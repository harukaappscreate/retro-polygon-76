# RETRO POLYGON 76, the flexible skin: the one list of its parts and wires, made from ../../shape/data. There are no parts to solder. The "parts" are:
#   SE1 to SE79  the 79 edges that get closed. Two rivets (plated holes) sit on one side of an edge, two golden dots on the tab that slides under it. Solder joins them
#   AU1 to AU10  the golden areas that feel a finger.   J1  the end of the tongue, which goes into the connector of the skeleton
import json, math, os, re
import ezdxf
from shapely import affinity
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, polylabel
NAME='retro-polygon-76-skin'; TITLE='RETRO POLYGON 76 - skin'; DATE='2026-12-28'; REV='0.1'; L='PolyParts'
DATA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','shape','data'); J=json.load(open(DATA+'/figure.json')); M=J['mesh']; W,H=M['size']; MS=ezdxf.readfile(DATA+'/mesh.dxf').modelspace()
at=lambda p:(p[0],H-p[1])                                                # sheet seen from the printed side, y up -> KiCad, y down
def polys(layer): return [[at(p[:2]) for p in e.get_points()] for e in MS if e.dxf.layer==layer and e.dxftype()=='LWPOLYLINE']
def circles(layer): return [(at((e.dxf.center.x,e.dxf.center.y)),e.dxf.radius) for e in MS if e.dxf.layer==layer and e.dxftype()=='CIRCLE']
def area(layer):                                                          # outer rings and the holes in them are separate lines in the DXF
    R=sorted((Polygon(g).buffer(0) for g in polys(layer)),key=lambda g:-g.area); o=Polygon(); add_=[]; sub=[]
    for i,g in enumerate(R): p=g.representative_point(); (sub if sum(q.contains(g.buffer(-.01)) for q in R[:i])%2 else add_).append(g)
    return unary_union(add_).difference(unary_union(sub))
SEAMS=M['seams']; PIN={p['pin']:p['net'] for p in M['pins']}
LOOP=polys('LOOP_B_CU'); WIRE=polys('WIRES_B_CU'); VIA=[c for c,r in circles('TOUCH_VIA')]
RV={(s['id'],i):at(p) for s in SEAMS for i,p in enumerate((s['rivets'][0],s['rivets'][-1])[:len(s['rivets'])])}       # long edges have a third rivet in the middle, which only holds
# ---- names of the pieces of the line: T0 to T15 where a tap meets it, else E1, E2 ... in the order along the line
tipx={p['pin']:p for p in M['pins']}; ff=next(f for f in M['faces'] if f['name']=='face_front')
def pin_of(w):                                                          # the tongue hangs in the window; contact 1 is on the viewer's right. The sheet shows the face upside down
    xs=sorted(v[-1][0] for v in WIRE); return xs.index(w[-1][0])+2       # contacts 2 .. 27 from left to right on the sheet
WN=[PIN[pin_of(w)] for w in WIRE]; assert sorted(WN)==sorted(v for v in PIN.values() if v!='GND')
def touch(a,b): return LineString(a).distance(LineString(b))<.02
ORDER=[k for l in M['links'] for k in l]                                  # the 72 edges that count, in the order along the line
LN=[None]*len(LOOP)
for i,l in enumerate(LOOP):
    t=[n for w,n in zip(WIRE,WN) if n[0]=='T' and touch(l,w)]; assert len(t)<2,t
    if t: LN[i]=t[0]
hole=lambda i:[k for k,p in RV.items() if min(math.dist(p,LOOP[i][0]),math.dist(p,LOOP[i][-1]))<.01]
at_hole={k:i for i in range(len(LOOP)) for k in hole(i)}; n=0; done=set()
for k in ORDER:                                                          # walk along the line and give numbers
    for r in(0,1):
        i=at_hole[(k,r)]
        if LN[i] is None and i not in done: done.add(i)
free=[i for i in range(len(LOOP)) if LN[i] is None]; key=lambda i:min(ORDER.index(k) for k,_ in hole(i)); free.sort(key=key)
for j,i in enumerate(free): LN[i]=f'E{j+1}'
assert None not in LN and len(set(LN))==len(LN)
for i,l in enumerate(LOOP):                                              # the two ends at the gap of the line stop at their tap
    if len(hole(i))==1:
        w=next(w for w,n in zip(WIRE,WN) if n==LN[i]); L_=LineString(l); s_=L_.project(Point(w[0])); h_=RV[hole(i)[0]]; from_start=math.dist(l[0],h_)<.01
        from shapely.ops import substring
        LOOP[i]=list((substring(L_,0,s_) if from_start else substring(L_,s_,L_.length)).coords)
