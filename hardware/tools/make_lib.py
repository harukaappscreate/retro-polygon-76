# Symbols and footprints for both boards. The standard ones are copied too, so they look the same in every version of KiCad
import os, shutil, copy, math, uuid, random
from sexp import *
import libinfo, design as d, layout as Y
OUT='../lib/'; PT=OUT+'PolyParts.pretty/'; shutil.rmtree(PT,ignore_errors=True); os.makedirs(PT); S=Sym; N='from_my_earlier_boards/'
_R=random.Random(76); U=lambda:str(uuid.UUID(int=_R.getrandbits(128),version=4)); G=2.54
own=[]
import design_skin as k_
def bma():                                                              # BMA456: a box with the names of the data sheet
    P={1:('SDO','input'),2:('SDX','bidirectional'),3:('VDDIO','power_in'),4:('ASDA','bidirectional'),5:('INT1','output'),6:('INT2','output'),7:('VDD','power_in'),8:('GNDIO','power_in'),9:('GND','power_in'),10:('CSB','input'),11:('ASCL','output'),12:('SCX','input')}
    prop=lambda k,v,x,y,h=False:[S('property'),k,v,[S('at'),x,y,0],[S('effects'),[S('font'),[S('size'),1.27,1.27]],*([S('hide')] if h else [])]]
    fn=lambda t:[t,[S('effects'),[S('font'),[S('size'),1.27,1.27]]]]
    pin=lambda n,x,y,r:[S('pin'),S(P[n][1]),S('line'),[S('at'),x,y,r],[S('length'),2.54],[S('name'),*fn(P[n][0])],[S('number'),*fn(str(n))]]
    L_=[(12,5.08),(2,2.54),(1,0),(10,-2.54)]; R_=[(5,5.08),(6,2.54),(4,-2.54),(11,-5.08)]
    b=[pin(n,-10.16,y,0) for n,y in L_]+[pin(n,10.16,y,180) for n,y in R_]+[pin(7,-2.54,12.7,270),pin(3,2.54,12.7,270),pin(9,-2.54,-12.7,90),pin(8,2.54,-12.7,90)]
    return [S('symbol'),'BMA456',[S('pin_names'),[S('offset'),1.016]],[S('in_bom'),S('yes')],[S('on_board'),S('yes')],prop('Reference','U',-7.62,11.43),prop('Value','BMA456',7.62,11.43),prop('Footprint','',0,0,True),prop('Datasheet','~',0,0,True),prop('ki_description','Acceleration sensor, 3 axes, I2C',0,0,True),[S('symbol'),'BMA456_0_1',[S('rectangle'),[S('start'),-7.62,10.16],[S('end'),7.62,-10.16],[S('stroke'),[S('width'),.254],[S('type'),S('default')]],[S('fill'),[S('type'),S('background')]]]],[S('symbol'),'BMA456_1_1',*b]]
for l,n in sorted(set(d.SRC_SYM)|set(k_.SRC_SYM)):
    if n=='BMA456': own.append(bma()); continue
    if l=='PolyParts': own.append(k_.SYM[n](S)); continue
    q=copy.deepcopy(libinfo.resolve(l,n))
    for p in find(q,'property'):
        if p[1]=='Footprint' and p[2]: p[2]='PolyParts:'+p[2].split(':')[-1]
    if n=='MAX98357A':                    # its thermal pad has no type in the standard symbol, and KiCad warns about that
        def fix(x):
            for e in x:
                if isinstance(e,list) and e: (e.__setitem__(1,S('passive')) if e[0]=='pin' and str(e[1])=='unspecified' else fix(e))
        fix(q)
    own.append(q)
open(OUT+'PolyParts.kicad_sym','w').write(dump([S('kicad_symbol_lib'),[S('version'),S('20220914')],[S('generator'),S('kicad_symbol_editor')],*own])+'\n')
ismodel=lambda x:isinstance(x,list) and x and x[0]=='model'
def take(l,n,new=None,nosilk=True,src=None,descr=None,mod=None):
    q=parse(open(src or f'/usr/share/kicad/footprints/{l}.pretty/{n}.kicad_mod').read())[0]; q[1]=new or n
    if nosilk: q=[x for x in q if not(isinstance(x,list) and x and str(x[0]).startswith('fp_') and x[0]!='fp_text' and find1(x,'layer')[1]=='F.SilkS')]
    q=[x for x in q if not(isinstance(x,list) and x and x[0]=='zone')]
    if descr: find1(q,'descr')[1]=descr
    if mod: q=mod(q) or q
    open(PT+(new or n)+'.kicad_mod','w').write(dump(q)+'\n')
