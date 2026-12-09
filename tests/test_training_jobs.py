"""APP-08 boundary tests and real local subprocess integration."""
import json
import shutil
import subprocess
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter,ValidationError
from backend.app import create_app
from backend.settings import Settings
from backend.training_schemas import TrainingRequest

GROUPS=['Calendar','Collision History','Traffic','Weather','Nonlinear Transformations']
def custom(family='decision_tree',parameters=None,cv=False):
    return {'mode':'custom','configuration':{'family':family,'parameters':parameters or {}},'groups':GROUPS,'temporal_cv':cv}

@pytest.mark.parametrize('payload',[
    {'mode':'other'}, {'mode':'official','parameters':{}},custom('xgboost'),
    custom(parameters={'max_depth':True}),custom(parameters={'min_samples_leaf':0}),
    custom(parameters={'n_jobs':-1}),custom(parameters={'max_depth':51}),
    custom('logistic_regression',{'C':float('nan')}),custom('logistic_regression',{'C':float('inf')}),
    custom('logistic_regression',{'C':True}),custom('logistic_regression',{'class_weight':'auto'}),
    custom('random_forest',{'n_estimators':1001}),custom('hist_gradient_boosting',{'learning_rate':0}),
    custom('hist_gradient_boosting',{'max_leaf_nodes':True}),
    custom()|{'groups':[]},custom()|{'groups':['Weather','Weather']},
    custom()|{'groups':['Nonlinear Transformations']},custom()|{'groups':['target']},
    custom()|{'temporal_cv':1},custom()|{'training_year':2019},custom()|{'path':'../artifacts'},
])
def test_strict_training_request(payload):
    with pytest.raises(ValidationError): TypeAdapter(TrainingRequest).validate_python(payload)

@pytest.fixture
def training_app(context):
    settings=Settings(repo_root=context.root,experiments_dir=context.root/'experiments/user'/('app08-test-'+uuid4().hex))
    app=create_app(settings)
    with TestClient(app,base_url='http://127.0.0.1:8000') as client: yield client,app

def wait(client,id,timeout=240):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        response=client.get('/api/v1/experiments/'+id);assert response.status_code==200
        record=response.json()
        if record['status'] not in ['QUEUED','RUNNING','CANCELLING']: return record
        time.sleep(.15)
    pytest.fail('Real training did not reach a terminal state')

def test_options_security_and_request_validation(training_app):
    client,app=training_app
    options=client.get('/api/v1/training/options');assert options.status_code==200
    assert len(options.json()['families'])==4 and len(options.json()['ordered_features'])==20
    assert options.json()['families'][0]['defaults']['C']==.1
    for request in [custom(parameters={'max_depth':True}),custom()|{'period':2020}]:
        assert client.post('/api/v1/experiments',json=request).status_code==422
    assert client.get('/api/v1/experiments/not-an-id').status_code==422
    assert client.get('/api/v1/experiments/e_'+'0'*32).status_code==404
    assert client.options('/api/v1/experiments/e_'+'0'*32,headers={'Origin':'http://127.0.0.1:5173','Access-Control-Request-Method':'DELETE'}).status_code==200
    assert client.post('/api/v1/experiments',json=custom(),headers={'Origin':'https://example.com'}).status_code==403

def test_real_tree_durable_result_export_and_delete(training_app,local_context):
    client,app=training_app
    response=client.post('/api/v1/experiments',json=custom(parameters={'max_depth':3},cv=True));assert response.status_code==202,response.text
    record=wait(client,response.json()['id']);assert record['status']=='COMPLETED',record
    result=record['result'];assert result['probability_kind']=='raw'
    assert result['reproducibility']['training_observations']==242424
    assert result['reproducibility']['excluded_boundary_observations']==666
    assert len(result['temporal_cv'])==3 and len(result['top_k'])==5
    id=record['id'];assert client.post(f'/api/v1/experiments/{id}/save').json()['saved_at']
    export=client.get(f'/api/v1/experiments/{id}/export?format=json');assert export.json()['result']==result
    assert 'attachment' in export.headers['Content-Disposition']
    assert client.get(f'/api/v1/experiments/{id}/export?format=csv').text.startswith('field,value')
    artifact=app.state.training.store.path(id,'model.joblib')
    artifact.write_bytes(artifact.read_bytes()+b'changed user artifact fixture')
    assert client.post(f'/api/v1/experiments/{id}/save').status_code==409
    assert client.delete(f'/api/v1/experiments/{id}').status_code==422
    assert client.delete(f'/api/v1/experiments/{id}?confirm=true').status_code==200
    assert client.get(f'/api/v1/experiments/{id}').status_code==404

