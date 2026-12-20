"""Проверка и фиксация хешей выпуска. Модельные клиенты не импортируются."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(r'E:\Work\MIEM\vai_experiments')
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def local(root,name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name or Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Unsafe release path')
    path=root/name
    if not path.resolve().is_relative_to(root.resolve()):raise ValueError('Release path escapes root')
    cursor=root
    for piece in Path(name).parts:
        cursor=cursor/piece
        if cursor.is_symlink() or (hasattr(cursor,'is_junction') and cursor.is_junction()):raise ValueError('Release links forbidden')
    return path
def tree(folder):
    result={};directories=[]
    for p in sorted(folder.rglob('*')):
        if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction()):raise ValueError('Release directory links forbidden')
        if '__pycache__' in p.parts:raise ValueError('Bytecode cache forbidden in frozen tree')
        if p.is_file():result[p.relative_to(folder).as_posix()]=sha(p)
        elif p.is_dir():directories.append(p.relative_to(folder).as_posix())
    return {'files':result,'directories':directories}
def verify(lock_path,root=ROOT,*,expected_release_id):
    lock=read(lock_path);payload={k:v for k,v in lock.items() if k!='release_id'}
    if lock['release_id']!=digest(payload) or lock['release_id']!=expected_release_id:raise ValueError('Release descriptor changed or differs from pinned release ID')
    if not lock.get('frozen') or not lock.get('qualification_passed'):raise ValueError('Release is not qualified/frozen')
    for name,expected in lock['files'].items():
        file=local(root,name)
        if sha(file)!=expected:raise ValueError('Frozen file changed: '+name)
        if file.suffix=='.py':
            cache=file.parent/'__pycache__'
            caches=([file.with_suffix('.pyc')] if file.with_suffix('.pyc').exists() else [])
            if cache.exists():caches.extend(cache.glob(file.stem+'.*.pyc'))
            for p in caches:
                rel=p.relative_to(root).as_posix()
                if rel not in lock['files'] or sha(p)!=lock['files'][rel]:
                    raise ValueError('Unpinned bytecode cache for frozen Python source: '+name)
    for name,expected in lock['trees'].items():
        folder=local(root,name)
        if tree(folder)!=expected:raise ValueError('Frozen directory changed: '+name)
    if lock.get('model_execution_authorized') is not False:raise ValueError('Preparation release unexpectedly authorizes model calls')
    return {'passed':True,'release_id':lock['release_id'],'snapshot':lock['snapshot'],'files_verified':len(lock['files']),
        'trees_verified':len(lock['trees']),'model_execution_authorized':False}
def negative_regressions(folder):
    """Проверить отказ при изменении файла, добавлении файла и правке дескриптора."""
    folder=Path(folder);folder.mkdir();(folder/'data').mkdir();file=folder/'data/x.txt';file.write_text('frozen',encoding='utf-8')
    lock={'frozen':True,'qualification_passed':True,'model_execution_authorized':False,'snapshot':'fixture',
        'files':{'data/x.txt':sha(file)},'trees':{'data':tree(folder/'data')}}
    lock['release_id']=digest(lock);expected_id=lock['release_id'];path=folder/'lock.json';path.write_text(json.dumps(lock),encoding='utf-8');verify(path,folder,expected_release_id=expected_id)
    def reject():
        try:verify(path,folder,expected_release_id=expected_id)
        except ValueError:return
        raise AssertionError('Modified release accepted')
    file.write_text('changed',encoding='utf-8');reject();file.write_text('frozen',encoding='utf-8')
    extra=folder/'data/extra.txt';extra.write_text('extra',encoding='utf-8');reject()
    # Удаляется только созданный этим тестом одиночный файл внутри fixture.
    extra.unlink();cache=folder/'data/__pycache__';cache.mkdir();reject();cache.rmdir()
    changed=dict(lock);changed['snapshot']='altered';path.write_text(json.dumps(changed),encoding='utf-8');reject()
    changed['release_id']=digest({k:v for k,v in changed.items() if k!='release_id'});path.write_text(json.dumps(changed),encoding='utf-8');reject()
    path.write_text(json.dumps(lock),encoding='utf-8');verify(path,folder,expected_release_id=expected_id)
    # Старые кеши не удаляются: разрешён только явно закреплённый SHA каждого кеша.
    runtime=folder/'runtime';runtime.mkdir();source=runtime/'helper.py';source.write_text('x=1',encoding='utf-8')
    cache=runtime/'__pycache__';cache.mkdir();bytecode=cache/'helper.cpython-test.pyc';bytecode.write_bytes(b'fixture-bytecode')
    second=dict(lock);second['files']=dict(lock['files']);second['files']['runtime/helper.py']=sha(source)
    second['release_id']=digest({k:v for k,v in second.items() if k!='release_id'})
    path.write_text(json.dumps(second),encoding='utf-8');second_id=second['release_id']
    try:verify(path,folder,expected_release_id=second_id)
    except ValueError:pass
    else:raise AssertionError('Unpinned cache accepted')
    second['files']['runtime/__pycache__/helper.cpython-test.pyc']=sha(bytecode)
    second['release_id']=digest({k:v for k,v in second.items() if k!='release_id'});second_id=second['release_id']
    path.write_text(json.dumps(second),encoding='utf-8');verify(path,folder,expected_release_id=second_id)
    bytecode.write_bytes(b'changed')
    try:verify(path,folder,expected_release_id=second_id)
    except ValueError:pass
    else:raise AssertionError('Changed pinned cache accepted')
    bytecode.write_bytes(b'fixture-bytecode');verify(path,folder,expected_release_id=second_id)
    return {'positive':2,'negative':7,'passed':True}
def main():
    sys.stdout.reconfigure(encoding='utf-8')
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['verify']);p.add_argument('lock',type=Path);p.add_argument('--release-id',required=True);a=p.parse_args()
    print(json.dumps(verify(a.lock,expected_release_id=a.release_id),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
