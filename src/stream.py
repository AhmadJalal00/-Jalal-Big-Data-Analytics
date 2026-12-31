"""Replay dated CSVs via actual HDFS. Choose a new RUN_ID for a new experiment."""
from common import *
import time,datetime,subprocess,re
s=spark_for('replay')
run=os.getenv('RUN_ID',str(int(time.time())))
assert re.fullmatch('[A-Za-z0-9_-]+',run)
root=ROOT+'/streams/'+run
inbox=root+'/incoming';sink=root+'/closed';check=root+'/state'
def h(*args):subprocess.run(['hdfs','dfs',*args],check=True)
h('-mkdir','-p',inbox)
batch=sales(s).select('line_id','ordered_on','item_no','sales_bottles',*cats,*nums).orderBy('ordered_on','line_id').toPandas()
import numpy as np
folder=Path('/tmp')/('iowa_'+run);folder.mkdir(exist_ok=False)
files=[]
for i,ind in enumerate(np.array_split(np.arange(len(batch)),20)):
    path=folder/f'part-{i:02}.csv'
    batch.iloc[ind].to_csv(path,index=False)
    files.append(path)
J=s._jvm.org.apache.hadoop.fs
fs=J.FileSystem.get(s._jsc.hadoopConfiguration())
def send(f):
    staged=J.Path(root+'/'+f.name)
    fs.copyFromLocalFile(False,False,J.Path(str(f)),staged)
    assert fs.rename(staged,J.Path(inbox+'/'+f.name))
    print('Published',f.name,flush=True)
schema='line_id STRING, ordered_on DATE, item_no STRING, sales_bottles INT, store_city STRING, category_name STRING, pack INT, bottle_volume_ml DOUBLE, mo INT, weekday INT'
stream=(s.readStream.schema(schema).option('header',True).option('escape','"').option('maxFilesPerTrigger',2)
    .csv(inbox).withColumn('event_time',F.col('ordered_on').cast('timestamp')))
stream.printSchema()
def aggregate(d):
    return d.withWatermark('event_time','7 days').groupBy(F.window('event_time','30 days'),'store_city').agg(F.sum('sales_bottles').alias('bottles'))
def console(d,mode,key):
    q=(d.writeStream.outputMode(mode).format('console').option('truncate',False).option('numRows',4)
       .option('checkpointLocation',check+'/'+key).trigger(availableNow=True).start())
    q.awaitTermination()
def persist():
    q=(aggregate(stream).writeStream.outputMode('append').format('parquet').option('path',sink)
       .option('checkpointLocation',check+'/parquet').trigger(availableNow=True).start())
    q.awaitTermination()
    print('Watermark',q.lastProgress.get('eventTime','no new events') if q.lastProgress else 'no new events')
def counts():
    d=s.read.parquet(sink)
    return [d.count(),d.select('window','store_city').distinct().count(),d.agg(F.sum('bottles')).first()[0]]
for f in files[:2]:send(f)
console(stream,'append','arrivals')
console(aggregate(stream),'update','updates')
for f in files[2:4]:send(f)
console(aggregate(stream),'append','appends')
persist();before=counts()
persist();after=counts()
assert before==after and before[0]==before[1]
send(files[4])
lookup=s.read.option('header',True).csv(ROOT+'/input/products.csv').select('item_no','catalog_variants')
model=PipelineModel.load(ROOT+'/models/linear')
enriched=stream.filter('pack>0 and bottle_volume_ml>0').join(F.broadcast(lookup),'item_no','left')
predicted=model.transform(enriched).select('line_id','ordered_on','item_no','catalog_variants','sales_bottles','prediction')
# Restrict displayed predictions to the newly sent file using its time-ordered line keys.
keys=batch.iloc[np.array_split(np.arange(len(batch)),20)[4]].line_id.tolist()
console(predicted.filter(F.col('line_id').isin(keys[:10])),'append','predictions')
for f in files[5:]:send(f)
persist();final=counts()
actual=s.read.parquet(sink)
expected=(s.read.schema(schema).option('header',True).option('escape','"').csv(inbox)
    .groupBy(F.window(F.col('ordered_on').cast('timestamp'),'30 days'),'store_city').agg(F.sum('sales_bottles').alias('bottles')))
assert final[0]==final[1] and actual.exceptAll(expected).count()==0
dump('stream.json',dict(run=run,files=len(files),rows=len(batch),before_restart=before,after_restart=after,final=final,
      all_windows=expected.count(),unfinalized=expected.count()-final[0],columns=['rows','distinct_window_city','units']))
h('-ls',inbox);s.stop()