def test_real_atomic_start_cancel_and_second_instance(training_app,local_context):
    client,app=training_app
    payload=custom('random_forest',{'n_estimators':1000,'max_depth':20,'min_samples_leaf':1})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:client.post('/api/v1/experiments',json=payload),range(2)))
    assert sorted(r.status_code for r in results)==[202,409]
    id=next(r.json()['id'] for r in results if r.status_code==202)
    process=app.state.training.process;tree=app.state.training.tree
    # Windows venv launcher plus its interpreter belong to the same worker tree.
    assert process.poll() is None and tree.active()>=1
    other=create_app(app.state.services[0].settings)
    with TestClient(other,base_url='http://127.0.0.1:8000') as second:
        assert second.post('/api/v1/experiments',json=custom()).status_code==409
        assert second.get('/health').status_code==200
    assert client.delete(f'/api/v1/experiments/{id}?confirm=true').status_code==409
    started=time.perf_counter();cancelled=client.post(f'/api/v1/experiments/{id}/cancel')
    assert cancelled.json()['status']=='CANCELLED' and process.poll() is not None
    assert app.state.training.active is None
    time.sleep(.2);assert client.get(f'/api/v1/experiments/{id}').json()['status']=='CANCELLED'
    assert time.perf_counter()-started<10

def test_timeout_and_shutdown_recovery(training_app,local_context):
    client,app=training_app;app.state.training.timeout=.1
    first=client.post('/api/v1/experiments',json=custom()).json()
    record=wait(client,first['id']);assert record['status']=='FAILED' and record['error']['code']=='TRAINING_TIMEOUT'
    app.state.training.timeout=1800
    second=client.post('/api/v1/experiments',json=custom('random_forest',{'n_estimators':1000})).json()
    process=app.state.training.process;settings=app.state.services[0].settings
    app.state.training.close();assert process.poll() is not None
    reopened=create_app(settings)
    with TestClient(reopened,base_url='http://127.0.0.1:8000') as recovered:
        history=recovered.get('/api/v1/experiments').json();assert history['active_id'] is None
        interrupted=recovered.get('/api/v1/experiments/'+second['id']).json()
        assert interrupted['status']=='FAILED' and interrupted['error']['code']=='BACKEND_SHUTDOWN'

@pytest.mark.parametrize('family,parameters',[
    ('logistic_regression',{}),('decision_tree',{}),
    ('random_forest',{'n_estimators':20}),('hist_gradient_boosting',{'max_iter':30}),
])
def test_real_family_jobs(training_app,local_context,family,parameters):
    client,app=training_app
    started=client.post('/api/v1/experiments',json=custom(family,parameters));assert started.status_code==202,started.text
    record=wait(client,started.json()['id']);assert record['status']=='COMPLETED',record
    assert record['result']['family']==family and record['result']['probability_kind']=='raw'
    assert len(record['result']['features'])==20
    assert record['result']['reproducibility']['training_positives']==2470
    pools=record['result']['reproducibility']['native_threadpools']
    assert pools and all(p['num_threads']==1 for p in pools)
    assert 'calibration' not in record['result']['effective_parameters']

def test_real_official_reproduction(training_app,local_context):
    client,app=training_app
    started=client.post('/api/v1/experiments',json={'mode':'official'});assert started.status_code==202,started.text
    record=wait(client,started.json()['id'],timeout=300);assert record['status']=='COMPLETED',record
    verification=record['result']['verification']
    assert verification['observations']==verification['registered_reference_observations']==727938
    assert all(p['full_daily_ranking_equal'] and p['metrics_equal'] for p in verification['periods'])
    assert record['result']['fit_seconds']>0

def isolated_generated(context):
    destination=context.root/'.runtime/verification/app08'/('generated-'+uuid4().hex)
    destination.mkdir(parents=True)
    tracked=subprocess.check_output(['git','ls-files','configs','reports','docs/audit/app01_fingerprints.csv','artifacts/ottawa/ottawa_v2_lr_01_metadata.json','requirements-ottawa.txt','requirements-ottawa-lock-win32-py311.txt'],cwd=context.root,text=True).splitlines()
    for name in tracked:
        source=context.root/name;target=destination/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    source=context.artifact_path;target=destination/source.relative_to(context.root);shutil.copyfile(source,target)
    for record in context.manifest['processed_data']:
        source=context.path(record['local_path']);target=destination/'.runtime/preparation/generated/ottawa'/source.name
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    return destination

