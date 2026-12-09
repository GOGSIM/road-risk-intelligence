"""One durable local job; fitting runs outside FastAPI and resource-cache locks."""
import csv
import io
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from datetime import datetime
from uuid import uuid4
from pydantic import TypeAdapter
from road_risk.ottawa.configuration import sha256
from road_risk.ottawa.modeling import build_pipeline,feature_selection
from .errors import ApiError,unavailable
from .training_process import WorkerTree
from .training_storage import Storage,Lease,now
from . import training_schemas as s

ACTIVE={'QUEUED','RUNNING','CANCELLING'}
THREADS=['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS']
PARAMETERS={'logistic_regression':s.LRParameters,'decision_tree':s.DTParameters,'random_forest':s.RFParameters,'hist_gradient_boosting':s.HGBParameters}

class Training:
    def __init__(self,resources,*,timeout=1800):
        self.resources=resources;self.settings=resources.settings;self.store=Storage(self.settings)
        self.lock=threading.RLock();self.lease=None;self.active=None;self.process=None;self.tree=None
        self.timeout=timeout;self.started=0;self.thread=None;self.closed=False
    def initialize(self):
        with self.lock:
            if self.closed: raise ApiError(503,'TRAINING_CLOSED','Training manager is shutting down.')
            if self.lease: return
            self.store.initialize()
            try: self.lease=Lease(self.store.safe(self.store.root/'manager.lock'))
            except OSError: raise ApiError(409,'STORAGE_IN_USE','Another backend owns this experiment storage.',next_action='Use the existing backend or stop it before using the same storage.') from None
            try:
                # Never kill a PID from disk. A native job closes on backend death;
                # wait for the worker-held lease to disappear before reclaiming.
                worker=Lease(self.store.safe(self.store.root/'worker.lock'));worker.close()
                for id in self.store.ids():
                    record=s.Experiment.model_validate(self.store.read(id))
                    if record.status in ACTIVE:
                        self.terminal(id,'FAILED','BACKEND_INTERRUPTED','The backend stopped before successful result publication. Partial artifacts are not completed results.')
            except (ValueError,TypeError):
                self.lease.close();self.lease=None
                raise ApiError(503,'EXPERIMENT_STORAGE_INVALID','A durable local job record is invalid.',next_action='Restore the affected local record from backup; official research and independent workflows remain available.') from None
            except BaseException:
                self.lease.close();self.lease=None;raise
    def options(self):
        c=self.resources.context();families=[]
        for family,model in PARAMETERS.items():
            schema=model.model_json_schema();defaults={k:build_pipeline(c,family,c.features)['classifier'].get_params()[k] for k in model.model_fields}
            fields=[]
            for name,field in schema['properties'].items():
                alternatives=field.get('anyOf',[field]);value=next((x for x in alternatives if x.get('type')!='null'),field)
                choices=value.get('enum',[value['const']] if 'const' in value else [])
                fields.append(s.ParameterOption(name=name,kind='choice' if choices else 'integer' if value.get('type')=='integer' else 'number',minimum=value.get('minimum',value.get('exclusiveMinimum')),maximum=value.get('maximum'),nullable=any(x.get('type')=='null' for x in alternatives),choices=choices+([None] if any(x.get('type')=='null' for x in alternatives) else [])))
            families.append(s.FamilyOption(family=family,defaults=defaults,parameters=fields))
        readiness=self.resources.readiness()
        return s.TrainingOptions(families=families,groups=['Calendar','Collision History','Traffic','Weather','Nonlinear Transformations'],ordered_features=list(c.features),feature_groups=c.feature_registry.set_index('feature_name').feature_group.to_dict(),frozen_configuration=c.config,readiness={'official_retraining':readiness['workflows']['official_retraining'],'custom_experiments':readiness['workflows']['custom_experiments'],'official_verification_2019':readiness['workflows']['official_inference_2019'],'official_verification_2020':readiness['workflows']['official_inference_2020'],'model_artifact':readiness['model_artifact'],'reference_predictions':readiness['workflows']['model_lab_analytics']['reference_prediction_statuses']},protocol={'training_year':2017,'training_observations':242424,'training_positives':2470,'development_year':2018,'development_observations':242424,'boundary_gap_observations':666,'temporal_cv_folds':3,'holdout_tuning':False,'random_seed':c.config['random_state']},limits={'active_jobs':1,'timeout_seconds':self.timeout,'native_threads':1,'rf_cv_n_jobs':1,'hard_memory_limit':False,'storage_owner':'one backend process per storage','recovery':'Interrupted jobs fail; training is not resumed','autosave':'Completed results are durable before COMPLETED; Save confirms and timestamps the result'})
    def start(self,request):
        with self.lock:
            self.initialize()
            if self.active: raise ApiError(409,'TRAINING_ACTIVE','A training job is already active.',{'active_id':self.active},'Wait for completion or cancel the active job.')
            readiness=self.resources.readiness()
            workflow=readiness['workflows']['official_retraining' if request.mode=='official' else 'custom_experiments']
            if workflow['status']!='READY': raise unavailable('training_datasets',workflow['status'])
            if request.mode=='official' and not readiness['model_artifact_available']: raise unavailable('official_model')
            if request.mode=='official' and any(readiness['workflows'][f'official_inference_{year}']['status']!='READY' for year in [2019,2020]):
                raise unavailable('official_verification_datasets','PREPARATION_REQUIRED')
            if request.mode=='custom': feature_selection(self.resources.context(),request.groups)
            id='e_'+uuid4().hex;stamp=now()
            self.store.folder(id).mkdir()
            record=s.Experiment(id=id,request=request,status='QUEUED',stage='QUEUED',created_at=stamp,updated_at=stamp)
            self.store.write(id,record.model_dump(mode='json'));self.store.write(id,request.model_dump(mode='json'),'request.json')
            self.active=id;self.started=time.monotonic()
            try:
                self.tree=WorkerTree()
                env=os.environ.copy();env.update({key:'1' for key in THREADS})
                env['ROAD_RISK_WORKER_JOB_NAME']=self.tree.name
                code_root=Path(__file__).resolve().parents[1]
                env.update(ROAD_RISK_REPO_ROOT=str(self.settings.repo_root),ROAD_RISK_RUNTIME_DIR=str(self.settings.runtime_dir),ROAD_RISK_EXPERIMENTS_DIR=str(self.settings.experiments_dir),PYTHONPATH=os.pathsep.join([str(code_root/'src'),str(code_root)]),PYTHONUNBUFFERED='1')
                with self.store.path(id,'worker.log').open('xb') as log:
                    self.process=subprocess.Popen([sys.executable,'-m','backend.training_worker',id],cwd=code_root,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,shell=False,close_fds=True,**({'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {'start_new_session':True}))
                self.tree.attach(self.process)
                record.status='RUNNING';record.stage='STARTING_WORKER';record.started_at=now();record.updated_at=now()
                self.store.write(id,record.model_dump(mode='json'))
                self.store.path(id,'go').write_text('owned',encoding='ascii')
                self.thread=threading.Thread(target=self.monitor,name='road-risk-training',daemon=True);self.thread.start()
            except BaseException:
                try:
                    if self.tree: self.tree.stop()
                    # The directly owned launcher handle is safe even if native
                    # assignment failed. A child must self-join the named job
                    # before its handshake/lease/fit, so it cannot escape.
                    if self.process and self.process.poll() is None: self.process.kill()
                    if self.process: self.process.wait(timeout=10)
                finally:
                    if self.tree: self.tree.close()
                    self.active=None;self.process=None;self.tree=None
                    self.terminal(id,'FAILED','WORKER_START_FAILED','The trusted local worker could not start. Inspect the local environment.')
                raise ApiError(503,'WORKER_START_FAILED','The local training worker could not start.') from None
            return self.get(id)
    def terminal(self,id,status,code=None,message=None,result=None):
        record=s.Experiment.model_validate(self.store.read(id));record.status=status;record.stage=status;record.finished_at=now();record.updated_at=record.finished_at
        record.total_seconds=(datetime.fromisoformat(record.finished_at)-datetime.fromisoformat(record.created_at)).total_seconds()
        record.result=result
        if code: record.error=s.ErrorResponse(code=code,message=message,details={},next_action='Inspect local training logs and prerequisites, then start a new job.')
        self.store.write(id,record.model_dump(mode='json'))
    def monitor(self):
        while True:
            time.sleep(.1)
            with self.lock:
                if not self.active: return
                id=self.active
                if time.monotonic()-self.started>self.timeout:
                    self.stop_active('FAILED','TRAINING_TIMEOUT','The bounded training timeout elapsed.');return
                if self.process.poll() is None: continue
                # No slot release until the whole owned process tree is gone.
                if self.tree.active(): self.tree.stop();continue
                record=s.Experiment.model_validate(self.store.read(id))
                if record.status=='CANCELLING': self.terminal(id,'CANCELLED','TRAINING_CANCELLED','Training was stopped before publication.')
                elif self.process.returncode!=0: self.terminal(id,'FAILED','TRAINING_FAILED','Dataset validation, fit or reference verification failed. Inspect local worker logs.')
                else:
                    try:
                        result=s.ExperimentResult.model_validate(self.store.read(id,'result.pending.json'))
                        artifact=self.store.path(id,'model.partial.joblib')
                        if sha256(artifact)!=result.artifact_sha256: raise ValueError('Artifact fingerprint mismatch')
                        if record.request.mode=='official' and (not result.verification or result.verification.get('observations')!=727938): raise ValueError('Incomplete official verification')
                        os.replace(artifact,self.store.path(id,'model.joblib'))
                        self.terminal(id,'COMPLETED',result=result)
                    except Exception: self.terminal(id,'FAILED','RESULT_PUBLICATION_FAILED','A valid complete training result could not be published.')
                self.tree.close();self.tree=None;self.process=None;self.active=None
                return
    def get(self,id):
        with self.lock:
            self.initialize();record=s.Experiment.model_validate(self.store.read(id))
            if record.id!=id: raise ApiError(409,'EXPERIMENT_IDENTITY_MISMATCH','Local record identity does not match the requested experiment.')
            if record.status in ACTIVE:
                event=self.store.path(id,'event.json')
                if event.is_file() and record.status!='CANCELLING':
                    value=self.store.read(id,'event.json');record.stage=value['stage'];record.updated_at=value['updated_at']
                record.total_seconds=(datetime.fromisoformat(now())-datetime.fromisoformat(record.created_at)).total_seconds()
            return record
    def history(self):
        with self.lock:
            self.initialize();return s.Experiments(active_id=self.active,experiments=sorted([self.get(id) for id in self.store.ids()],key=lambda r:r.created_at,reverse=True))
    def stop_active(self,status,code,message):
        id=self.active
        if not id: return
        record=self.get(id);record.status='CANCELLING';record.updated_at=now();self.store.write(id,record.model_dump(mode='json'))
        self.tree.stop();self.process.wait(timeout=10)
        deadline=time.monotonic()+10
        while self.tree.active():
            if time.monotonic()>deadline: raise ApiError(503,'WORKER_STOP_PENDING','Owned process tree has not finished stopping; active slot remains reserved.')
            time.sleep(.01)
        self.terminal(id,status,code,message);self.tree.close();self.tree=None;self.process=None;self.active=None
    def cancel(self,id):
        with self.lock:
            record=self.get(id)
            if id==self.active: self.stop_active('CANCELLED','TRAINING_CANCELLED','The worker and its owned child processes were stopped.')
            elif record.status in ACTIVE: raise ApiError(409,'JOB_OWNERSHIP_CONFLICT','The active worker is not owned by this manager.')
            return self.get(id)
    def save(self,id):
        with self.lock:
            record=self.get(id)
            if record.status!='COMPLETED': raise ApiError(409,'RESULT_NOT_READY','Only complete results can be confirmed as saved.')
            if sha256(self.store.path(id,'model.joblib'))!=record.result.artifact_sha256: raise ApiError(409,'RESULT_INTEGRITY_MISMATCH','Saved artifact identity does not match.')
            record.saved_at=now();record.updated_at=now();self.store.write(id,record.model_dump(mode='json'));return record
    def delete(self,id):
        with self.lock:
            record=self.get(id)
            if record.status in ACTIVE: raise ApiError(409,'TRAINING_ACTIVE','Stop the active job before deleting it.')
            self.store.delete(id);return s.DeletedExperiment(id=id)
    def export(self,id,format,scope):
        record=self.get(id)
        body=record.request.model_dump(mode='json') if scope=='configuration' else record.model_dump(mode='json')
        if format=='json': return json.dumps(body,allow_nan=False,indent=2).encode('utf-8'),'application/json',f'{id}-{scope}.json'
        output=io.StringIO(newline='');writer=csv.writer(output);writer.writerow(['field','value'])
        def flatten(value,prefix=''):
            if isinstance(value,dict):
                for key,item in value.items(): flatten(item,f'{prefix}.{key}' if prefix else key)
            else:
                cell=json.dumps(value,allow_nan=False) if isinstance(value,list) else '' if value is None else str(value)
                if cell.lstrip().startswith(('=','+','-','@')): cell="'"+cell
                writer.writerow([prefix,cell])
        flatten(body);return output.getvalue().encode('utf-8'),'text/csv; charset=utf-8',f'{id}-{scope}.csv'
    def close(self):
        with self.lock:
            if self.active: self.stop_active('FAILED','BACKEND_SHUTDOWN','Backend shutdown interrupted training; start a new job to retry.')
            self.closed=True
            if self.lease: self.lease.close();self.lease=None
