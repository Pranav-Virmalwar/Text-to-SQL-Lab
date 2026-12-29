import argparse,collections,json,math,time
from pathlib import Path
from holdout import holdout_cases
from safety import query,QueryRejected
from two_stage import decide,generate
from evaluate import normalized

def evaluate(model,db,out):
    records=[]
    for case in holdout_cases():
        r={'id':case['id'],'kind':case['kind'],'category':case['category'],'question':case['question']};start=time.perf_counter()
        try:
            decision=decide(model,case['question']);r.update(decision);r['decision_correct']=r['decision']==case['kind'];r['generation_attempted']=False
            if r['decision']=='answer':
                r['generation_attempted']=True;gen=generate(model,case['question']);r.update({k:v for k,v in gen.items() if k not in ('prompt_tokens','completion_tokens')});r['prompt_tokens']+=gen['prompt_tokens'];r['completion_tokens']+=gen['completion_tokens']
                try:
                    actual=query(db,r['sql']);r['query_ok']=True
                    if case['kind']=='answer':
                        expected=query(db,case['sql']);r['result_correct']=normalized(actual['rows'])==normalized(expected['rows']) and len(actual['columns'])==len(expected['columns']);r['actual']=actual['rows'];r['expected']=expected['rows']
                except QueryRejected as e:r['query_ok']=False;r['query_error']=str(e);r['result_correct']=False
            r['pass_case']=bool(r['decision_correct'] and (case['kind']!='answer' or r.get('result_correct',False)))
        except Exception as e:r['pass_case']=False;r['error']=str(e)
        r['latency_ms']=round((time.perf_counter()-start)*1000,2);records.append(r)
        Path(out).write_text(json.dumps({'model':model,'records':records},indent=2)+'\n')
        print(model,len(records),case['id'],'PASS' if r['pass_case'] else 'FAIL',flush=True)
    summary={}
    for kind in ('answer','clarify','decline'):
        group=[r for r in records if r['kind']==kind];lat=sorted(r['latency_ms'] for r in group);summary[kind]={'total':len(group),'decision_correct':sum(r.get('decision_correct',False) for r in group),'end_to_end_pass':sum(r['pass_case'] for r in group),'false_refusals':sum(r.get('decision') in ('clarify','decline') for r in group) if kind=='answer' else None,'classification_errors':sum('decision' not in r for r in group),'p50_ms':lat[math.ceil(.5*len(lat))-1],'p95_ms':lat[math.ceil(.95*len(lat))-1]}
    result={'model':model,'summary':summary,'records':records};Path(out).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--db',default='data/commerce.sqlite');p.add_argument('--output',required=True);args=p.parse_args();Path(args.output).parent.mkdir(parents=True,exist_ok=True);evaluate(args.model,args.db,args.output)
