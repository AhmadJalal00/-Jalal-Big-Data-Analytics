"""Count rule violations, test injected defects by ID, and protect fictional contacts."""
from common import *
from pyspark.sql.window import Window
import random,secrets
s=spark_for('quality');base=sales(s).cache()
def check(df):
    c=F.col
    d=df.withColumn('multiplicity',F.count('*').over(Window.partitionBy('line_id')))
    tests={
    'missing_id':c('line_id').isNull(),'duplicate_key':c('multiplicity')>1,
    'missing_city':c('store_city').isNull()|(c('store_city')=='UNKNOWN'),
    'missing_cost':c('state_bottle_cost').isNull(),'missing_item':c('item_no').isNull(),
    'invalid_pack':c('pack')<=0,'invalid_volume':c('bottle_volume_ml')<=0,
    'invalid_quantity':c('sales_bottles')<=0,'negative_sales':c('sales_dollars')<0,
    'negative_cost':c('state_bottle_cost')<0,'stale_date':c('ordered_on')<'2021-01-01',
    'future_date':c('ordered_on')>'2025-12-31','missing_date':c('ordered_on').isNull(),
    'price_mismatch':F.abs(c('sales_dollars')-c('state_bottle_retail')*c('sales_bottles'))>0.011,
    'case_mismatch':c('case_order')!=(c('sales_bottles')>=c('pack')).cast('int'),
    'wrong_year':F.year('ordered_on')!=c('year')}
    z=d.select('row_id',*[F.coalesce(v.cast('int'),F.lit(0)).alias(k) for k,v in tests.items()]).cache()
    sums=z.agg(*[F.sum(k).alias(k) for k in tests]).first().asDict()
    return z,sums
original,counts=check(base)
ok=original.filter(' + '.join(counts)+'=0').select('row_id').orderBy('row_id').collect()
changes=[('missing_id','line_id',None),('missing_city','store_city',None),('missing_cost','state_bottle_cost',None),
 ('missing_item','item_no',None),('invalid_pack','pack',0),('invalid_volume','bottle_volume_ml',-1),
 ('invalid_quantity','sales_bottles',0),('negative_sales','sales_dollars',-1),('negative_cost','state_bottle_cost',-5),
 ('stale_date','ordered_on','2018-10-01'),('future_date','ordered_on','2028-04-01'),('missing_date','ordered_on',None),
 ('price_mismatch','state_bottle_retail',99999),('case_mismatch','case_order',9),('wrong_year','year',2016)]
ids=random.Random(7).sample([r[0] for r in ok],len(changes)+1)
dirty=base;expected={}
for i,(rule,col,value) in zip(ids,changes):
    dirty=dirty.withColumn(col,F.when(F.col('row_id')==i,F.lit(value).cast(base.schema[col].dataType)).otherwise(F.col(col)))
    expected[rule]=i
expected['duplicate_key']=ids[-1]
dirty=dirty.union(base.filter(F.col('row_id')==ids[-1]))
observed,new=check(dirty)
evidence={r['row_id']:r.asDict() for r in observed.filter(F.col('row_id').isin(ids)).collect()}
found={k:evidence[i][k]==1 for k,i in expected.items()}
dump('quality.json',dict(baseline=counts,after_injection=new,seed=7,targets=expected,detected=found))
assert all(found.values())
salt=secrets.token_hex(32)
dummy=base.select('row_id','sales_bottles').withColumn('dummy_email',F.concat(F.lit('example'),F.col('row_id'),F.lit('@example.invalid')))
protected=(dummy.withColumn('masked',F.regexp_replace('dummy_email',r'(?<=^.).+(?=@)','***'))
    .withColumn('pseudonym',F.sha2(F.concat(F.lit(salt),F.col('dummy_email')),256))
    .withColumn('size_band',F.when(F.col('sales_bottles')<=5,'1-5').when(F.col('sales_bottles')<=12,'6-12').otherwise('13+')))
protected.show(5,False)
protected.select('masked','pseudonym','size_band').write.mode('overwrite').parquet(ROOT+'/private/masked')
s.stop()
