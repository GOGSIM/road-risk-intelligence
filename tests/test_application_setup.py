"""APP-09 setup/static boundaries; real clean-install lifecycle is browser evidence."""
import json
import subprocess
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.settings import Settings
from backend.application_build import assets,check_build,publish_build,source_identity
from scripts.application_setup import SetupError,interpreter,pins,run

@pytest.fixture
def built(tmp_path):
    root=tmp_path/'candidate with spaces';frontend=root/'frontend';(frontend/'src').mkdir(parents=True)
    (frontend/'src/main.tsx').write_text('/* Synthetic build identity fixture only */')
    (frontend/'package.json').write_text('{}');dist=frontend/'dist';(dist/'assets').mkdir(parents=True)
    (dist/'index.html').write_text('<html><script type="module" src="/assets/test.js"></script><link rel="stylesheet" href="/assets/test.css"></html>')
    (dist/'assets/test.js').write_text('// Synthetic static fixture; not application predictions')
    (dist/'assets/worker.mjs').write_text('// Synthetic module worker MIME fixture')
    (dist/'assets/test.css').write_text('body{}')
    publish_build(root);return root

def test_build_identity_revalidates_inputs_and_assets(built):
    assert check_build(built)['same_origin_api']
    (built/'frontend/src/main.tsx').write_text('changed source fixture')
    with pytest.raises(ValueError,match='sources changed'): check_build(built)
    publish_build(built);(built/'frontend/dist/assets/test.js').unlink()
    with pytest.raises(ValueError,match='missing entry'): check_build(built)

def test_partial_build_is_not_published(built):
    (built/'frontend/dist/index.html').write_text('<script src="https://example.com/remote.js"></script>')
    with pytest.raises(ValueError,match='local built'): publish_build(built)
    with pytest.raises(ValueError): check_build(built)

def test_static_same_origin_api_priority_and_contracts(built):
    app=create_app(Settings(repo_root=built))
    with TestClient(app,base_url='http://127.0.0.1:8000') as client:
        assert client.get('/').headers['content-type'].startswith('text/html')
        assert 'javascript' in client.get('/assets/test.js').headers['content-type']
        assert 'javascript' in client.get('/assets/worker.mjs').headers['content-type']
        assert client.get('/assets/test.css').headers['content-type'].startswith('text/css')
        assert client.head('/assets/test.js').status_code==200
        assert client.get('/health').json()['status']=='alive'
        assert len(client.get('/openapi.json').json()['paths'])==31
        assert client.get('/docs').status_code==200
        for path in ['/api/v1/unknown','/assets/missing.js','/.git/config','/.env','/.runtime/data.json','/experiments/user/a','/data/raw/x.csv','/.build-info.json']:
            response=client.get(path);assert response.status_code==404
            assert response.headers['content-type'].startswith('application/json')
        assert client.get('/model-lab/features',follow_redirects=False).headers['location']=='/#model-lab/features'
        assert client.get('/risk-explorer',follow_redirects=False).headers['location']=='/#risk-explorer'
        assert client.get('/api/v1/status',headers={'Origin':'https://example.com'}).status_code==403

def test_backend_only_mode_does_not_require_build(tmp_path):
    with TestClient(create_app(Settings(repo_root=tmp_path)),base_url='http://127.0.0.1:8000') as client:
        assert client.get('/health').status_code==200
        assert client.get('/').status_code==404
        assert len(client.get('/openapi.json').json()['paths'])==31

def test_static_symlink_escape_is_rejected(built,tmp_path):
    outside=tmp_path/'private.txt';outside.write_text('Must not be served')
    link=built/'frontend/dist/assets/private.txt'
    try: link.symlink_to(outside)
    except OSError:
        folder=built/'frontend/dist/assets/escape';folder.mkdir()
        # Windows junctions work without symlink privilege; no deletion/move.
        folder.rmdir();result=subprocess.run(['cmd','/c','mklink','/J',str(folder),str(tmp_path)],capture_output=True);assert result.returncode==0
        path='/assets/escape/private.txt'
    else: path='/assets/private.txt'
    with TestClient(create_app(Settings(repo_root=built)),base_url='http://127.0.0.1:8000') as client: assert client.get(path).status_code==404
    with pytest.raises(ValueError,match='escapes'): assets(built)

def test_pins_are_consistent_and_venv_is_platform_specific(tmp_path):
    first=tmp_path/'a.txt';second=tmp_path/'b.txt';first.write_text('numpy==2.4.6\n# comment\n');second.write_text('numpy==0.0\n')
    assert pins([first])=={'numpy':'2.4.6'}
    with pytest.raises(SetupError,match='Conflicting'): pins([first,second])
    assert '.venv-backend' in str(interpreter(tmp_path))

