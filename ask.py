"""Interactive local demo: model proposes SQL; SQLite enforces a read-only boundary."""
import argparse,json
from two_stage import decide,generate
from safety import query,QueryRejected

def main():
    p=argparse.ArgumentParser();p.add_argument('question');p.add_argument('--model',default='llama3.2:3b');p.add_argument('--db',default='data/commerce.sqlite');a=p.parse_args()
    try:
        decision=decide(a.model,a.question);result={'decision':decision['decision'],'explanation':decision['explanation']}
        if decision['decision']=='answer':
            proposal=generate(a.model,a.question);result['sql']=proposal['sql'];result['result']=query(a.db,proposal['sql'])
        print(json.dumps(result,indent=2))
    except (QueryRejected,ValueError,OSError) as e:print(json.dumps({'error':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