def test_generated_training_fallback_and_damaged_canonical(local_context):
    root=isolated_generated(local_context);app=create_app(Settings(repo_root=root))
    with TestClient(app,base_url='http://127.0.0.1:8000') as client:
        started=client.post('/api/v1/experiments',json=custom());assert started.status_code==202,started.text
        record=wait(client,started.json()['id']);assert record['status']=='COMPLETED',record
        assert all(s['resolution']=='exact_hash_generated_copy' for s in record['result']['reproducibility']['source_files'])
        official=client.post('/api/v1/experiments',json={'mode':'official'});assert official.status_code==202,official.text
        record=wait(client,official.json()['id'],300);assert record['status']=='COMPLETED',record
        assert record['result']['verification']['registered_reference_observations']==0
        assert record['result']['verification']['observations']==727938
        # A present damaged reference must fail verification, never use fallback.
        damaged=root/'reports/ottawa/calibrated_predictions_2018.csv'
        damaged.write_text('damaged reference fixture',encoding='utf-8')
        failed=client.post('/api/v1/experiments',json={'mode':'official'});assert failed.status_code==202
        record=wait(client,failed.json()['id']);assert record['status']=='FAILED' and record['result'] is None
        damaged.unlink()
        # Custom training is independent of the classifier artifact.
        artifact=root/local_context.artifact_path.relative_to(local_context.root)
        saved=artifact.with_suffix('.unavailable');artifact.rename(saved)
        try:
            custom_start=client.post('/api/v1/experiments',json=custom());assert custom_start.status_code==202
            assert wait(client,custom_start.json()['id'])['status']=='COMPLETED'
            assert client.post('/api/v1/experiments',json={'mode':'official'}).status_code==503
        finally: saved.rename(artifact)
        holdouts=[]
        for name in ['ottawa_test_2019.csv','ottawa_stress_2020.csv']:
            source=root/'.runtime/preparation/generated/ottawa'/name
            backup=source.with_suffix('.unavailable');source.rename(backup);holdouts.append((source,backup))
        try:
            assert client.post('/api/v1/experiments',json={'mode':'official'}).status_code==503
            development_only=client.post('/api/v1/experiments',json=custom());assert development_only.status_code==202
            assert wait(client,development_only.json()['id'])['status']=='COMPLETED'
        finally:
            for source,backup in holdouts: backup.rename(source)
        canonical=root/'data/processed/ottawa/ottawa_historical_cohort.csv'
        canonical.parent.mkdir(parents=True,exist_ok=True);canonical.write_text('damaged canonical fixture',encoding='utf-8')
        assert client.post('/api/v1/experiments',json=custom()).status_code==503

def test_symlink_result_and_storage_escape(training_app,context):
    client,app=training_app;manager=app.state.training;manager.initialize()
    link=manager.store.root/('e_'+'a'*32)
    try: link.symlink_to(context.root/'artifacts',target_is_directory=True)
    except OSError:
        command=subprocess.run(['cmd','/c','mklink','/J',str(link),str(context.root/'artifacts')],capture_output=True)
        assert command.returncode==0
    assert client.get('/api/v1/experiments/'+link.name).status_code==409
    assert client.delete('/api/v1/experiments/'+link.name+'?confirm=true').status_code==409

def test_native_assignment_failure_releases_reservation(training_app,local_context,monkeypatch):
    client,app=training_app
    def fail(*args): raise OSError('Synthetic native assignment failure')
    with monkeypatch.context() as patch:
        patch.setattr('backend.training_process.WorkerTree.attach',fail)
        response=client.post('/api/v1/experiments',json=custom())
        assert response.status_code==503 and response.json()['code']=='WORKER_START_FAILED'
    assert app.state.training.active is None
    records=client.get('/api/v1/experiments').json()['experiments']
    assert len(records)==1 and records[0]['status']=='FAILED'
    following=client.post('/api/v1/experiments',json=custom());assert following.status_code==202
    assert wait(client,following.json()['id'])['status']=='COMPLETED'

def test_partial_and_corrupt_local_storage_keep_backend_live(training_app):
    client,app=training_app;store=app.state.training.store;store.initialize()
    id='e_'+'b'*32;store.folder(id).mkdir()
    store.path(id,'model.partial.joblib').write_bytes(b'Not a ready artifact')
    assert client.get('/api/v1/experiments').json()['experiments']==[]
    app.state.training.lease.close();app.state.training.lease=None
    store.path(id,'record.json').write_text('{incomplete fixture',encoding='utf-8')
    assert client.get('/api/v1/experiments').status_code==503
    assert client.get('/health').status_code==200
    assert client.get('/api/v1/evaluation').status_code==200

def test_atomic_record_replacement_retries_transient_windows_reader(training_app,monkeypatch):
    import os
    from backend.training_storage import atomic
    client,app=training_app;store=app.state.training.store;store.initialize()
    path=store.root/'atomic-test.json';atomic(path,{'value':1})
    original=os.replace;attempts=[]
    def transient(source,destination):
        attempts.append(1)
        if os.name=='nt' and len(attempts)==1: raise PermissionError('Synthetic transient reader sharing conflict')
        return original(source,destination)
    monkeypatch.setattr('backend.training_storage.os.replace',transient)
    atomic(path,{'value':2})
    assert json.loads(path.read_text())=={'value':2}
    assert len(attempts)==(2 if os.name=='nt' else 1)
    assert not list(store.root.glob('atomic-test.json.*.tmp'))
