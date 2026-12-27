# Looks for places for the small parts: as close as possible to the pins they belong to, without touching anything. Writes places.json: part -> x, y, turn (millimetres of its board)
import json, math, os
if os.path.exists('places.json'): os.remove('places.json')
import design as d, layout as Y, place as q
from shapely.geometry import box, Point
from shapely.strtree import STRtree
from shapely.ops import unary_union
from shapely import affinity
KEEP=[Point(x,y).buffer(3.0) for _,(x,y),_ in Y.TAB]+[Point(Y.at(n,x,y)).buffer(1.6) for n,x,y in d.FID]
# free for wires and for the sponge behind the display: nothing between the tongue connector and the module but what belongs there
POWER={'GND','GND_F','3V3','5V','5V_F'}; GAPS={'C':.12,'R':.12}
AT={}                                                                   # wishes: part -> (x, y) or (x, y, turn)
exec(open('wishes.py').read()) if os.path.exists('wishes.py') else None
P=d.PARTS; done=[p for p in P if p['pos']]; by={p['ref']:p for p in P}; PL={}; rest=[p for p in P if not p['pos']]
rest.sort(key=lambda p:(p['ref'] not in AT,p['kind']!='C' or p['value']!='100n',p['kind']!='C',P.index(p)))
while rest:
    p=rest.pop(0); bd=Y.rect(p['on']).buffer(-.6); W=[]
    if p['ref'] in AT: x,y=Y.at(p['on'],*AT[p['ref']][:2]); W=[(None,[(x,y)],1.)]
    else:
        near=[by[r] for r in p['near']]
        for n,net in p['pins'].items():
            src=near if net in POWER or any(net in u['pins'].values() for u in near) else done
            pts=[(a['x'],a['y']) for u in src if u.get('pads') and u is not p for a in u['pads'] if u['pins'].get(a['n'])==net]
            if pts: W.append((n,pts,.5 if net in('GND','GND_F') else 1.))
        assert W,p['ref']
    tree=[u['court'] for u in done if u['side']==p['side']]; T=STRtree(tree); allp=[t for _,ts,_ in W for t in ts]; cx=sum(a for a,_ in allp)/len(allp); cy=sum(b for _,b in allp)/len(allp); best=None
    S=sorted(((round((cx+i*.2)*20)/20,round((cy+j*.2)*20)/20) for i in range(-75,76) for j in range(-75,76)),key=lambda s:(s[0]-cx)**2+(s[1]-cy)**2)
    for r in ((AT[p['ref']][2],) if len(AT.get(p['ref'],()))>2 else (0,90,180,270)):
        ps,c=q.raw(p['fp'].split(':')[1],r,p['side']); off={a['n']:(a['x'],a['y']) for a in ps}; c=c.buffer(GAPS.get(p['kind'],.05),join_style=2)
        for x,y in S:
            sc=sum(w*min(math.hypot(x+(off[n][0] if n else 0)-a,y+(off[n][1] if n else 0)-b) for a,b in pts) for n,pts,w in W)
            if best and sc>=best[0]-1e-9: continue
            g=affinity.translate(c,x,y)
            if not bd.contains(g) or any(k.intersects(g) for k in KEEP) or any(tree[i].intersects(g) for i in T.query(g)): continue
            best=(sc,x,y,r)
    assert best,('no room',p['ref']); u,v=Y.back(p['on'],best[1],best[2]); PL[p['ref']]=(round(u,3),round(v,3),best[3]); p.update(xy=(u,v),pos=(best[1],best[2]),rot=best[3]); q.put(p); done.append(p)
    if best[0]>7: print('far',p['ref'],p['value'],{k:v for k,v in p['pins'].items()},round(best[0],1),PL[p['ref']][:2])
json.dump(PL,open('places.json','w'),indent=0); print(len(PL),'places')
