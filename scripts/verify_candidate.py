"""Export an allowlisted source-only Git candidate for isolated verification."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
OVERLAY={
 'backend/app.py','backend/application_build.py','backend/frontend.py','backend/integrated_server.py',
 'requirements-application-build.txt','requirements-application-constraints.txt',
 'scripts/application_data.py','scripts/application_setup.py','scripts/bootstrap.py','scripts/run_app.py','scripts/verify_candidate.py',
 'tests/test_application_setup.py','frontend/e2e/services.ts','frontend/playwright.config.ts','frontend/e2e/integrated.spec.ts','frontend/e2e/integrated-services.ts',
 'docs/QUICK_START.md','docs/FULL_RESEARCH_REPRODUCTION.md','docs/ARCHITECTURE.md','docs/BACKEND_API.md','docs/IMPLEMENTATION_STATUS.md','docs/audit/app09_verification.json',
 'frontend/e2e/foundation.spec.ts','frontend/e2e/model-lab.spec.ts','frontend/e2e/lab-network.spec.ts','frontend/e2e/risk-explorer.spec.ts',
 'frontend/e2e/references.ts','frontend/e2e/training.spec.ts','frontend/e2e/performance.spec.ts',
 'frontend/e2e/application-verification.spec.ts','frontend/e2e/application-performance.spec.ts','tests/test_application_verification.py',
 'docs/TESTING_AND_VERIFICATION.md','docs/audit/app10_verification.json','docs/RISK_EXPLORER.md','frontend/src/styles/index.css','frontend/e2e/basemap-transport.ts',
 'frontend/src/features/explorer/details-panel.tsx','frontend/src/features/explorer/details-panel.test.tsx',
}
def snapshot(destination,stage='app09'):
    if stage not in {'app09','app10'}: raise ValueError('Unknown verification stage')
    destination=Path(destination).resolve();boundary=ROOT/'.runtime'/stage
    if not destination.is_relative_to(boundary) or destination==boundary or destination.exists(): raise ValueError('Use a new candidate directory under the selected .runtime stage; no existing checkout is overwritten')
    changes=set(subprocess.check_output(['git','diff','--name-only','HEAD'],cwd=ROOT,text=True).splitlines())
    changes|=set(subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines())
    selected=sorted(changes&OVERLAY)
    subprocess.run(['git','clone','--no-local','--no-hardlinks',str(ROOT),str(destination)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    for name in selected:
        source=ROOT/name
        if source.is_symlink(): raise ValueError('Source links cannot be exported')
        target=destination/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    subprocess.run(['git','add','--',*selected],cwd=destination,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    tree=subprocess.check_output(['git','write-tree'],cwd=destination,text=True).strip()
    tracked=subprocess.check_output(['git','ls-files'],cwd=destination,text=True).splitlines()
    excluded=['.venv','.venv-backend','frontend/node_modules','frontend/dist','.runtime','experiments/user','data/raw/ottawa','data/processed/ottawa','reports/ottawa/calibrated_predictions_2018.csv','reports/ottawa/final_test_predictions_2019.csv','reports/ottawa/stress_test_predictions_2020.csv']
    if any((destination/name).exists() for name in excluded): raise ValueError('Candidate unexpectedly contains ignored inputs')
    return {'destination':str(destination),'baseline':subprocess.check_output(['git','rev-parse','HEAD'],cwd=destination,text=True).strip(),'candidate_tree':tree,'overlay':selected,'unrelated_changes_excluded':sorted(changes-OVERLAY),'source_sha256':{name:hashlib.sha256((destination/name).read_bytes()).hexdigest() for name in tracked},'ignored_inputs_absent_before_bootstrap':True}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--destination',type=Path);parser.add_argument('--report',type=Path);parser.add_argument('--stage',choices=['app09','app10'],default='app09');args=parser.parse_args()
    destination=args.destination or ROOT/'.runtime'/args.stage/f'candidate {time.time_ns()}'
    result=snapshot(destination,args.stage)
    if args.report:
        report=args.report.resolve()
        if not report.is_relative_to(ROOT/'.runtime/verification'/args.stage): raise ValueError('Candidate report must stay in the selected private verification directory')
        report.parent.mkdir(parents=True,exist_ok=True);report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='source_sha256'},indent=2))
if __name__=='__main__': main()
