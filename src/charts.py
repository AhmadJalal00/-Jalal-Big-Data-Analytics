from pathlib import Path
import json
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import seaborn as sns
import plotly.express as px
from plotly.offline import get_plotlyjs
R=Path('results');C=Path('figures');C.mkdir(exist_ok=True)
a=pd.read_parquet('data/analysis.parquet');t=pd.read_csv('data/simulated_text.csv',dtype={'county_fips_code':str})
pop=pd.read_csv(R/'population_monthly.csv')
model=json.loads((R/'models.json').read_text())
navy='#143449';teal='#06796e';orange='#c86730';blue='#3975a3'
sns.set_theme(style='whitegrid',font_scale=1.05,rc={'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#d5e3e5','text.color':navy,'axes.labelcolor':navy,'grid.color':'#e2eaeb'})
def save(name):
    plt.tight_layout(pad=.6);plt.savefig(C/(name+'.png'),bbox_inches='tight',dpi=175,facecolor='white');plt.close()
fig,ax=plt.subplots(figsize=(10,3.7))
ax.plot(pd.to_datetime(pop.month),pop.bottles/1e3,color=teal,linewidth=2)
ax.set_ylabel('Bottles (thousands)');ax.set_xlabel('Order month');ax.grid(axis='x',visible=False)
save('monthly_bottles')
annual=pd.read_csv(R/'population_annual.csv')
fig,ax=plt.subplots(figsize=(9,3.6))
for k,color,label in [('positive_lines',blue,'Order lines'),('bottles',teal,'Bottles'),('sales_usd',orange,'Sales in USD')]:
    v=100*annual[k]/annual[k].iloc[0]
    ax.plot(annual.year,v,color=color,lw=2.8,label=label,marker='o')
    ax.text(2025.1,v.iloc[-1],f'{v.iloc[-1]-100:.1f}%',va='center',color=color,fontweight='bold')
ax.set_xticks(annual.year);ax.set_xlim(2020.85,2025.72);ax.set_ylim(78,105)
ax.legend(ncol=3,loc='upper right',frameon=False);ax.set_ylabel('Index, 2021 = 100');ax.grid(axis='x',visible=False)
save('trend_index')
fig,ax=plt.subplots(figsize=(8.5,3.4))
imp=pd.Series(model['importance']).sort_values()
ax.barh([x.replace('_',' ').replace('mo','month').title() for x in imp.index],imp.values,color=teal)
ax.xaxis.set_major_formatter(mt.PercentFormatter(1));ax.set_xlabel('Share of forest importance');ax.grid(axis='y',visible=False)
save('importance')
fig,ax=plt.subplots(figsize=(8.6,3.6))
city=pd.read_csv(R/'logistic_by_city.csv').head(8).sort_values('fn_rate')
ax.barh(city.store_city.str.title(),city.fn_rate,color=blue)
for i,row in enumerate(city.itertuples()):ax.text(row.fn_rate+.012,i,f'{row.fn}/{int(row.positives)}',va='center',fontsize=10)
ax.set_xlim(0,.72);ax.xaxis.set_major_formatter(mt.PercentFormatter(1));ax.grid(axis='y',visible=False);ax.set_xlabel('Share of actual case orders missed')
save('city_errors')
fig,ax=plt.subplots(figsize=(9.4,3.5))
top=a.groupby('category_name').sales_bottles.sum().nlargest(7).sort_values()
ax.barh(top.index.str.title(),top,color=teal);ax.grid(axis='y',visible=False);ax.set_xlabel('Bottles in sampled lines')
ax.xaxis.set_major_formatter(mt.StrMethodFormatter('{x:,.0f}'))
save('categories')
fig,ax=plt.subplots(figsize=(8.8,3.3))
sns.countplot(data=t,x='sentiment',order=['negative','neutral','positive'],color=teal,ax=ax)
ax.set(xlabel='Rule based on simulated rating',ylabel='Simulated comments');save('simulated_sentiment')
fig,ax=plt.subplots(figsize=(9.7,3.7))
top=t.category_name.value_counts().head(6)
sns.countplot(data=t[t.category_name.isin(top.index)],y='category_name',order=list(top.index),hue='sentiment',palette={'negative':orange,'neutral':blue,'positive':teal},ax=ax)
ax.set(xlabel='Simulated comments',ylabel='');ax.legend(title='',loc='lower right');save('simulated_groups')
(C/'plotly.min.js').write_text(get_plotlyjs(),encoding='utf8')
def html(fig,name):
    fig.write_html(C/(name+'.html'),include_plotlyjs='directory',full_html=True)
counts=t.sentiment.value_counts().rename_axis('Label').reset_index(name='Rows')
html(px.pie(counts,names='Label',values='Rows',title='Simulated ratings only · no customer feedback',color_discrete_sequence=[teal,blue,orange]),'simulated_pie')
byplace=t.groupby(['store_city','sentiment']).size().reset_index(name='comments')
html(px.bar(byplace[byplace.store_city.isin(t.store_city.value_counts().head(10).index)],x='store_city',y='comments',color='sentiment',title='Ten most frequent cities · simulated sentiment',color_discrete_sequence=[orange,blue,teal]),'simulated_cities')
geo=json.loads(Path('data/iowa_counties.geojson').read_text())
county=t.groupby('county_fips_code').agg(sim_rating=('sim_rating','mean'),lines=('line_id','size')).reset_index()
assert set(county.county_fips_code)<=set(g['id'] for g in geo['features'])
fig=px.choropleth(county,geojson=geo,locations='county_fips_code',color='sim_rating',hover_data=['lines'],range_color=(1,5),color_continuous_scale='Teal',
    title='Simulated mean rating by Iowa county · blank counties have no mapped observations')
fig.update_geos(fitbounds='locations',visible=False);html(fig,'simulated_county_map')
# A seasonal naive forecast carries the same month forward. Backtest on 2025 before projecting 2026.
pop['usd']=pop.sales_cents/100
forecast=pop[['month','usd']].copy();forecast['prior_year']=forecast.usd.shift(12)
cut=forecast.tail(12)
out=pd.DataFrame({'month':pd.date_range('2026-01-01',periods=12,freq='MS').strftime('%Y-%m'),'seasonal_naive_usd':cut.usd.values})
out.to_csv(R/'seasonal_forecast.csv',index=False)
z=pd.read_csv(R/'linear_predictions.csv');e=(z.sales_bottles-z.prediction).abs()
info=dict(test_median_abs=float(e.median()),largest_sse_share=float((e**2).max()/(e**2).sum()),
    largest_id=z.loc[e.idxmax(),'line_id'],forecast_mae_usd=float((cut.usd-cut.prior_year).abs().mean()),
    mapped=int(county.lines.sum()),sim_labels=t.sentiment.value_counts().to_dict(),
    profile_missing=t.isna().sum().to_dict(),exact_duplicates=int(t.duplicated().sum()),repeated_phrases=int(t.sim_comment.duplicated().sum()))
(R/'diagnostics.json').write_text(json.dumps(info,indent=2));print(info)
