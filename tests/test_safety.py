import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from database import create
from safety import query,QueryRejected
from benchmark import cases
from evaluate import run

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
if __name__=='__main__':unittest.main()
