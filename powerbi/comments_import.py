"""Power BI Desktop Python source. Point BDA_SNAPSHOT at one reviewed snapshot directory."""
import os
from pathlib import Path
import pandas as pd
folder=Path(os.environ['BDA_SNAPSHOT'])
videos=pd.read_csv(folder/'videos.csv')
comments=pd.read_csv(folder/'comments.csv')
dataset=comments.merge(videos[['id','video','url']],left_on='video_id',right_on='id',how='left',validate='many_to_one')
dataset['posted']=pd.to_datetime(dataset.posted,utc=True).dt.tz_localize(None)
dataset=dataset.drop(columns=['text'])
