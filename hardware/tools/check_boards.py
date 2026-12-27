# Reads the two finished board files and compares them with the plan in ../../shape/data: shapes, folds, rivets, the line along the edges, the tongue, the chessmen of the feet. python3 check_boards.py
import json, math, re, sys, pcbnew, numpy as np
from collections import defaultdict
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, polygonize
from shapely.strtree import STRtree
import layout as Y, design as d, design_skin as k
T=pcbnew.ToMM; NG=[]; XY=lambda p:(T(p.x)-20,T(p.y)-20)
def ok(t,c,x=''): print('OK ' if c else 'NG ',t,x); (None if c else NG.append(t))
def cuts(b): return [LineString([XY(s.GetStart()),XY(s.GetEnd())]) for s in b.GetDrawings() if s.GetLayer()==pcbnew.Edge_Cuts]
def off(rings,seg): t=STRtree(seg); return max(t.geometries[t.nearest(Point(p))].distance(Point(p)) for r in rings for p in r.exterior.coords)
# ==== the skin ====
b=pcbnew.LoadBoard('../'+k.NAME+'.kicad_pcb'); E=[Polygon(g) for g in k.polys('EDGE')]; seg=cuts(b); w=off(E,seg); ok(f'skin: outline and {len(E)-1} openings are where mesh.dxf has them, largest difference {w:.4f} mm',w<.02 and len(E)==6)
mat=max(polygonize(unary_union(seg)),key=lambda q:q.area); root=max(k.polys('EDGE')[1:],key=lambda g:Polygon(g).area); root=Polygon(root).bounds[3]; tg=[g for g in mat.difference(LineString([(k.TIP[0]-9,root),(k.TIP[0]+9,root)]).buffer(.05)).geoms if g.contains(Point(k.TIP))][0].bounds; ok(f'the tongue is cut free on three sides: {tg[2]-tg[0]:.2f} x {tg[3]-tg[1]:.2f} mm hang on its root (with its round corners)',14.49<tg[2]-tg[0]<15.9 and abs(tg[3]-tg[1]-k.TL)<.1)
F={f.GetReference():f for f in b.GetFootprints()}; riv=[XY(a.GetPosition()) for f in F.values() for a in f.Pads() if a.GetDrillSize().x and abs(T(a.GetDrillSize().x)-1.0)<.01]; plan=[k.at(p) for s in k.SEAMS for p in s['rivets']]
w=max(min(math.dist(p,q) for q in riv) for p in plan); ok(f'{len(riv)} rivets, all in place, largest difference {w:.4f} mm',len(riv)==len(plan)==157 and w<.002)
net={(r,a.GetNumber()):a.GetNetname() for r,f in F.items() for a in f.Pads() if a.GetNumber()}
def tapsets(closed):                                                     # which taps hang together when the edges in `closed` are soldered
    par={}
    def find(x):
        while par.setdefault(x,x)!=x: x=par[x]
        return x
    for s in closed: par[find(net[(f'SE{s+1}','1')])]=find(net[(f'SE{s+1}','2')])
    return [find(f'T{i}') for i in range(16)]
links=lambda c:[a==z for a,z in zip(tapsets(c),tapsets(c)[1:])]; allk=[x for l in k.M['links'] for x in l]
ok('the line, read from the nets of the board: all 72 edges soldered = 15 links, none = 0',sum(links(allk))==15 and sum(links([]))==0)
bad=sum([i for i,v in enumerate(links([x for x in allk if x!=m])) if not v]!=[next(i for i,l in enumerate(k.M['links']) if m in l)] for m in allk); ok('one edge left open: the right link is missing, and no other, 72 times',bad==0,bad)
c=b.GetConnectivity(); ok('as delivered: no edge is closed, nothing is unconnected',c.GetUnconnectedCount(False)==0)
Z=[Polygon(z) for z in k.polys('BEND_ZONE')]; zt=STRtree(Z)
cu=[]
for f in F.values():
    for a in f.Pads():
        for l in(pcbnew.F_Cu,pcbnew.B_Cu):
            if a.IsOnLayer(l): ps=pcbnew.SHAPE_POLY_SET(); a.TransformShapeToPolygon(ps,l,0,pcbnew.FromMM(.01)); cu+=[Polygon([XY(ps.Outline(i).CPoint(j)) for j in range(ps.Outline(i).PointCount())]) for i in range(ps.OutlineCount())]
for s in b.GetDrawings():
    if s.GetLayer() in(pcbnew.F_Cu,pcbnew.B_Cu): ps=s.GetPolyShape(); cu+=[Polygon([XY(ps.Outline(i).CPoint(j)) for j in range(ps.Outline(i).PointCount())]).buffer(0) for i in range(ps.OutlineCount())]
a=sum(g.intersection(Z[i]).area for g in cu for i in zt.query(g)); ok(f'no plate of copper, no gold and no hole in a bend: {a:.3f} mm2',a<.05)
fold=[(LineString([k.at(f['a']),k.at(f['b'])]),f['zone']) for f in k.M['folds']]; worst=0; n=0
for t in b.GetTracks():
    l=LineString([XY(t.GetStart()),XY(t.GetEnd())])
    for f,z in fold:
        if l.length>.3 and l.crosses(f):
            u=np.subtract(l.coords[1],l.coords[0]); v=np.subtract(f.coords[1],f.coords[0]); worst=max(worst,abs(np.degrees(np.arcsin(min(1,abs(u@v)/np.linalg.norm(u)/np.linalg.norm(v)))))); n+=1
