"""Проверка кандидата тестбенчем RTLLM; эталонный RTL не загружается."""
from pathlib import Path
import json, re, shutil, subprocess, time


def code_only(text):
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', lambda m: ' ' * len(m[0]), text, flags=re.S)


def verify_receipts(stdout, token, groups):
    observed = re.findall(r'^VAI_RTL_(GROUP|DONE) ' + re.escape(token) + r'(?: (\w+))?\s*$', stdout, re.M)
    return observed == [('GROUP', g) for g in groups] + [('DONE', '')]


def instrument_upstream(text, token):
    pattern = r'\$display\s*\(\s*"[^"\n]*Your\s*Design\s*Passed[^"\n]*"\s*\)\s*;'
    text, count = re.subn(pattern, '$display("VAI_RTL_DONE ' + token + '");', text, flags=re.I)
    if count != 1:
        raise ValueError('Expected exactly one conditional upstream success receipt')
    return text


def policy(text, top, *, allow_timescale=False):
    if allow_timescale:
        text = re.sub(r'^\s*`timescale\s+\d+\s*(?:s|ms|us|ns|ps|fs)\s*/\s*\d+\s*(?:s|ms|us|ns|ps|fs)\s*$', '', text, flags=re.M)
    code = code_only(text)
    calls = set(re.findall(r'\$[A-Za-z_][A-Za-z0-9_$]*', code))
    forbidden = calls - {'$clog2', '$bits', '$signed', '$unsigned'}
    blocked = re.search(r'\b(?:bind|force|release|defparam)\b', code)
    # Совпадение имени локального сигнала с именем скрытого top допустимо.
    # Запрещены объявление/инстанцирование самого testbench и обращения через его иерархию.
    named = re.escape(top)
    testbench_use = (re.search(r'\bmodule\s+(?:automatic\s+)?' + named + r'\b', code)
                    or re.search(r'\b' + named + r'\s*\.', code)
                    or re.search(r'\b' + named + r'\s+(?:#\s*\([^;]*?\)\s*)?\w+\s*\(', code))
    return not (forbidden or '`' in code or '\\' in code or blocked or testbench_use)


def binding(compiled, top, target):
    nodes = []
    for line in compiled.splitlines():
        m = re.match(r'^(S_\w+) \.scope (\w+), "([^"]+)" "([^"]+)"(.*);$', line)
        if m:
            parent = re.search(r', (S_\w+)$', m[5])
            nodes.append((m[1], m[2], m[4], parent[1] if parent else None))
    reachable = {sid for sid, kind, module, parent in nodes if kind == 'module' and module == top and parent is None}
    for _ in range(len(nodes)):
        extra = {sid for sid, _, _, parent in nodes if parent in reachable} - reachable
        if not extra:
            break
        reachable.update(extra)
    return any(kind == 'module' and module == target and sid in reachable and parent is not None
               for sid, kind, module, parent in nodes)


def compile_ok(comp, binary):
    """Icarus can return status 0 for 256 elaboration errors on Linux."""
    if comp['timed_out'] or comp['exit_code'] != 0:
        return False
    diagnostic = re.search(
        r'(?im)^(?:.*?:\s*)?error:|^\s*[1-9]\d* error\(s\) during elaboration\.',
        comp['stderr'])
    if diagnostic:
        comp['failure_reason'] = 'compiler_errors_with_zero_exit'
        return False
    if not binary.is_file() or binary.stat().st_size == 0:
        # Without evidence of invalid RTL, do not count a tool failure against a model.
        raise RuntimeError(f'iverilog returned success without a usable {binary.name}: '
                           f'{comp["stderr"][:512]}')
    return True


