"""Офлайн-квалификация двух задач или всех50; не импортирует модельные клиенты."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor,as_completed
import sys,shutil,re,json,traceback,argparse,importlib.util,subprocess
ROOT=Path(r'E:\Work\MIEM\vai_experiments');STAGE=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(1,str(STAGE))
from rtllm_support_v5 import read,write,sha,load_case,load_manifest
from rtllm_evaluator_v6 import evaluate,assets
from controls import positive,mutants
from contracts import CONTRACTS
def helper(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
seven=helper(ROOT/'evaluation/rtllm-v4/controls.py','seven_controls')
legacy=helper(ROOT/'evaluation/rtllm-v3.1/controls.py','legacy_controls')
legacycontracts=helper(ROOT/'evaluation/rtllm-v3.1/contracts.py','legacy_contracts')
SEVEN=(3,20,21,22,28,42,44)
def correct(n,d,c):
    if n in CONTRACTS:return positive(n)
    if n in SEVEN:return seven.positive(n)
    if n in legacycontracts.NOTES:return legacy.positive(n,d,c)
    text=(d/c['oracle_project_dir']/c['evaluation']['source_files'][0]).read_text(encoding='utf-8-sig')
    if n==41:text=text.replace('if(!brstn)\ten_data_reg','if(!arstn)\ten_data_reg')
    return text
def one(out,n,kind,code):
    cid=f'RTLLM-GEN-{n:03d}';d,c=load_case(ROOT,cid);path=out/(cid+'-'+kind);path.mkdir();candidate=path/'candidate'
    shutil.copytree(d/c['project_dir'],candidate);(candidate/c['evaluation']['source_files'][0]).write_text(code,encoding='utf-8')
    try:
        result=evaluate(cid,candidate,path/'evaluation',root=ROOT);expected='pass' if (kind.startswith('positive') or kind=='alternate') else 'fail'
        row={'case_id':cid,'kind':kind,'expected':expected,'actual':result['verdict'],'matched':result['verdict']==expected,
            'functional':result['testbench_verdict'],'synthesis':(result.get('synthesis') or {}).get('status'),
            'failed_criteria':result.get('failed_criteria'),'evaluation':str(path/'evaluation/result.json')}
        if kind.startswith('mutant_'):
            phase=result.get('supplemental') or result.get('upstream') or {}
            row['compile_passed']=(phase.get('checks') or {}).get('compile',{}).get('status')=='pass'
            row['matched']=row['matched'] and row['compile_passed'] and row['functional']=='fail' and row['synthesis']=='pass'
    except Exception as e:row={'case_id':cid,'kind':kind,'matched':False,'error':str(e),'traceback':traceback.format_exc()}
    write(path/'assertion.json',row);return row
def main():
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser();p.add_argument('--full',action='store_true');p.add_argument('--ids',default='17,43');a=p.parse_args()
    ids=list(range(1,51)) if a.full else [int(s) for s in a.ids.split(',')];folder,m=load_manifest(ROOT);_,lock=assets(ROOT)
    out=ROOT/'artifacts'/('rtllm-v6-qualification-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'));out.mkdir()
    shutil.copytree(ROOT/'evaluation/rtllm-v6',out/'evaluator-assets',ignore=shutil.ignore_patterns('__pycache__'))
    write(out/'evaluator-manifest.json',lock);shutil.copy2(ROOT/'scripts/rtllm_evaluator_v6.py',out/'host.py');shutil.copytree(STAGE,out/'tools',ignore=shutil.ignore_patterns('__pycache__'))
    preflight=subprocess.run(['docker','version','--format','{{.Server.Version}}'],capture_output=True,text=True,timeout=8);assert preflight.returncode==0 and preflight.stdout.strip()
    write(out/'conditions.json',{'corpus_id':m['id'],'snapshot':folder.name,'ids':ids,'workers':4,'docker_version':preflight.stdout.strip(),'model_requests':0,'paid_requests':0})
    jobs=[]
    for n in ids:
        d,c=load_case(ROOT,f'RTLLM-GEN-{n:03d}');code=correct(n,d,c);
        if n!=45:code=re.sub(r'^\s*`timescale[^\n]*','',code,flags=re.M)
        jobs.append((n,'positive',code))
        if n in CONTRACTS:jobs.append((n,'alternate',positive(n,True)))
        stub=(d/c['project_dir']/c['evaluation']['source_files'][0]).read_text(encoding='utf-8-sig');clean=re.sub(r'//[^\n]*|/\*.*?\*/',' ',stub,flags=re.S)
        outputs=re.findall(r'\boutput\s+(?:(?:reg|wire|logic|signed)\b\s*)*(?:\[[^]]+\]\s*)?(\w+)',clean);assert outputs
        for kind,bit in (('zero','0'),('one','1')):
            text=re.sub(r'\breg\b','wire',stub);text=text.replace('endmodule','\n'.join("assign "+s+"='"+bit+';' for s in outputs)+'\nendmodule',1);jobs.append((n,kind,text))
        if n in CONTRACTS:changes=mutants(n)
        elif n in SEVEN:changes=seven.mutants(n)
        elif n in legacycontracts.NOTES:changes={'semantic':legacy.mutant(n,code)}
        else:changes={}
        jobs.extend((n,'mutant_'+key,value) for key,value in changes.items())
    from additional_controls import additions
    jobs.extend(j for j in additions(ROOT) if j[0] in ids)
    print(str(out),flush=True);rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for f in as_completed([pool.submit(one,out,*j) for j in jobs]):
            r=f.result();rows.append(r);write(out/'progress.json',rows);print(json.dumps({k:r.get(k) for k in ('case_id','kind','actual','matched','error')},ensure_ascii=False),flush=True)
    write(out/'qualification.json',{'corpus_id':m['id'],'N':len(rows),'all_expected':all(r['matched'] for r in rows),'results':rows,
        'evaluator_manifest_sha256':sha(ROOT/'evaluation/rtllm-v6/manifest.json'),'model_requests':0,'paid_requests':0})
    print(json.dumps({'artifact':str(out),'N':len(rows),'all_expected':all(r['matched'] for r in rows)}),flush=True)
if __name__=='__main__':main()
