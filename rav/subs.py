import math
A='https://api.ravelry.com'
def wperm(w):
    w=(w or '').split('/')[0].strip().lower()
    return '' if w in ('','any gauge','no weight specified') else w.replace(' ','-')
def main_fiber(y):
    f=sorted(y.get('yarn_fibers') or [],key=lambda f:-(f.get('percentage') or 0))
    if not f: return '',''
    c=f[0].get('fiber_category') or {}
    return c.get('permalink',''),(c.get('parent') or {}).get('permalink','')
def fibers(y):
    return ', '.join(f"{f.get('percentage')}% {(f.get('fiber_type') or {}).get('name','')}" for f in sorted(y.get('yarn_fibers') or [],key=lambda f:-(f.get('percentage') or 0))[:3])
def ypg(y):
    return y['yardage']/y['grams'] if y.get('yardage') and y.get('grams') else None
def build(P,PID,entries,stash_raw,get):
    # suggested yarn ids per pattern
    sug={};ids=set()
    for pid,p in P.items():
        L=[]
        for pk in p.get('packs') or []:
            i=pk.get('yarn_id') or (pk.get('yarn') or {}).get('id')
            if i and i not in L: L.append(i)
        sug[pid]=L[:3];ids|=set(L[:3])
    for s in stash_raw:
        i=(s.get('yarn') or {}).get('id')
        if i: ids.add(i)
    Y={};ids=sorted(ids)
    for i in range(0,len(ids),50):
        try: Y.update(get(f"{A}/yarns.json?ids={'+'.join(map(str,ids[i:i+50]))}")['yarns'])
        except SystemExit:
            for j in ids[i:i+50]:
                try: Y.update(get(f"{A}/yarns.json?ids={j}")['yarns'])
                except SystemExit: pass
    cache={}
    def search(w,f):
        k=(w,f)
        if k not in cache:
            u=f"{A}/yarns/search.json?weight={w}&discontinued=no&page_size=100"+(f"&fiber={f}" if f else '')
            try: cache[k]=get(u)['yarns']
            except SystemExit: cache[k]=[]
        return cache[k]
    out={}  # yarn id -> compact info
    def keep(y,fib=''):
        out[str(y['id'])]=dict(n=y.get('name',''),c=y.get('yarn_company_name') or (y.get('yarn_company') or {}).get('name',''),w=(y.get('yarn_weight') or {}).get('name',''),yd=y.get('yardage') or 0,g=y.get('grams') or 0,f=fib or out.get(str(y['id']),{}).get('f',''),r=round(y.get('rating_average') or 0,1),u='https://www.ravelry.com/yarns/library/'+y['permalink'] if y.get('permalink') else '',d=bool(y.get('discontinued')))
    subs_for={}
    def subs(yid):
        if yid in subs_for: return subs_for[yid]
        y=Y.get(str(yid));res=[]
        if y:
            w=wperm((y.get('yarn_weight') or {}).get('name'));r=ypg(y);mf,pf=main_fiber(y)
            if w and r:
                seen=set();cand=[]
                for f in [mf,pf,'']:
                    if f is None or (f=='' and len(cand)>=5): continue
                    for rank,c in enumerate(search(w,f)):
                        if c['id']==yid or c['id'] in seen: continue
                        rc=ypg(c)
                        if not rc: continue
                        d=abs(math.log(rc/r))
                        if d>0.25: continue
                        seen.add(c['id']);cand.append((d+0.004*rank+(0 if f==mf else 0.1 if f==pf else 0.2),c,f))
                    if len(cand)>=5: break
                cand.sort(key=lambda t:t[0])
                for _,c,f in cand[:5]:
                    keep(c,f.replace('-',' ').title() if f else '');res.append(c['id'])
        subs_for[yid]=res;return res
    for e in entries:
        pid=PID.get(e['rid'])
        if not pid: continue
        L=sug.get(str(pid)) or []
        orig=[i for i in L if str(i) in Y]
        for i in orig: keep(Y[str(i)],fibers(Y[str(i)]))
        s=[];
        for i in orig:
            for j in subs(i):
                if j not in s and j not in orig: s.append(j)
        if orig: e['sugIds']=orig
        if s: e['subs']=s[:6]
    stash=[]
    for x in stash_raw:
        y=x.get('yarn') or {};pk=x.get('primary_pack') or {};yd=Y.get(str(y.get('id'))) or y
        stash.append(dict(id=x['id'],n=(x.get('name') or '').strip(),cw=x.get('colorway_name') or pk.get('colorway') or '',w=(yd.get('yarn_weight') or {}).get('name',''),yd=round(pk.get('total_yards') or 0),sk=pk.get('skeins') or 0,f=fibers(yd),u=f"https://www.ravelry.com/people/ccolley67/stash/{x['permalink']}" if x.get('permalink') else ''))
    return out,stash
