# Builds the rigid board: one panel with skeleton, floor and two ears, four layers, black with white print and gold
import json, math, os
import design as d, place, layout as Y, ezdxf
from pcb import *
P=Board(d.NAME,4,1.6,W=Y.W,H=Y.H,hole=.18); b=P.b; b.SetLayerType(I1,pcbnew.LT_POWER); b.SetLayerType(I2,pcbnew.LT_POWER); P.parts(d.PARTS)
R=Y.rings(); [P.ring(list(g.exterior.coords)[:-1]) for g in R]; P.fp('Bites',(0,0),ref='BITES',art=True)
LY={0:F,1:I2,2:B}
for bd in('bone','floor'):
    J=json.load(open(f'route_{bd}.json')); ox,oy=J['ox'],J['oy']; VS={}
    for a in (l.split() for l in open(f'route_{bd}.txt')):
        n=J['names'][int(a[1])]
        if a[0]=='S': x0,y0,x1,y1,w=map(float,a[2:7]); P.track(n,LY[int(a[7])],(x0+ox,y0+oy),(x1+ox,y1+oy),w)
        else:
            c=(float(a[2])+ox,float(a[3])+oy); v=VS.setdefault(n,[]); near=next((e for e in v if math.dist(e,c)<.56),None)      # holes of one wire closer than 0.56 mm become one
            if near is None: v.append(c)
            elif math.dist(near,c)>.01: [P.track(n,l,near,c,.3) for l in(F,B)]
    [P.via(n,c) for n,v in VS.items() for c in v]
for pc,z in(('bone',{F:'GND',I1:'GND',I2:'3V3',B:'GND'}),('floor',{F:'GND_F',I1:'GND_F',I2:'GND_F',B:'GND_F'})):
    for l,n in z.items(): P.zone(l,n,Y.rect(pc).buffer(-.5,join_style=2))
