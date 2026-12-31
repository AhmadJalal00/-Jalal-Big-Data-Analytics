"""Five-fold training-only selection, reload checks, error slices and feature ablation."""
from common import *
from pyspark.ml.regression import LinearRegression
from pyspark.ml.classification import LogisticRegression,RandomForestClassifier
from pyspark.ml.evaluation import RegressionEvaluator,MulticlassClassificationEvaluator
from pyspark.ml.tuning import ParamGridBuilder,CrossValidator
from collections import defaultdict
s=spark_for('models')
full=sales(s)
print('Missing features and outcomes')
full.select([F.sum(F.col(k).isNull().cast('int')).alias(k) for k in cats+nums+['sales_bottles','case_order']]).show()
print('Duplicate line keys',full.count()-full.select('line_id').distinct().count())
valid=(full.dropDuplicates(['line_id']).select('line_id',*cats,*nums,'sales_bottles','case_order')
       .dropna().filter('pack>0 and sales_bottles>0 and bottle_volume_ml>0')
       .withColumn('case_order',F.col('case_order').cast('double')).orderBy('line_id').cache())
n=valid.count()
train0,test=valid.randomSplit([0.8,0.2],seed=7);train0.cache();test.cache()
# Learn an extreme tail cutoff from training data only. Evaluate on all valid test orders.
cap=train0.approxQuantile('sales_bottles',[0.995],0.0)[0]
train=train0.filter(F.col('sales_bottles')<=cap).cache()
out={'source':full.count(),'valid':n,'train_before':train0.count(),'cap':cap,'train':train.count(),'test':test.count(),
     'features':cats+nums,'split_seed':7,'f1':'support-weighted','test_case_rate':test.agg(F.avg('case_order')).first()[0]}
assert out['test']+out['train_before']==n
print(out,flush=True)
def metrics(z,reg):
    z=z.cache()
    if reg:
        a={k:RegressionEvaluator(labelCol='sales_bottles',metricName=k).evaluate(z) for k in ['rmse','mae','r2']}
    else:
        a={k:MulticlassClassificationEvaluator(labelCol='case_order',metricName=k).evaluate(z) for k in ['accuracy','f1']}
        cm=z.groupBy('case_order','prediction').count().collect()
        a['confusion']={str(int(r[0]))+str(int(r[1])):r[2] for r in cm}
    z.unpersist();return a
def pipe(est,block=()):return Pipeline(stages=features(block)+[est])
def lr():return LinearRegression(labelCol='sales_bottles',maxIter=45,solver='l-bfgs',standardization=False)
def forest():return RandomForestClassifier(labelCol='case_order',numTrees=100,maxDepth=5,seed=7,maxBins=64)
def logistic():return LogisticRegression(labelCol='case_order',maxIter=50,regParam=0.01,standardization=False)
def grouped(pred,key,reg):
    if reg:
        g=pred.groupBy('store_city').agg(F.count('*').alias('n'),F.avg(F.abs(F.col('sales_bottles')-F.col('prediction'))).alias('mae'))
    else:
        g=pred.groupBy('store_city').agg(F.count('*').alias('n'),F.sum('case_order').alias('positives'),
            F.sum(((F.col('case_order')==1)&(F.col('prediction')==0)).cast('int')).alias('fn'),
            F.avg((F.col('case_order')!=F.col('prediction')).cast('double')).alias('error_rate')).withColumn('fn_rate',F.col('fn')/F.col('positives'))
    g.orderBy(F.desc('n')).toPandas().to_csv(R/(key+'_by_city.csv'),index=False)
avg=train.agg(F.avg('sales_bottles')).first()[0]
out['constant']=metrics(test.withColumn('prediction',F.lit(avg)),True)
out['linear_before']=metrics(pipe(lr()).fit(train).transform(test),True)
dump('training_progress.json',out)
est=lr();definition=pipe(est)
definition.write().overwrite().save(ROOT+'/models/pipeline')
grid=ParamGridBuilder().addGrid(est.regParam,[0.05,0.5]).addGrid(est.elasticNetParam,[0.25,0.75]).build()
cv=CrossValidator(estimator=definition,estimatorParamMaps=grid,evaluator=RegressionEvaluator(labelCol='sales_bottles',metricName='rmse'),
    numFolds=5,seed=7,parallelism=1).fit(train)
best=cv.bestModel;coef=best.stages[-1]
out['validation']=[dict(reg=m[est.regParam],elastic=m[est.elasticNetParam],rmse=v) for m,v in zip(grid,cv.avgMetrics)]
out['best']={'reg':coef.getRegParam(),'elastic':coef.getElasticNetParam()}
new=s.createDataFrame([('DES MOINES','CANADIAN WHISKIES',12,750.,10,2)],cats+nums)
for name,method in [('linear',best),('logistic',logistic),('forest',forest)]:
    reg=name=='linear'
    model=method if reg else pipe(method()).fit(train)
    path=ROOT+'/models/'+name
    model.write().overwrite().save(path)
    check=PipelineModel.load(path)
    pred=check.transform(test).cache()
    v=float(check.transform(new).first().prediction)
    assert abs(v-model.transform(new).first().prediction)<1e-7
    out[name]={'train':metrics(check.transform(train),reg),'test':metrics(pred.select('line_id','prediction','sales_bottles','case_order'),reg),'new':v}
    grouped(pred,name,reg)
    pred.select('line_id','store_city','sales_bottles','case_order','prediction').orderBy('line_id').toPandas().to_csv(R/(name+'_predictions.csv'),index=False)
    if name=='forest':
        attrs=pred.schema['unscaled'].metadata['ml_attr']['attrs']
        labels={x['idx']:x['name'] for group in attrs.values() for x in group}
        imp=defaultdict(float)
        for i,value in enumerate(check.stages[-1].featureImportances.toArray()):
            label=labels[i];base=next((k for k in cats if label.startswith(k+'_vec_')),label)
            imp[base]+=float(value)
        out['importance']=dict(sorted(imp.items(),key=lambda p:-p[1]))
    pred.unpersist();dump('models.json',out)
blocked=list(out['importance'])[:3];out['removed']=blocked
for name,est in [('forest',forest()),('logistic',logistic()),('linear',lr().setRegParam(out['best']['reg']).setElasticNetParam(out['best']['elastic']))]:
    out[name]['reduced']=metrics(pipe(est,blocked).fit(train).transform(test),name=='linear')
dump('models.json',out)
s.stop()
