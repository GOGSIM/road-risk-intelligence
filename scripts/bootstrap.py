"""Prepare the local application without activation, notebooks or model fitting."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import venv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from application_setup import ROOT,SetupError,app_root,interpreter,prerequisites,environment_status,run
sys.path.insert(0,str(ROOT))
from backend.application_build import check_build,publish_build,confined
from backend.settings import Settings
from backend.training_storage import atomic,Lease

def bootstrap(args):
    root=app_root();settings=Settings.from_env();start=time.monotonic()
    confined(root/'.venv-backend',root)
    frontend=confined(root/'frontend',root)
    confined(frontend/'node_modules',frontend);confined(frontend/'dist',frontend)
    tools=prerequisites(root,args.allow_unverified_platform)
    state=confined(settings.runtime_dir/'bootstrap',settings.runtime_dir);state.mkdir(parents=True,exist_ok=True)
    try: lease=Lease(state/'setup.lock')
    except OSError: raise SetupError('Another bootstrap owns this application setup. Wait and retry.') from None
    report={'prerequisites':tools,'environment_reused':False,'frontend_dependencies_reused':False,'frontend_build_reused':False,'fit_performed':False}
    try:
        atomic(state/'result.json',{**report,'status':'IN_PROGRESS'})
        python=interpreter(root);status=environment_status(root,args.dev)
        if status.get('prefix_conflict'): raise SetupError('The application interpreter belongs to another environment. Repair .venv-backend; research/system Python will not be modified.')
        if not status['valid']:
            if not python.is_file():
                if (root/'.venv-backend').exists() and any((root/'.venv-backend').iterdir()): raise SetupError('Incomplete application venv exists. Preserve/rename .venv-backend and rerun; research .venv is never changed.')
                print('Create isolated .venv-backend',flush=True);venv.EnvBuilder(with_pip=True).create(root/'.venv-backend')
            # Build tools satisfy pyproject>=68 only when the editable package
            # needs installation; no change to the original research environment.
            if not status.get('package_ready'):
                run([python,'-m','pip','install','-r','requirements-application-build.txt'],root)
            commands=[python,'-m','pip','install','-c','requirements-application-constraints.txt','-r','requirements-ottawa.txt','-r','requirements-backend.txt']
            if args.dev: commands += ['-r','requirements-dev.txt']
            run(commands,root)
            run([python,'-m','pip','install','--no-deps','--no-build-isolation','-e','.'],root)
        else: report['environment_reused']=True
        run([python,'-m','pip','check'],root)
        status=environment_status(root,args.dev)
        if not status['valid']: raise SetupError('Installed package versions/editable identity do not match application constraints: '+str(status))
        report['environment']=status
        npm=[tools['node_executable'],tools['npm_cli']]
        frontend=root/'frontend';npm_ok=False
        if (frontend/'node_modules/.package-lock.json').is_file():
            try: run([*npm,'ls','--all','--json'],frontend,capture=True);npm_ok=True
            except SetupError: pass
        marker=state/'frontend.json';previous=json.loads(marker.read_text()) if marker.is_file() else {}
        from backend.application_build import sha
        identity={'lock_sha256':sha(frontend/'package-lock.json'),'package_sha256':sha(frontend/'package.json'),'node':tools['node'],'npm':tools['npm']}
        if not npm_ok or previous!=identity:
            run([*npm,'ci'],frontend);atomic(marker,identity)
        else: report['frontend_dependencies_reused']=True
        try:
            if args.rebuild_frontend or not report['frontend_dependencies_reused']: raise ValueError('Build requested')
            check_build(root);report['frontend_build_reused']=True
        except (ValueError,OSError):
            env=os.environ.copy();env['VITE_API_BASE_URL']=''
            confined(frontend/'dist/.build-info.json',frontend).unlink(missing_ok=True)
            run([*npm,'run','build'],frontend,env=env);publish_build(root)
        check_build(root)
        output=state/'data.json'
        command=[python,root/'scripts/application_data.py','--output',output]
        if args.skip_data: command.append('--skip-data')
        if args.local_data: command += ['--local-data',args.local_data.resolve()]
        if not args.skip_data:
            print('Data preparation uses registered APP-03 sources only. Local import is not network acquisition. Download/use does not grant redistribution rights.',flush=True)
        result=subprocess.run([str(x) for x in command],cwd=root,shell=False)
        report['data']=json.loads(output.read_text(encoding='utf-8'))
        report.update(status='READY' if result.returncode==0 else 'INSTALLED_PARTIAL' if result.returncode==2 else 'FAILED',application_installed=True,seconds=time.monotonic()-start)
        atomic(state/'result.json',report)
        for name,workflow in report['data'].get('readiness',{}).get('workflows',{}).items(): print(f"{workflow['status']:22s} {name}")
        print(f"Application: {report['status']}. Report: {state/'result.json'}",flush=True)
        print('Start: python scripts/run_app.py --no-browser. Missing data can be prepared by rerunning bootstrap or the documented APP-03 CLI.',flush=True)
        return result.returncode
    except BaseException as error:
        atomic(state/'result.json',{**report,'status':'FAILED','error':str(error),'seconds':time.monotonic()-start})
        raise
    finally: lease.close()

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);data=parser.add_mutually_exclusive_group();data.add_argument('--skip-data',action='store_true');data.add_argument('--local-data',type=Path,help='Import exact-hash raw snapshots and verified geography from a local research checkout; no network acquisition')
    parser.add_argument('--allow-unverified-platform',action='store_true');parser.add_argument('--dev',action='store_true');parser.add_argument('--rebuild-frontend',action='store_true');args=parser.parse_args(argv)
    try: return bootstrap(args)
    except (SetupError,OSError,ValueError) as error:
        print('Bootstrap failed: '+str(error),file=sys.stderr);return error.code if isinstance(error,SetupError) else 4
if __name__=='__main__': raise SystemExit(main())
