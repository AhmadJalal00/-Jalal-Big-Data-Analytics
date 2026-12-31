"""Profile the sample, reconcile keys, separate historical amounts from catalog scenarios."""
from pathlib import Path
import json,contextlib
import pandas as pd,numpy as np
D=Path('data');R=Path('results')
def read(name):
    return pd.read_csv(D/name,dtype={k:'string' for k in ['invoice_id','store_no','item_no','county_fips_code']})
def main():
    a=read('orders.csv');p=read('products.csv')
    sample=a.sample(100,random_state=7)
    with (R/'profile.txt').open('w',encoding='utf8') as f, contextlib.redirect_stdout(f):
        for name,df in [('Seed 7 sample',sample),('All selected rows',a)]:
            print(name,df.head().to_string(),df.shape,df.dtypes,sep='\n');df.info()
            print(df.isna().sum(),df.duplicated().sum(),df.describe().to_string(),df.describe(include=['object','string']).to_string(),sep='\n')
            for k in df.select_dtypes(include=['string','object']):
                print(k,df[k].nunique(),df[k].unique()[:5],df[k].value_counts(dropna=False).head(3))
            print(pd.crosstab(df.store_city,df.ordered_on.str[:4]).to_string())
    a.isna().sum().rename('missing').to_csv(R/'missing.csv')
    before=(len(a),a.sales_dollars.sum())
    a=a.merge(p,on='item_no',how='left',validate='many_to_one',indicator=True)
    assert before[0]==len(a) and abs(before[1]-a.sales_dollars.sum())<.001
    a['catalog_match']=a.pop('_merge').eq('both').astype(int)
    for k in ['store_city','county_name','category_name','vendor_name','im_desc']:
        a[k]=a[k].str.strip().str.upper().str.replace(r'\s+',' ',regex=True).replace('',np.nan).fillna('UNKNOWN')
    a['ordered_on']=pd.to_datetime(a.ordered_on)
    a['month']=a.ordered_on.dt.strftime('%Y-%m');a['year']=a.ordered_on.dt.year
    a['weekday']=a.ordered_on.dt.dayofweek
    a['mo']=a.ordered_on.dt.month
    a['unit_price']=(a.sales_dollars/a.sales_bottles).round(6)
    a['case_order']=a.sales_bottles.ge(a.pack).where(a.pack.gt(0)).astype('Int64')
    a['actual_cost']=(a.sales_bottles*a.state_bottle_cost).round(2)
    a['actual_margin']=(a.sales_dollars-a.actual_cost).round(2)
    a['reference_cost']=(a.sales_bottles*a.catalog_cost).round(2)
    a['reference_margin']=(a.sales_dollars-a.reference_cost).round(2)
    a['matched_sales']=a.sales_dollars.where(a.reference_cost.notna())
    a['tags']='city='+a.store_city.str.replace(',',' ',regex=False)+',category='+a.category_name.str.replace(',',' ',regex=False)
    a['row_id']=np.arange(1,len(a)+1)
    a.to_csv(D/'analysis.csv',index=False,date_format='%Y-%m-%d')
    a.to_parquet(D/'analysis.parquet',index=False)
    b=a[['line_id','invoice_id','ordered_on','store_no','store_city','item_no','category_name','sales_bottles','sales_dollars','tags']].copy()
    for y in [2021,2025]:
        b[b.ordered_on.dt.year==y].sample(500,random_state=7).to_csv(D/f'sheet_{y}.csv',index=False)
    b.sample(500,random_state=7).to_csv(D/'transactions_500.csv',index=False)
    stores=a.sort_values(['ordered_on','invoice_id']).drop_duplicates('store_no',keep='last')[['store_no','store_city','county_name','county_fips_code']]
    stores.to_excel(D/'stores.xlsx',index=False);pd.read_excel(D/'stores.xlsx',dtype=str).to_csv(D/'stores.csv',index=False)
    p.to_json(D/'products.json',orient='records')
    for key in ['year','month','store_city','category_name','item_no','county_fips_code']:
        g=a.groupby(key,dropna=False).agg(lines=('invoice_id','size'),units=('sales_bottles','sum'),mean_units=('sales_bottles','mean'),
            sales=('sales_dollars','sum'),case_rate=('case_order','mean'),costed_lines=('reference_cost','count'),
            matched_sales=('matched_sales','sum'),reference_cost=('reference_cost','sum'),reference_margin=('reference_margin','sum'))
        g.loc[g.costed_lines.eq(0),['matched_sales','reference_cost','reference_margin']]=np.nan
        g['rank_by_mean']=g.mean_units.rank(method='dense',ascending=False).astype(int)
        g['below_mean']=g.mean_units<a.sales_bottles.mean()
        g.round(6).to_csv(R/f'by_{key}.csv')
    full=pd.read_csv(R/'population_monthly.csv')
    full['year']=full.month.str[:4]
    annual=full.groupby('year').sum(numeric_only=True)
    annual['mean_units']=annual.bottles/annual.positive_lines
    annual['sales_usd']=annual.sales_cents/100
    annual.to_csv(R/'population_annual.csv')
    a.groupby(['store_city','category_name']).sales_bottles.agg(['size','sum','mean','min','max']).to_csv(R/'city_category.csv')
    a.pivot_table(index='store_city',columns='year',values='sales_dollars',aggfunc='sum',fill_value=0).round(2).to_csv(R/'city_year_pivot.csv')
    # Simulated comments live in a separate table. They never enter the models.
    txt=a[['line_id','invoice_id','store_city','category_name','county_fips_code']].copy()
    txt['simulated']=True
    rng=np.random.default_rng(7);txt['sim_rating']=rng.integers(1,6,len(a))
    phrases=[['Damaged carton!','Several bottles broken.'],['Delay at unloading','Packing needs work'],['Routine arrival.','As expected'],['Arrived on time','Good packaging'],['Excellent condition!','Very fast delivery']]
    txt['sim_comment']=[rng.choice(phrases[r-1]) for r in txt.sim_rating]
    txt['clean_comment']=txt.sim_comment.str.lower().str.replace('[^a-z ]','',regex=True).str.strip()
    txt['sentiment']=np.select([txt.sim_rating<=2,txt.sim_rating>=4],['negative','positive'],default='neutral')
    txt['category_mean']=txt.groupby('category_name').sim_rating.transform('mean').round(4)
    txt.to_csv(D/'simulated_text.csv',index=False)
    m=dict(rows=len(a),unique_keys=a.line_id.nunique(),invoice_ids=a.invoice_id.nunique(),cities=a.store_city.nunique(),stores=a.store_no.nunique(),
        items=a.item_no.nunique(),categories=a.category_name.nunique(),start=str(a.ordered_on.min().date()),end=str(a.ordered_on.max().date()),
        matches=int(a.catalog_match.sum()),costed=int(a.reference_cost.count()),actual_costed=int(a.actual_cost.count()),
        dollars=round(float(a.sales_dollars.sum()),2),units=int(a.sales_bottles.sum()),mean=float(a.sales_bottles.mean()),
        case_rate=float(a.case_order.mean()),case_rows=int(a.case_order.sum()),valid_case=int(a.case_order.count()),
        covered_sales=round(float(a.matched_sales.sum()),2),scenario_cost=round(float(a.reference_cost.sum()),2),
        scenario_margin=round(float(a.reference_margin.sum()),2),population_rows=int(full.rows.sum()),population_eligible=int(full.positive_lines.sum()),
        population_units=int(full.bottles.sum()),population_sales=int(full.sales_cents.sum())/100,returns=int(full.return_lines.sum()))
    print(json.dumps(m,indent=2));(R/'summary.json').write_text(json.dumps(m,indent=2))
    print(annual.to_string())
if __name__=='__main__':main()
