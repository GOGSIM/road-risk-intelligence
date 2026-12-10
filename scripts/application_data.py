"""Application-environment adapter over APP-03, never a second data pipeline."""
import argparse
import json
import shutil
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'src'))
from backend.settings import Settings
from backend.application_build import confined
from road_risk.ottawa.configuration import load_context,load_official_model,verify_hash
from road_risk.ottawa.data_readiness import data_readiness,load_prepared
from road_risk.ottawa.acquisition import load_sources,acquire_source
from road_risk.ottawa.preparation import build_datasets
from road_risk.ottawa.preparation_verification import cached_verification,verify_generated
from road_risk.ottawa.geography import geography_status,prepare_geography
from road_risk.ottawa.bootstrap_storage import atomic_bytes,atomic_json,runtime_path

def prepare(skip=False,local=None):
    settings=Settings.from_env();c=load_context(settings.repo_root);events=[];built=None
    # Trusted artifact compatibility check never fits or acquires a model.
    model=load_official_model(c)
    ready=data_readiness(c,runtime_directory=settings.runtime_dir)
    bad=[r for r in ready['raw_datasets']+ready['processed_datasets'] if r['status'] in {'HASH_MISMATCH','SCHEMA_MISMATCH'}]
    if bad: raise ValueError('Damaged canonical inputs: '+', '.join(r['local_path'] for r in bad))
    if not skip:
        processed=all(r['status']=='READY' for r in ready['processed_datasets'])
        if not processed:
            sources=load_sources(c);failed=False
            for id,source in sources.items():
                candidate=Path(local).resolve()/source['local_path'] if local else None
                if local and not candidate.is_file() and not c.path(source['local_path']).exists():
                    result={'source_id':id,'status':'MISSING_LOCAL_IMPORT','network_requested':False,'local_path':source['local_path']}
                else:
                    print(('Import/check ' if local else 'Check/acquire ')+id+' · '+source['source_url'],file=sys.stderr,flush=True)
                    result=acquire_source(c,id,candidate=candidate)
                events.append(result);failed |= result['status']!='READY'
            if not failed:
                built=build_datasets(c,progress=lambda message:print(message,file=sys.stderr,flush=True))
                cached=cached_verification(c)
                verification=cached or verify_generated(c,progress=lambda message:print(message,file=sys.stderr,flush=True))
                events.append({'operation':'raw_to_processed','build':built,'verification':verification,'reused_verification':cached is not None})
        # APP-03 prepares in its original runtime. Materialize only verified
        # generated read roots for a validated backend runtime override.
        if settings.runtime_dir!=c.root/'.runtime':
            for record in c.manifest['processed_data']:
                source=c.root/'.runtime/preparation/generated/ottawa'/Path(record['local_path']).name
                target=settings.runtime_dir/'preparation/generated/ottawa'/source.name
                if source.is_file() and not target.exists():
                    verify_hash(source,record['sha256']);atomic_bytes(confined(target,settings.runtime_dir),source.read_bytes());events.append({'operation':'verified_runtime_copy','resource':source.name})
        geo=geography_status(c,runtime_directory=settings.runtime_dir)
        if geo['status']!='READY':
            if local:
                original=load_context(Path(local).resolve())
                status=geography_status(original)
                if status['status']=='READY':
                    for name in ['intersections.geojson','metadata.json']:
                        target=settings.runtime_dir/'geography/ottawa'/name
                        if target.exists(): raise ValueError('Existing invalid geography is preserved; inspect it before importing')
                        atomic_bytes(confined(target,settings.runtime_dir),(original.root/'.runtime/geography/ottawa'/name).read_bytes())
                    events.append({'operation':'verified_local_geography_import','source_fingerprint':status.get('fingerprint'),'network_requested':False})
            else:
                print('Acquire missing City of Ottawa WGS84 geometry; attribution and publication restrictions remain applicable.',file=sys.stderr,flush=True)
                events.append({'operation':'geography_acquisition','result':prepare_geography(c)})
                if settings.runtime_dir!=c.root/'.runtime':
                    for name in ['intersections.geojson','metadata.json']:
                        source=c.root/'.runtime/geography/ottawa'/name;target=settings.runtime_dir/'geography/ottawa'/name
                        if not target.exists(): atomic_bytes(confined(target,settings.runtime_dir),source.read_bytes())
    ready=data_readiness(c,runtime_directory=settings.runtime_dir)
    wanted=['official_inference_2019','official_inference_2020','model_lab_analytics','official_retraining','custom_experiments','geographic_visualization']
    complete=ready['model_artifact_available'] and all(ready['workflows'][name]['status']=='READY' for name in wanted)
    return {'status':'READY' if complete else 'PARTIAL','model_compatibility':'VERIFIED_TRUSTED_LOAD','events':events,'readiness':ready,'redistribution':'Technical readiness does not grant redistribution rights','fit_performed':False,'reference_predictions_included':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--skip-data',action='store_true');parser.add_argument('--local-data',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    settings=Settings.from_env();output=args.output.resolve()
    if not output.is_relative_to(settings.runtime_dir): parser.error('Report must stay inside configured runtime')
    try:
        result=prepare(args.skip_data,args.local_data);atomic_json(output,result);return 0 if result['status']=='READY' else 2
    except Exception as error:
        atomic_json(output,{'status':'FAILED','error':str(error),'fit_performed':False});print(f'Data/artifact verification failed: {error}',file=sys.stderr);return 4
if __name__=='__main__': raise SystemExit(main())