ln=lambda x1,y1,x2,y2,ly,w:[S('fp_line'),[S('start'),x1,y1],[S('end'),x2,y2],[S('stroke'),[S('width'),w],[S('type'),S('solid')]],[S('layer'),ly],[S('tstamp'),S(U())]]
rect=lambda x0,y0,x1,y1,ly,w:[ln(*a,ly,w) for a in ((x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0))]
tx=lambda k,v,x,y,s=1:[S('fp_text'),S(k),v,[S('at'),x,y],[S('layer'),'F.Fab'],[S('effects'),[S('font'),[S('size'),s,s],[S('thickness'),s*.15]]],[S('tstamp'),S(U())]]
def pad(n,t,shape,x,y,w,h,layers,drill=None,extra=()): return [S('pad'),n,S(t),S(shape),[S('at'),x,y],[S('size'),w,h]]+([[S('drill'),*drill]] if drill else [])+[[S('layers'),*layers],*extra,[S('tstamp'),S(U())]]
FCM,BCM=('F.Cu','F.Mask'),('B.Cu','B.Mask')
def fp(n,desc,body,attr=('smd',)): open(PT+n+'.kicad_mod','w').write(dump([S('footprint'),n,[S('version'),S('20221018')],[S('generator'),S('pcbnew')],[S('layer'),'F.Cu'],[S('descr'),desc],[S('attr'),*[S(a) for a in attr]],tx('reference','REF**',0,-1.2),tx('value',n,0,1.2),*body])+'\n')
HAND=('exclude_from_pos_files','exclude_from_bom'); ART=('board_only','exclude_from_pos_files','exclude_from_bom')
own3d=lambda n:[S('model'),'${KIPRJMOD}/lib/PolyParts.3dshapes/'+n+'.wrl',[S('offset'),[S('xyz'),0,0,0]],[S('scale'),[S('xyz'),1,1,1]],[S('rotate'),[S('xyz'),0,0,0]]]
def custom(n,x,y,pts,layers,anchor=.3): return pad(n,'smd','custom',x,y,anchor,anchor,layers,extra=([S('options'),[S('clearance'),S('outline')],[S('anchor'),S('circle')]],[S('primitives'),[S('gr_poly'),[S('pts'),*[[S('xy'),round(a-x,4),round(b-y,4)] for a,b in pts]],[S('width'),0],[S('fill'),S('yes')]]]))
def molex():        # Molex drawing SD-52559-049 rev L, "recommended P.C. board pattern", mounting side: pads 0.6 x 1.5, 1.3 between the two rows, nails 0.8 wide and 1.0 beside the last contact. Contact 1 on the left, odd row below
    b=[pad(str(n),'smd','rect',round((n-1)*.5-6.75,3),(1.4 if n%2 else -1.4),.6,1.5,('F.Cu','F.Paste','F.Mask')) for n in range(1,29)]
    b+=[pad('MP','smd','rect',sx*7.75,sy*1.4,.8,1.5,('F.Cu','F.Paste','F.Mask')) for sx in(-1,1) for sy in(-1,1)]
    b+=rect(-9.45,-1.15,9.45,1.15,'F.Fab',.1)+rect(-10.1,-2.4,10.1,2.4,'F.CrtYd',.05)+[own3d('Molex_0525592852')]
    fp('Molex_0525592852','Molex 0525592852, FFC/FPC connector, 28 contacts, 0.5 mm, upright, 3.9 mm high. The gold of the cable looks to the odd row',b)
def foot():         # the end of a leg of the skeleton: 6.0 mm wide, gold on both sides. Origin 1.3 mm below the floor's upper face
    b=[pad(n,'smd','rect',x,0,1.6,1.8,ly) for n,x,ly in(('1',-1.75,FCM),('2',1.75,FCM),('3',-1.75,BCM),('4',1.75,BCM))]
    fp('Foot','Foot of the skeleton: 1, 2 on the front, 3, 4 on the back. Soldered to the floor from below',b+rect(-2.9,-1.15,2.9,1.15,'F.CrtYd',.05),HAND)
