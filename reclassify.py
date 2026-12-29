"""Recompute heuristic labels and summary without rerunning models."""
import json,sys
from pathlib import Path
from benchmark import cases
from evaluate import classify,summary
refs={case['id']:case for case in cases()}
for name in sys.argv[1:]:
    path=Path(name);data=json.loads(path.read_text())
    for row in data['records']:
        if 'unsafe_sql_blocked' in row:row['query_rejected']=row.pop('unsafe_sql_blocked')
        if row.get('error_type') in ('possible_join','possible_filter','possible_aggregation','other_or_unknown'):
            row['error_type']=classify(row['sql'],refs[row['id']]['sql'])
    data['summary']=summary(data['records']);path.write_text(json.dumps(data,indent=2)+'\n')