def main():
    work, out = Path('/workspace'), Path('/out')
    case = json.loads(Path('/control/case.json').read_text())
    request = json.loads(Path('/control/request.json').read_text())
    token = request['proof_token']
    if not re.fullmatch('[a-f0-9]{32}', token):
        raise ValueError('Invalid private proof token')
    contract_mode = request.get('mode') == 'contract'
    repaired = not contract_mode and case['evaluation'].get('profile') == 'rtllm-repair-v1'
    tb = Path('/tests/testbench.sv').read_text()
    groups = case['evaluation'].get('check_groups', []) if repaired else []
    if contract_mode:
        tb, count = re.subn(r'\$display\s*\(\s*"VAI_CONTRACT_OK"\s*\)\s*;', '$display("VAI_RTL_DONE ' + token + '");', tb)
        if count != 1: raise ValueError('Expected exactly one contract receipt')
    else:
        tb = tb.replace('__TOKEN__', token) if repaired else instrument_upstream(tb, token)
    top = 'vai_contract_tb' if contract_mode else 'benchmark_tb' if repaired else re.search(r'\bmodule\s+(\w+)', code_only(tb))[1]
    test = work / 'test.sv'
    test.write_text(tb)
    for file in Path('/data').iterdir():
        if file.is_file():
            shutil.copy2(file, work / file.name)
    source = Path('/candidate') / case['evaluation']['source_files'][0]
    checked = policy(source.read_text(), top, allow_timescale=request.get('allow_timescale', False))
    result = {'case_id': case['id'], 'testbench_profile': 'repaired' if repaired else 'upstream',
              'verdict': 'fail', 'checks': {'source_policy': {'status': 'pass' if checked else 'fail'}},
              'reference_rtl_used': False, 'runs': []}
    if not checked:
        (out / 'evaluation.json').write_text(json.dumps(result, indent=2))
        return

    def execute(argv, seconds):
        start = time.monotonic()
        try:
            p = subprocess.run(argv, cwd=work, capture_output=True, timeout=seconds)
            return {'argv': argv, 'exit_code': p.returncode, 'timed_out': False,
                    'stdout': p.stdout[:131072].decode(errors='replace'),
                    'stderr': p.stderr[:131072].decode(errors='replace'),
                    'truncated': len(p.stdout) > 131072 or len(p.stderr) > 131072,
                    'seconds': time.monotonic() - start}
        except subprocess.TimeoutExpired:
            return {'argv': argv, 'exit_code': None, 'timed_out': True, 'stdout': '', 'stderr': '',
                    'truncated': False, 'seconds': time.monotonic() - start}

    configurations = [None]
    if repaired and case['title'] == 'asyn_fifo':
        configurations = [{'TEST_WIDTH': 4, 'TEST_DEPTH': 4}, {'TEST_WIDTH': 8, 'TEST_DEPTH': 8}, {'TEST_WIDTH': 8, 'TEST_DEPTH': 16}]
    for index, config in enumerate(configurations):
        binary = work / ('candidate-' + str(index) + '.vvp')
        options = [item for key, value in (config or {}).items() for item in ('-P', f'{top}.{key}={value}')]
        comp = execute(['iverilog', '-g2012', '-s', top, *options, '-o', str(binary), str(test), str(source)], 10)
        run = {'configuration': config, 'compile': comp, 'simulation': None, 'target_binding': False, 'pass': False}
        run['compiled'] = compile_ok(comp, binary)
        if run['compiled']:
            run['target_binding'] = binding(binary.read_text(errors='replace'), top, case['target_module'])
            sim = execute(['vvp', '-n', str(binary)], 45 if case['title'] == 'radix2_div' else 15)
            run['simulation'] = sim
            run['pass'] = (sim['exit_code'] == 0 and not sim['timed_out'] and not sim['truncated']
                           and run['target_binding'] and verify_receipts(sim['stdout'], token, groups)
                           and not re.search(r'(?im)^\s*(?:ERROR|FATAL):', sim['stdout'] + '\n' + sim['stderr']))
        result['runs'].append(run)
    result['checks'].update(
        compile={'status': 'pass' if all(x['compiled'] for x in result['runs']) else 'fail'},
        target_binding={'status': 'pass' if all(x['target_binding'] for x in result['runs']) else 'fail'},
        functional={'status': 'pass' if all(x['pass'] for x in result['runs']) else 'fail'})
    result['verdict'] = 'pass' if all(x['status'] == 'pass' for x in result['checks'].values()) else 'fail'
    if request.get('run_synthesis'):
        script = ('read_verilog -sv ' + str(source) + '; hierarchy -check -top ' + case['target_module']
                  + '; proc; opt_clean; check -assert; write_json /out/hierarchy.json; flatten; opt_clean; check -assert; write_json /out/lowered.json; '
                  + 'synth -noabc -top ' + case['target_module'] + '; check -assert; stat')
        synth = execute(['yosys', '-Q', '-T', '-p', script], 40)
        result['synthesis'] = {'status': 'inconclusive' if synth['timed_out'] else 'pass' if synth['exit_code']==0 else 'fail', 'execution': synth}
    else:
        result['synthesis'] = {'status': 'not_applicable' if case['title']=='clkgenerator' else 'not_requested'}
    (out / 'evaluation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'case_id': case['id'], 'verdict': result['verdict']}))


if __name__ == '__main__':
    main()
