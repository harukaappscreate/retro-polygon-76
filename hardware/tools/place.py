# Puts every part in its place (with KiCad itself), so that pads, courtyards and overlaps are the real ones
import pcbnew, math, sys, functools
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity
import design as d, layout as Y
MM=lambda v:pcbnew.FromMM(float(v)); T=pcbnew.ToMM; LIBP='../lib/PolyParts.pretty'
V=lambda x,y:pcbnew.VECTOR2I(MM(round(float(x),4)),MM(round(float(y),4)))
_b=pcbnew.BOARD(); _b.SetCopperLayerCount(4)
def poly(ps): return unary_union([Polygon([(T(ps.Outline(i).CPoint(k).x),T(ps.Outline(i).CPoint(k).y)) for k in range(ps.Outline(i).PointCount())]).buffer(0) for i in range(ps.OutlineCount())])
def load(name,pos,rot=0,side='F'):
    f=pcbnew.FootprintLoad(LIBP,name); _b.Add(f); f.SetPosition(V(*pos))
    if rot: f.SetOrientationDegrees(rot)
    if side=='B': f.Flip(V(*pos),False)
    return f
def pads(f):                                                             # mask: 1 = front, 2 = inside, 4 = back
    o=[]
    for a in f.Pads():
        ps=pcbnew.SHAPE_POLY_SET(); a.TransformShapeToPolygon(ps,pcbnew.F_Cu if a.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu,0,MM(.005))
        m=(1 if a.IsOnLayer(pcbnew.F_Cu) else 0)|(4 if a.IsOnLayer(pcbnew.B_Cu) else 0); p=a.GetPosition(); dr=a.GetDrillSize()
        k={pcbnew.PAD_ATTRIB_SMD:'smd',pcbnew.PAD_ATTRIB_PTH:'pth',pcbnew.PAD_ATTRIB_NPTH:'npth'}[a.GetAttribute()]
        o.append(dict(n=a.GetNumber(),t=k,mask=m,x=T(p.x),y=T(p.y),w=T(a.GetSize().x),h=T(a.GetSize().y),a=a.GetOrientation().AsDegrees(),shape=a.GetShape(),poly=poly(ps),drill=(T(dr.x),T(dr.y)),paste=a.IsOnLayer(pcbnew.F_Paste)))
    return o
def court(f,side='F'):
    f.BuildCourtyardCaches() if hasattr(f,'BuildCourtyardCaches') else None
    ps=f.GetPolyCourtyard(pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd) if hasattr(f,'GetPolyCourtyard') else f.GetCourtyard(pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd)
    return poly(ps) if ps.OutlineCount() else None
@functools.lru_cache(None)
def raw(name,rot,side='F'):
    f=load(name,(0,0),rot,side); ps=pads(f); c=court(f,side)
    if 'WROOM' in name: assert rot==270; c=box(-13.4,-9.8,13.1,9.8)    # no radio is used, so the wide free area at the antenna is not needed
    return ps,(c if c is not None else unary_union([a['poly'] for a in ps]))
def put(p):
    ps,c=raw(p['fp'].split(':')[1],p['rot'],p['side']); x,y=p['pos']
    p['pads']=[{**a,'x':a['x']+x,'y':a['y']+y,'poly':affinity.translate(a['poly'],x,y)} for a in ps]; p['court']=affinity.translate(c,x,y)
for p in d.PARTS:
    if p['pos']: put(p)
back=Y.back
if __name__=='__main__':
    err=[]
    for i,a in enumerate(d.PARTS):
        bd=Y.rect(a['on']); c=a['court']
        if a['kind'] not in('USB','FOOT') and not bd.buffer(-.4).contains(c): err.append(('edge',a['ref'],a['value'],a['xy'],round(c.difference(bd.buffer(-.4)).area,2)))
        for b in d.PARTS[i+1:]:
            if a['on']==b['on'] and a['side']==b['side'] and c.intersection(b['court']).area>.002: err.append(('overlap',a['ref'],a['value'],a['xy'],b['ref'],b['value'],b['xy'],[round(v,2) for v in c.intersection(b['court']).bounds]))
    print('parts',len(d.PARTS),'problems',len(err)); [print('  ',e) for e in err[:60]]
