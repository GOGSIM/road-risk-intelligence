"""Dependency-free setup helpers; never import ML packages in system Python."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
class SetupError(RuntimeError):
    def __init__(self,message,code=4): super().__init__(message);self.code=code

def app_root():
    root=Path(os.environ.get('ROAD_RISK_REPO_ROOT',ROOT))
    return (ROOT/root).resolve() if not root.is_absolute() else root.resolve()

def interpreter(root): return root/('.venv-backend/Scripts/python.exe' if os.name=='nt' else '.venv-backend/bin/python')

def run(args,root,*,env=None,capture=False):
    environment=(os.environ.copy() if env is None else env.copy());environment['PIP_NO_INPUT']='1'
    result=subprocess.run([str(a) for a in args],cwd=root,env=environment,stdin=subprocess.DEVNULL,shell=False,text=True,encoding='utf-8',errors='replace',stdout=subprocess.PIPE if capture else None,stderr=subprocess.PIPE if capture else None,**({'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}))
    if result.returncode: raise SetupError(f'Command failed ({result.returncode}): {Path(str(args[0])).name} {args[1:]}'+(f'\n{result.stderr[-3000:]}' if capture else ''))
    return result.stdout if capture else None

def pins(paths):
    result={}
    for path in paths:
        for line in path.read_text(encoding='utf-8').splitlines():
            match=re.match(r'^([A-Za-z0-9_.-]+)==([^\s;#]+)',line)
            if match:
                name=re.sub(r'[-_.]+','-',match[1]).lower();value=match[2]
                if name in result and result[name]!=value: raise SetupError('Conflicting application pins: '+name)
                result[name]=value
    return result

def prerequisites(root,allow_unverified=False):
    required=['requirements-ottawa.txt','requirements-ottawa-lock-win32-py311.txt','requirements-backend.txt','requirements-backend-constraints.txt','requirements-dev.txt','requirements-application-constraints.txt','requirements-application-build.txt','pyproject.toml','frontend/package.json','frontend/package-lock.json']
    for name in required:
        if not (root/name).is_file(): raise SetupError('Missing prerequisite file: '+name,3)
    expected=json.loads((root/'configs/ottawa/environment_v2.json').read_text(encoding='utf-8'))
    if platform.python_implementation()!=expected['python_implementation'] or platform.python_version()!=expected['python'] or struct.calcsize('P')!=8:
        raise SetupError(f"Use 64-bit {expected['python_implementation']} {expected['python']}; the broader package Python range is not frozen-artifact certification.",3)
    if not (sys.platform=='win32' and platform.machine().lower() in {'amd64','x86_64'}) and not allow_unverified:
        raise SetupError('Only Windows AMD64 is verified. --allow-unverified-platform permits an engineering attempt, not platform certification.',3)
    import venv,ensurepip  # standard library availability, before project install
    node=shutil.which('node');npm=shutil.which('npm')
    if not node or not npm: raise SetupError('Install the Node.js/npm versions in frontend/package.json and add them to PATH.',3)
    npm_path=Path(npm).resolve()
    candidates=[npm_path if npm_path.name=='npm-cli.js' else npm_path.parent/'node_modules/npm/bin/npm-cli.js',npm_path.parent/'npm-cli.js']
    cli=next((p for p in candidates if p.is_file()),None)
    if cli is None: raise SetupError('Cannot locate the installed npm CLI beside Node/npm. Repair the documented Node installation.',3)
    engines=json.loads((root/'frontend/package.json').read_text(encoding='utf-8'))['engines']
    actual_node=run([node,'--version'],root,capture=True).strip().lstrip('v')
    actual_npm=run([node,cli,'--version'],root,capture=True).strip()
    if actual_node!=engines['node'] or actual_npm!=engines['npm']: raise SetupError(f"Required Node {engines['node']} / npm {engines['npm']}; found {actual_node} / {actual_npm}. Install explicitly; bootstrap never installs system tools.",3)
    return {'python':platform.python_version(),'architecture':platform.machine(),'node':actual_node,'npm':actual_npm,'node_executable':node,'npm_cli':str(cli),'platform_verified':sys.platform=='win32' and platform.machine().lower() in {'amd64','x86_64'}}

def environment_status(root,dev=False):
    python=interpreter(root)
    if not python.is_file(): return {'valid':False,'reason':'Application venv is absent'}
    paths=[root/n for n in ['requirements-ottawa.txt','requirements-backend.txt','requirements-backend-constraints.txt','requirements-application-constraints.txt']]
    required=pins([root/'requirements-ottawa.txt',root/'requirements-backend.txt'])
    if dev: paths.append(root/'requirements-dev.txt');required.update(pins([root/'requirements-dev.txt']))
    expected=pins(paths)
    code="import importlib.metadata as m,json,platform,sys;print(json.dumps({'python':platform.python_version(),'prefix':sys.prefix,'base_prefix':sys.base_prefix,'versions':{d.metadata['Name'].lower().replace('_','-'):d.version for d in m.distributions()},'editable':next((d.read_text('direct_url.json') for d in m.distributions() if d.metadata['Name']=='road-risk-intelligence'),None)}))"
    try:
        actual=json.loads(run([python,'-c',code],root,capture=True))
        prefix_conflict=Path(actual['prefix']).resolve()!=(root/'.venv-backend').resolve() or actual['prefix']==actual['base_prefix']
        bad={n:actual['versions'].get(n) for n,v in expected.items() if n in actual['versions'] and actual['versions'][n]!=v or n in required and n not in actual['versions']}
        editable=json.loads(actual['editable'] or '{}')
        from urllib.parse import unquote,urlsplit
        parsed=unquote(urlsplit(editable.get('url','')).path)
        if os.name=='nt' and parsed.startswith('/'): parsed=parsed[1:]
        package_ready=editable.get('dir_info',{}).get('editable') is True and Path(parsed).resolve()==root
        return {'valid':actual['python']=='3.11.7' and not bad and package_ready and not prefix_conflict,'prefix_conflict':prefix_conflict,'mismatches':bad,'package_ready':package_ready,'python':actual['python'],'versions':actual['versions']}
    except (SetupError,ValueError,KeyError): return {'valid':False,'reason':'Application environment is incomplete or invalid'}
