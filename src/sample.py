"""Reconstruct the public sample. Run from repository root, supplying two Iowa ZIP exports."""
from pathlib import Path
import sys, zipfile, json, hashlib, urllib.request
import pandas as pd
import numpy as np

D=Path('data'); R=Path('results')
for folder in [D,R]: folder.mkdir(exist_ok=True)
def fetch(n):
    dest=Path('source')/f'{n}.zip'
    dest.parent.mkdir(exist_ok=True)
    if not dest.exists():
        urllib.request.urlretrieve(f'https://idh-be.iowa.gov/api/v1/datasets/{n}/rows.csv',dest)
    return dest

def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(4*1024**2),b''): h.update(chunk)
    return h.hexdigest()

def sample(sales,products):
    keep='invoice_id ordered_on store_no store_city county_fips_code county_name category_name vendor_name item_no im_desc pack bottle_volume_ml state_bottle_cost state_bottle_retail sales_bottles sales_dollars'.split()
    text={k:'string' for k in keep[:10]}
    rng=np.random.default_rng(7)
    pool={}; chunks=[]; received=0
    with zipfile.ZipFile(sales) as z:
        for name in sorted(z.namelist()):
            if not name.endswith('.csv'): continue
            with z.open(name) as f:
                for x in pd.read_csv(f,usecols=keep,dtype=text,chunksize=100000,low_memory=False):
                    received+=len(x)
                    x=x[x.ordered_on.between('2021-01-01','2025-12-31')].copy()
                    if x.empty:continue
                    x['month']=x.ordered_on.str[:7]
                    x['eligible']=x.sales_bottles.gt(0)&x.invoice_id.notna()&x.sales_dollars.notna()
                    x['return_line']=x.sales_bottles.lt(0)
                    x['eligible_units']=x.sales_bottles.where(x.eligible,0)
                    x['eligible_cents']=(100*x.sales_dollars.where(x.eligible,0)).round().astype('int64')
                    x['cost_known']=x.state_bottle_cost.notna()&x.eligible
                    x['price_known']=x.state_bottle_retail.notna()&x.eligible
                    chunks.append(x.groupby('month').agg(rows=('month','size'),positive_lines=('eligible','sum'),
                        return_lines=('return_line','sum'),bottles=('eligible_units','sum'),sales_cents=('eligible_cents','sum'),
                        with_cost=('cost_known','sum'),with_price=('price_known','sum')))
                    x=x.loc[x.eligible,keep+['month']].copy()
                    x['priority']=rng.random(len(x))
                    for k,g in x.groupby('month'):
                        a=g.nsmallest(500,'priority')
                        if k in pool:a=pd.concat([pool[k],a]).nsmallest(500,'priority')
                        pool[k]=a
            print(name,received,len(pool),flush=True)
    totals=pd.concat(chunks).groupby(level=0).sum().sort_index()
    totals.to_csv(R/'population_monthly.csv')
    a=pd.concat(pool.values()).drop(columns='priority').sort_values(['ordered_on','invoice_id'])
    assert len(a)>=10000 and a.store_city.nunique()>=5 and len(totals)==60
    # Later invoice numbers can identify several items. Keep the source identifier intact.
    a['line_id']=a.invoice_id+'-'+a.groupby('invoice_id').cumcount().add(1).astype(str).str.zfill(3)
    assert a.line_id.is_unique
    a.to_csv(D/'orders.csv',index=False)
    p=pd.read_csv(products,compression='zip',dtype={'item_no':'string','vendor_no':'string'})
    # Keep one current record only when a single price/cost is supported across all variants.
    pro=p.groupby('item_no',as_index=False).agg(catalog_variants=('item_no','size'),
        cost_values=('state_bottle_cost','nunique'),catalog_cost=('state_bottle_cost','first'),
        retail_values=('state_bottle_retail','nunique'),catalog_price=('state_bottle_retail','first'),
        catalog_date=('report_as_of','max'),catalog_pack=('pack','first'),pack_values=('pack','nunique'))
    for col,n in [('catalog_cost','cost_values'),('catalog_price','retail_values'),('catalog_pack','pack_values')]:
        pro.loc[pro[n]!=1,col]=np.nan
    pro.to_csv(D/'products.csv',index=False)
    metadata=dict(source_sales='https://data.iowa.gov/catalog/dataset/1080',source_products='https://data.iowa.gov/catalog/dataset/1029',
        sales_sha256=digest(sales),products_sha256=digest(products),retrieved_utc=pd.Timestamp.now(tz='UTC').isoformat(),
        archive_lines=received,catalog_rows=len(p),catalog_keys=len(pro),repeated_catalog_keys=int((pro.catalog_variants>1).sum()),
        sample_lines=len(a),seed=7,method='Lowest 500 sequential NumPy PCG64 priorities per month in sorted member and original CSV row order.')
    (R/'source_manifest.json').write_text(json.dumps(metadata,indent=2))
    print(metadata,totals.sum(),a.isna().sum(),sep='\n')
if __name__=='__main__':
    sample(*sys.argv[1:]) if len(sys.argv)==3 else sample(fetch(1080),fetch(1029))
