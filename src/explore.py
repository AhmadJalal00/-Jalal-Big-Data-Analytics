"""Reproduce Parts 1 and 2 on HDFS. Console output includes the SQL and displayed results."""
from common import *
from pyspark.sql.window import Window
import time,json,pandas as pd
s=spark_for('explore')
s.range(5).write.mode('overwrite').parquet(ROOT+'/five');assert s.read.parquet(ROOT+'/five').count()==5
d=sales(s).cache();c=F.col
print('Count, columns',d.count(),d.columns);d.printSchema()
s.createDataFrame([(r.line_id,r.sales_bottles) for r in d.take(3)],['line_id','bottles']).show()
s.createDataFrame([{'city':r.store_city,'cases':r.case_order} for r in d.take(3)]).show()
for h,i in [(False,False),(True,False),(True,True)]:
    print('header, inferSchema',h,i)
    x=s.read.csv(ROOT+'/input/orders.csv',header=h,inferSchema=i,escape='"');x.printSchema();x.show(2,False)
a=d.select('line_id','store_city','pack','sales_bottles','sales_dollars','category_name','ordered_on','state_bottle_cost','year')
a.show();a.show(2,False);a.show(1,vertical=True);print(a.take(2),a.tail(2))
a.describe('sales_bottles','sales_dollars').show();a.select('store_city').distinct().orderBy('store_city').show()
def cases(n):
    return a.withColumn('source',F.lit('Iowa')).withColumn('cases',c('sales_bottles')/c('pack')).withColumn('large',c('cases')>=n)
cases(1).show(4);cases(2).drop('source').show(4)
filters={'greater':'sales_bottles>12','equal':'pack=12','unequal':'pack<>12','like':"store_city LIKE 'D%'",
    'not_like':"store_city NOT LIKE 'D%'",'isin':"store_city IN ('AMES','IOWA CITY')",'between':'sales_bottles BETWEEN 6 AND 12',
    'missing':'state_bottle_cost IS NULL','known':'state_bottle_cost IS NOT NULL',
    'both':'pack=12 AND sales_bottles>=12','either':'pack=6 OR sales_bottles>=24'}
print(filters);a.agg(*[F.sum(F.expr(v).cast('int')).alias(k) for k,v in filters.items()]).show(truncate=False)
for keys in [['store_city'],['category_name'],['store_city','category_name'],['month'],['item_no']]:
    d.groupBy(*keys).agg(F.count('*').alias('n'),F.sum('sales_bottles').alias('units'),F.sum('sales_dollars').alias('revenue'),
    F.avg('sales_bottles'),F.max('sales_bottles'),F.min('sales_bottles'),F.countDistinct('item_no')).orderBy(F.desc('revenue')).show(8,False)
for frame in [a,a.na.drop(subset=['state_bottle_cost']),a.fillna({'state_bottle_cost':-1}),
              a.withColumn('cost_missing',c('state_bottle_cost').isNull()).withColumn('cost_display',F.coalesce(c('state_bottle_cost').cast('string'),F.lit('N/A')))]:
    print('Rows',frame.count());frame.show(2)
clean=(d.dropDuplicates(['line_id']).withColumn('city',F.upper(F.trim(c('store_city'))))
       .withColumn('label',F.concat_ws(' / ','city','item_no')).withColumn('root_units',F.sqrt('sales_bottles'))
       .withColumn('date_a',F.to_date(c('ordered_on').cast('string'),'yyyy-MM-dd'))
       .withColumn('date_b',F.from_unixtime(F.unix_timestamp(c('ordered_on').cast('string'),'yyyy-MM-dd'),'yyyy-MM-dd')))
clean.select('label','root_units','date_a','date_b').show(4)
tot=clean.groupBy('city').agg(F.sum('sales_bottles').alias('n')).toPandas().set_index('city').n.to_dict()
assert tot==pd.read_csv('data/analysis.csv').groupby('store_city').sales_bottles.sum().to_dict()
print('Pandas and Spark agree on all city quantities.')
mix=(a.withColumn('type_place',F.concat_ws('**','category_name','store_city')).withColumn('parts',F.split('type_place',r'\*\*'))
    .withColumn('dummy_mail',F.concat(F.lit('fake-'),c('year'),F.lit('@example.invalid'))).withColumn('split_mail',F.split('dummy_mail','-')))
