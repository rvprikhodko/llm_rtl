"""Версионированная оценка RTLLM: тесты, синтез, структура и ограничения отдельно."""
from pathlib import Path
import argparse,copy,importlib.util,json,re,shutil,sys,time,uuid
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
from rtllm_support_v5 import read,write,sha,digest,load_case,load_manifest,local
from rtllm_evaluator_v2 import inventory,scope
from vai_experiments.sandbox.docker_backend import DockerBackend

ASSETS='evaluation/rtllm-v6'
VERSION='rtllm-contract-v6'

def assets(root=ROOT):
    folder=root/ASSETS; lock=read(folder/'manifest.json')
    if any(sha(root/p)!=h for p,h in lock['files'].items()):raise ValueError('V3 asset changed')
    if sha(root/'datasets/manifests/rtllm-corpus-v5.json')!=lock['corpus_pointer_sha256']:raise ValueError('Corpus changed')
    return folder,lock

def invoke(case,projection,out,testbench,mode,root,*,synthesis):
    folder,_=assets(root)
    for part in ('control','tests','data','out','workspace'):(out/part).mkdir(parents=True,exist_ok=False)
    write(out/'control/case.json',case)
    write(out/'control/request.json',{'proof_token':uuid.uuid4().hex,'mode':mode,'run_synthesis':synthesis,'allow_timescale':case['title']=='clkgenerator'})
    (out/'tests/testbench.sv').write_text(testbench,encoding='utf-8')
    directory,_=load_case(root,case['id']); data=directory/case['evaluation'].get('data_dir','evaluator/data')
    if data.is_dir():shutil.copytree(data,out/'data',dirs_exist_ok=True)
    image=read(root/'configs/environment.evaluator-v2.lock.json')['evaluator_image_id']
    run=DockerBackend(image).run(out/'workspace',['python','-I','-B','/engine.py'],timeout=120,inspect=True,
        mounts=[(projection,'/candidate',True),(out/'control','/control',True),(out/'tests','/tests',True),
                (out/'data','/data',True),(out/'out','/out',False),(folder/'engine.py','/engine.py',True)])
    write(out/'execution.json',run)
    meta=run.get('inspect') or {}; trusted={'/candidate','/control','/tests','/data','/engine.py'}
    if not (meta.get('network_mode')=='none' and meta.get('readonly_rootfs') and meta.get('user')=='1000:1000'
            and {m['Destination'] for m in meta.get('mounts',[])}>=trusted
            and all(not m['RW'] for m in meta.get('mounts',[]) if m['Destination'] in trusted)):
        raise ValueError('V3 isolation failure')
    if run['exit_code']!=0 or run['timed_out'] or not (out/'out/evaluation.json').is_file():
        return {'verdict':'inconclusive','reason':'kernel_incomplete','checks':{}}
    result=read(out/'out/evaluation.json')
    if result.get('case_id')!=case['id'] or result.get('reference_rtl_used') is not False:raise ValueError('Kernel identity differs')
    return result

