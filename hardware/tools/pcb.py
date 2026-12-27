# What both boards need: a new KiCad 7 board, nets, parts, wires, filled shapes, letters (my own 6 x 6 dot font)
import json, math, re, pcbnew
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity
from pcbnew import VECTOR2I
OX,OY=20.0,20.0; MM=lambda v:pcbnew.FromMM(float(v))
def V(x,y): return VECTOR2I(MM(round(float(OX+x),4)),MM(round(float(OY+y),4)))
F,B,I1,I2=pcbnew.F_Cu,pcbnew.B_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu; FS,BS,FM,BM=pcbnew.F_SilkS,pcbnew.B_SilkS,pcbnew.F_Mask,pcbnew.B_Mask; E=pcbnew.Edge_Cuts
F6={}
for m in re.finditer(r'ENCODING (\d+)\n.*?BBX (\d+) (\d+) (-?\d+) (-?\d+)\nBITMAP\n(.*?)ENDCHAR',open('haruka_apps_6x6.bdf',encoding='utf8').read(),re.S):
    f=[0]*6; h,yo=int(m[3]),int(m[5]); top=5-(yo+h)
    for i,r in enumerate(m[6].split()):
        if 0<=top+i<6: f[top+i]=int(r,16)>>int(m[4])>>2
    F6[chr(int(m[1]))]=f
def text(t,x,y,px=.2,align='c',rot=0,mirror=False):                      # panel millimetres, y down; (x, y) = middle of the line
    w=(len(t)*6-1)*px; x0=-w/2 if align=='c' else -w if align=='r' else 0; o=[]
    for r in range(6):
        row=[F6.get(ch,F6['?'])[r]>>(5-c)&1 for ch in t for c in range(6)]; c=0
        while c<len(row):
            if row[c]:
                e=c
                while e<len(row) and row[e]: e+=1
                o.append(box(x0+c*px,(r-2.5)*px,x0+e*px,(r-1.5)*px)); c=e
            else: c+=1
    g=unary_union(o)
    if mirror: g=affinity.scale(g,-1,1,origin=(0,0))
    return affinity.translate(affinity.rotate(g,-rot,origin=(0,0)),x,y)
