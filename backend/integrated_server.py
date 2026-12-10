"""Trusted child entry point; socket ownership precedes startup-ready publication."""
import json
import os
import socket
import threading
import time
from pathlib import Path
from .training_process import join_worker_job
from .training_storage import atomic

def main():
    join_worker_job()
    from .settings import Settings
    import uvicorn
    from .app import create_app
    settings=Settings.from_env();token=os.environ['ROAD_RISK_LAUNCH_TOKEN']
    if len(token)!=32 or any(c not in '0123456789abcdef' for c in token): raise ValueError('Invalid launcher identity')
    folder=settings.runtime_dir/'launcher'/token
    if not folder.resolve().is_relative_to(settings.runtime_dir): raise ValueError('Unsafe launcher storage')
    outcome=folder/'ready.json';stop=threading.Event()
    sock=socket.socket(socket.AF_INET6 if ':' in settings.host else socket.AF_INET,socket.SOCK_STREAM)
    try:
        # No SO_REUSEADDR on Windows: an occupied listener must never be shared.
        if os.name=='nt': sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        sock.bind((settings.host,settings.port));sock.listen(128)
    except OSError as error:
        atomic(outcome,{'token':token,'status':'FAILED','code':'PORT_UNAVAILABLE','message':'Loopback port is occupied or cannot bind. Use ROAD_RISK_PORT or --port; no existing process was stopped.'});sock.close();return 3
    config=uvicorn.Config(create_app(settings),host=settings.host,port=settings.port,access_log=False,timeout_graceful_shutdown=20)
    server=uvicorn.Server(config)
    original_parent=os.getppid()
    host='['+settings.host+']' if ':' in settings.host else settings.host
    def observe():
        published=False
        while not stop.wait(.05):
            if os.name!='nt' and os.getppid()!=original_parent: server.should_exit=True
            if server.started and not published:
                atomic(outcome,{'token':token,'status':'READY','pid':os.getpid(),'url':f'http://{host}:{settings.port}','port':settings.port});published=True
            if (folder/'stop').is_file(): server.should_exit=True
    watcher=threading.Thread(target=observe,daemon=True);watcher.start()
    try: server.run(sockets=[sock]);return 0 if server.started else 3
    finally:
        stop.set();watcher.join(timeout=2);sock.close()
        atomic(folder/'stopped.json',{'token':token,'status':'STOPPED','pid':os.getpid()})
if __name__=='__main__': raise SystemExit(main())
