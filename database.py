"""Create a reproducible fictional commerce database; no real customer data."""
import random,sqlite3
from pathlib import Path

def create(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise FileExistsError(f'{path} already exists; choose a new path')
    c=sqlite3.connect(path)
    c.executescript('''
    CREATE TABLE regions(id INTEGER PRIMARY KEY,name TEXT);
    CREATE TABLE customers(id INTEGER PRIMARY KEY,name TEXT,region_id INTEGER,status TEXT,created_at TEXT);
    CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT);
    CREATE TABLE suppliers(id INTEGER PRIMARY KEY,name TEXT,region_id INTEGER);
    CREATE TABLE products(id INTEGER PRIMARY KEY,name TEXT,category_id INTEGER,supplier_id INTEGER,price_cents INTEGER,status TEXT);
    CREATE TABLE orders(id INTEGER PRIMARY KEY,customer_id INTEGER,order_date TEXT,status TEXT);
    CREATE TABLE order_items(id INTEGER PRIMARY KEY,order_id INTEGER,product_id INTEGER,quantity INTEGER,unit_price_cents INTEGER);
    CREATE TABLE payments(id INTEGER PRIMARY KEY,order_id INTEGER,status TEXT,amount_cents INTEGER);
    CREATE TABLE refunds(id INTEGER PRIMARY KEY,payment_id INTEGER,amount_cents INTEGER);
    CREATE TABLE shipments(id INTEGER PRIMARY KEY,order_id INTEGER,status TEXT,shipped_date TEXT);
    CREATE TABLE tickets(id INTEGER PRIMARY KEY,customer_id INTEGER,status TEXT,priority TEXT);
    ''')
    rng=random.Random(42)
    for i in range(1,11):
        c.execute('INSERT INTO regions VALUES (?,?)',(i,f'Region {i}'))
        c.execute('INSERT INTO categories VALUES (?,?)',(i,f'Category {i}'))
        c.execute('INSERT INTO suppliers VALUES (?,?,?)',(i,f'Supplier {i}',i))
    for i in range(1,101):c.execute('INSERT INTO customers VALUES (?,?,?,?,?)',(i,f'Customer {i}',(i-1)%10+1,'active' if i%4 else 'inactive',f'2023-{(i%12)+1:02d}-01'))
    for i in range(1,81):c.execute('INSERT INTO products VALUES (?,?,?,?,?,?)',(i,f'Product {i}',(i-1)%10+1,(i*3-1)%10+1,rng.randrange(500,10001),'active' if i%5 else 'retired'))
    iid=0
    for i in range(1,501):
        customer=rng.randint(1,100);status=rng.choice(['completed','completed','pending','cancelled']);day=f'2024-{(i%12)+1:02d}-{(i%27)+1:02d}'
        c.execute('INSERT INTO orders VALUES (?,?,?,?)',(i,customer,day,status));total=0
        for _ in range(rng.randint(1,4)):
            iid+=1;product=rng.randint(1,80);qty=rng.randint(1,5);price=rng.randint(500,10000);total+=price*qty
            c.execute('INSERT INTO order_items VALUES (?,?,?,?,?)',(iid,i,product,qty,price))
        c.execute('INSERT INTO payments VALUES (?,?,?,?)',(i,i,'paid' if status=='completed' else 'unpaid',total))
        if i%9==0:c.execute('INSERT INTO refunds VALUES (?,?,?)',(i,i,total//4))
        c.execute('INSERT INTO shipments VALUES (?,?,?,?)',(i,i,'shipped' if status=='completed' else 'pending',day if status=='completed' else None))
    for i in range(1,151):c.execute('INSERT INTO tickets VALUES (?,?,?,?)',(i,rng.randint(1,100),rng.choice(['open','closed']),rng.choice(['high','low'])))
    c.commit();c.close()
if __name__=='__main__':create('data/commerce.sqlite');print('Created data/commerce.sqlite')
