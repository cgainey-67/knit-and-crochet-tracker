import json,subprocess,datetime,os,concurrent.futures as cf
from collections import Counter
def get(u):
    r=subprocess.run(['curl','-s','-w','\n%{http_code}',u],capture_output=True,text=True).stdout
    b,c=r.rsplit('\n',1)
    if c!='200': raise SystemExit(f'HTTP {c} for {u.split("?")[0]}: {b[:120]}')
    return json.loads(b)
U='ccolley67';A='https://api.ravelry.com'
first=get(f'{A}/people/{U}/library/search.json?page_size=100&page=1')
lib=first['volumes']
for pg in range(2,first['paginator']['last_page']+1): lib+=get(f'{A}/people/{U}/library/search.json?page_size=100&page={pg}')['volumes']
q=get(f'{A}/people/{U}/queue/list.json?page_size=100')['queued_projects']
pr=get(f'{A}/projects/{U}/list.json?page_size=100')['projects']
ids=sorted({x['pattern_id'] for x in lib+q+pr if x.get('pattern_id')});P={}
for i in range(0,len(ids),50): P.update(get(f"{A}/patterns.json?ids={'+'.join(map(str,ids[i:i+50]))}")['patterns'])
def needle(p,craft):
    out=[]
    for n in p.get('pattern_needle_sizes',[]):
        m=n.get('metric');us=(n.get('us') or '').strip();us=us[:-2] if us.endswith('.0') else us;h=n.get('hook')
        if m is None: continue
        ms=('%g'%m)+' mm';out.append(ms+((f' ({h})' if h else '') if craft=='crochet' else (f' (US {us})' if us else '')))
    return ', '.join(dict.fromkeys(out))
def info(pid):
    p=P.get(str(pid)) or {};c=(p.get('craft') or {}).get('name','')
    return p,('crochet' if c=='Crochet' else 'knit' if c=='Knitting' else '')
def sy(p):
    out=[]
    for pk in p.get('packs') or []:
        y=pk.get('yarn') or {};n=(pk.get('yarn_name') or ' '.join(filter(None,[y.get('yarn_company_name'),y.get('name')])) or '').strip()
        if n and n not in out: out.append(n)
    return ', '.join(out[:3])
purl=lambda p:'https://www.ravelry.com/patterns/library/'+p['permalink'] if p.get('permalink') else ''
imgs={};PID={}
library=[]
for v in sorted(lib,key=lambda v:v.get('created_at') or '',reverse=True):
    p,craft=info(v.get('pattern_id'));rid='l'+str(v['id']);PID[rid]=v.get('pattern_id')
    e=dict(rid=rid,name=(v.get('title') or '').strip(),author=v.get('author_name') or '',craft=craft,count=v.get('patterns_count') or 1)
    if p: e.update(weight=(p.get('yarn_weight') or {}).get('name',''),yards=p.get('yardage') or 0,needle=needle(p,craft),free=bool(p.get('free')),url=purl(p),suggested=sy(p))
    imgs[rid]=v.get('small_image_url') or v.get('square_image_url');library.append(e)
queue=[]
for x in sorted(q,key=lambda x:x.get('position_in_queue') or 0):
    p,craft=info(x.get('pattern_id'));rid='q'+str(x['id']);PID[rid]=x.get('pattern_id')
    queue.append(dict(rid=rid,name=(x.get('short_pattern_name') or x.get('name') or '').strip(),author=(p.get('pattern_author') or {}).get('name') or x.get('pattern_author_name') or '',craft=craft or 'knit',weight=(p.get('yarn_weight') or {}).get('name',''),yards=p.get('yardage') or 0,needle=needle(p,craft),yarn=x.get('yarn_name') or '',notes=x.get('notes') or '',free=bool(p.get('free')),url=purl(p),suggested=sy(p)))
    imgs[rid]=(x.get('best_photo') or {}).get('small_url')
SM={'In progress':'active','Finished':'done','Hibernating':'paused','Frogged':'paused'}
projects=[]
for x in pr:
    p,craft=info(x.get('pattern_id'));d=lambda s:(s or '').replace('/','-')[:10];rid='p'+str(x['id']);PID[rid]=x.get('pattern_id')
    projects.append(dict(rid=rid,name=x['name'],pattern=x.get('pattern_name') or '',author=(p.get('pattern_author') or {}).get('name',''),craft='crochet' if x.get('craft_name')=='Crochet' else 'knit',status=SM.get(x.get('status_name'),'active'),start=d(x.get('started')),finish=d(x.get('completed')),progress=x.get('progress') or 0,weight=(p.get('yarn_weight') or {}).get('name',''),yards=p.get('yardage') or 0,needle=needle(p,craft),notes=x.get('notes') or '',url=f'https://www.ravelry.com/projects/{U}/'+x['permalink'],patternUrl=purl(p),suggested=sy(p)))
    imgs[rid]=(x.get('first_photo') or {}).get('small_url')
# images: download only new ones
IMG='../knitting/rimg';os.makedirs('raw',exist_ok=True)
have={f[:-4] for f in os.listdir(IMG)}
need={k:u for k,u in imgs.items() if u and k not in have}
def dl(kv):
    k,u=kv;u=u.split('#')[0].replace('http://images4.ravelry.com','https://images4-g.ravelrycache.com').replace('http://','https://',1)
    c=subprocess.run(['curl','-s','-L','--max-time','30','-o',f'raw/{k}','-w','%{http_code}',u],capture_output=True,text=True).stdout
    if c!='200': return k,False
    try:
        from PIL import Image
        im=Image.open(f'raw/{k}').convert('RGB');im.thumbnail((360,360));im.save(f'{IMG}/{k}.jpg','JPEG',quality=78,optimize=True);return k,True
    except Exception: return k,False
with cf.ThreadPoolExecutor(8) as ex: got=dict(ex.map(dl,need.items()))
new=[k for k,ok in got.items() if ok]
avail={f[:-4] for f in os.listdir(IMG)}
for L in (library,queue,projects):
    for x in L:
        if x['rid'] in avail: x['img']='rimg/'+x['rid']+'.jpg'
def dedupe(L):
    seen=set();out=[]
    for x in L:
        k=(x.get('name','').strip().lower(),x.get('author','').strip().lower())
        if k not in seen: seen.add(k);out.append(x)
    return out
library,queue,projects=dedupe(library),dedupe(queue),dedupe(projects)
import subs
YARNS,_=subs.build(P,PID,library+queue+projects,[],get)
out=dict(syncedAt=datetime.date.today().isoformat(),projects=projects,queue=queue,library=library,yarns=YARNS)
old=json.load(open('../knitting/ravelry.json'))
open('../knitting/ravelry.json','w').write(json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'))
oid=lambda d,k:{x['rid'] for x in d.get(k,[])}
for k in ('library','queue','projects'):
    print(f"{k}: {len(out[k])} (added {len(oid(out,k)-oid(old,k))}, removed {len(oid(old,k)-oid(out,k))})")
print('yarns:',len(YARNS),'with subs:',sum(1 for L in (library,queue,projects) for x in L if x.get('subs')))
print('new images:',len(new),'failed:',len(need)-len(new))
json.dump(new,open('newimgs.json','w'))
