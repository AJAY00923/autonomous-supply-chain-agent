from pathlib import Path
import json
import httpx
import pytest
from supply_chain_agent.llm.live import Provider, run
from supply_chain_agent.agent.planner import Planner
from supply_chain_agent.agent.store import OrderStore

@pytest.mark.parametrize('name',['openai','anthropic'])
def test_native_loop(name,tmp_path):
    calls=[]
    def handler(req):
        body=json.loads(req.content); calls.append(body)
        idx=len(calls)-1
        names=['inventory','suppliers','plan']
        if name=='openai':
            msg={'content':None,'tool_calls':[{'id':str(idx),'type':'function','function':{'name':names[idx],'arguments':'{}'}}]} if idx<3 else {'content':'Proposal reviewed.'}
            return httpx.Response(200,json={'choices':[{'message':msg}],'usage':{'prompt_tokens':10,'completion_tokens':5}})
        blocks=[{'type':'tool_use','id':str(idx),'name':names[idx],'input':{}}] if idx<3 else [{'type':'text','text':'Proposal reviewed.'}]
        return httpx.Response(200,json={'content':blocks,'usage':{'input_tokens':10,'output_tokens':5}})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        p=Provider(name,'test-model','fake-key',client)
        planner=Planner(Path('data/generated'),OrderStore(tmp_path/'orders.db'))
        result=run(planner,'SKU-005','WH-CHI','plan',p,(1,2))
        assert result.provider==name and result.requests==4 and result.input_tokens==40
        assert result.plan.order.approval_status=='pending'
        assert result.estimated_cost==pytest.approx(0.00008)
        assert len(planner.store.list())==1
        assert calls[-1]['messages'][-1]['role']==('tool' if name=='openai' else 'user')

def test_fallback(tmp_path):
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(429))) as c:
        p=Provider('openai','test','fake',c)
        planner=Planner(Path('data/generated'),OrderStore(tmp_path/'orders.db'))
        result=run(planner,'SKU-005','WH-CHI','plan',p)
        assert result.provider=='offline_mock' and result.fallback_reason=='HTTPStatusError'
        assert result.requests==1 and result.plan.order.approval_status=='pending'

def test_offline(tmp_path):
    planner=Planner(Path('data/generated'),OrderStore(tmp_path/'orders.db'))
    result=run(planner,'SKU-001','WH-CHI','plan')
    assert result.requests==0 and result.plan.action=='no_order'

def test_scope_and_approval_guard(tmp_path):
    def handler(req):
        return httpx.Response(200,json={'choices':[{'message':{'content':None,'tool_calls':[{'id':'x','type':'function','function':{'name':'approve','arguments':'{}'}},{'id':'y','type':'function','function':{'name':'inventory','arguments':'{"sku":"OTHER"}'}}]}}]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        p=Provider('openai','test','fake',c)
        planner=Planner(Path('data/generated'),OrderStore(tmp_path/'orders.db'))
        result=run(planner,'SKU-005','WH-CHI','plan',p,max_rounds=1)
        assert result.provider=='offline_mock'
        assert all(e['status']=='error' for e in result.tool_events)
        assert result.plan.order.sku=='SKU-005' and result.plan.order.approval_status=='pending'
