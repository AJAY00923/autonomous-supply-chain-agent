"""Bounded provider-native tool calling. Model text never authorizes an order."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter
from uuid import uuid4
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field
from supply_chain_agent.agent.planner import Planner
from supply_chain_agent.agent.store import OrderStore
from supply_chain_agent.domain.orders import Plan
from supply_chain_agent.tools.inventory import inventory_lookup, average_daily_demand

PROMPT = ('You are a supply chain planning assistant. Only use the scoped SKU and warehouse. '
          'Call inventory and suppliers before plan. Plan creates a simulated pending proposal. '
          'Never approve orders. Explain only returned facts. No invented quantities. '
          'Return a concise explanation after using plan.')
TOOLS = [{'name': name, 'description': desc, 'parameters': {'type':'object','properties':{},'additionalProperties':False}}
         for name, desc in [('inventory','Read inventory and recent average demand'),('suppliers','Read supplier offers'),('plan','Create or retrieve a validated simulated proposal')]]

class Result(BaseModel):
    provider: Literal['openai','anthropic','offline_mock']
    model: str | None = None
    run_id: str
    prompt_hash: str
    plan: Plan
    model_commentary: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    requests: int = 0
    estimated_cost: float | None = None
    fallback_reason: str | None = None
    duration_ms: float
    tool_events: list[dict]

class EmptyArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Provider:
    def __init__(self, name, model, key, client=None):
        if name not in ('openai','anthropic') or not model or not key:
            raise ValueError('Provider, model and API key required')
        self.name, self.model, self.key = name, model, key
        self.client = client or httpx.Client(timeout=30, follow_redirects=False)
        self.messages = []
    def start(self, request):
        self.messages = [{'role':'user','content':request}]
    def step(self):
        if self.name == 'openai':
            response = self.client.post('https://api.openai.com/v1/chat/completions', headers={'Authorization':f'Bearer {self.key}'}, json={'model':self.model,'messages':[{'role':'system','content':PROMPT}, *self.messages], 'tools':[{'type':'function','function':t} for t in TOOLS], 'max_completion_tokens':700})
            response.raise_for_status(); body = response.json(); msg = body['choices'][0]['message']; self.messages.append({'role':'assistant','content':msg.get('content'), **({'tool_calls':msg['tool_calls']} if msg.get('tool_calls') else {})})
            calls = [(c['id'],c['function']['name'],c['function']['arguments']) for c in msg.get('tool_calls') or []]
            usage = body.get('usage') or {}
            return calls,msg.get('content') or '',usage.get('prompt_tokens',0),usage.get('completion_tokens',0)
        response = self.client.post('https://api.anthropic.com/v1/messages', headers={'x-api-key':self.key,'anthropic-version':'2023-06-01'}, json={'model':self.model,'system':PROMPT,'messages':self.messages,'tools':[{'name':t['name'],'description':t['description'],'input_schema':t['parameters']} for t in TOOLS],'max_tokens':700})
        response.raise_for_status(); body=response.json(); blocks=body['content']; self.messages.append({'role':'assistant','content':blocks}); usage=body.get('usage') or {}
        return [(b['id'],b['name'],json.dumps(b['input'])) for b in blocks if b['type']=='tool_use'], '\n'.join(b['text'] for b in blocks if b['type']=='text'),usage.get('input_tokens',0),usage.get('output_tokens',0)
    def feedback(self, outputs):
        if self.name=='openai':
            self.messages.extend({'role':'tool','tool_call_id':i,'content':v} for i,v in outputs)
        else:
            self.messages.append({'role':'user','content':[{'type':'tool_result','tool_use_id':i,'content':v} for i,v in outputs]})


def run(planner, sku, warehouse, request, provider=None, rates=None, max_rounds=5):
    if not 1 <= max_rounds <= 5 or len(request)>2000:
        raise ValueError('Invalid request length or round limit')
    start=perf_counter(); events=[]; plan=None; seen=set(); requests=it=ot=0; commentary=None; fallback=None
    name=provider.name if provider else 'offline_mock'
    if provider:
        try:
            provider.start(json.dumps({'sku':sku,'warehouse':warehouse,'request':request}))
            for _ in range(max_rounds):
                requests+=1
                calls,text,i,o=provider.step(); it+=i; ot+=o
                if not calls:
                    if plan is None: raise ValueError('Missing planning tool call')
                    commentary=text; break
                if len(calls)>8: raise ValueError('Too many tool calls')
                outputs=[]
                for call_id,tool,args in calls:
                    tick=perf_counter(); status='ok'
                    try:
                        EmptyArgs.model_validate_json(args)
                        if tool=='inventory':
                            value={'inventory':inventory_lookup(planner.data.inventory,sku,warehouse).to_dict(),'average_daily_demand':average_daily_demand(planner.data.demand,sku,warehouse)}
                        elif tool=='suppliers':
                            value=planner.data.suppliers[planner.data.suppliers.sku==sku].to_dict('records')
                        elif tool=='plan' and {'inventory','suppliers'}<=seen:
                            if plan is None: plan=planner.plan(sku,warehouse)
                            value=plan.model_dump(mode='json')
                        else: raise ValueError('Unknown tool or required reads missing')
                        seen.add(tool)
                        output=json.dumps(value,default=str,allow_nan=False)
                    except (ValueError,KeyError,IndexError,TypeError):
                        status='error'; output=json.dumps({'error':'Invalid tool request or unavailable data'})
                    events.append({'tool':tool,'status':status,'duration_ms':(perf_counter()-tick)*1000})
                    outputs.append((call_id,output))
                provider.feedback(outputs)
            else: raise ValueError('Round limit reached')
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            fallback=type(exc).__name__; name='offline_mock'; commentary=None
    if plan is None: plan=planner.plan(sku,warehouse)
    cost=(it*rates[0]+ot*rates[1])/1_000_000 if rates is not None and provider and not fallback else None
    return Result(provider=name,model=provider.model if provider else None,run_id=str(uuid4()),prompt_hash=hashlib.sha256(PROMPT.encode()).hexdigest(),plan=plan,model_commentary=commentary,input_tokens=it,output_tokens=ot,requests=requests,estimated_cost=cost,fallback_reason=fallback,duration_ms=(perf_counter()-start)*1000,tool_events=events)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--provider',choices=['offline_mock','openai','anthropic'],default='offline_mock'); parser.add_argument('--sku',required=True); parser.add_argument('--warehouse',required=True); parser.add_argument('--request',default='Assess replenishment and propose a safe order if needed.'); parser.add_argument('--db',default='data/live-demo.sqlite3'); parser.add_argument('--data-dir',default='data/generated'); parser.add_argument('--trace',default='reports/live/traces.jsonl'); args=parser.parse_args()
    provider=None; rates=None
    if args.provider!='offline_mock':
        prefix=args.provider.upper(); model=os.getenv(prefix+'_MODEL'); key=os.getenv(prefix+'_API_KEY')
        if not model or not key: parser.error(f'Set {prefix}_MODEL and {prefix}_API_KEY')
        provider=Provider(args.provider,model,key)
        a,b=os.getenv(prefix+'_INPUT_USD_PER_MILLION'),os.getenv(prefix+'_OUTPUT_USD_PER_MILLION')
        if a is not None and b is not None:
            import math
            rates=(float(a),float(b))
            if any(not math.isfinite(x) or x<0 for x in rates): parser.error('Invalid token rates')
    try: result=run(Planner(Path(args.data_dir),OrderStore(Path(args.db))),args.sku,args.warehouse,args.request,provider,rates)
    finally:
        if provider: provider.client.close()
    trace=Path(args.trace); trace.parent.mkdir(parents=True,exist_ok=True)
    # Do not persist free-form model commentary or credentials in traces.
    with trace.open('a') as f: f.write(result.model_dump_json(exclude={'model_commentary'})+'\n')
    print(result.model_dump_json(indent=2))

if __name__=='__main__': main()