def evaluate(case_id,candidate,output,*,root=ROOT,run_synthesis=True):
    candidate,output=Path(candidate),Path(output)
    if output.exists():raise FileExistsError(output)
    if output.resolve().is_relative_to(candidate.resolve()):raise ValueError('Output cannot be inside candidate')
    folder,lock=assets(root); directory,case=load_case(root,case_id); spec=read(folder/'registry.json')['cases'][case_id]
    if sha(directory/'case.json')!=spec['source_case_sha256']:raise ValueError('Case changed')
    before=inventory(candidate); initial=inventory(directory/case['project_dir']); selection=scope(initial,before,case)
    output.mkdir(parents=True);write(output/'input.inventory.json',before);write(output/'submission-scope.json',selection)
    result={'grading_version':VERSION,'case_id':case_id,'verdict':'inconclusive','testbench_verdict':'not_run',
        'contract_status':spec['contract_status'],'coverage_status':spec['coverage_status'],'ambiguities_ru':spec['ambiguities_ru'],
        'checks':selection['checks'],'ignored_auxiliary_files':selection['ignored_auxiliary_files'],
        'input_inventory_sha256':digest(before),'reference_rtl_used':False,'agent_completion':'not_inferred_from_candidate'}
    start=time.monotonic()
    if selection['checks']['declared_sources']['status']=='fail':
        result.update(verdict='fail',reason='missing_declared_dut')
    else:
        projection=output/'candidate';projection.mkdir()
        for name in selection['selected_sources']:
            src=local(candidate,name)
            if src.stat().st_size>2_000_000:raise ValueError('DUT source too large')
            dest=local(projection,name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
        upstream=invoke(case,projection,output/'original-tests',(directory/case['evaluation'].get('diagnostic_testbench',case['evaluation']['hidden_testbench'])).read_text(encoding='utf-8'),'upstream',root,
                        synthesis=run_synthesis and case['title']!='clkgenerator')
        result['upstream']=upstream
        supplemental=None
        if spec.get('supplemental'):
            supplemental=invoke(case,projection,output/'contract-tests',(folder/spec['supplemental']).read_text(encoding='utf-8'),'contract',root,synthesis=False)
            result['supplemental']=supplemental
        vals=[upstream['verdict']]+([supplemental['verdict']] if supplemental else [])
        result['testbench_verdict']='fail' if 'fail' in vals else 'pass' if all(x=='pass' for x in vals) else 'inconclusive'
        result['synthesis']=upstream.get('synthesis',{'status':'not_run'})
        if case['title']=='clkgenerator':result['synthesis']={'status':'not_applicable','reason':'visible task is simulation-only clock source'}
        structure={'status':'not_applicable'}
        lowered=output/'original-tests/out/lowered.json'
        if case_id in ('RTLLM-GEN-008','RTLLM-GEN-009','RTLLM-GEN-029','RTLLM-GEN-041'):
            if lowered.exists():
                module_spec=importlib.util.spec_from_file_location('v3structure',folder/'structure.py')
                helper=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(helper)
                structure=helper.assess(read(lowered),case)
                if case_id in ('RTLLM-GEN-008','RTLLM-GEN-009'):
                    arc_spec=importlib.util.spec_from_file_location('v6architecture',folder/'architecture.py')
                    arc=importlib.util.module_from_spec(arc_spec);arc_spec.loader.exec_module(arc)
                    hierarchy=output/'original-tests/out/hierarchy.json'
                    structure=arc.assess(read(hierarchy),case) if hierarchy.exists() else {'status':'inconclusive','reason':'hierarchy_missing'}
            else:structure={'status':'inconclusive','reason':'lowered_netlist_missing'}
        result['structure']=structure
        decision_spec=importlib.util.spec_from_file_location('v31decision',folder/'decision.py')
        decision=importlib.util.module_from_spec(decision_spec);decision_spec.loader.exec_module(decision)
        result.update(decision.decide(result,spec))
        result['upstream_authority']=spec.get('upstream_authority','required')
        result['all_testbenches_verdict']=result['testbench_verdict']
        if spec.get('upstream_authority')=='diagnostic_only':
            result['testbench_verdict']=decision.functional_status(supplemental)
            result['diagnostic_upstream_verdict']=upstream['verdict']
        if inventory(projection)!={n:before[n] for n in selection['selected_sources']}:raise ValueError('Projection changed')
    if inventory(candidate)!=before:raise ValueError('Saved candidate changed')
    result.update(elapsed_seconds=time.monotonic()-start,candidate_preserved=True)
    write(output/'result.json',result)
    return result

def main():
    sys.stdout.reconfigure(encoding='utf-8'); p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('case_id');p.add_argument('candidate',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    result=evaluate(a.case_id,a.candidate,a.output)
    print(json.dumps({'case':a.case_id,'verdict':result['verdict'],'testbench_verdict':result['testbench_verdict']}))
if __name__=='__main__':main()
