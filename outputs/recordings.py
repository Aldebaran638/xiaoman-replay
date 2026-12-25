from pathlib import Path
import hashlib,json,os,tempfile
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def identity(path):
    st=path.stat()
    return [st.st_size,st.st_mtime_ns]
def remember(folder,path,sha=None):
    path=Path(path)
    record=folder/'source.json'
    info=identity(path)
    if record.exists():
        old=json.loads(record.read_text('utf8'))
        if old['path']==str(path) and old['info']==info:return old['sha']
    value=sha or digest(path)
    if identity(path)!=info:raise ValueError('文件正在变化')
    with tempfile.NamedTemporaryFile('w',dir=folder,delete=False,encoding='utf8') as f:
        json.dump(dict(path=str(path),info=info,sha=value),f)
    os.replace(f.name,record)
    return value
def existing(work,size,checksum):
    wanted=None
    for idx in (work/'replays').glob('*/frames.json'):
        source=Path(json.loads(idx.read_text('utf8'))['path'])
        if not source.is_file() or source.stat().st_size!=size:continue
        record=idx.parent/'source.json'
        if record.exists():
            prior=json.loads(record.read_text('utf8'))
            if prior['info']!=identity(source) and prior['sha']!=digest(source):continue
        if wanted is None:wanted=checksum()
        if remember(idx.parent,source)==wanted:return source
    return None