print(f'    {n} wires cross a fold, the most slanted one by {worst:.0f} degrees')
# ==== the tongue and the connector: contact by contact, turned as in the head ====
B=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); FB={f.GetReference():f for f in B.GetFootprints()}
sk={a.GetNumber():(XY(a.GetPosition())[0],a.GetNetname()) for a in F['J1'].Pads()}; bo={a.GetNumber():(Y.back('bone',*XY(a.GetPosition())),a.GetNetname()) for a in FB['J6'].Pads() if a.GetNumber()!='MP'}
cx=sum(v[0] for v in sk.values())/28; ff=next(f for f in k.M['faces'] if f['name']=='face_front'); flip=-1 if (ff['body'][1][0]-ff['body'][0][0])*(k.at(ff['sheet'][1])[0]-k.at(ff['sheet'][0])[0])<0 or abs(ff['body'][1][0]-ff['body'][0][0])<1 and (ff['body'][2][0]-ff['body'][1][0])*(k.at(ff['sheet'][2])[0]-k.at(ff['sheet'][1])[0])<0 else 1
w=max(abs(flip*(sk[str(i)][0]-cx)-bo[str(i)][0][0]) for i in range(1,29)); free=lambda n:n=='' or n.startswith('unconnected'); same=all(bo[str(i)][1]=='GND' if free(sk[str(i)][1]) else bo[str(i)][1][2:]==sk[str(i)][1] for i in range(1,29)) and sum(free(v[1]) for v in sk.values())==2
ok(f'tongue and connector: 28 contacts face each other (largest difference {w:.4f} mm), and every wire meets its own',w<.002 and same and flip==-1)
odd=[bo[str(i)][0][1] for i in range(1,29,2)]; even=[bo[str(i)][0][1] for i in range(2,29,2)]; ok('odd contacts are the upper row: the gold of the tongue looks up there',min(odd)>max(even))
lcd={a.GetNumber():(Y.back('bone',*XY(a.GetPosition())),a.GetNetname()) for a in FB['J7'].Pads()}; ok('display connector: contact 1 on the right, odd contacts above',lcd['1'][0][0]>lcd['28'][0][0] and lcd['1'][0][1]>lcd['2'][0][1])
# ==== the rigid panel ====
seg=cuts(B); w=off([Y.put(n,Y.PC[n]['g']) for n in Y.NAMES],seg); print(f'    outlines of skeleton, floor and ears: up to {w:.2f} mm away from the cut lines (that is at the bridges)')
R=Y.rings(); g=max(polygonize(unary_union(seg)),key=lambda q:q.area); hol=[Polygon(i) for i in g.interiors]; sol=Polygon(g.exterior).difference(unary_union(hol)); miss=sum(Y.rect(n).difference(sol).difference(unary_union([Y.put('floor',s) for s in Y.SLOTS])).area for n in Y.NAMES); extra=unary_union([Y.rect(n,0).buffer(.3).difference(Y.rect(n)) for n in Y.NAMES]).difference(unary_union([Point(p).buffer(3.4) for _,p,_ in Y.TAB])).intersection(sol).area
ok(f'panel: the four pieces are whole (missing {miss:.3f} mm2), only inner corners keep a little more ({extra:.2f} mm2)',miss<.05 and extra<4)
bi=[XY(a.GetPosition()) for a in FB['BITES'].Pads()]; w=max(min(LineString(s.coords).distance(Point(p)) for s in [Y.rect(n).exterior for n in Y.NAMES]) for p in bi); ok(f'{len(bi)} breaking holes sit on the edges of the pieces, {w:.2f} mm off at most',w<.3 and len(bi)==5*len(Y.TAB))
P=lambda r:{a.GetNumber():(XY(a.GetPosition()),a.GetNetname()) for a in FB[r].Pads()}
for f,s in(('J2','J4'),('J3','J5')): p,q=P(f),P(s); w=max(abs(Y.back('floor',*p[i][0])[0]-Y.back('bone',*q[i][0])[0]) for i in '1234'); ok(f'feet {f} and {s}: pads beside each other ({w:.3f} mm), {", ".join(q[i][1] for i in "1234")}',w<.002 and all(p[i][1]==q[i][1]+'_F' for i in '1234'))
sl=[Y.put('floor',s) for s in Y.SLOTS]; clear=[]
for s in Y.SLOTS:
    foot=box(s.centroid.x-3.0,-1.8,s.centroid.x+3.0,-.2); clear.append(min(s.exterior.distance(Point(p)) for p in foot.exterior.coords) if s.contains(foot) else -1)
ok(f'the feet (6.0 x 1.6 mm) pass through the slots, {min(clear):.2f} mm of air at the corners',min(clear)>.05)
ok('nothing is unconnected on the panel',B.GetConnectivity().GetUnconnectedCount(False)==0)
kids={str(kk):v for kk,v in d.S3PIN.items()}; J=json.load(open(Y.DATA+'/pins.json')); gp={int(d.S3PIN[int(a.GetNumber())]):a.GetNetname() for a in FB['U3'].Pads() if a.GetNumber() and int(a.GetNumber()) in d.S3PIN}
ok('pins.json, which the program reads, is what the board has: touch, buses, taps',all(gp[g_]=='TOUCH_'+n for n,g_ in J['touch'].items()) and all(gp[g_]==n for n,g_ in J['gpio'].items()) and all(next(a.GetNetname() for a in FB['U4'].Pads() if a.GetNumber()==str(p))=='E_'+t for p,t in zip(d.PINS,J['tap'])))
print('NG',len(NG)); sys.exit(bool(NG))
