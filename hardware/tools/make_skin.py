# Builds the flexible skin: one sheet of 76 faces, two layers of copper, white coverlay, black print, gold. Everything comes from ../../shape/data
import math
import design_skin as d
from design_skin import *
from pcb import *
P=Board(d.NAME,2,.15,edge_clear=.3,track=.1,clear=.1,hole=.2,W=W,H=H); [P.ring(g) for g in polys('EDGE')]; P.parts(d.PARTS)
for s in SINGLE: P.fp(f"Seam_{s['id']+1:02d}",at(s['rivets'][0]),ref=f"SE{s['id']+1}",art=True)
for f in P.b.GetFootprints():                                            # the line runs over the copper of the seven single rivets: they belong to its wire
    if f.GetReference() in {f"SE{s['id']+1}" for s in SINGLE}:
        for a in f.Pads():
            if a.GetDrillSize().x: c=(pcbnew.ToMM(a.GetPosition().x)-OX,pcbnew.ToMM(a.GetPosition().y)-OY); k=min(range(len(LOOP)),key=lambda i:LineString(LOOP[i]).distance(Point(c))); a.SetNet(P.net(LN[k])) if LineString(LOOP[k]).distance(Point(c))<1.2 else None
for i,(c,r_) in enumerate(circles('SOUND_NPTH')): P.fp('Hole_1.2mm',c,ref=f'S{i+1}',art=True)
seg=lambda n,l,p,w:[P.track(n,l,a,c,w) for a,c in zip(p,p[1:])]
for n,l in zip(LN,LOOP): seg(n,B,l,.2)
for n,w in zip(WN,WIRE): seg(n,B,w,.1)
def pick(pts,p): return min(pts,key=lambda q:math.dist(p,q))
# ---- bridges of copper over the folds between golden plates that belong together
FOLD=[(f,at(f['a']),at(f['b'])) for f in M['folds']]; ZONE=unary_union([Polygon(z) for z in polys('BEND_ZONE')]); HOLES=[(at(p),.9) for s in SEAMS for p in s['rivets']]; nb=0; BR=[]
for n,gs in AREA.items():
    G_=unary_union([Polygon(g) for g in gs]); fs=set(M['touch'][n]['faces'])
    for f,a,c in FOLD:
        if f.get('face') in fs and f.get('parent') in fs:
            u=((c[0]-a[0]),(c[1]-a[1])); l=math.hypot(*u); u=(u[0]/l,u[1]/l); v=(-u[1],u[0]); k=0
            for t in(.5,.25,.75,.35,.65,.15,.85):
                m=(a[0]+u[0]*l*t,a[1]+u[1]*l*t); e=[]
                for s in(1,-1):
                    r=next((r/10 for r in range(0,80) if G_.buffer(-.4).contains(Point(m[0]+s*v[0]*r/10,m[1]+s*v[1]*r/10))),None); e.append(None if r is None else (m[0]+s*v[0]*r,m[1]+s*v[1]*r))
                if None in e or k==3: continue
                L_=LineString(e)
                if any(L_.distance(Point(p))<r+.45 for p,r in HOLES): continue
                P.track(n,F,*e,.3); BR.append(L_); k+=1; nb+=1
            assert k>=2,(n,f['face'],f['parent'],k)
    gp=[Polygon(g) for g in gs]; sh=lambda g: g.buffer(-.45) if not g.buffer(-.45).is_empty else g.buffer(-.15) if not g.buffer(-.15).is_empty else g; lines=[l for l in BR if any(l.distance(g)<.01 for g in gp)]; comp=list(range(len(gp)))
    def root(i):
        while comp[i]!=i: i=comp[i]
        return i
    for l in lines:
        t=[i for i,g in enumerate(gp) if l.intersection(g).length>.2]
        for a,c in zip(t,t[1:]): comp[root(a)]=root(c)
    for a in range(len(gp)):
        for c in range(a):
            if gp[a].distance(gp[c])<.01: comp[root(a)]=root(c)
    while len({root(i) for i in range(len(gp))})>1:                      # pieces of one plate, divided by a drawing
        from shapely.ops import nearest_points
        d_,a,c=min((sh(gp[a]).distance(sh(gp[c])),a,c) for a in range(len(gp)) for c in range(a) if root(a)!=root(c)); q=[p.coords[0] for p in nearest_points(sh(gp[a]),sh(gp[c]))]; P.track(n,F,*q,.3); BR.append(LineString(q)); print('joined',n,round(d_,2),'in a bend' if LineString(q).intersects(ZONE) else ''); comp[root(a)]=root(c)
