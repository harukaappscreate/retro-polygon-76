# The numbers of the rigid panel: where skeleton, ears and floor lie on it, the slots between them, bridges and breaking holes. The shapes come from ../../shape/data
# a board's own millimetres (skeleton and ears: x right, z up, seen from the front; floor: x right, y to the back, seen from above) -> panel millimetres (x right, y down, as in KiCad)
import json, os, math
import ezdxf
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(HERE,'..','..','shape','data'); J=json.load(open(DATA+'/figure.json')); T=1.6
def dx(f,layer): return [Polygon([p[:2] for p in e.get_points()]) for e in ezdxf.readfile(f'{DATA}/{f}.dxf').modelspace() if e.dxf.layer==layer and e.dxftype()=='LWPOLYLINE']
BONE=dx('bone','EDGE')[0]; EARS=sorted(dx('bone','EAR_EDGE'),key=lambda p:p.centroid.x); FLOOR=dx('floor','EDGE')[0]
SLOTS=[LineString([(g.centroid.x-2.6,g.centroid.y),(g.centroid.x+2.6,g.centroid.y)]).buffer(1.0,24) for g in dx('floor','SLOT_NPTH')]      # for a cutter of 2 mm: round ends, 7.2 mm long, so that the foot of 6.0 x 1.6 mm passes
GAP=2.0; RAIL=5.0; W=134.0
# piece: outline in its own millimetres, offset (own + offset, then y turned over), turn in degrees around its own centre
PC={'bone':dict(g=BONE,ox=W/2,top=RAIL+GAP,rot=0),'floor':dict(g=FLOOR,ox=W/2,top=0,rot=0),'ear L':dict(g=EARS[0],ox=0,top=0,rot=0),'ear R':dict(g=EARS[1],ox=0,top=0,rot=0)}
def setp(n,cx,cy): b=PC[n]['g'].bounds; PC[n].update(ox=cx-(b[0]+b[2])/2,oy=cy+(b[1]+b[3])/2)       # centre of the piece on the panel
b=BONE.bounds; hb=b[3]-b[1]; hf=FLOOR.bounds[3]-FLOOR.bounds[1]; STRIP=4.0
setp('bone',W/2,RAIL+GAP+hb/2); yf=RAIL+GAP+hb+GAP+STRIP+GAP; setp('floor',W/2,yf+hf/2); H=round(yf+hf+GAP+RAIL,2)
setp('ear L',W/2-37,RAIL+GAP+hb-29); setp('ear R',W/2+37,RAIL+GAP+hb-29)
NAMES=list(PC)
def at(n,x,y): q=PC[n]; return q['ox']+x,q['oy']-y
def back(n,x,y): q=PC[n]; return x-q['ox'],q['oy']-y                    # panel -> millimetres of the board
def turn(n): return 0
def put(n,g): q=PC[n]; return affinity.affine_transform(g,[1,0,0,-1,q['ox'],q['oy']])
def rect(n,g=0): r=put(n,PC[n]['g']); return r.buffer(g,join_style=2) if g else r
# ---- bridges: point near the edge of a piece (its own millimetres) and width. The nearest point of the outline is taken
TABS=[('bone',-16,134),('bone',16,134),('bone',-24.5,122),('bone',24.5,122),('bone',-54.5,64.5),('bone',54.5,64.5),('bone',-33,61),('bone',33,61),('bone',-7,30),('bone',7,30),
 ('floor',-60,-28),('floor',60,-28),('floor',-60,10),('floor',60,10),('floor',-30,-40),('floor',30,-40),('floor',-42,32),('floor',45,32)]
for s,n in((-1,'ear L'),(1,'ear R')): TABS+=[(n,s*19.2,122.8),(n,s*25.2,144.6),(n,s*35.5,150.5)]
TW=4.0; HOLES=5; PITCH=.85; DR=.5
def tabs():                                                             # (piece, foot on the outline, unit vector outwards), panel millimetres
    o=[]
    for n,x,y in TABS:
        r=rect(n).exterior; p=Point(at(n,x,y)); s=r.project(p); a=r.interpolate(s); e,f=r.interpolate((s-1.2)%r.length),r.interpolate((s+1.2)%r.length); t=(f.x-e.x,f.y-e.y); l=math.hypot(*t); u=(t[1]/l,-t[0]/l)
        if rect(n).contains(Point(a.x+u[0]*.3,a.y+u[1]*.3)): u=(-u[0],-u[1])
        o.append((n,(a.x,a.y),u))
    return o
TAB=tabs()
def bites():
    o=[]
    for n,(x,y),u in TAB:
        for i in range(HOLES): k=(i-(HOLES-1)/2)*PITCH; o.append((round(x-u[1]*k-u[0]*.05,3),round(y+u[0]*k-u[1]*.05,3)))
    return o
def bridge(n,p,u): x,y=p; c=[(-.6,-TW/2),(GAP+.6,-TW/2),(GAP+.6,TW/2),(-.6,TW/2)]; return Polygon([(x+u[0]*a-u[1]*k,y+u[1]*a+u[0]*k) for a,k in c])
PIECES=unary_union([rect(n) for n in NAMES])
def panel():                                                            # one plate with slots
    sheet=box(0,0,W,H).buffer(-1.5).buffer(1.5); slot=PIECES.buffer(GAP,resolution=24).difference(PIECES)
    waste=sheet.difference(PIECES.buffer(GAP,resolution=24)); waste=waste.buffer(-1.0).buffer(1.0); keep=[g for g in getattr(waste,'geoms',[waste])]; main=max(keep,key=lambda g:g.area); main=unary_union([g for g in keep if g.area>60])
    br=unary_union([bridge(*t) for t in TAB]); g=unary_union([main,PIECES,br]); g=g.buffer(-.02).buffer(.02)
    g=g.buffer(.95,resolution=16).buffer(-.95,resolution=16)            # inner corners for a cutter of 2 mm in the waste; the pieces keep their own outline
    g=unary_union([g.difference(PIECES.buffer(.001)),PIECES]) if False else g
    for s in SLOTS: g=g.difference(put('floor',s))
    return g
def rings(): g=panel(); g=max(getattr(g,'geoms',[g]),key=lambda q:q.area); return [Polygon(g.exterior)]+[Polygon(i) for i in g.interiors if Polygon(i).area>.5]
if __name__=='__main__':
    g=panel(); print('panel',W,'x',H,g.geom_type,'parts',len(getattr(g,'geoms',[g])),'openings',len(rings())-1,'bridges',len(TAB),'holes',len(bites()))
    d=max((Point(p).distance(PIECES.boundary) for n in NAMES for p in rect(n).exterior.coords),default=0)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f,a=plt.subplots(figsize=(7,12)); 
    for q in getattr(g,'geoms',[g]): a.fill(*q.exterior.xy,color='#ccd'); [a.fill(*i.xy,color='w') for i in q.interiors]
    for n in NAMES: a.plot(*rect(n).exterior.xy,'k',lw=.6)
    for x,y in bites(): a.plot(x,y,'r.',ms=1.5)
    a.set_aspect('equal'); a.invert_yaxis(); plt.savefig('/tmp/panel.png',dpi=90)
