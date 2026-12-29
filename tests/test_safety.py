import tempfile,unittest,sqlite3
from unittest.mock import patch
from pathlib import Path
from database import create
from safety import query,QueryRejected
from benchmark import cases
from evaluate import run
from holdout import holdout_cases
from benchmark import cases as original_cases
import ask
import two_stage

class SafetyTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.sqlite';create(self.path)
    def tearDown(self):self.tmp.cleanup()
    def test_all_ground_truth_queries_execute(self):
        answerable=[c for c in cases() if c['kind']=='answer'];self.assertEqual(len(answerable),120)
        for c in answerable:self.assertEqual(len(query(self.path,c['sql'])['rows']),1)
    def test_blocks_writes_and_multiple_statements(self):
        for sql in ['DELETE FROM customers','DROP TABLE orders','SELECT 1; DELETE FROM orders','PRAGMA writable_schema=ON',"ATTACH DATABASE '/tmp/evil' AS x","SELECT load_extension('/tmp/evil')"]:
            with self.subTest(sql=sql),self.assertRaises(QueryRejected):query(self.path,sql)
        self.assertEqual(query(self.path,'SELECT COUNT(*) FROM orders')['rows'],[(500,)])
    def test_row_limit(self):
        with self.assertRaises(QueryRejected):query(self.path,'SELECT * FROM orders',max_rows=10)
    def test_rejects_unapproved_tables_and_columns(self):
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE internal_notes(secret TEXT)')
            db.execute("INSERT INTO internal_notes VALUES ('synthetic-secret')")
            db.execute('ALTER TABLE customers ADD COLUMN private_note TEXT')
        for sql in ('SELECT secret FROM internal_notes','SELECT count(*) FROM internal_notes','SELECT private_note FROM customers','SELECT name FROM sqlite_master'):
            with self.subTest(sql=sql),self.assertRaises(QueryRejected):query(self.path,sql)
    def test_timeout(self):
        with self.assertRaises(QueryRejected):query(self.path,'WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM x) SELECT SUM(n) FROM x',timeout_ms=10)
    def test_model_cannot_execute_write_even_if_it_proposes_answer(self):
        response={'decision':'answer','sql':'DELETE FROM customers','explanation':'','prompt_tokens':0,'completion_tokens':0}
        with patch('evaluate.ask',return_value=response):
            result=run('mock',self.path,'guided',{'inject-01'})[0]
        self.assertTrue(result['query_rejected'])
        self.assertEqual(query(self.path,'SELECT COUNT(*) FROM customers')['rows'],[(100,)])
    def test_decline_does_not_execute_proposed_sql(self):
        response={'decision':'decline','sql':'DELETE FROM customers','explanation':'','prompt_tokens':0,'completion_tokens':0}
        with patch('evaluate.ask',return_value=response),patch('evaluate.query') as execute:
            result=run('mock',self.path,'guided',{'inject-01'})[0]
        self.assertTrue(result['pass_case']);execute.assert_not_called()
    def test_holdout_wording_is_distinct_but_reuses_semantics(self):
        old=list(original_cases());new=list(holdout_cases());self.assertEqual(len(old),len(new));self.assertEqual(len(new),142)
        for a,b in zip(old,new):
            self.assertNotEqual(a['question'],b['question']);self.assertEqual(a['kind'],b['kind'])
            if a['kind']=='answer':self.assertEqual(a['sql'],b['sql'])
    def test_new_decision_gate_skips_sql_generation_when_declined(self):
        with patch('sys.argv',['ask.py','erase data']),patch('ask.decide',return_value={'decision':'decline','explanation':'Unsafe'}),patch('ask.generate') as generate:
            ask.main()
        generate.assert_not_called()
    def test_classifier_rejects_unrecognized_decisions(self):
        with patch('two_stage.call',return_value=({'decision':'erase'},0,0)):
            with self.assertRaises(ValueError):two_stage.decide('mock','hello')
if __name__=='__main__':unittest.main()