print('bridges between golden plates',nb)
# ---- copper that only keeps the faces flat: islands on both sides, joined to nothing, never in a bend
TOUCHG=unary_union([Polygon(g) for gs in AREA.values() for g in gs]); SHEET=Polygon(polys('EDGE')[0]) if len(polys('EDGE'))==1 else None
E_=sorted((Polygon(g) for g in polys('EDGE')),key=lambda g:-g.area); SHEET=E_[0].difference(unary_union(E_[1:])); WIN=E_[1].centroid
face=lambda n:FACE[n]; riv=unary_union([Point(p).buffer(.9+.35) for p,_ in HOLES]); snd=unary_union([Point(c).buffer(r+.45) for c,r in circles('SOUND_NPTH')])
tabs=unary_union([unary_union([Point(at(p)).buffer(s['tab_pad_d']/2+.35) for p in s['tab_pads']]) for s in SEAMS]); wires=unary_union([LineString(w).buffer(.05+.3) for w in WIRE]+[LineString(l).buffer(.1+.3) for l in LOOP]); vias=unary_union([Point(v).buffer(.3+.5) for v in VIA])
tongue=box(TIP[0]-7.25-.6,min(END,END+TL)-2 if END<TIP[1] else END-TL-2,TIP[0]+7.25+.6,END+TL+2.5 if END<TIP[1] else END+2)
clean=lambda g,r=.4: unary_union([q for q in getattr(g.buffer(-r).buffer(r),'geoms',[g.buffer(-r).buffer(r)]) if q.area>6]).simplify(.004)
isF=[]; isB=[]
for n,g in FACE.items():
    g=g.intersection(SHEET.buffer(-.45)).difference(ZONE.buffer(.25)).difference(riv).difference(snd).difference(tabs).difference(tongue)
    isF.append(clean(g.difference(TOUCHG.buffer(3.0)).difference(unary_union(BR).buffer(3.0)).difference(vias))); isB.append(clean(g.difference(wires).difference(vias).difference(TOUCHG.buffer(1.0))))
deco=unary_union([Polygon(g) for g in polys('GOLD_F_MASK') if Polygon(g).intersection(TOUCHG).area<1]); deco=unary_union([g for g in getattr(deco,'geoms',[deco]) if g.area>.3])
cF=unary_union(isF+[deco.buffer(.05).difference(riv).difference(ZONE)]); print('islands front',P.geo(cF,F,1.),'back',P.geo(unary_union(isB),B,1.),'cm2',round(cF.area/100,1),round(unary_union(isB).area/100,1),'gold for looks',round(deco.area/100,1),'gold to touch',round(TOUCHG.area/100,1))
gold=area('GOLD_F_MASK'); print('mask openings',P.geo(gold.difference(ZONE).difference(SLITS),FM))
# ---- print: the drawing on the outside, numbers on the inside
bare=unary_union([gold.buffer(.08),unary_union([Point(p).buffer(1.0) for p,_ in HOLES]),unary_union([Point(at(p)).buffer(s['tab_pad_d']/2+.12) for s in SEAMS for p in s['tab_pads']])])
ink=area('INK_F_SILK').union(unary_union([Point(at(p)).buffer(.95) for p in M['sound_closed']])); print('print outside',P.geo(ink.difference(bare).intersection(SHEET.buffer(-.15)),FS))
N=[]; off=unary_union([Point(p).buffer(1.05) for p,_ in HOLES]); step={n:o['step'] for o in J['fold_order'] for n in o['faces']}; inside=SHEET.buffer(-.35)
def word(t,x,y,rot,px=.2): N.append((t,text(t,x,y,px,rot=rot,mirror=True)))
def ang(a,c): r=-math.degrees(math.atan2(c[1]-a[1],c[0]-a[0])); return (r+90)%180-90
CENT={n:g.representative_point() for n,g in FACE.items()}
def try_(t,spots,rot,px=.2):
    for x,y in spots:
        g=text(t,x,y,px,rot=rot,mirror=True); b=box(*g.bounds)
        if inside.contains(g) and not b.intersects(off) and not any(b.intersects(box(*q.bounds)) for _,q in N) and g.intersection(ZONE).area<.02: N.append((t,g)); return True
    return False
