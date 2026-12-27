# Input for the router: one board at a time (bone, floor). GND is a whole layer inside; the other layer inside is 3.3 V (floor: GND too)
# Router layers: 0 = front, 1 = inside (not used), 2 = back
import json, math, sys
import place as q, design as d, layout as Y
from collections import defaultdict
from shapely.geometry import LineString, Point, Polygon, box
BD=sys.argv[1]; PARTS=[p for p in d.PARTS if p['on']==BD]; r=Y.rect(BD); OX,OY=r.bounds[0]-1,r.bounds[1]-1; BW,BH=r.bounds[2]-OX+1,r.bounds[3]-OY+1
pre=''; PLANE={'GND','3V3'} if BD=='bone' else {'GND_F'}
CL={'VBUS':3,'5V':3,'5V_F':3,'GND':2,'GND_F':2,'3V3':2,'SPK_P':2,'SPK_N':2,'LCD_A':1,'LCD_K':1}
names=sorted({n for p in PARTS for n in p['pins'].values() if n}); nid={n:i for i,n in enumerate(names)}; K=[]
def obj(kind,a,b,c,e,r_,mask,tr,vi,clr,net=-1): K.append((kind,a-OX,b-OY,(c-OX) if kind!=1 else 0,(e-OY) if kind!=1 else 0,r_,mask,int(tr),int(vi),clr,net))
for ring in [r.exterior,*r.interiors,*([Y.put(BD,g).exterior for g in Y.SLOTS] if BD=='floor' else [])]:
    n=int(ring.length/.25)
    for i in range(n): p=ring.interpolate(i*ring.length/n); obj(1,p.x,p.y,0,0,.05,7,1,1,.40)
for n_,(x,y),u in Y.TAB:
    if n_==BD: obj(1,x-u[0]*.5,y-u[1]*.5,0,0,2.6,7,0,1,-.3); obj(1,x,y,0,0,2.3,7,1,1,.0)      # no holes and no wires beside a bridge
for n_,x,y in d.FID:
    if n_==BD: u=Y.at(BD,x,y); obj(1,*u,0,0,1.0,1,1,1,.2)
pads=[]; units=[]; bynet=defaultdict(list)
def pad(n,mask,s,cx,cy,md,smd,cl):
    k,a,b,c,e,r_=s; pads.append((nid[n] if n else -1,mask,k,a-OX,b-OY,(c-OX) if k!=1 else 0,(e-OY) if k!=1 else 0,r_,cx-OX,cy-OY,md,smd,cl)); return len(pads)-1
def shape(a):
    x,y,w,h,t=a['x'],a['y'],a['w'],a['h'],a['a']%180; md=min(w,h)
    if a['shape']==0 or abs(w-h)<1e-6 and a['shape']==2: return (1,x,y,0,0,w/2)
    if abs(t-90)<.01: w,h=h,w
    if a['shape']==2: k=md/2; return (2,x-(w/2-k),y-(h/2-k),x+(w/2-k),y+(h/2-k),k)
    return (0,x-w/2,y-h/2,x+w/2,y+h/2,0)
for p in PARTS:
    for a in p['pads']:
        mask=7 if a['t']!='smd' else a['mask']; md=min(a['w'],a['h'])
        if a['t']=='npth': obj(1,a['x'],a['y'],0,0,max(a['drill'])/2,7,1,1,.3); continue
        n=p['pins'].get(a['n']); cl=2 if md>=.45 else 1 if md>=.29 else 0
        if CL.get(n)==3 and p['kind']!='USB' and md>=.9: cl=3
        i=pad(n,mask,shape(a),a['x'],a['y'],md,int(a['t']=='smd'),cl)
        if not n: continue
        if n in PLANE:
            if a['t']=='smd': units.append((nid[n],1,CL[n],1 if p['kind'] in('USB',) else 3,[i],[]))
        else: bynet[n].append(i)
crit={'5V':-9,'SPK_P':-6,'SPK_N':-6,'USB_DP':-8,'USB_DM':-8,'VBUS':-9,'5V_F':-8,'CC1':-7,'CC2':-7,'LCD_SCK':-5}; one=[]
for n,v in sorted(bynet.items()):
    if len(v)<2: one.append(n); continue
    pts=[pads[i][8:10] for i in v]; L=max(a[0] for a in pts)-min(a[0] for a in pts)+max(a[1] for a in pts)-min(a[1] for a in pts)
    units.append((nid[n],0,CL.get(n,0),crit.get(n[len(pre):],10+L/10),v,[]))
with open(f'/tmp/route_{BD}.in','w') as f:
    f.write(f'{BW} {BH} {len(names)}\n{len(K)}\n'); [f.write(' '.join(f'{x:g}' for x in k)+'\n') for k in K]
    f.write(f'{len(pads)}\n'); [f.write(' '.join(f'{x:.6g}' for x in k)+'\n') for k in pads]
    f.write(f'{len(units)}\n'); [f.write(f'{a} {b} {c} {e:g} {len(v)} '+' '.join(map(str,v))+f' {len(g)} '+' '.join(map(str,g))+'\n') for a,b,c,e,v,g in units]
    z=[n for n in names if n not in PLANE][0]; f.write(f'0\n{nid[z]} {nid[z]}\n0\n')
    f.write('1.0 1e6 1.1 14\n'); R=[]
    for l,a,b,c,e,m in []: u,v=at(a,b),at(c,e); R.append((l,min(u[0],v[0])-OX,min(u[1],v[1])-OY,max(u[0],v[0])-OX,max(u[1],v[1])-OY,m))
    f.write(f'{len(R)}\n'); [f.write(' '.join(f'{x:g}' for x in k)+'\n') for k in R]
json.dump(dict(names=names,ox=OX,oy=OY,board=BD),open(f'/tmp/route_{BD}.json','w'))
print(BD,'things',len(K),'pads',len(pads),'units',len(units),'single',one)
