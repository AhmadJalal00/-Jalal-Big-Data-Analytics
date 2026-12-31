import os,json
from pathlib import Path
from pyspark.sql import SparkSession, functions as F, types as T
from pyspark.ml import Pipeline,PipelineModel
from pyspark.ml.feature import StringIndexer,OneHotEncoder,VectorAssembler,StandardScaler
ROOT=os.getenv("IOWA_FS","hdfs://127.0.0.1:9000/user/analyst/iowa")
R=Path("results");R.mkdir(exist_ok=True)
def spark_for(task):
    s=(SparkSession.builder.appName('Iowa-'+task).master(os.getenv('SPARK_MASTER','local[3]'))
       .config('spark.sql.shuffle.partitions','4').config('spark.sql.session.timeZone','UTC')
       .config('spark.driver.memory','2400m').config('spark.sql.adaptive.enabled','false')
       .config('spark.ui.enabled','true').config('spark.driver.maxResultSize','512m')
       .config('spark.sql.csv.parser.columnPruning.enabled','false').getOrCreate())
    s.sparkContext.setLogLevel("ERROR")
    print("Spark",s.version,s.sparkContext.applicationId,s.sparkContext._jsc.sc().startTime(),s.sparkContext.uiWebUrl,flush=True)
    return s
def sales(s):
    schema=T.StructType([T.StructField(k,T.StringType()) for k in open('data/analysis.csv').readline().strip().split(',')])
    df=s.read.option('header',True).option('escape','"').schema(schema).csv(ROOT+'/input/analysis.csv')
    for k in 'pack sales_bottles case_order catalog_match weekday mo year row_id'.split():
        df=df.withColumn(k,F.col(k).cast('int'))
    for k in 'sales_dollars unit_price state_bottle_cost state_bottle_retail bottle_volume_ml reference_cost reference_margin'.split():
        df=df.withColumn(k,F.col(k).cast('double'))
    return df.withColumn('ordered_on',F.to_date('ordered_on'))
cats=['store_city','category_name']
nums=['pack','bottle_volume_ml','mo','weekday']
def features(block=()):
    c=[x for x in cats if x not in block];n=[x for x in nums if x not in block]
    stages=[]
    if c:
        ix=[k+'_index' for k in c];encoded=[k+'_vec' for k in c]
        stages=[StringIndexer(inputCols=c,outputCols=ix,handleInvalid='keep'),
                OneHotEncoder(inputCols=ix,outputCols=encoded,dropLast=True,handleInvalid='keep')]
    else:encoded=[]
    return stages+[VectorAssembler(inputCols=encoded+n,outputCol='unscaled'),StandardScaler(inputCol='unscaled',outputCol='features',withMean=False,withStd=True)]
def dump(name,obj):
    (R/name).write_text(json.dumps(obj,indent=2,allow_nan=False,default=str));print(name,obj,flush=True)
