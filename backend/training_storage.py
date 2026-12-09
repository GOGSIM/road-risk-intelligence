"""Confined local records, atomic publication and advisory process leases."""
import json
import os
import re
import stat
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from .errors import ApiError

def now(): return datetime.now(timezone.utc).isoformat()

def atomic(path, value):
    temp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    try:
        with temp.open('x',encoding='utf-8',newline='\n') as stream:
            json.dump(value,stream,allow_nan=False,ensure_ascii=False)
            stream.flush(); os.fsync(stream.fileno())
        # Windows readers/antivirus may briefly deny delete sharing. Retrying
        # the same rename preserves atomic visibility; never rewrite in place.
        deadline=time.monotonic()+1
        while True:
            try: os.replace(temp,path);break
            except PermissionError:
                if os.name!='nt' or time.monotonic()>=deadline: raise
                time.sleep(.01)
    finally:
        temp.unlink(missing_ok=True)

class Lease:
    def __init__(self,path):
        self.file=path.open('a+b')
        try:
            self.file.seek(0)
            if os.name=='nt':
                import msvcrt
                if path.stat().st_size==0: self.file.write(b'0'); self.file.flush()
                self.file.seek(0); msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.file.close(); raise
    def close(self): self.file.close()

class Storage:
    def __init__(self,settings):
        self.root=settings.experiments_dir
        self.boundary=settings.repo_root/'experiments'/'user'
    def safe(self,path):
        if not path.resolve().is_relative_to(self.boundary) or path.is_symlink():
            raise ApiError(409,'UNSAFE_STORAGE','Local experiment storage is not confined.',next_action='Remove storage links and restore the configured ignored directory.')
        cursor=path
        while cursor!=self.boundary.parent:
            if cursor.is_symlink() or cursor.exists() and getattr(cursor.lstat(),'st_file_attributes',0) & getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0):
                raise ApiError(409,'UNSAFE_STORAGE','Storage links and reparse points are forbidden.')
            cursor=cursor.parent
        return path
    def initialize(self): self.safe(self.root).mkdir(parents=True,exist_ok=True)
    def folder(self,id):
        if re.fullmatch(r'e_[0-9a-f]{32}',id) is None: raise ApiError(422,'INVALID_EXPERIMENT_ID','Invalid local experiment ID.')
        return self.safe(self.root/id)
    def path(self,id,name): return self.safe(self.folder(id)/name)
    def read(self,id,name='record.json'):
        path=self.path(id,name)
        if not path.is_file(): raise ApiError(404,'EXPERIMENT_NOT_FOUND','Local experiment does not exist.')
        return json.loads(path.read_text(encoding='utf-8'))
    def write(self,id,value,name='record.json'): atomic(self.path(id,name),value)
    def ids(self):
        if not self.root.exists(): return []
        # A crash before the first atomic record was published did not accept a
        # job. Retain its orphan staging directory, but never list it as ready.
        return sorted(p.name for p in self.root.iterdir() if re.fullmatch(r'e_[0-9a-f]{32}',p.name) and self.safe(p).is_dir() and (p/'record.json').is_file())
    def delete(self,id):
        folder=self.folder(id)
        allowed={'record.json','request.json','event.json','result.pending.json','model.partial.joblib','model.joblib','go','worker.log'}
        paths=list(folder.iterdir())
        if any(self.safe(p).is_dir() or p.name not in allowed and not p.name.endswith('.tmp') for p in paths):
            raise ApiError(409,'UNEXPECTED_STORAGE_CONTENT','Deletion refused because storage contains unrecognized files.')
        for path in paths: path.unlink()
        folder.rmdir()
