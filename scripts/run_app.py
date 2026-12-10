"""Launch one owned localhost UI/API server; never install, acquire data or fit."""
import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parent))
from application_setup import ROOT,SetupError,app_root,interpreter
sys.path.insert(0,str(ROOT))
from backend.settings import Settings
from backend.application_build import check_build,confined
from backend.training_storage import Lease,atomic
from backend.training_process import WorkerTree

def launch(args):
    root=app_root();values={'repo_root':root}
    settings=Settings.from_env()
    if args.port is not None: values['port']=args.port
    else: values['port']=settings.port
    values.update(host=settings.host,runtime_dir=settings.runtime_dir,experiments_dir=settings.experiments_dir)
    settings=Settings(**values)
    base=confined(settings.runtime_dir/'launcher',settings.runtime_dir);base.mkdir(parents=True,exist_ok=True)
    key=settings.host.replace(':','_')+'-'+str(settings.port);active=base/(key+'.json')
    if args.stop:
        if not active.is_file(): raise SetupError('No owned launcher record exists on this configured port.',2)
        record=json.loads(confined(active,settings.runtime_dir).read_text(encoding='utf-8'));token=record['token']
        if len(token)!=32 or any(c not in '0123456789abcdef' for c in token): raise SetupError('Invalid owned launcher identity.',2)
        folder=confined(base/token,settings.runtime_dir)
        if record.get('status')!='READY': raise SetupError('The recorded launcher is not active.',2)
        (folder/'stop').write_text(token,encoding='ascii')
        deadline=time.monotonic()+35
        while time.monotonic()<deadline:
            if (folder/'stopped.json').is_file(): print('Owned application stopped.');return 0
            time.sleep(.1)
        raise SetupError('Owned application did not acknowledge graceful shutdown. Inspect its private log.',4)
    python=interpreter(root)
    confined(root/'.venv-backend',root)
    if not python.is_file(): raise SetupError('Application environment is missing. Run python scripts/bootstrap.py.',2)
    check_build(root)
    try: lease=Lease(base/(key+'.lock'))
    except OSError: raise SetupError('An owned launcher already uses this port. Use --stop or choose --port; no foreign process was stopped.',3) from None
    tree=WorkerTree();process=None;token=uuid4().hex;folder=base/token;folder.mkdir()
    env=os.environ.copy();env.update(ROAD_RISK_REPO_ROOT=str(root),ROAD_RISK_RUNTIME_DIR=str(settings.runtime_dir),ROAD_RISK_EXPERIMENTS_DIR=str(settings.experiments_dir),ROAD_RISK_HOST=settings.host,ROAD_RISK_PORT=str(settings.port),ROAD_RISK_LAUNCH_TOKEN=token,ROAD_RISK_WORKER_JOB_NAME=tree.name,PYTHONPATH=os.pathsep.join([str(root/'src'),str(root)]))
    stopping=False;interrupted=False
    def interrupt(*unused):
        nonlocal stopping,interrupted
        stopping=True;interrupted=True
    previous={sig:signal.signal(sig,interrupt) for sig in [signal.SIGINT,signal.SIGTERM]}
    try:
        with (folder/'server.log').open('xb') as log:
            process=subprocess.Popen([str(python),'-m','backend.integrated_server'],cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,shell=False,close_fds=True,**({'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {'start_new_session':True}))
        tree.attach(process);deadline=time.monotonic()+args.startup_timeout
        while time.monotonic()<deadline and process.poll() is None and not stopping:
            path=folder/'ready.json'
            if path.is_file():
                ready=json.loads(path.read_text(encoding='utf-8'))
                if ready.get('token')!=token: raise SetupError('Owned startup identity mismatch.',3)
                if ready['status']!='READY': raise SetupError(ready['message'],3)
                host='['+settings.host+']' if ':' in settings.host else settings.host
                if ready.get('url')!=f'http://{host}:{settings.port}' or ready.get('port')!=settings.port:
                    raise SetupError('Owned bound-port/origin identity mismatch.',3)
                atomic(active,ready);print('Application ready: '+ready['url'],flush=True)
                print('Stop with Ctrl+C or: python scripts/run_app.py --stop'+(f' --port {settings.port}' if args.port else ''),flush=True)
                if not args.no_browser:
                    import webbrowser
                    webbrowser.open(ready['url'])
                break
            time.sleep(.05)
        else:
            if not stopping:
                ready=json.loads((folder/'ready.json').read_text()) if (folder/'ready.json').is_file() else {}
                raise SetupError(ready.get('message',f'Owned startup failed or timed out. Inspect {folder/"server.log"}'),3)
        while process.poll() is None and not stopping: time.sleep(.1)
        if stopping:
            (folder/'stop').write_text(token,encoding='ascii')
            try: process.wait(timeout=35)
            except subprocess.TimeoutExpired: raise SetupError('Graceful shutdown timed out; the owned process tree will be stopped.',4)
        return 130 if interrupted else (process.returncode or 0)
    finally:
        if process and process.poll() is None: tree.stop();process.wait(timeout=10)
        tree.close();lease.close()
        atomic(active,{'token':token,'status':'STOPPED'})
        for sig,handler in previous.items(): signal.signal(sig,handler)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--no-browser',action='store_true');parser.add_argument('--stop',action='store_true');parser.add_argument('--port',type=int);parser.add_argument('--startup-timeout',type=float,default=30);args=parser.parse_args(argv)
    if not 1<=args.startup_timeout<=120: parser.error('Startup timeout must be 1–120 seconds')
    try: return launch(args)
    except (SetupError,OSError,ValueError) as error: print('Application launch failed: '+str(error),file=sys.stderr);return error.code if isinstance(error,SetupError) else 2
if __name__=='__main__': raise SystemExit(main())
