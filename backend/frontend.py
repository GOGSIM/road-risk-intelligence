"""Serve only compiled frontend assets; research/API paths never fall back."""
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse,RedirectResponse
from .application_build import confined

SPA={'risk-explorer':'risk-explorer',**{'model-lab/'+name:'model-lab/'+name for name in ['overview','experiments','features','calibration','validation']}}

def attach_frontend(app,settings):
    root=settings.repo_root/'frontend/dist'
    def serve(frontend_path:str=''):
        if frontend_path in SPA: return RedirectResponse('/#'+SPA[frontend_path],status_code=307)
        name='index.html' if frontend_path in {'','index.html'} else frontend_path
        # Current hash routes only require index plus assets/public build files.
        # Hidden metadata, absolute/traversal names and private namespaces fail.
        parts=Path(name).parts
        if name.startswith(('api/','health/','docs/','openapi.json/')) or '\\' in name or ':' in name or any(part.startswith('.') for part in parts) or name.endswith('/'):
            raise HTTPException(404)
        try: path=confined(root/name,root)
        except ValueError: raise HTTPException(404) from None
        if not path.is_file(): raise HTTPException(404)
        # Windows MIME registry can classify .mjs as text/plain. nosniff then
        # rejects the bundled MapLibre worker; JS module types are explicit.
        media={'.js':'text/javascript','.mjs':'text/javascript','.css':'text/css'}
        return FileResponse(path,media_type=media.get(path.suffix.lower()))
    app.add_api_route('/',serve,methods=['GET','HEAD'],include_in_schema=False)
    app.add_api_route('/{frontend_path:path}',serve,methods=['GET','HEAD'],include_in_schema=False)
