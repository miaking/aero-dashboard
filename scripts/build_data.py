# Aero dashboard data builder. Usage: python3 -I builder.py <tracker_repo_dir> <dromos.json> <out data.json>
import json,subprocess,sys,datetime as dt
repo,dromf,outf=sys.argv[1:4]
ts=lambda s:int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
F='docs/data/top-allocators.json'
log=subprocess.check_output(['git','-C',repo,'log','--reverse','--format=%H %ct','--',F]).decode().split('\n')
snaps=[];commits=[]
for line in log:
    if not line: continue
    h,ct=line.split()
    try: d=json.loads(subprocess.check_output(['git','-C',repo,'show',f'{h}:{F}']))
    except Exception: continue
    snaps.append(d);commits.append(int(ct))
v3=json.load(open(f'{repo}/docs/data/v3.json'))
hist=json.load(open(f'{repo}/docs/data/v3-history.json'))
drom=json.load(open(dromf))
pools=[];gidx={}
for x in v3['gauges']:
    k=x['gauge'].lower();gidx[k]=len(pools)
    pools.append([x['chain'],k,x['pool'].lower(),x['symbol0'],x['symbol1'],x['kind'],round(x['weight'],1),round(x['feesUsdPerDay'],3),round(x['incentivesUsdPerDay'],3),round(x.get('fees24hUsdPerDay') or 0,3),1 if x.get('steady') else 0])
P={};splits=[];skey={}
def sk(split):
    t=tuple((s['chain'],s['gauge'].lower(),round(s['share'],4)) for s in split)
    if t not in skey: skey[t]=len(splits);splits.append([[c,g,sh] for c,g,sh in t])
    return skey[t]
for s in snaps:
    t=ts(s['boardAsOf'])
    for p in s['positions']:
        if p['apr7d']>20: continue  # broken board rows (bad token price)
        r=P.setdefault(p['id'],{'id':p['id'],'o':p['owner'],'c':p['contract'],'obs':[]})
        if r['obs'] and r['obs'][-1][0]==t: continue
        r['obs'].append([t,p['rank'],round(p['apr7d'],4),p['sAero'],p['earned7d'],p['moves7d'],p['lastMoved'],sk(p['split'])])
ref={g for sp in splits for c,g,sh in sp}
at=[ts(a) for a in hist['at']];step=3;ph={}
for g in ref:
    if g in gidx:
        arr=hist['pools'].get(f"{pools[gidx[g]][0]}:{g}")
        if arr: ph[g]=[None if v is None else round(v,3) for v in arr[::step]]
out={'built':int(dt.datetime.now(dt.timezone.utc).timestamp()),'poolsAt':ts(v3['checkedAt']),'moveCost':v3['moveCostUsd'],
 'pools':pools,'splits':splits,'positions':list(P.values()),'histAt':at[::step],'poolHist':ph,'dromos':drom,
 'boardFrom':ts(snaps[0]['boardAsOf']),'boardTo':ts(snaps[-1]['boardAsOf'])}
open(outf,'w').write(json.dumps(out,separators=(',',':')))
# changes in the newest board snapshot, if it was committed in the last 70 minutes
now=dt.datetime.now(dt.timezone.utc).timestamp()
name=lambda g:(lambda i:f"{pools[i][3]}/{pools[i][4]} ({pools[i][0]})" if i is not None else g[:10])(gidx.get(g))
ch=[]
if len(snaps)>1 and now-commits[-1]<70*60:
    a={p['id']:p for p in snaps[-2]['positions']};b={p['id']:p for p in snaps[-1]['positions']}
    for i in b.keys()-a.keys(): ch.append(f"ВОШЁЛ в топ-10: #{i} {b[i]['owner'][:6]}…{b[i]['owner'][-4:]} APR7д {b[i]['apr7d']*100:.0f}% → "+', '.join(f"{name(s['gauge'].lower())} {s['share']*100:.0f}%" for s in b[i]['split']))
    for i in a.keys()-b.keys(): ch.append(f"ВЫШЕЛ из топ-10: #{i} {a[i]['owner'][:6]}…{a[i]['owner'][-4:]}")
    for i in a.keys()&b.keys():
        if b[i]['lastMoved']!=a[i]['lastMoved']: ch.append(f"ПЕРЕЛОЖИЛСЯ #{i} {b[i]['owner'][:6]}…{b[i]['owner'][-4:]} → "+', '.join(f"{name(s['gauge'].lower())} {s['share']*100:.0f}%" for s in b[i]['split']))
print(json.dumps({'kb':len(json.dumps(out))//1024,'positions':len(P),'boardTo':out['boardTo'],'poolsAt':out['poolsAt'],'changes':ch},ensure_ascii=False))
