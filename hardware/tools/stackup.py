# Writes the layers and the colours into the two board files. Skeleton: black, white print, gold. Skin: polyimide, white coverlay, black print, gold
L=lambda n,t,th,x='':f'      (layer "{n}" (type "{t}") (thickness {th}){x})\n'
def put(name,silk,mask,body,th):
    p=f'../{name}.kicad_pcb'; s=open(p).read(); S=f'    (stackup\n      (layer "F.SilkS" (type "Top Silk Screen") (color "{silk}"))\n      (layer "F.Paste" (type "Top Solder Paste"))\n      (layer "F.Mask" (type "Top Solder Mask") (color "{mask}") (thickness {th}))\n{body}      (layer "B.Mask" (type "Bottom Solder Mask") (color "{mask}") (thickness {th}))\n      (layer "B.Paste" (type "Bottom Solder Paste"))\n      (layer "B.SilkS" (type "Bottom Silk Screen") (color "{silk}"))\n      (copper_finish "ENIG")\n      (dielectric_constraints no)\n    )\n'
    assert s.count('  (setup\n')==1
    if 'stackup' not in s: open(p,'w').write(s.replace('  (setup\n','  (setup\n'+S,1))
    print('stackup ok',name)
D=' (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)'
put('retro-polygon-76-bones','White','Black',L('F.Cu','copper',.035)+L('dielectric 1','prepreg',.2,D)+L('In1.Cu','copper',.035)+L('dielectric 2','core',1.04,D)+L('In2.Cu','copper',.035)+L('dielectric 3','prepreg',.2,D)+L('B.Cu','copper',.035),.01)
put('retro-polygon-76-skin','Black','#F2F2ECF0',L('F.Cu','copper',.018)+L('dielectric 1','core',.025,' (material "Polyimide") (epsilon_r 3.2) (loss_tangent 0.004)')+L('B.Cu','copper',.018),.049)
