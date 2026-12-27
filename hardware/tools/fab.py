# Files for the factory, for both boards: Gerber, drill, positions, parts list, and one zip for each order
import subprocess,os,csv,shutil,glob,zipfile
from collections import OrderedDict
import design as d, design_skin as k
O='../manufacturing/'; shutil.rmtree(O,ignore_errors=True); r=lambda *a:subprocess.run(['kicad-cli',*a],capture_output=True,text=True)
for n,l in((d.NAME,'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts'),(k.NAME,'F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts,User.Eco1')):
    g=O+n.split('-')[-1]+'/gerber/'; os.makedirs(g); r('pcb','export','gerbers',f'../{n}.kicad_pcb','-o',g,'-l',l,'--use-drill-file-origin')
    r('pcb','export','drill',f'../{n}.kicad_pcb','-o',g,'--format','excellon','--excellon-separate-th','--drill-origin','plot','--generate-map','--map-format','gerberx2')
    for f in glob.glob(g+'*Eco1*'): os.rename(f,f.replace('User_Eco1','STIFFENER').replace('Eco1_User','STIFFENER'))
    z=zipfile.ZipFile(f'{O}{n}_gerbers.zip','w',zipfile.ZIP_DEFLATED); [z.write(x,os.path.basename(x)) for x in sorted(glob.glob(g+'*'))]; z.close()
r('pcb','export','pos',f'../{d.NAME}.kicad_pcb','-o',f'{O}{d.NAME}_positions.csv','--format','csv','--units','mm','--side','front','--use-drill-file-origin')
SRC={q['MPN']:q['Shop']+' '+q['Link'] for q in csv.DictReader(open('sources.csv'))}
MAKER={'USB4105':'GCT','RC0603':'YAGEO','CC0805':'YAGEO','YC124':'YAGEO','USBLC6':'STMicroelectronics','MF-MSMF':'Bourns','SMF5':'any maker','CL10':'Samsung Electro-Mechanics','AP2112':'Diodes Incorporated','ESP32':'Espressif','C0603C':'KEMET','TL3342':'E-Switch','TCA9555':'Texas Instruments','MAX98357':'Analog Devices','AO3400':'Alpha & Omega Semiconductor','052559':'Molex','BMA456':'Bosch Sensortec'}
g=OrderedDict()
for p in d.PARTS:
    if not p['nobom']: g.setdefault(('push button' if p['kind']=='TACT' else p['value'],p['fp'].split(':')[-1],p['mpn']),[]).append(p['ref'])
with open(f'{O}{d.NAME}_bom.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['Refs','Qty','Value','Package','Manufacturer','MPN','Side','Source','Notes'])
    for (v,fp,m),x in g.items(): w.writerow([' '.join(x),len(x),v,fp,next(q for a,q in MAKER.items() if m.startswith(a)),m,'top',SRC[m],{'0525592852':'upright, 3.9 mm; contact 1 is on the right, seen with the head up'}.get(m,'')])
    for m,k_,q,n in (('NHD-1.5-240240AF-CSXP','Newhaven','display 1.5 inch, 240 x 240','by hand: behind the window of the face, its cable goes into J7'),('CMS-28528N-L152','Same Sky','speaker 28 mm, 8 ohm','by hand: glued on the back, two wires to LS1')): w.writerow(['-',1,q,'-',k_,m,'-',SRC[m],n])
for x in sorted(glob.glob(O+'**',recursive=True)):
    if os.path.isfile(x): print(os.path.getsize(x),x[len(O):])
