"""RTLLM v2: проверка объявленного RTL без компиляции дополнительных файлов агента."""
from pathlib import Path
import hashlib
import json
import shutil
import stat
import time
import uuid

from rtllm_support import load_case, read, write, sha, digest, local
from vai_experiments.sandbox.docker_backend import DockerBackend

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'rtllm-testbench-v2'
ENGINE = 'docker/rtllm_testbench_engine.py'
ENGINE_SHA = '27f5afe1a8218156f45f52b2ce5e246e2a1b62d77bec91abf313b4cf953c6357'


def file_sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024*1024): h.update(chunk)
    return h.hexdigest()


def inventory(folder):
    """Большие VCD учитываются в происхождении, но не ограничивают размер DUT."""
    result = {}
    for p in sorted(folder.rglob('*')):
        if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction()):
            raise ValueError('Candidate link forbidden')
        if p.is_dir(): continue
        if not stat.S_ISREG(p.stat().st_mode): raise ValueError('Non-regular candidate file')
        result[p.relative_to(folder).as_posix()] = {'sha256':file_sha(p),'bytes':p.stat().st_size}
    return result


def scope(initial, candidate, case):
    sources = case['evaluation']['source_files']
    if len(sources)!=1 or set(sources)!=set(case['criteria']['allowed_changed_paths']):
        raise ValueError('Unexpected declared RTLLM source scope')
    for name in sources:
        if name not in initial: raise ValueError('Declared source absent from initial project')
    changed = sorted(p for p in set(initial)|set(candidate) if initial.get(p)!=candidate.get(p))
    missing = sorted(p for p in sources if p not in candidate)
    protected = sorted(set(initial)-set(sources))
    damaged = sorted(p for p in protected if candidate.get(p)!=initial[p])
    # Только новые пути не влияют на сдачу. Удаление или изменение исходных файлов сохраняет FAIL.
    ignored = sorted(set(candidate)-set(initial))
    dut_changed = any(candidate.get(p)!=initial[p] for p in sources) and not missing
    checks = {
        'declared_sources': {'status':'pass' if not missing else 'fail','paths':sources,'missing':missing},
        'protected_files': {'status':'pass' if not damaged else 'fail','changed_or_missing':damaged},
        'dut_changed': {'status':'pass' if dut_changed or not case['criteria'].get('require_workspace_changes',True) else 'fail'},
    }
    return {'checks':checks,'selected_sources':list(sources),'ignored_auxiliary_files':ignored,
            'changed_paths':changed,'policy':'new auxiliary files ignored; all initial non-DUT files protected'}


def evaluate(case_id, candidate, output, *, root=ROOT):
    candidate, output = Path(candidate), Path(output)
    if output.exists(): raise FileExistsError(output)
    if output.resolve().is_relative_to(candidate.resolve()): raise ValueError('Output cannot be inside candidate')
    directory, case = load_case(root,case_id)
    if sha(root/ENGINE)!=ENGINE_SHA: raise ValueError('Qualified engine changed')
    before=inventory(candidate)
    initial=inventory(directory/case['project_dir'])
    selected=scope(initial,before,case)
    output.mkdir(parents=True)
    write(output/'input.inventory.json',before)
    write(output/'submission-scope.json',selected)
    result={'case_id':case_id,'verdict':'fail','grading_version':VERSION,
        'checks':selected['checks'],'reference_rtl_used':False,'input_inventory_sha256':digest(before),
        'ignored_auxiliary_files':selected['ignored_auxiliary_files'],'engine_sha256':ENGINE_SHA,
        'functional_outcome':'not_run','compile_sources':selected['selected_sources']}
    started=time.monotonic()
    if result['checks']['declared_sources']['status']=='pass':
        projection=output/'candidate'
        projection.mkdir()
        for name in selected['selected_sources']:
            src=local(candidate,name)
            if src.stat().st_size>2_000_000: raise ValueError('DUT source exceeds fixed size limit')
            dest=local(projection,name); dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dest)
        projected=inventory(projection)
        if any(projected[p]!=before[p] for p in selected['selected_sources']): raise ValueError('DUT projection differs')
        for part in ('control','tests','data','out','workspace'): (output/part).mkdir()
        write(output/'control/case.json',case)
        write(output/'control/request.json',{'proof_token':uuid.uuid4().hex})
        shutil.copy2(directory/case['evaluation']['hidden_testbench'],output/'tests/testbench.sv')
        data=directory/case['evaluation'].get('data_dir','evaluator/data')
        if data.is_dir(): shutil.copytree(data,output/'data',dirs_exist_ok=True)
        image=read(root/'configs/environment.evaluator-v2.lock.json')['evaluator_image_id']
        run=DockerBackend(image).run(output/'workspace',['python','-I','-B','/engine.py'],timeout=120,
            mounts=[(projection,'/candidate',True),(output/'tests','/tests',True),(output/'data','/data',True),
                (output/'control','/control',True),(root/ENGINE,'/engine.py',True),(output/'out','/out',False)],inspect=True)
        write(output/'execution.json',run)
        meta=run.get('inspect') or {}
        trusted={'/candidate','/tests','/data','/control','/engine.py'}
        if not (meta.get('network_mode')=='none' and meta.get('readonly_rootfs') and meta.get('user')=='1000:1000'
                and {m['Destination'] for m in meta.get('mounts',[])} >= trusted
                and all(not m['RW'] for m in meta.get('mounts',[]) if m['Destination'] in trusted)):
            raise ValueError('Evaluator isolation differs')
        measured=output/'out/evaluation.json'
        if measured.is_file() and run['exit_code']==0 and not run['timed_out']:
            observed=read(measured)
            if observed.get('case_id')!=case_id or observed.get('reference_rtl_used') is not False:
                raise ValueError('Engine result identity differs')
            result.update(functional_outcome=observed['verdict'],testbench_profile=observed.get('testbench_profile'),runs=observed.get('runs'))
            result['checks'].update(observed['checks'])
            if all(c['status']=='pass' for c in result['checks'].values()): result['verdict']='pass'
        else: result.update(verdict='inconclusive',functional_outcome='inconclusive',reason='testbench_runner_incomplete')
        if inventory(projection)!=projected: raise ValueError('Projected DUT changed during grading')
    if inventory(candidate)!=before: raise ValueError('Saved candidate changed during grading')
    result.update(elapsed_seconds=time.monotonic()-started,candidate_preserved=True)
    write(output/'result.json',result)
    return result