# ---- gold of the ears, both sides, joined to nothing: solder joins it to the crown
ears=[Y.put('ear L' if g.centroid.x<0 else 'ear R',g) for g in Y.dx('bone','EAR_GOLD_F_B')]; BT=unary_union([Point(*q).buffer(.55) for q in Y.bites()])
ear=unary_union([g.intersection(unary_union([Y.rect(n,-.32) for n in('ear L','ear R')])) for g in ears]).difference(BT.buffer(.1)); [P.geo(ear,l) for l in(F,B)]; [P.geo(ear.buffer(-.0),l) for l in(FM,BM)]
# ---- print. Bones on the front, the chessboard on the floor, words
bare=lambda side: unary_union([a['poly'].buffer(.12) for p in d.PARTS for a in p['pads'] if a['mask']&(1 if side=='F' else 4)])
body=lambda pad=.25: unary_union([p['court'].buffer(pad,join_style=2) for p in d.PARTS if p['side']=='F' and p['kind'] not in('SLOT','FOOT')])
keepF=unary_union([bare('F'),BT,*[Point(Y.at(n,x,y)).buffer(1.2) for n,x,y in d.FID],*[Y.put('floor',s).buffer(.3) for s in Y.SLOTS]]); keepB=unary_union([bare('B'),BT,*[Y.put('floor',s).buffer(.3) for s in Y.SLOTS]])
ink=[Y.put('bone',g) for g in Y.dx('bone','BONES_F_SILK')]; ink=unary_union(ink).difference(body(.3)); ink=unary_union([g for g in getattr(ink,'geoms',[ink]) if g.area>1.2])
chess=unary_union([Y.put('floor',g) for g in Y.dx('floor','WHITE_F_SILK')]).intersection(Y.rect('floor',-.4)).difference(body(.35))
A=lambda n,x,y:Y.at(n,x,y); T=[]; TB=[]
def t(s,n,x,y,px=.2,**k): T.append((s,text(s,*A(n,x,y),px,**k)))
def tb(s,n,x,y,px=.2,**k): TB.append((s,text(s,*A(n,x,y),px,mirror=True,**k)))
t('SKIN','bone',-14.8,129.6,.25); t('DISPLAY','bone',-15.9,92.6,.25); t('EDGES','bone',19.4,104.2,.2); t('TOUCH','bone',-14.4,121.6,.2); t('SOUND','bone',-9.6,74.9,.16) if False else None
tb('RETRO POLYGON 76','bone',0,124,.4); tb('SKELETON  REV 0.1','bone',0,119.4,.25); tb('haruka_apps 2026','bone',0,116.0,.25); tb('MIT LICENSE','bone',0,112.8,.25); tb('NOT TESTED','bone',0,102.0,.2)
tb('SPEAKER','bone',-1.6,71.4,.2); tb('+  -','bone',-9.5,73.2,.2) if False else None
for s,x in(('5V',-5),('GND',5)): tb(s,'bone',x,84.0,.22)
for s,x in(('3V3',-7.5),('GND',-2.5),('TX',2.5)): tb(s,'bone',x,94.4,.2)
tb('SMALL TOUCHES OF SOLDER ONLY','floor',0,-26,.25) if False else None
tb('RETRO POLYGON 76','floor',0,-18,.6); tb('FLOOR  REV 0.1','floor',0,-24.5,.3); tb('76 FACES, 79 EDGES, 157 RIVETS, 1 SHEET','floor',0,-29,.25); tb('5 V ONLY, USB-C. NO BATTERY, NO RADIO.','floor',0,-32.6,.25)
for s,x,y in(('5V',-12,-8.0),('GND',-12,5.8),('USB',12,-8.0),('BOOT  EN',12,5.8)): tb(s,'floor',x,y,.22)
tb('SOLDER THE FEET HERE','floor',0,12,.3)
t('BOOT','floor',24.0,23.0,.2) if False else None
print('print over something:',[s for s,g in T if g.intersection(keepF).area>0],[s for s,g in TB if g.intersection(keepB).area>0])
print('shapes',P.geo(ink.difference(keepF),FS),P.geo(chess.difference(keepF),FS),P.geo(unary_union([g for _,g in T]).difference(keepF),FS),P.geo(unary_union([g for _,g in TB]).difference(keepB),BS))
# ---- the frame that is thrown away
free=Polygon(R[0].exterior).difference(unary_union(R[1:])).difference(unary_union([Y.rect(n) for n in Y.NAMES])).difference(BT)
for i,(x,y) in enumerate(((3.6,3.6),(Y.W-3.6,3.6),(3.6,Y.H-3.6))): assert free.contains(Point(x,y).buffer(1.5)),(x,y); P.fp('Fiducial_1mm_Mask2mm',(x,y),ref=f'FID{i+1}',art=True)
for i,(n,x,y) in enumerate(d.FID): P.fp('Fiducial_1mm_Mask2mm',Y.at(n,x,y),ref=f'FID{i+4}',art=True)
for i,(x,y) in enumerate(((12,14),(Y.W-12,14),(3.0,120),(Y.W-3.0,120))): assert free.contains(Point(x,y).buffer(2.4)),('tooling',x,y); P.fp('Tooling_3mm',(x,y),ref=f'TOOL{i+1}',art=True)
W_=[text('RETRO POLYGON 76',21,40,.3),text('SKELETON, FLOOR',21,45,.22),text('AND TWO EARS',21,48,.22),text('haruka_apps 2026',Y.W-21,40,.25),text('MIT LICENSE',Y.W-21,44,.22),text('EAR',18,126,.22),text('EAR',Y.W-18,126,.22),text('FLOOR',Y.W/2,Y.H-3,.25),text('4 LAYERS, 1.6 MM',Y.W-21,48,.2)]
g=unary_union(W_); print('words off the frame',round(g.difference(free.buffer(-.2)).area,2)); P.geo(g.intersection(free),FS)
P.way(*Y.at('floor',38,-34)); P.save()