def test_failed_install_command_is_not_success(tmp_path):
    import sys
    with pytest.raises(SetupError,match='Command failed'): run([sys.executable,'-c','raise SystemExit(7)'],tmp_path,capture=True)

def test_prerequisite_failure_has_actionable_exit(tmp_path):
    from scripts.application_setup import prerequisites
    with pytest.raises(SetupError,match='Missing prerequisite file') as caught: prerequisites(tmp_path)
    assert caught.value.code==3

def test_source_identity_does_not_include_dist_or_node_modules(built):
    before=source_identity(built);(built/'frontend/dist/debug.txt').write_text('private build-only change')
    assert source_identity(built)==before

def test_missing_node_is_actionable(context,monkeypatch):
    from scripts.application_setup import prerequisites
    monkeypatch.setattr('scripts.application_setup.shutil.which',lambda value:None)
    with pytest.raises(SetupError,match='Node.js/npm') as caught: prerequisites(context.root)
    assert caught.value.code==3

def test_frozen_python_version_is_not_wide_pyproject_range(context,monkeypatch):
    from scripts.application_setup import prerequisites
    monkeypatch.setattr('scripts.application_setup.platform.python_version',lambda:'3.13.0')
    with pytest.raises(SetupError,match='3.11.7'): prerequisites(context.root)

def test_failed_build_invalidates_marker_and_records_failure(built,monkeypatch):
    from types import SimpleNamespace
    import scripts.bootstrap as module
    (built/'frontend/package-lock.json').write_text('{}')
    monkeypatch.setattr(module,'app_root',lambda:built)
    monkeypatch.setattr(module.Settings,'from_env',lambda:Settings(repo_root=built))
    monkeypatch.setattr(module,'prerequisites',lambda *args:{'node_executable':'synthetic-node','npm_cli':'synthetic-npm','node':'test','npm':'test'})
    monkeypatch.setattr(module,'environment_status',lambda *args:{'valid':True})
    def command(args,*unused,**kwargs):
        if list(args)[-2:]==['run','build']: raise SetupError('Synthetic failed frontend build')
    monkeypatch.setattr(module,'run',command)
    args=SimpleNamespace(allow_unverified_platform=False,dev=False,rebuild_frontend=False,skip_data=True,local_data=None)
    with pytest.raises(SetupError,match='failed frontend build'): module.bootstrap(args)
    report=json.loads((built/'.runtime/bootstrap/result.json').read_text())
    assert report['status']=='FAILED' and report['fit_performed'] is False
    assert not (built/'frontend/dist/.build-info.json').exists()

def test_research_environment_alias_is_rejected(built,tmp_path):
    target=built/'.venv';target.mkdir();link=built/'.venv-backend'
    try: link.symlink_to(target,target_is_directory=True)
    except OSError:
        result=subprocess.run(['cmd','/c','mklink','/J',str(link),str(target)],capture_output=True);assert result.returncode==0
    from backend.application_build import confined
    with pytest.raises(ValueError): confined(link,built)


def test_launcher_missing_environment_is_actionable(built,monkeypatch,capsys):
    import scripts.run_app as module
    monkeypatch.setattr(module,'app_root',lambda:built)
    monkeypatch.setattr(module.Settings,'from_env',lambda:Settings(repo_root=built))
    assert module.main(['--no-browser'])==2
    assert 'bootstrap.py' in capsys.readouterr().err


def test_launcher_failed_child_releases_only_owned_resources(built,monkeypatch,capsys):
    import scripts.run_app as module
    closed=[]
    class OwnedTree:
        name='unit-test-owned-identity'
        def attach(self,process): closed.append('attached')
        def close(self): closed.append('tree closed')
    class OwnedLease:
        def __init__(self,path): pass
        def close(self): closed.append('lease closed')
    class ExitedChild:
        def __init__(self,*args,**kwargs):
            assert kwargs['shell'] is False
            assert args[0][-2:]==['-m','backend.integrated_server']
        def poll(self): return 1
    python=built/'.venv-backend/Scripts/python.exe';python.parent.mkdir(parents=True);python.write_text('fixture only')
    monkeypatch.setattr(module,'app_root',lambda:built)
    monkeypatch.setattr(module.Settings,'from_env',lambda:Settings(repo_root=built))
    monkeypatch.setattr(module,'interpreter',lambda root:python)
    monkeypatch.setattr(module,'WorkerTree',OwnedTree);monkeypatch.setattr(module,'Lease',OwnedLease)
    monkeypatch.setattr(module.subprocess,'Popen',ExitedChild)
    assert module.main(['--no-browser'])==3
    assert 'startup failed' in capsys.readouterr().err
    assert closed==['attached','tree closed','lease closed']
    record=next((built/'.runtime/launcher').glob('127.0.0.1-*.json'))
    assert json.loads(record.read_text())['status']=='STOPPED'
