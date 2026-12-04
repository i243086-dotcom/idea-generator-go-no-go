from pathlib import Path
import json, threading, time
from fastapi import FastAPI
from pydantic import BaseModel, Field
from schemas.models import TraceRecord as CanonicalTraceRecord
ROOT=Path(__file__).parent; STORE=ROOT/'traces.jsonl'; LOCK=threading.Lock()
class Trace(BaseModel):
    run_id:str; step_id:int=Field(ge=0); parent_step:int|None=None; agent:str; kind:str; tool:str|None=None; input:dict|str={}; output:dict|str={}; tokens_in:int=0; tokens_out:int=0; cost_usd:float|None=0; latency_ms:int=0; retries:int=0; model:str|None=None; cache_hit:bool=False; error:dict|str|None=None; ts:str|None=None
app=FastAPI(title='M13 AgenticOps')
@app.post('/trace')
def trace(item:CanonicalTraceRecord):
    with LOCK:
        rows=[]
        if STORE.exists(): rows=[json.loads(x) for x in STORE.read_text().splitlines() if x]
        if any(x['run_id']==item.run_id and x['step_id']==item.step_id for x in rows): return {'run_id':item.run_id,'step_id':item.step_id,'duplicate':True}
        data=item.model_dump(); data['ts']=data['ts'] or time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()); STORE.parent.mkdir(exist_ok=True); with_open=STORE.open('a',encoding='utf-8'); with_open.write(json.dumps(data)+'\n'); with_open.close()
    return {'run_id':item.run_id,'step_id':item.step_id}
@app.get('/runs/{run_id}/trace')
def traces(run_id:str): return {'records':[json.loads(x) for x in STORE.read_text().splitlines() if x and json.loads(x)['run_id']==run_id] if STORE.exists() else [],'next_cursor':None}
@app.get('/metrics')
def metrics():
    rows=[json.loads(x) for x in STORE.read_text().splitlines() if x] if STORE.exists() else []; return {'trace_events':len(rows),'runs':len({x['run_id'] for x in rows}),'model_tokens':sum(x['tokens_in']+x['tokens_out'] for x in rows),'model_cost_usd':sum(x.get('cost_usd') or 0 for x in rows)}
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/ready')
def ready(): return {'status':'ready'}