mix.select('type_place','parts','dummy_mail','split_mail').show(3,False)
pivot=d.groupBy('store_city').pivot('year').sum('sales_bottles')
pivot.show(6);d.groupBy('store_city').pivot('year',[2021,2025]).count().fillna(0).show(6)
d.groupBy('store_city').pivot('year',[2021,2025]).agg(F.sum('sales_bottles'),F.avg('sales_dollars')).show(6)
filled=pivot.fillna(0);total=sum(c(str(y)) for y in range(2021,2026))
filled.select('store_city',*[(100*c(str(y))/total).alias(str(y)) for y in range(2021,2026)]).show(6)
d.crosstab('store_city','year').show(6);d.crosstab('category_name','case_order').show(6)
initial=F.udf(lambda x:x.strip()[:1] if x and x.strip() else None,T.StringType())
tag=F.udf(lambda x:'case' if x==1 else 'loose' if x==0 else None,T.StringType())
band=F.udf(lambda n:None if n is None else 'small' if n<=6 else 'medium' if n<=12 else 'large',T.StringType())
bounds=d.agg(F.min('sales_bottles'),F.max('sales_bottles')).first();lo,hi=bounds
norm=F.udf(lambda n:None if n is None or hi==lo else float((n-lo)/(hi-lo)),T.DoubleType())
d.select(initial('store_city'),tag('case_order'),band('sales_bottles'),norm('sales_bottles')).show(5)
for expr in [initial('store_city'),F.substring(F.trim('store_city'),1,1)]:
    start=time.perf_counter();q=d.select(expr.alias('letter')).groupBy('letter').count();q.explain();q.collect();print('seconds',time.perf_counter()-start)
d.createOrReplaceTempView('orders')
queries=["SELECT store_city, SUM(sales_dollars) AS usd FROM orders WHERE sales_bottles>0 GROUP BY store_city HAVING COUNT(*)>=100 ORDER BY usd DESC",
    "SELECT line_id, CASE WHEN sales_bottles>=pack THEN 'case' ELSE 'loose' END AS size FROM orders WHERE sales_bottles > (SELECT AVG(sales_bottles) FROM orders)",
    "SELECT * FROM (SELECT year,store_city,sales_bottles FROM orders) PIVOT (SUM(sales_bottles) FOR year IN (2021,2022,2023,2024,2025))"]
for sql in queries:print(sql);s.sql(sql).show(8,False)
w=Window.partitionBy('store_city').orderBy('ordered_on','line_id');g=Window.orderBy('ordered_on','line_id')
rank=Window.orderBy(c('sales_bottles').desc());part=Window.partitionBy('store_city').orderBy(c('sales_bottles').desc())
a.select('line_id','store_city','ordered_on','sales_bottles',F.rank().over(rank).alias('overall_rank'),
 F.rank().over(part).alias('city_rank'),F.dense_rank().over(part).alias('dense'),F.row_number().over(w).alias('seq'),
 F.sum('sales_bottles').over(w).alias('city_cum'),F.sum('sales_bottles').over(g).alias('global_cum'),
 F.lag('sales_bottles').over(w).alias('previous'),F.lead('sales_bottles').over(w).alias('next')).show(12,False)
p=s.read.csv(ROOT+'/input/products.csv',header=True);p.createOrReplaceTempView('catalog')
stats={}
for kind in ['inner','left','right','full','left_anti']:
    sql='SELECT * FROM orders '+kind.replace('_',' ')+' JOIN catalog USING (item_no)'
    print(sql);j=d.join(p,'item_no',kind);j.select('item_no','line_id').show(3)
    q=s.sql(sql);q.select('item_no','line_id').show(3);stats[kind]=j.count();assert stats[kind]==q.count()
p.join(d,'item_no','left_anti').show(5)
dump('joins.json',stats)
for fmt in ['csv','parquet']:
    d.coalesce(2).write.mode('overwrite').format(fmt).option('header',True).save(ROOT+'/formats/'+fmt)
s.stop()