# ---- the parts
PARTS=[]; mid=lambda p,q:((p[0]+q[0])/2,(p[1]+q[1])/2)
def add(ref,sym,val,fp,pins,block,pos,grp,lib=L,kind=None): PARTS.append(dict(ref=ref,lib=lib,sym=sym,value=val,fp=L+':'+fp,pins=pins,block=block,pos=pos,rot=0,side='F',kind=kind or fp,mpn='',nobom=True,grp=grp))
TIP=(sum(w[-1][0] for w in WIRE)/len(WIRE),WIRE[0][-1][1]); TL=M['tongue']['length']; STIFF=Polygon(polys('TONGUE_STIFFENER')[0]); END=max((abs(y-TIP[1]),y) for x,y in STIFF.exterior.coords)[1]; up=1 if END>TIP[1] else -1
END=max(STIFF.bounds[1],STIFF.bounds[3],key=lambda y:-abs(y-TIP[1])) if STIFF.contains(Point(TIP)) else END
add('J1','Conn_01x28','tongue, into the skeleton','Tongue_28',{str(i):(None if n=='GND' else n) for i,n in PIN.items()},'TONGUE',(round(TIP[0],3),0),'The end of the tongue: 28 gold contacts on the back, 0.5 mm apart. A stiffener on the front makes it 0.3 mm thick. Contacts 1 and 28 meet GND in the connector and end here',lib='Connector_Generic',kind='TONGUE')
GOLD=polys('TOUCH_CU'); TN=[n for n in PIN.values() if n!='GND' and n[0]!='T']
FACE={f['name']:Polygon([at(p) for p in f['sheet']]) for f in M['faces']}
def owner(g): c=Polygon(g).representative_point(); return next(n for n,t in M['touch'].items() if any(FACE[f].buffer(.01).contains(c) for f in t['faces']))
AREA={}; 
SLITS=unary_union([Polygon(g) for g in polys('EDGE') if Polygon(g).area<400]).buffer(.40,24)
def flatp(q):                                                            # a pad can have no hole: cut the plate through the middle of the opening, the halves overlap a little
    if not q.interiors: return [q]
    c=Polygon(q.interiors[0]).centroid; a=box(-999,-999,c.x+.1,999); b=box(c.x-.1,-999,999,999)
    return [z for h in(a,b) for k in getattr(q.intersection(h),'geoms',[q.intersection(h)]) if not k.buffer(-.25).is_empty for z in flatp(k)]
for g in GOLD:
    q=Polygon(g).difference(SLITS); AREA.setdefault(owner(g),[]).extend([list(z.exterior.coords)[:-1] for k in getattr(q,'geoms',[q]) if k.area>1 for z in flatp(k)])
assert len(AREA)==10
for i,n in enumerate(TN): v=at(M['touch'][n]['via']); add(f'AU{i+1}','TestPoint',n,'Touch_'+n,{'1':n},'TONGUE',(round(v[0],3),round(v[1],3)),'Golden areas that feel a finger',lib='Connector',kind='TOUCH')
for li,link in enumerate(M['links']):
    for k in link:
        s=SEAMS[k]; a,b=(LN[at_hole[(k,r)]] for r in(0,1))
        add(f'SE{k+1}','Seam',f"{s['tab_on']} / {s['over']}",f'Seam_{k+1:02d}',{'1':a,'2':b,'3':None},'EDGES',tuple(round(v,3) for v in RV[(k,0)]),f'Link {li+1}, between tap T{li} and tap T{li+1}: closed when all of these edges are soldered',kind='SEAM')
ZONES=unary_union([Polygon(z) for z in polys('BEND_ZONE')]).buffer(.05)      # nothing that gets nickel or solder goes in here
SINGLE=[s for s in SEAMS if len(s['rivets'])==1]
PWR_FLAGS=[]; SRC_SYM=sorted({(p['lib'],p['sym']) for p in PARTS}); SRC_FP=[]
for p in PARTS: p['lib']=L
wire=lambda n:n
# ---- symbol and footprints, used by make_lib.py
def seam_symbol(S):
    fn=lambda t:[t,[S('effects'),[S('font'),[S('size'),1.0,1.0]]]]; prop=lambda k,v,x,y,h=False:[S('property'),k,v,[S('at'),x,y,0],[S('effects'),[S('font'),[S('size'),1.27,1.27]],*([S('hide')] if h else [])]]
    st=lambda w=.254:[S('stroke'),[S('width'),w],[S('type'),S('default')]]; cir=lambda x,y:[S('circle'),[S('center'),x,y],[S('radius'),.6],st(),[S('fill'),[S('type'),S('none')]]]
    line=lambda *p:[S('polyline'),[S('pts'),*[[S('xy'),*q] for q in p]],st(),[S('fill'),[S('type'),S('none')]]]
    pin=lambda n,x,y,r:[S('pin'),S('passive'),S('line'),[S('at'),x,y,r],[S('length'),2.31 if n=='3' else 2.54],[S('name'),*fn({'1':'rivet','2':'rivet','3':'tab'}[n])],[S('number'),*fn(n)]]
    return [S('symbol'),'Seam',[S('pin_names'),[S('offset'),0],S('hide')],[S('in_bom'),S('no')],[S('on_board'),S('yes')],prop('Reference','SE',0,3.0),prop('Value','Seam',0,-5.5),prop('Footprint','',0,0,True),prop('Datasheet','~',0,0,True),prop('ki_description','Edge that is closed with solder: two rivets on one side, a bridge on the tab under it. Open as delivered',0,0,True),
      [S('symbol'),'Seam_0_1',cir(-1.9,0),cir(1.9,0),line((-2.6,-1.5),(-2.6,-.9),(-1.2,-.9),(-1.2,-1.5),(1.2,-1.5),(1.2,-.9),(2.6,-.9),(2.6,-1.5))],[S('symbol'),'Seam_1_1',pin('1',-5.08,0,0),pin('2',5.08,0,180),pin('3',0,-3.81,90)]]
