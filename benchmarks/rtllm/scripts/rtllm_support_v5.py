"""Изолированный адаптер RTLLM. Не импортирует агента или клиент модели."""
from pathlib import Path
import json,re,hashlib,shutil

POINTER='datasets/manifests/rtllm-corpus-v5.json'
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def files(folder):
    result={};total=0
    for p in sorted(folder.rglob('*')):
        if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction()):raise ValueError('Links forbidden')
        if p.is_dir():continue
        if not p.is_file() or p.stat().st_size>2_000_000:raise ValueError('Invalid file')
        total+=p.stat().st_size
        if total>16_000_000:raise ValueError('Case too large')
        result[p.relative_to(folder).as_posix()]=sha(p)
    return result
def local(folder,name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name:raise ValueError('Unsafe path')
    p=Path(name)
    if p.is_absolute() or '..' in p.parts:raise ValueError('Path escapes root')
    target=folder/p
    if not target.resolve().is_relative_to(folder.resolve()):raise ValueError('Path escapes root')
    cursor=folder
    for part in p.parts:
        cursor=cursor/part
        if cursor.is_symlink() or (hasattr(cursor,'is_junction') and cursor.is_junction()):raise ValueError('Links forbidden')
    return target
def load_manifest(root):
    pointer=read(root/POINTER)
    if not re.fullmatch(r'rtllm-[a-f0-9]{16}',pointer.get('snapshot','')):raise ValueError('Unsafe snapshot')
    folder=local(root/'datasets/trusted',pointer['snapshot'])
    if sha(folder/'import.json')!=pointer['manifest_sha256']:raise ValueError('Manifest changed')
    m=read(folder/'import.json')
    if m.get('schema_version')!='vai.rtllm-corpus.v1' or len(m['cases'])!=50:raise ValueError('Wrong corpus schema/count')
    identity=digest([{'id':c['id'],'files':c['files']} for c in m['cases']])
    if identity!=m['id'] or identity!=pointer['id'] or folder.name!='rtllm-'+identity[:16]:raise ValueError('Identity mismatch')
    ids=[c['id'] for c in m['cases']]
    if len(set(ids))!=50:raise ValueError('Duplicate case')
    for item in m['cases']:
        if not re.fullmatch(r'RTLLM-GEN-\d{3}',item['id']):raise ValueError('Unsafe case id')
        if files(folder/'cases'/item['id'])!=item['files']:raise ValueError('Case changed: '+item['id'])
    return folder,m
def load_case(root,case_id):
    folder,m=load_manifest(root)
    if case_id not in [c['id'] for c in m['cases']]:raise ValueError('Unknown case')
    directory=folder/'cases'/case_id;c=read(directory/'case.json')
    if c['id']!=case_id:raise ValueError('Case identity mismatch')
    project=local(directory,c['project_dir']);oracle=local(directory,c['oracle_project_dir'])
    hidden=local(directory,c['evaluation']['hidden_testbench'])
    if not project.is_dir() or not oracle.is_dir() or not hidden.is_file():raise ValueError('Missing case inputs')
    if hidden.is_relative_to(project) or oracle.is_relative_to(project):raise ValueError('Trusted material in workspace')
    expected={'LICENSE','TASK.md','filelist.f',c['evaluation']['source_files'][0]}
    if set(files(project))!=expected:raise ValueError('Unexpected visible files')
    return directory,c
def prepare_workspace(root,case_id,destination,*,inspection_only=False):
    directory,c=load_case(root,case_id)
    if not inspection_only:raise PermissionError('RTLLM model series not enabled; complete independent semantic qualification first')
    if destination.exists():raise FileExistsError(destination)
    if destination.resolve().is_relative_to((root/'datasets/trusted').resolve()):raise ValueError('Cannot prepare inside trusted corpus')
    shutil.copytree(directory/c['project_dir'],destination)
    initial=files(directory/c['project_dir'])
    if files(destination)!=initial:raise ValueError('Copy changed')
    return {'case_id':case_id,'initial_snapshot':initial,
        'prompt':'\n'.join(local(directory,p).read_text(encoding='utf-8') for p in c['prompt_files']),
        'inspection_only':True,'model_execution_enabled':False}

def strip_comments(text):return re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S)
def interface_from_reference(text,public_name,testbench):
    code=strip_comments(text)
    blocks=list(re.finditer(r'\bmodule\s+(\w+)\b(.*?)\bendmodule\b',code,re.S))
    names=[b.group(1) for b in blocks]
    special={'adder_pipe_64bit':'verified_adder_64bit','multi_pipe_4bit':'verified_multi_pipe'}
    chosen=next((n for n in (public_name,'verified_'+public_name,special.get(public_name)) if n in names),None)
    if not chosen:raise ValueError('No reference top for '+public_name)
    block=next(b.group(0) for b in blocks if b.group(1)==chosen)
    header,body=block.split(';',1)
    header=re.sub(r'\bmodule\s+'+re.escape(chosen)+r'\b','module '+public_name,header,count=1)+';'
    ansi=bool(re.search(r'\b(?:input|output|inout)\b',header))
    port_declarations=[] if ansi else re.findall(r'^\s*(?:input|output|inout)\b[^;]*;',body,re.M)
    if not ansi and not port_declarations:raise ValueError('No port declarations')
    parameters=re.findall(r'^\s*parameter\b[^;]*;',body,re.M)
    parameter_names={p:set(re.findall(r'\b(\w+)\s*=',p)) for p in parameters}
    used=set(re.findall(r'\b\w+\b',header+' '.join(port_declarations)))
    used.update(re.findall(r'\.(\w+)\s*\(',testbench))
    selected=[]
    for _ in range(len(parameters)+1):
        for p,n in parameter_names.items():
            if n&used and p not in selected:
                selected.append(p);used.update(re.findall(r'\b\w+\b',p))
    stub='// Interface-only task stub. Implement the required behavior.\n'+header+'\n'+'\n'.join(selected+port_declarations)+'\nendmodule\n'
    assert not re.search(r'\b(?:assign|always|initial|function|task)\b',strip_comments(stub))
    normalized=re.sub(r'(\bmodule\s+)'+re.escape(chosen)+r'\b',r'\g<1>'+public_name,text,count=1)
    return stub,normalized,{'original_top':chosen,'public_top':public_name,
        'oracle_top_renamed':chosen!=public_name,'stub_origin':'port/required-parameter declarations only; no implementation'}
