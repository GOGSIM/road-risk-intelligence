from typing import Annotated,Literal
from fastapi import APIRouter,Depends,Request,Query
from fastapi.responses import Response
from .training import Training
from .errors import ApiError
from . import training_schemas as s

router=APIRouter(prefix='/api/v1')
def manager(request:Request): return request.app.state.training
Service=Annotated[Training,Depends(manager)]
@router.get('/training/options',response_model=s.TrainingOptions)
def options(svc:Service): return svc.options()
@router.get('/experiments',response_model=s.Experiments)
def history(svc:Service): return svc.history()
@router.post('/experiments',response_model=s.Experiment,status_code=202)
def start(request:s.TrainingRequest,svc:Service): return svc.start(request)
@router.get('/experiments/{id}',response_model=s.Experiment)
def details(id:s.ExperimentId,svc:Service): return svc.get(id)
@router.post('/experiments/{id}/cancel',response_model=s.Experiment)
def cancel(id:s.ExperimentId,svc:Service): return svc.cancel(id)
@router.post('/experiments/{id}/save',response_model=s.Experiment)
def save(id:s.ExperimentId,svc:Service): return svc.save(id)
@router.delete('/experiments/{id}',response_model=s.DeletedExperiment)
def delete(id:s.ExperimentId,svc:Service,confirm:bool=False):
    if not confirm: raise ApiError(422,'DELETE_CONFIRMATION_REQUIRED','Confirm deletion of this local experiment explicitly.')
    return svc.delete(id)
@router.get('/experiments/{id}/export',responses={200:{'content':{'text/csv':{},'application/json':{}}}})
def export(id:s.ExperimentId,svc:Service,format:Literal['json','csv']='json',scope:Literal['configuration','result']='result'):
    body,media,name=svc.export(id,format,scope)
    return Response(body,media_type=media,headers={'Content-Disposition':f'attachment; filename="{name}"'})
