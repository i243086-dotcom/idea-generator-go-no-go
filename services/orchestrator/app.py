from enum import Enum
from uuid import uuid4
from fastapi import FastAPI
from pydantic import BaseModel
from schemas.models import InternalValidateInput, RunStart
class State(str,Enum): queued='queued'; running='running'; completed='completed'; failed='failed'
class Validate(BaseModel): user_id:str; idea_text:str; title:str|None=None; profile_version:int
class Run(BaseModel): run_id:str; state:State; idea_text:str; error:dict|None=None
app=FastAPI(title='M3 Orchestrator')
@app.post('/internal/validate',response_model=RunStart,status_code=202)
def validate(req:InternalValidateInput): return RunStart(run_id='run_'+uuid4().hex,idea_id='pending',version=1,state='queued')
@app.get('/internal/runs/{run_id}',response_model=Run)
def run(run_id:str): return Run(run_id=run_id,state=State.failed,idea_text='',error={'code':'not_persisted','message':'profile service integration pending','retryable':True})
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/ready')
def ready(): return {'status':'ready'}
