"""Fixed trusted entry point; no API-supplied executable, path or estimator import."""
import json
import os
import sys
import time
import traceback
from pathlib import Path
from .settings import Settings
from .training_storage import Storage, Lease, atomic, now

def run(id):
    # Native thread environment is set by the parent before Python/ML imports.
    from .training_process import join_worker_job
    join_worker_job()
    settings=Settings.from_env();store=Storage(settings)
    lease=Lease(store.safe(store.root/'worker.lock'))
    try:
        deadline=time.monotonic()+15
        while not store.path(id,'go').exists():
            if time.monotonic()>deadline: raise RuntimeError('Worker ownership handshake expired')
            time.sleep(.025)
        execute(settings,store,id)
    finally: lease.close()

def execute(settings,store,id):
    import joblib
    import pandas as pd
    from importlib.metadata import version
    import platform
    from threadpoolctl import threadpool_info
    from pydantic import TypeAdapter
    from road_risk.ottawa.configuration import load_context,load_official_model,sha256
    from road_risk.ottawa.data import load_reference
    from road_risk.ottawa.data_readiness import load_prepared,resource_statuses
    from road_risk.ottawa.modeling import retrain_official,train_custom,split_development
    from road_risk.ottawa.inference import predict
    from road_risk.ottawa.evaluation import evaluate,evaluate_top_k
    from road_risk.ottawa.ranking import rank_daily
    from road_risk.ottawa.verification import verify_period
    from .resources import clean,records
    from .training_schemas import TrainingRequest,ExperimentResult
    request=TypeAdapter(TrainingRequest).validate_python(store.read(id,'request.json'))
    events=[];fit_start=None;fit_seconds=0
    def stage(name):
        nonlocal fit_start,fit_seconds
        if name=='FIT_FROZEN_CLASSIFIER': fit_start=time.perf_counter()
        if name=='RESTORE_FROZEN_CALIBRATION' and fit_start is not None: fit_seconds=time.perf_counter()-fit_start
        events.append({'stage':name,'at':now()})
        store.write(id,{'stage':name,'updated_at':now(),'events':events},'event.json')
    stage('VALIDATE_DATASET')
    c=load_context(settings.repo_root)
    cohort=load_prepared(c,'cohort',runtime_directory=settings.runtime_dir)
    record=next(r for r in c.manifest['processed_data'] if r['dataset_role']=='Fixed historical cohort')
    cohort_directory=None if c.path(record['local_path']).exists() else settings.runtime_dir/'preparation/generated/ottawa'
    dataset=load_prepared(c,'extended',runtime_directory=settings.runtime_dir)
    split=split_development(dataset,c)
    sources=[]
    def source(name):
        role={'extended':'Extended development dataset','test':'Independent test dataset','stress':'Temporal stress dataset','cohort':'Fixed historical cohort'}[name]
        r=next(r for r in c.manifest['processed_data'] if r['dataset_role']==role)
        path=c.path(r['local_path']);resolution='canonical'
        if not path.exists(): path=settings.runtime_dir/'preparation/generated/ottawa'/path.name;resolution='exact_hash_generated_copy'
        sources.append({'role':role,'registered_source_sha256':r['sha256'],'resolved_source':path.relative_to(c.root).as_posix(),'resolution':resolution})
    source('extended');source('cohort')
    common={'random_seed':c.config['random_state'],'training_observations':len(split.training),'training_positives':int(split.training['target'].sum()),'development_observations':len(split.development),'excluded_boundary_observations':len(split.boundary_gap),'training_target_end':split.training['target_date'].max().date().isoformat(),'training_year':2017,'development_year':2018,'python':platform.python_version(),'library_versions':{n:version(n) for n in ['scikit-learn','numpy','pandas','scipy','joblib']},'native_thread_limits':{k:os.environ[k] for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS']},'events':events}
    verification=None
    if request.mode=='custom':
        trained=train_custom(c,dataset,request.configuration.family,parameters=request.configuration.parameters.model_dump(),groups=request.groups,temporal_cv=request.temporal_cv,cohort_directory=cohort_directory,progress=stage)
        pipeline=trained.pipeline;calibration=None;family=trained.family;features=trained.features;parameters=trained.parameters
        fit_seconds=trained.training_seconds;metrics=trained.development_metrics;top_k=records(trained.top_k_metrics);cv=None if trained.temporal_cv is None else records(trained.temporal_cv)
        common.update(trained.reproducibility);probability_kind='raw'
    else:
        original_artifact_sha=sha256(c.artifact_path)
        original=load_official_model(c)
        fresh=retrain_official(original,dataset,cohort_directory=cohort_directory,progress=stage)
        stage('VERIFY_REFERENCE_PREDICTIONS')
        # All aggregate inputs used by the existing verifier must be registered.
        names=['final/final_model_scorecard.csv','final/model_artifact_verification.csv','extended_top_k_results.csv','final_test_top_k_2019.csv','stress_test_top_k_2020.csv','calibration_metrics_2018.csv','final_test_metrics_2019.csv','stress_test_metrics_2020.csv','final_model_family_comparison.csv','calibration_reliability_2018.csv','final_test_reliability_2019.csv','stress_test_reliability_2020.csv']
        statuses=resource_statuses(c,['reports/ottawa/'+n for n in names])
        if any(s['status']!='READY' for s in statuses): raise RuntimeError('Registered verification reports unavailable')
        periods=[]
        for year,name,filename in [(2018,'extended','calibrated_predictions_2018.csv'),(2019,'test','final_test_predictions_2019.csv'),(2020,'stress','stress_test_predictions_2020.csv')]:
            table=dataset if year==2018 else load_prepared(c,name,runtime_directory=settings.runtime_dir)
            if year!=2018: source(name)
            if (c.root/'reports/ottawa'/filename).exists():
                reference=load_reference(c,year,cohort_directory=cohort_directory)
                origin='registered_reference_predictions'
            else:
                subset=table.loc[table.prediction_date.dt.year.eq(year)].reset_index(drop=True)
                reference=predict(original,subset).assign(target=subset.target)
                origin='verified_official_artifact_inference_plus_registered_aggregate_reports'
            checked=verify_period(fresh,year,table,interpretation=False,cohort_directory=cohort_directory,reference=reference)
            periods.append({**checked,'comparison_source':origin})
        if sha256(c.artifact_path)!=original_artifact_sha: raise RuntimeError('Official artifact changed during reproduction')
        verification={'periods':periods,'observations':sum(p['observations'] for p in periods),'registered_reference_observations':sum(p['observations'] for p in periods if p['comparison_source']=='registered_reference_predictions'),'rtol':1e-9,'atol':1e-10,'official_artifact_sha256':original_artifact_sha,'frozen_calibration':fresh.calibration,'fresh_unfitted_clone_checked':True,'frozen_pipeline_preserved':True}
        dev=split.development.reset_index(drop=True);pred=predict(fresh,dev)
        metrics=evaluate(dev.target,pred.calibrated_probability,probabilities=pred.calibrated_probability)
        top_k=records(evaluate_top_k(rank_daily(pred.assign(target=dev.target),cohort=cohort),[5,10,20,50,100]))
        pipeline=fresh.pipeline;calibration=fresh.calibration;family='logistic_regression';features=c.features;parameters=pipeline['classifier'].get_params();cv=None;probability_kind='calibrated'
    stage('SAVE_REPRODUCTION_RESULT' if request.mode=='official' else 'SAVE_EXPERIMENT_RESULT')
    pools=[{k:p.get(k) for k in ['user_api','internal_api','num_threads','version']} for p in threadpool_info()]
    if any(p['num_threads']!=1 for p in pools): raise RuntimeError('Native thread limits are not active')
    common['native_threadpools']=pools
    common['source_files']=sources;common['frozen_config_sha256']=sha256(c.root/'configs/ottawa/frozen_model_config_v2.json')
    for source_file in sources:
        actual_sha=sha256(c.path(source_file['resolved_source']))
        if actual_sha!=source_file['registered_source_sha256']: raise RuntimeError('A source snapshot changed during the job')
        source_file['actual_source_sha256']=actual_sha
    artifact=store.path(id,'model.partial.joblib')
    joblib.dump({'schema_version':1,'pipeline':pipeline,'calibration':calibration,'features':tuple(features)},artifact)
    result=ExperimentResult(family=family,features=list(features),effective_parameters=clean(parameters),probability_kind=probability_kind,metrics=clean(metrics),top_k=top_k,temporal_cv=cv,fit_seconds=fit_seconds,reproducibility=clean(common),verification=clean(verification),artifact_sha256=sha256(artifact))
    store.write(id,result.model_dump(mode='json'),'result.pending.json')

if __name__=='__main__':
    try:
        if len(sys.argv)!=2: raise ValueError('Expected fixed local job ID')
        run(sys.argv[1])
    except BaseException:
        traceback.print_exc();sys.exit(1)
