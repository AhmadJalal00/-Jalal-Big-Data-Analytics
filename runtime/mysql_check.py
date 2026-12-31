import subprocess,time,csv
from pathlib import Path
root=Path('.');name='jalal-iowa-mysql'
def run(args,inp=None):
 r=subprocess.run(['docker',*args],input=inp,text=True,capture_output=True)
 if r.returncode:raise RuntimeError(r.stderr[-1000:])
 return r.stdout
known=run(['ps','-a','--format','{{.Names}}']).split()
if name not in known:run(['run','-d','--name',name,'--network','none','--memory','700m','-e','MYSQL_ALLOW_EMPTY_PASSWORD=yes','mysql:8.4'])
else:run(['start',name])
for i in range(50):
 try:run(['exec',name,'mysqladmin','ping','--silent']);break
 except Exception:time.sleep(2)
sql='CREATE DATABASE IF NOT EXISTS jalal_iowa; USE jalal_iowa;\n'
for table in ['transactions','stores','items']:
 rows=list(csv.DictReader((root/'results'/f'{table}_dw.csv').open()));cols=list(rows[0])
 def typ(k):return 'DECIMAL(15,2)' if k=='sales_dollars' else 'INT' if k=='sales_bottles' else 'VARCHAR(180)'
 pk='line_id' if table=='transactions' else 'store_no' if table=='stores' else 'item_no'
 sql+=f'CREATE TABLE IF NOT EXISTS {table} ('+','.join(f'{k} {typ(k)}' for k in cols)+', PRIMARY KEY ('+pk+'));\n'
 sql+=f'DELETE FROM {table};\n'
 def literal(x):return "'"+x.replace('\\','\\\\').replace("'","''")+"'"
 sql+=f'INSERT INTO {table} VALUES '+','.join('('+','.join(literal(r[k]) for k in cols)+')' for r in rows)+';\n'
sql+="SELECT 'transactions' AS table_name,COUNT(*) AS row_count,COUNT(DISTINCT line_id) AS unique_keys,SUM(sales_dollars) AS usd FROM transactions;\n"
sql+="SELECT 'stores' AS table_name,COUNT(*) AS row_count FROM stores; SELECT 'items' AS table_name,COUNT(*) AS row_count FROM items;\n"
sql+="SELECT COUNT(*) AS joined_rows, SUM(t.sales_dollars) AS usd FROM transactions t JOIN stores s USING(store_no) JOIN items i USING(item_no);\n"
(root/'sql/mysql_verified_load.sql').write_text(sql)
a=run(['exec','-i',name,'mysql','-uroot','--batch'],sql);b=run(['exec','-i',name,'mysql','-uroot','--batch'],sql)
assert a==b and '88403.46' in a and '500' in a
(root/'results/mysql_verified.txt').write_text('MySQL 8.4 in isolated Docker container. Two identical loads.\n'+a)
print(a);run(['stop',name])
