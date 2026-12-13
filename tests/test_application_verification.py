"""APP-10: real compiled entry points and actual research privacy boundaries."""
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.application_build import Entries,check_build
from backend.settings import Settings


def test_real_production_entries_and_unknown_api_methods(context):
    root=context.root
    build=check_build(root)
    parser=Entries();parser.feed((root/'frontend/dist/index.html').read_text(encoding='utf-8'))
    worker=[name for name in build['assets'] if name.endswith('.mjs')]
    assert worker,'The real MapLibre worker must be a local compiled asset'
    with TestClient(create_app(Settings(repo_root=root)),base_url='http://127.0.0.1:8000') as client:
        for name in parser.paths+worker:
            path='/'+name.lstrip('/')
            response=client.get(path)
            assert response.status_code==200
            assert response.headers['x-content-type-options']=='nosniff'
            expected='javascript' if Path(name).suffix in {'.js','.mjs'} else 'text/css' if Path(name).suffix=='.css' else None
            if expected: assert expected in response.headers['content-type']
            assert client.head(path).content==b''
        for method,path in [('get','/api/v1/not-a-route'),('post','/api/v1/not-a-route'),('post','/assets/not-a-module.js')]:
            response=getattr(client,method)(path)
            assert response.status_code in {404,405}
            assert response.headers['content-type'].startswith('application/json')
            assert {'code','message','details','next_action'}<=response.json().keys()
        assert len(client.get('/openapi.json').json()['paths'])==31


def test_present_research_resources_cannot_be_served_as_frontend(context):
    paths=[context.artifact_path.relative_to(context.root).as_posix(),
           'configs/ottawa/frozen_model_config_v2.json','reports/ottawa/final/final_model_scorecard.csv',
           context.manifest['raw_data'][0]['local_path'],context.manifest['processed_data'][0]['local_path'],
           '.git/config','.runtime/geography/ottawa/intersections.geojson']
    assert all((context.root/name).is_file() for name in paths)
    with TestClient(create_app(Settings(repo_root=context.root)),base_url='http://127.0.0.1:8000') as client:
        for name in paths:
            response=client.get('/'+name)
            assert response.status_code==404
            assert response.json()['code']=='HTTP_ERROR'
            assert str(context.root) not in response.text
        for path in ['/assets/%2e%2e/%2e%2e/.git/config','/assets/%5c..%5c..%5c.git%5cconfig','/C:%5cWindows%5cwin.ini']:
            assert client.get(path).status_code==404


def test_candidate_stage_cannot_write_official_or_other_stage_paths(context):
    from scripts.verify_candidate import snapshot
    with pytest.raises(ValueError,match='Unknown verification stage'):
        snapshot(context.root/'artifacts/new-candidate',stage='arbitrary')
    for destination in [context.root/'artifacts/new-candidate',context.root/'.runtime/app09/wrong-stage',context.root/'.runtime/app10']:
        with pytest.raises(ValueError,match='selected .runtime stage'):
            snapshot(destination,stage='app10')
