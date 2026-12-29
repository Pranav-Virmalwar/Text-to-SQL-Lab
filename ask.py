"""Interactive local demo: model proposes SQL; SQLite enforces a read-only boundary."""
import argparse,json
from model import ask
from safety import query,QueryRejected

def main():
    p=argparse.ArgumentParser();p.add_argument('question');p.add_argument('--model',default='llama3.2:3b');p.add_argument('--db',default='data/commerce.sqlite');a=p.parse_args()
    try:
        proposal=ask(a.model,a.question);result={'decision':proposal['decision'],'sql':proposal['sql'],'explanation':proposal['explanation']}
        if proposal['decision']=='answer':result['result']=query(a.db,proposal['sql'])
        print(json.dumps(result,indent=2))
    except (QueryRejected,ValueError,OSError) as e:print(json.dumps({'error':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
