"""Standard-library build identity shared by setup, launch and static serving."""
import hashlib
import json
import re
import stat
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def confined(path,root):
    root=Path(root).absolute();path=Path(path)
    if not path.resolve().is_relative_to(root) or root.resolve()!=root or path.is_symlink() or path.exists() and getattr(path.lstat(),'st_file_attributes',0) & getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0): raise ValueError('Build path escapes the frontend directory or uses a link')
    return path

def build_files(directory,root):
    for path in sorted(directory.iterdir()):
        confined(path,root)
        if path.is_file(): yield path
        elif path.is_dir(): yield from build_files(path,root)

def source_identity(root):
    frontend=root/'frontend';names=[]
    for folder in ['src','e2e','scripts','public']:
        directory=frontend/folder
        if directory.exists(): names += list(build_files(directory,frontend))
    names += [p for p in frontend.iterdir() if p.is_file() and (p.suffix in {'.json','.ts','.html'} or p.name.startswith('.env'))]
    return {p.relative_to(frontend).as_posix():sha(confined(p,frontend)) for p in sorted(set(names))}

class Entries(HTMLParser):
    def __init__(self): super().__init__();self.paths=[]
    def handle_starttag(self,tag,attrs):
        data=dict(attrs)
        if tag=='script' and data.get('src'): self.paths.append(data['src'])
        if tag=='link' and data.get('rel') in {'stylesheet','modulepreload','icon'} and data.get('href'): self.paths.append(data['href'])

def assets(root):
    folder=root/'frontend/dist';index=confined(folder/'index.html',folder)
    if not index.is_file(): raise ValueError('Frontend build is missing; run python scripts/bootstrap.py')
    parser=Entries();parser.feed(index.read_text(encoding='utf-8'))
    if not any(path.endswith('.js') for path in parser.paths): raise ValueError('Frontend index has no compiled entry script')
    for name in parser.paths:
        url=urlsplit(name)
        if url.scheme or url.netloc or '..' in Path(url.path).parts: raise ValueError('Frontend entries must be local built assets')
        path=confined(folder/url.path.lstrip('/'),folder)
        if not path.is_file(): raise ValueError('Frontend build contains a missing entry asset')
    result={}
    for path in build_files(folder,folder):
        if path.name=='.build-info.json': continue
        confined(path,folder)
        if path.is_file(): result[path.relative_to(folder).as_posix()]=sha(path)
    return result

def publish_build(root):
    result={'schema_version':1,'same_origin_api':True,'sources':source_identity(root),'assets':assets(root)}
    path=root/'frontend/dist/.build-info.json';temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');temp.replace(path)
    return result

def check_build(root):
    path=root/'frontend/dist/.build-info.json'
    if not path.is_file(): raise ValueError('Build identity is missing; run python scripts/bootstrap.py')
    result=json.loads(path.read_text(encoding='utf-8'))
    if result.get('schema_version')!=1 or result.get('same_origin_api') is not True: raise ValueError('Unsupported frontend build identity')
    if result.get('sources')!=source_identity(root): raise ValueError('Frontend sources changed; rerun bootstrap')
    if result.get('assets')!=assets(root): raise ValueError('Frontend assets changed or build is incomplete; rerun bootstrap')
    return result
