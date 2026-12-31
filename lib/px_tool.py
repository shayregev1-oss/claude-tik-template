"""Maintain prices.json for the app 'גרפים' tab.
python3 -I px_tool.py close <key> <YYYY-MM-DD> <price>         # add/replace a daily close
python3 -I px_tool.py intraday <key> <fromISO> <toISO> <p1,p2,...> [daily]
python3 -I px_tool.py add <key> <label> <SYM> <firstBuy> <weekly_tool_result_file> <daily_csv_file>
   weekly file = Alpha Vantage TIME_SERIES_WEEKLY_ADJUSTED saved tool-result (json {result: csv});
   daily csv = 'date close' pairs (whitespace separated) from TIME_SERIES_DAILY compact
python3 -I px_tool.py stamp <YYYY-MM-DD>                       # set 'updated'
Then: cp prices.json <scratchpad>/prices.json and publish_files it as 'prices.json' to the app.
"""
import json,sys,csv,io,datetime as dt
F='/mnt/project-files/app-data/prices.json'
d=json.load(open(F)); A=d['assets']; c=sys.argv[1]
if c=='close':
    k,day,p=sys.argv[2],sys.argv[3],float(sys.argv[4]); s=A[k]['daily']
    s[:]=[x for x in s if x[0]!=day]+[[day,p]]; s.sort()
elif c=='intraday':
    k=sys.argv[2]; A[k]['intraday']={'from':sys.argv[3],'to':sys.argv[4],'p':[float(x) for x in sys.argv[5].split(',')]}
    if len(sys.argv)>6: A[k]['intraday']['daily']=True
elif c=='add':
    k,label,sym,fb,wf,df=sys.argv[2:8]
    cut=(dt.date.today()-dt.timedelta(days=3*365+10)).isoformat()
    r=json.load(open(wf)); s=(r.get('result') or r.get('sample_data')).replace('\r','')
    wk=sorted([[x['timestamp'],float(x['adjusted close'])] for x in csv.DictReader(io.StringIO(s)) if x['timestamp']>=cut])
    t=open(df).read().split(); dl=sorted([[t[i],float(t[i+1])] for i in range(0,len(t),2)])
    A[k]={'label':label,'sym':sym,'cur':'$','firstBuy':fb,'daily':[x for x in wk if x[0]<dl[0][0]]+dl}
    A[k]['intraday']={'from':dl[-2][0],'to':dl[-1][0],'p':[dl[-2][1],dl[-1][1]],'daily':True}
elif c=='stamp':
    d['updated']=sys.argv[2]
json.dump(d,open(F,'w'),ensure_ascii=False,separators=(',',':'))
print('ok',{k:(len(v['daily']),v['daily'][-1]) for k,v in A.items()})