SYM={'Seam':seam_symbol}
_real=[(l,n) for l,n in SRC_SYM if n!='Seam']; SRC_SYM=_real+[(L,'Seam')]
def footprints(g):
    fp,pad,custom,FCM,BCM,HAND,ART,S=(g[k] for k in('fp','pad','custom','FCM','BCM','HAND','ART','S'))
    rel=lambda pts,o:[(round(x-o[0],4),round(y-o[1],4)) for x,y in pts]; ex=lambda q:list(q.exterior.coords)[:-1]
    def mask(x,y,r): return pad('','smd','circle',x,y,2*r,2*r,('F.Mask',))
    def riv(n,x,y): return pad(n,'thru_hole','circle',x,y,M['rivet']['pad'],M['rivet']['pad'],('*.Cu','*.Mask'),(M['rivet']['hole'],))
    for p in PARTS:
        n=p['fp'].split(':')[1]; o=p['pos']
        if p['kind']=='SEAM':
            s=SEAMS[int(p['ref'][2:])-1]; r=[rel([at(q)],o)[0] for q in s['rivets']]; t=[rel([at(q)],o)[0] for q in s['tab_pads']]; R=s['tab_pad_d']/2
            away=affinity.translate(ZONES,-o[0],-o[1]); bar=unary_union([Point(q).buffer(R+.02,16) for q in t]+[LineString(t).buffer(.35)]).difference(away); win=lambda q:custom('',*q,ex(Point(q).buffer(R,16).difference(away).simplify(.004)),('F.Mask',),1.0); b=[riv('1',*r[0]),riv('2',*r[-1])]+[riv('',*q) for q in r[1:-1]]+[custom('3',*t[0],ex(bar.simplify(.004)),('F.Cu',),1.0)]+[win(q) for q in t]
            fp(n,f"Edge {p['value']}: rivets 1 and 2 (hole 1.0, copper 1.8) on {s['over']}, the bridge 3 on the tab of {s['tab_on']}",b,HAND)
        if p['kind']=='TOUCH':
            b=[pad('1','thru_hole','circle',0,0,.6,.6,('*.Cu',),(.3,))]
            for q in AREA[p['value']]: q=Polygon(q); c=polylabel(q,.1); b.append(custom('1',*rel([(c.x,c.y)],o)[0],rel(ex(q.simplify(.002)),o),('F.Cu',),.5))
            b=[pad(*a) if isinstance(a,tuple) else a for a in b]; fp(n,f"Golden area {p['value']}, on {len(AREA[p['value']])} plates",b,HAND)
        if p['kind']=='TONGUE':
            y0=END; d=1 if TIP[1]>END else -1
            fp(n,'End of the tongue: 28 contacts, 0.35 x 4.0 mm, 0.5 mm apart, on the back',[pad(str(i),'smd','rect',round((i-1)*.5-6.75,3),round(y0+d*2.31,3),.35,4.0,BCM) for i in range(1,29)],HAND)
    for s in SINGLE:
        o=at(s['rivets'][0]); t=rel([at(s['tab_pads'][0])],o)[0]; R=s['tab_pad_d']/2
        fp(f"Seam_{s['id']+1:02d}",f"Edge {s['tab_on']} / {s['over']}: too short for two rivets, it only holds",[riv('',0,0)]+[custom('',*t,ex(Point(t).buffer(R+e,16).difference(affinity.translate(ZONES,-o[0],-o[1])).simplify(.004)),(l,),1.0) for e,l in((.02,'F.Cu'),(0,'F.Mask'))],ART)
if __name__=='__main__':
    print(len(PARTS),'parts; line',len(LOOP),'pieces,',sum(n[0]=='T' for n in LN),'with a tap; tongue ends at y',END,'wires end at',TIP,'stiffener',STIFF.bounds); print([ (w[-1][0],n) for w,n in zip(WIRE,WN)][:4])
