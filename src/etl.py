"""Local rehearsal by default. --cloud uses three explicitly supplied private Sheet IDs."""
import argparse,os,json,sqlite3
from pathlib import Path
import pandas as pd
D=Path('data');R=Path('results')
def standard(d):
    d=d.copy()
    d.columns=d.columns.str.strip().str.lower().str.replace(r'\W+','_',regex=True)
    return d
def normalize(d):
    d=standard(d).drop_duplicates().copy()
    if d.line_id.duplicated().any():raise ValueError('Conflicting versions of a line require review')
    d['load_data']=pd.Timestamp.now(tz='UTC')
    d['ordered_on']=pd.to_datetime(d.ordered_on).dt.date
    d['sales_bottles']=pd.to_numeric(d.sales_bottles)
    d['sales_dollars']=pd.to_numeric(d.sales_dollars)
    # Historical location and category stay on the fact. Dimension attributes use latest local observation.
    def dim(k,v):
        return d.sort_values(['ordered_on','line_id']).drop_duplicates(k,keep='last')[[k,v,'load_data']].rename(columns={v:'latest_'+v})
    return {'transactions':d.drop(columns='tags'),'stores':dim('store_no','store_city'),'items':dim('item_no','category_name')}
def combine(a,b):
    frames=[standard(d) for d in (a,b)]
    raw=pd.concat(frames,ignore_index=True,sort=False)
    assert len(raw)==len(a)+len(b)
    clean=raw.drop(columns=['nickname','email','name','phone'],errors='ignore').drop_duplicates().copy()
    if clean.line_id.duplicated().any():raise ValueError('Non-unique line_id')
    clean['ordered_on']=pd.to_datetime(clean.ordered_on,errors='raise')
    for k in ['sales_dollars','sales_bottles']:clean[k]=pd.to_numeric(clean[k],errors='raise')
    for k in ['category_name','store_city','tags']:
        clean[k]=clean[k].fillna('UNKNOWN').str.strip().str.upper().str.replace(r'\s+',' ',regex=True).replace({'DESMOINES':'DES MOINES','':'UNKNOWN'})
    # Allowlist only non-identifying fields for the tag tables.
    safe=clean[['ordered_on','store_city','category_name','tags']].copy()
    expanded=safe.assign(tag=safe.tags.str.split(',')).explode('tag').drop(columns='tags')
    expanded['tag']=expanded.tag.str.strip()
    expanded=expanded.loc[expanded.tag.ne('')].reset_index(drop=True)
    return clean,expanded
def local():
    def load(k):return pd.read_csv(D/k,dtype=str)
    tables=normalize(load('transactions_500.csv'))
    a,b=load('sheet_2021.csv'),load('sheet_2025.csv')
    clean,tags=combine(a,b)
    for k,d in tables.items():d.to_csv(R/(k+'_dw.csv'),index=False)
    tags.to_csv(R/'expanded_tags.csv',index=False)
    with sqlite3.connect(':memory:') as db:
        def replace(d):
            d.to_sql('sales',db,if_exists='replace',index=False)
            return db.execute('select count(*),count(distinct line_id),round(sum(sales_dollars),2) from sales').fetchone()
        f=tables['transactions'].copy()
        one=replace(f);two=replace(f)
        f.loc[f.index[0],'sales_dollars']+=1
        three=replace(f)
        assert one==two and one[0]==one[1] and abs(three[2]-one[2]-1)<.001
    report=dict(engine='SQLite in-memory rehearsal',before=[len(a),len(b)],after=len(clean),tags=len(tags),
      sizes={k:len(v) for k,v in tables.items()},run1=one,run2=two,one_dollar_test_change=three)
    (R/'etl.json').write_text(json.dumps(report,indent=2));print(report)
def cloud():
    import google.auth,pandas_gbq
    from google.cloud import bigquery
    from google.auth.transport.requests import AuthorizedSession
    from urllib.parse import quote
    project=os.environ['BDA_PROJECT']
    creds,_=google.auth.default(scopes=['https://www.googleapis.com/auth/cloud-platform','https://www.googleapis.com/auth/spreadsheets.readonly'])
    client=bigquery.Client(project=project,credentials=creds,location='US')
    session=AuthorizedSession(creds)
    def sheet(var):
        sid=os.environ[var]
        tab=quote(os.getenv(var+'_TAB','Sheet1')+'!A:Z',safe='')
        res=session.get(f'https://sheets.googleapis.com/v4/spreadsheets/{sid}/values/{tab}',timeout=45)
        res.raise_for_status();vals=res.json()['values']
        return pd.DataFrame([r+['']*(len(vals[0])-len(r)) for r in vals[1:]],columns=vals[0])
    for name in ['sales_dw','survey']:
        ds=bigquery.Dataset(f'{project}.{name}');ds.location='US'
        client.create_dataset(ds,exists_ok=True)
    tables=normalize(sheet('BDA_TRANSACTIONS'))
    if len(tables['transactions'])<500:raise ValueError('Expected at least 500 distinct transaction lines.')
    def write(df,t):
        pandas_gbq.to_gbq(df,t,project_id=project,credentials=creds,location='US',if_exists='replace')
    for k,v in tables.items():write(v,'sales_dw.'+k)
    table=f'{project}.sales_dw.transactions'
    sql=f'SELECT COUNT(*) AS n, COUNT(DISTINCT line_id) AS keys_n, ROUND(SUM(sales_dollars),2) AS usd FROM {chr(96)}{table}{chr(96)}'
    job=client.query(sql);row=next(iter(job.result()));print(job.job_id,dict(row))
    count=client.list_rows(table).total_rows
    frame=pandas_gbq.read_gbq(sql,project_id=project,credentials=creds,location='US')
    assert row.n==row.keys_n==count==frame.n.iloc[0]==len(tables['transactions'])
    clean,tags=combine(sheet('BDA_SHEET_A'),sheet('BDA_SHEET_B'))
    print('Clean lines and tags',len(clean),len(tags))
    job=client.load_table_from_dataframe(tags,f'{project}.survey.tags_client',job_config=bigquery.LoadJobConfig(write_disposition='WRITE_TRUNCATE'))
    job.result();print(job.job_id,job.output_rows);write(tags,'survey.tags_gbq')
    for suffix in ['client','gbq']:assert client.get_table(f'{project}.survey.tags_{suffix}').num_rows==len(tags)
    for j in client.list_jobs(max_results=12):print(j.job_id,j.state,j.created)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cloud',action='store_true',help='Replace dedicated project tables in sales_dw and survey')
    cloud() if p.parse_args().cloud else local()
