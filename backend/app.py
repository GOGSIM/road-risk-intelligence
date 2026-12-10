"""FastAPI factory with partial readiness and local-only request boundaries."""
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from road_risk.ottawa.configuration import ContractError, IntegrityError, EnvironmentMismatch

from .analytics import Analytics
from .errors import ApiError
from .predictions import Predictions
from .resources import Resources
from .routes import router
from .schemas import ErrorResponse, Health
from .settings import Settings
from .training import Training
from .training_routes import router as training_router
from .frontend import attach_frontend


def error_response(error):
    body=ErrorResponse(code=error.code,message=error.message,details=error.details,next_action=error.next_action)
    return JSONResponse(status_code=error.status,content=body.model_dump(mode="json"))


def create_app(settings:Settings|None=None):
    settings=settings or Settings.from_env()
    resources=Resources(settings)
    training=Training(resources)

    @asynccontextmanager
    async def lifespan(app):
        # Existing job storage is recovered without loading datasets/models.
        # An absent storage directory stays absent until training API is used.
        if settings.experiments_dir.exists():
            try: training.initialize()
            except (ApiError,OSError): pass  # independent inference/analytics stay live
        try: yield
        finally:
            training.close()
            resources.close()

    errors={code:{"model":ErrorResponse} for code in [400,403,404,409,422,500,503]}
    app=FastAPI(title="Road Accident Risk Intelligence — local API",version="1.0",lifespan=lifespan,responses=errors)
    app.state.services=(resources,Predictions(resources),Analytics(resources))
    app.state.training=training
    app.add_middleware(CORSMiddleware,allow_origins=list(settings.origins),allow_methods=["GET","POST","DELETE"],allow_headers=["Content-Type"],allow_credentials=False)

    @app.middleware("http")
    async def local_boundary(request,call_next):
        try:
            parsed=urlsplit("//"+request.headers.get("host",""))
            host=parsed.hostname
            port=parsed.port
        except ValueError:
            host=None
        if host not in {"127.0.0.1","localhost","::1"}:
            return error_response(ApiError(400,"INVALID_HOST","Only localhost Host headers are accepted."))
        origin=request.headers.get("origin")
        if origin is not None and origin not in settings.origins:
            return error_response(ApiError(403,"INVALID_ORIGIN","Origin is not an allowed local application origin."))
        response=await call_next(request)
        response.headers["Cache-Control"]="no-store"
        response.headers["X-Content-Type-Options"]="nosniff"
        return response

    @app.exception_handler(ApiError)
    async def api_error(request,exc): return error_response(exc)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request,exc):
        return error_response(ApiError(422,"INVALID_REQUEST","Request fields violate the API contract.",{"errors":[{"location":".".join(map(str,e["loc"])),"type":e["type"]} for e in exc.errors()]},"Use the schemas in /openapi.json and the historical dates returned by /api/v1/dates."))

    @app.exception_handler(HTTPException)
    async def http_error(request,exc):
        return error_response(ApiError(exc.status_code,"HTTP_ERROR","Requested HTTP resource or method is unavailable."))

    async def resource_error(request,exc):
        code="INTEGRITY_MISMATCH" if isinstance(exc,IntegrityError) else "ENVIRONMENT_MISMATCH" if isinstance(exc,EnvironmentMismatch) else "RESOURCE_MISSING" if isinstance(exc,FileNotFoundError) else "RESEARCH_CONTRACT_ERROR"
        return error_response(ApiError(503,code,"Verified local research prerequisites could not be loaded.",next_action="Inspect /api/v1/status; restore original inputs/environment or run explicit data preparation."))
    for kind in [ContractError,FileNotFoundError,OSError]: app.add_exception_handler(kind,resource_error)

    @app.exception_handler(Exception)
    async def unexpected(request,exc):
        return error_response(ApiError(500,"INTERNAL_ERROR","The backend could not complete this operation.",next_action="Inspect local diagnostics and report the operation; no reference file was changed."))

    @app.get("/health",response_model=Health)
    async def health(): return Health()

    app.include_router(router)
    app.include_router(training_router)
    attach_frontend(app,settings)
    return app