def slot():         # the slot in the floor is part of the cut lines; here are the four pads under the floor. y up = to the back
    b=[pad(n,'smd','rect',x,y,1.9,2.6,BCM) for n,x,y in(('1',-1.75,2.65),('2',1.75,2.65),('3',-1.75,-2.65),('4',1.75,-2.65))]
    fp('Floor_Slot','Four pads under the floor beside the slot for a foot: 1, 2 = front of the skeleton, 3, 4 = its back',b+rect(-3.9,-4.1,3.9,4.1,'F.CrtYd',.05),HAND)
def bosch():        # BMA456 data sheet rev 3.6, land pattern: 12 pads on a grid of 0.5 mm, centres at +-0.75 and +-0.25, 0.30 x 0.35, mask opening 0.05 larger
    XY=[(-.75,.75),(-.25,.75),(.25,.75),(.75,.75),(.75,.25),(.75,-.25),(.75,-.75),(.25,-.75),(-.25,-.75),(-.75,-.75),(-.75,-.25),(-.75,.25)]
    b=[pad(str(i+1),'smd','rect',x,y,*((.30,.35) if i+1 not in(5,6,11,12) else (.35,.30)),('F.Cu','F.Paste','F.Mask'),extra=([S('solder_mask_margin'),.05],)) for i,(x,y) in enumerate(XY)]
    fp('Bosch_LGA-12_2x2mm_P0.5mm','Bosch BMA456, LGA-12, 2.0 x 2.0 x 0.65 mm. Contact 1 lower left',b+rect(-1,-1,1,1,'F.Fab',.1)+rect(-1.3,-1.3,1.3,1.3,'F.CrtYd',.05)+[own3d('BMA456')])
def spk():
    b=[pad('1','smd','roundrect',-2,0,2.4,3.2,FCM,extra=([S('roundrect_rratio'),.2],)),pad('2','smd','roundrect',2,0,2.4,3.2,FCM,extra=([S('roundrect_rratio'),.2],))]
    fp('Speaker_Pads','Two pads for the wires of the speaker Same Sky CMS-28528N-L152. 1 = red (+), 2 = black (-)',b+rect(-3.6,-2,3.6,2,'F.CrtYd',.05),HAND)
OWN={'Molex_0525592852':molex,'Foot':foot,'Floor_Slot':slot,'Bosch_LGA-12_2x2mm_P0.5mm':bosch,'Speaker_Pads':spk,'ESP32-S3-WROOM-1_no_radio':lambda:take('','ESP32-S3-WROOM-1_no_radio',src=N+'ESP32-S3-WROOM-1_no_radio.kicad_mod')}
for f in sorted(set(d.SRC_FP)):
    l,n=f.split(':')
    if l=='PolyParts': OWN[n]()
    else: take(l,n)
# ---- only on the board, not in the schematic
def hole(n,dia,desc): fp(n,desc,[pad('','np_thru_hole','circle',0,0,dia,dia,('*.Cu','*.Mask'),(dia,))],ART)
hole('Hole_1.2mm',1.2,'Hole for the sound, without copper')
hole('Tooling_3mm',3.0,'Tooling hole on the frame')
BI=Y.bites(); fp('Bites',f'{len(BI)} holes of 0.5 mm where the pieces break apart, five at each of the {len(Y.TAB)} bridges',[pad('','np_thru_hole','circle',x,y,.5,.5,('*.Cu','*.Mask'),(.5,)) for x,y in BI],ART)
k_.footprints(globals())
open('../sym-lib-table','w').write('(sym_lib_table\n  (version 7)\n  (lib (name "PolyParts")(type "KiCad")(uri "${KIPRJMOD}/lib/PolyParts.kicad_sym")(options "")(descr "%s"))\n)\n'%d.TITLE)
open('../fp-lib-table','w').write('(fp_lib_table\n  (version 7)\n  (lib (name "PolyParts")(type "KiCad")(uri "${KIPRJMOD}/lib/PolyParts.pretty")(options "")(descr "%s"))\n)\n'%d.TITLE)
print(len(os.listdir(PT)),'footprints',len(own),'symbols')