class Board:
    def __init__(s,name,layers,thick,edge_clear=.3,track=.15,clear=.15,hole=.25,W=0,H=0):
        s.name=name; s.b=b=pcbnew.BOARD(); b.SetCopperLayerCount(layers); ds=b.GetDesignSettings(); ds.SetBoardThickness(MM(thick)); ds.SetAuxOrigin(V(0,H)); ds.SetGridOrigin(V(0,H)); ds.m_TrackMinWidth=MM(track); ds.m_ViasMinSize=MM(.6); ds.m_MinThroughDrill=MM(.2); ds.m_MinClearance=MM(clear)
        ds.m_CopperEdgeClearance=MM(edge_clear); ds.m_HoleToHoleMin=MM(.25); ds.m_HoleClearance=MM(hole); ds.m_SilkClearance=0; k=ds.m_NetSettings.m_DefaultNetClass; k.SetClearance(MM(clear)); k.SetTrackWidth(MM(.2)); k.SetViaDiameter(MM(.6)); k.SetViaDrill(MM(.3)); s.nets={}; s.n=dict(track=0,via=0)
        s.rec=json.load(open(f'records_{name}.json'))
    def net(s,n):
        if n not in s.nets: i=pcbnew.NETINFO_ITEM(s.b,n); s.b.Add(i); s.nets[n]=i
        return s.nets[n]
    def fp(s,name,pos,rot=0,ref='',art=False,side='F'):
        f=pcbnew.FootprintLoad('../lib/PolyParts.pretty',name); f.SetFPID(pcbnew.LIB_ID('PolyParts',name)); f.SetReference(ref); s.b.Add(f); f.SetPosition(V(*pos))
        if rot: f.SetOrientationDegrees(rot)
        if side=='B': f.Flip(V(*pos),False)
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
        if art: f.SetAttributes(f.GetAttributes()|pcbnew.FP_BOARD_ONLY|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        return f
    def parts(s,PARTS):
        for p in PARTS:
            f=s.fp(p['fp'].split(':')[1],p['pos'],p['rot'],p['ref'],side=p['side']); f.SetValue(p['value']); r=s.rec[p['ref']]; f.SetPath(pcbnew.KIID_PATH('/'+r['sheet']+'/'+r['sym'])); f.SetProperty('Sheetname',r['sheetname']); f.SetProperty('Sheetfile',r['sheetfile'])
            if p['mpn']: f.SetProperty('MPN',p['mpn'])
            if p['nobom']: f.SetAttributes(f.GetAttributes()|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
            for a in f.Pads():
                n=p['pins'].get(a.GetNumber())
                if n: a.SetNet(s.net(n))
    def shp(s,layer,w,kind): q=pcbnew.PCB_SHAPE(s.b); q.SetLayer(layer); q.SetWidth(MM(w)); q.SetShape(kind); return q
    def line(s,layer,a,c,w): q=s.shp(layer,w,pcbnew.SHAPE_T_SEGMENT); q.SetStart(V(*a)); q.SetEnd(V(*c)); s.b.Add(q)
    def ring(s,pts):                                                     # a closed cut line
        p=[]
        for c in pts:
            c=V(*c)
            if not p or math.hypot(c.x-p[-1].x,c.y-p[-1].y)>=MM(.012): p.append(c)
        while math.hypot(p[0].x-p[-1].x,p[0].y-p[-1].y)<MM(.012): p.pop()
        for a,c in zip(p,p[1:]+p[:1]): q=s.shp(E,.1,pcbnew.SHAPE_T_SEGMENT); q.SetStart(a); q.SetEnd(c); s.b.Add(q)
    def track(s,n,l,a,c,w):
        if math.dist(a,c)<.004: return
        t=pcbnew.PCB_TRACK(s.b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(l); t.SetNet(s.net(n)); s.b.Add(t); s.n['track']+=1
    def via(s,n,a): v=pcbnew.PCB_VIA(s.b); v.SetPosition(V(*a)); v.SetDrill(MM(.3)); v.SetWidth(MM(.6)); v.SetNet(s.net(n)); s.b.Add(v); s.n['via']+=1
    def zone(s,layer,n,g,clr=.2,mw=.25):
        z=pcbnew.ZONE(s.b); z.SetLayer(layer); z.SetNet(s.net(n)); o=z.Outline(); o.NewOutline()
        for x,y in list(g.exterior.coords)[:-1]: c=V(x,y); o.Append(c.x,c.y)
        z.SetLocalClearance(MM(clr)); z.SetMinThickness(MM(mw)); z.SetThermalReliefGap(MM(.25)); z.SetThermalReliefSpokeWidth(MM(.4)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); s.b.Add(z); return z
    def geo(s,g,layer,least=.004):                                       # filled shapes without a net: print, mask, copper islands
        k=0
        for g_ in (g.geoms if hasattr(g,'geoms') else [g]):
            if g_.is_empty or g_.geom_type!='Polygon' or g_.area<least: continue
            ps=pcbnew.SHAPE_POLY_SET(); ps.NewOutline(); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4))) for x,y in list(g_.exterior.coords)[:-1]]
            for h in g_.interiors: hi=ps.NewHole(0); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4)),0,hi) for x,y in list(h.coords)[:-1]]
            ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
            for i in range(ps.OutlineCount()): one=pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i)); q=s.shp(layer,0,pcbnew.SHAPE_T_POLY); q.SetFilled(True); q.SetPolyShape(one); s.b.Add(q); k+=1
        return k
    def way(s,x,y):                                                       # PCBWay puts the order number here
        t=pcbnew.PCB_TEXT(s.b); t.SetText('WayWayWay'); t.SetLayer(BS); t.SetTextSize(VECTOR2I(MM(1.5),MM(1.5))); t.SetTextThickness(MM(.2)); t.SetMirrored(True); t.SetPosition(V(x,y)); s.b.Add(t)
    def save(s): s.b.Save('../'+s.name+'.kicad_pcb'); print(s.name,'saved',s.n)
