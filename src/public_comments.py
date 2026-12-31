"""Opt-in YouTube Data API snapshot. No account names, identifiers for authors or API keys are saved."""
import os,sys,re,datetime,html
from pathlib import Path
import pandas as pd
import requests
from textblob import TextBlob
def call(route,**params):
    r=requests.get('https://www.googleapis.com/youtube/v3/'+route,params=params,
                   headers={'X-Goog-Api-Key':os.environ['YOUTUBE_API_KEY']},timeout=30)
    if not r.ok:
        try:reason=r.json()['error']['errors'][0]['reason']
        except Exception:reason='HTTP '+str(r.status_code)
        if reason=='commentsDisabled':return {'items':[],'disabled':True}
        raise RuntimeError(f'{route} failed ({reason}). Check quota, project and input.')
    return r.json()
def snapshot(channel):
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    folder=Path('private_snapshots')/stamp;folder.mkdir(parents=True,exist_ok=False)
    ch=call('channels',part='snippet,statistics,contentDetails',id=channel)['items'][0]
    pd.DataFrame([{'channel_id':channel,'channel':ch['snippet']['title'],'utc':stamp,**ch['statistics']}]).to_csv(folder/'channel.csv',index=False)
    play=ch['contentDetails']['relatedPlaylists']['uploads']
    ids=[v['contentDetails']['videoId'] for v in call('playlistItems',part='contentDetails',playlistId=play,maxResults=50)['items']]
    videos=call('videos',part='snippet,statistics',id=','.join(ids))['items'][:20]
    if len(videos)!=20:raise ValueError('Fewer than 20 accessible videos. Select a larger relevant channel.')
    stats=[];rows=[]
    for v in videos:
        vid=v['id'];res=call('commentThreads',part='snippet',videoId=vid,textFormat='plainText',maxResults=100,order='time')
        stats.append({'utc':stamp,'id':vid,'video':v['snippet']['title'],'url':'https://youtu.be/'+vid,
          'published':v['snippet']['publishedAt'],'disabled':res.get('disabled',False),**v['statistics']})
        for comment in res['items']:
            z=comment['snippet']['topLevelComment']['snippet']
            txt=re.sub(r'(?i)https?://\S+|\S+@\S+|@\w+|(?:\+?\d[\s\-()]*){7,}','[removed]',html.unescape(z['textDisplay']))
            pol,sub=TextBlob(txt).sentiment
            rows.append(dict(video_id=vid,utc=stamp,posted=z['publishedAt'],text=txt,polarity=pol,subjectivity=sub,
             sentiment='positive' if pol>0.05 else 'negative' if pol<-.05 else 'neutral',tone='subjective' if sub>=.5 else 'objective'))
    pd.DataFrame(stats).to_csv(folder/'videos.csv',index=False)
    if not rows:raise ValueError('No public comments found. Video metadata was saved.')
    df=pd.DataFrame(rows).drop_duplicates(['video_id','posted','text']).reset_index(drop=True)
    df['comment_no']=df.index+1;df.to_csv(folder/'comments.csv',index=False)
    blind=df.sample(min(len(df),20),random_state=7)[['comment_no','text']].copy()
    blind['human_label']='';blind.to_csv(folder/'manual_review.csv',index=False)
    print(folder,len(videos),len(df),'Review private text for names before use.')
def evaluate(folder):
    df=pd.read_csv(folder/'comments.csv');human=pd.read_csv(folder/'manual_review.csv')
    if len(human)!=20 or not human.human_label.isin(['positive','neutral','negative']).all():raise ValueError('Enter 20 independent labels first.')
    comp=human.merge(df[['comment_no','sentiment']],on='comment_no',validate='one_to_one')
    assert len(comp)==20
    print(pd.crosstab(comp.human_label,comp.sentiment),comp.human_label.eq(comp.sentiment).mean())
    comp.to_csv(folder/'comparison.csv',index=False)
    from wordcloud import WordCloud
    WordCloud(width=1200,height=600,background_color='white',random_state=7).generate(' '.join(df.text.dropna())).to_file(str(folder/'terms.png'))
if __name__=='__main__':
    if len(sys.argv)>1:evaluate(Path(sys.argv[1]))
    else:snapshot(os.environ['YOUTUBE_CHANNEL_ID'])