miss=[]
for s in SEAMS:                                                          # the number of an edge, on its tab and beside the rivets it belongs to
    t=str(s['id']+1); f,a,c=next((f,a,c) for f,a,c in FOLD if f.get('tab_of')==s['tab_on'] and f.get('under')==s['over']); tp=[at(p) for p in s['tab_pads']]; rp=[at(p) for p in s['rivets']]
    for q,o in((tp,'tab'),(rp,'face')):
        r=ang(a,c) if o=='tab' else (ang(q[0],q[-1]) if len(q)>1 else 0); u=(math.cos(math.radians(-r)),math.sin(math.radians(-r))); v=(-u[1],u[0]); m=(sum(p[0] for p in q)/len(q),sum(p[1] for p in q)/len(q))
        sp=[(m[0]+u[0]*i*.5+v[0]*j*.4,m[1]+u[1]*i*.5+v[1]*j*.4) for i in sorted(range(-22,23),key=abs) for j in sorted(range(-10,11),key=abs)]
        lim=FACE[s['over']] if o=='face' else unary_union([Point(p).buffer(4.5) for p in q]).difference(FACE[s['tab_on']].buffer(.1)); sp=[p for p in sp if lim.contains(Point(p))]; sp.sort(key=lambda p:math.dist(p,m))
        if not(try_(t,sp,r,.2) or try_(t,sp,r+90,.2) or try_(t,sp,r,.16) or try_(t,sp,r+90,.16)): miss.append((t,o))
print('numbers inside',len(N),'no room for',miss); nn=len(N)
for f,a,c in FOLD:                                                       # the order of the folds, larger, beside the fold on its plate
    if 'face' not in f: continue
    t=('F' if f['angle']>0 else 'V')+str(step[f['face']]); r=ang(a,c); m=((a[0]+c[0])/2,(a[1]+c[1])/2); g=CENT[f['face']]; u=((c[0]-a[0]),(c[1]-a[1])); l=math.hypot(*u); u=(u[0]/l,u[1]/l); v=(-u[1],u[0]); sg=1 if (g.x-m[0])*v[0]+(g.y-m[1])*v[1]>0 else -1; h=f['zone']/2+1.3
    sp=[(m[0]+u[0]*i*.6+v[0]*sg*(h+j*.4),m[1]+u[1]*i*.6+v[1]*sg*(h+j*.4)) for j in range(0,22) for i in sorted(range(-16,17),key=abs)]; sp=[p for p in sp if FACE[f['face']].contains(Point(p))]
    if not(try_(t,sp,r,.25) or try_(t,sp,r,.2) or try_(t,sp,r+90,.2) or try_(t,sp,r,.16) or try_(t,sp,r+90,.16)): miss.append((t,f['face']))
print('fold numbers',len(N)-nn,'missing',miss); print('print inside',P.geo(unary_union([g for _,g in N]).difference(off),BS))
# ---- for people: fold lines, bends, the stiffener
for f,a,c in FOLD: P.line(pcbnew.Dwgs_User,a,c,.1)
for z in polys('BEND_ZONE'): [P.line(pcbnew.Cmts_User,a,c,.05) for a,c in zip(z,z[1:]+z[:1])]
P.geo(STIFF,pcbnew.Eco1_User); P.save()
