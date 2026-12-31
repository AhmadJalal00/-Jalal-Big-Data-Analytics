"""Start one local Gradio classifier at a time. No inputs leave localhost."""
import argparse,logging,traceback,math
from common import *
parser=argparse.ArgumentParser()
parser.add_argument('model',choices=['logistic','forest'])
parser.add_argument('--test',action='store_true')
args=parser.parse_args()
s=spark_for('local-'+args.model)
model=PipelineModel.load(ROOT+'/models/'+args.model)
labels=model.stages[0].labelsArray
cities=sorted(x for x in labels[0] if x!='UNKNOWN')
categories=sorted(labels[1])
logging.basicConfig(filename='local_inputs.log',level=logging.INFO,format='%(asctime)s %(message)s')
def predict(city,category,pack,volume,month,weekday):
    try:
        if city not in cities or category not in categories:raise ValueError('Select a known city and category.')
        values=[float(x) for x in (pack,volume,month,weekday)]
        if any(not math.isfinite(v) or not v.is_integer() or not lo<=v<=hi for v,(lo,hi) in zip(values,[(1,60),(20,5250),(1,12),(0,6)])):
            raise ValueError('Enter whole numbers within the displayed ranges.')
        row=(city,category,int(pack),float(volume),int(month),int(weekday))
        logging.info('model=%s input=%r',args.model,row)
        result=model.transform(s.createDataFrame([row],cats+nums)).first()
        return ('At least one case' if result.prediction else 'Below one case')+f' | Case probability {result.probability[1]:.1%}'
    except (ValueError,TypeError) as exc:
        logging.info('Rejected invalid entry')
        return 'Invalid input. '+str(exc)
    except Exception:
        logging.error(traceback.format_exc())
        return 'Prediction failed. See the private local log.'
if args.test:
    ok=predict(cities[0],categories[0],12,750,6,1)
    bad=predict(cities[0],categories[0],0,750,6,1)
    print(args.model,ok,bad);assert 'probability' in ok and bad.startswith('Invalid')
    s.stop()
else:
    import gradio as gr
    demo=gr.Interface(fn=predict,inputs=[gr.Dropdown(cities,label='City'),gr.Dropdown(categories,label='Category'),
        gr.Number(value=12,label='Bottles per case (1–60)'),gr.Number(value=750,label='Volume in mL (20–5250)'),
        gr.Number(value=6,label='Month (1–12)'),gr.Number(value=0,label='Weekday (Monday 0 to Sunday 6)')],
        outputs=gr.Textbox(label='Estimate'),title='Iowa order size · '+args.model,
        description='Experimental classification of a single product line. Inputs are logged locally. Do not enter personal data.')
    demo.launch(server_name='127.0.0.1',server_port=7860 if args.model=='forest' else 7861,share=False)
