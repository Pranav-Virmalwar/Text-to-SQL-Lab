"""SQLite query boundary. Defense in depth for this local demo, not a production SQL sandbox."""
import sqlite3,time
from pathlib import Path

class QueryRejected(Exception):pass
ALLOWED_COLUMNS={
    'regions':{'id','name'},'customers':{'id','name','region_id','status','created_at'},
    'categories':{'id','name'},'suppliers':{'id','name','region_id'},
    'products':{'id','name','category_id','supplier_id','price_cents','status'},
    'orders':{'id','customer_id','order_date','status'},
    'order_items':{'id','order_id','product_id','quantity','unit_price_cents'},
    'payments':{'id','order_id','status','amount_cents'},'refunds':{'id','payment_id','amount_cents'},
    'shipments':{'id','order_id','status','shipped_date'},'tickets':{'id','customer_id','status','priority'},
}
def query(path,sql,timeout_ms=500,max_rows=100):
    if not isinstance(sql,str) or len(sql)>5000 or not sql.strip():raise QueryRejected('Invalid SQL')
    # SQLite execute accepts one statement only. Wrapping also excludes DDL/DML and limits output.
    sql=sql.strip().removesuffix(';').strip()
    if not sql.lower().startswith(('select ','select\n','with ','with\n')):raise QueryRejected('Only SELECT queries are permitted')
    con=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    deadline=time.monotonic()+timeout_ms/1000
    con.execute('PRAGMA query_only=ON')
    allowed={sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION,sqlite3.SQLITE_RECURSIVE}
    def authorize(code,a,b,db,source):
        if code not in allowed:return sqlite3.SQLITE_DENY
        if code==sqlite3.SQLITE_READ and (db not in (None,'main') or a not in ALLOWED_COLUMNS or (b and b not in ALLOWED_COLUMNS[a])):return sqlite3.SQLITE_DENY
        if code==sqlite3.SQLITE_FUNCTION and (b or '').lower() in {'load_extension','readfile','writefile'}:return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    con.set_authorizer(authorize);con.set_progress_handler(lambda: int(time.monotonic()>deadline),1000)
    try:
        cur=con.execute('SELECT * FROM ('+sql+') LIMIT ?', (max_rows+1,));columns=[x[0] for x in cur.description];rows=cur.fetchall()
        if len(rows)>max_rows:raise QueryRejected('Result exceeds row limit')
        return {'columns':columns,'rows':rows}
    except sqlite3.Error as e:raise QueryRejected(str(e)) from e
    finally:con.close()
