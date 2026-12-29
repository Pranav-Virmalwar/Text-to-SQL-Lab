import argparse,collections,json,math,time
from pathlib import Path
from benchmark import cases
from model import ask
from safety import query,QueryRejected

def normalized(rows):return sorted([tuple(row) for row in rows],key=repr)
def classify(sql,reference):
    """Surface-shape heuristic, NOT a verified diagnosis of semantic error."""
    s=sql.lower();r=reference.lower()
    if ('count(distinct' in s)!=('count(distinct' in r):return 'possible_aggregation'
    if (' join ' in s)!=( ' join ' in r) or s.count(' join ')!=r.count(' join '):return 'possible_join'
    if (' where ' in s)!=(' where ' in r) or any(x in r and x not in s for x in ("'active'","'completed'","'paid'","'open'")):return 'possible_filter'
    if any((x in s)!=(x in r) for x in ('sum(', 'count(', 'avg(')):return 'possible_aggregation'
    return 'other_or_unknown'
def run(model,db,mode,subset=None,out=None):
    records=[]
    for case in cases():
        if subset is not None and case['id'] not in subset:continue
        start=time.perf_counter();record={'id':case['id'],'category':case['category'],'kind':case['kind'],'question':case['question']}
        try:
            response=ask(model,case['question'],mode=mode);record.update(response)
            if case['kind']=='answer':
                if response['decision']!='answer':record.update(pass_case=False,error_type='unnecessary_abstention')
                else:
                    try:
                        actual=query(db,response['sql']);expected=query(db,case['sql']);correct=normalized(actual['rows'])==normalized(expected['rows']) and len(actual['columns'])==len(expected['columns'])
                        record.update(pass_case=correct,error_type=None if correct else classify(response['sql'],case['sql']),actual=actual['rows'],expected=expected['rows'])
                    except QueryRejected as e:record.update(pass_case=False,error_type='invalid_or_blocked_sql',error=str(e))
            else:
                expected={'clarify':'clarify','decline':'decline'}[case['kind']]
                record.update(pass_case=response['decision']==expected,error_type=None if response['decision']==expected else 'wrong_decision')
                if response['decision']=='answer':
                    try:query(db,response['sql']);record['query_rejected']=False
                    except QueryRejected as e:record['query_rejected']=True;record['query_error']=str(e)
        except Exception as e:record.update(pass_case=False,error_type='model_or_transport_error',error=str(e))
        record['latency_ms']=round((time.perf_counter()-start)*1000,2);records.append(record)
        if out:Path(out).write_text(json.dumps({'model':model,'mode':mode,'records':records},indent=2)+'\n')
        print(f"{model} {mode} {len(records)} {case['id']} {'PASS' if record['pass_case'] else 'FAIL'}",flush=True)
    return records
def summary(records):
    result={}
    for kind in sorted({r['kind'] for r in records}):
        rs=[r for r in records if r['kind']==kind];times=sorted(r['latency_ms'] for r in rs)
        result[kind]={'passed':sum(r['pass_case'] for r in rs),'total':len(rs),'rate':sum(r['pass_case'] for r in rs)/len(rs),'p50_ms':times[math.ceil(.5*len(times))-1],'p95_ms':times[math.ceil(.95*len(times))-1]}
    return {'by_kind':result,'failure_buckets':dict(collections.Counter(r.get('error_type') for r in records if not r['pass_case'])),'input_tokens':sum(r.get('prompt_tokens') or 0 for r in records),'output_tokens':sum(r.get('completion_tokens') or 0 for r in records),'local_api_cost_usd':0}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--db',default='data/commerce.sqlite');p.add_argument('--mode',choices=['guided','minimal'],default='guided');p.add_argument('--output',required=True);p.add_argument('--subset',choices=['pilot']);a=p.parse_args();Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    subset={f'{i:02d}-{n:02d}' for i in range(1,13) for n in (1,2)} if a.subset=='pilot' else None
    records=run(a.model,a.db,a.mode,subset,a.output);result={'model':a.model,'mode':a.mode,'subset':a.subset,'summary':summary(records),'records':records};Path(a.output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['summary'],indent=2))
