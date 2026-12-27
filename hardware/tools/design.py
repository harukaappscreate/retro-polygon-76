# RETRO POLYGON 76, the rigid panel (skeleton, floor, ears): the one list of parts and wires. Schematic, placement and checks are all made from it
# Places: skeleton x right, z up (mm above the floor), floor x right, y to the back. 電源・ESP32-S3・TCA9555・アンプの回路は RETRO SIGNATURE 30（自作）から
import json, os
import layout as Y
NAME='retro-polygon-76-bones'; TITLE='RETRO POLYGON 76 - skeleton and floor'; DATE='2026-12-28'; REV='0.1'; L='PolyParts'
R3='Resistor_SMD:R_0603_1608Metric'; C3='Capacitor_SMD:C_0603_1608Metric'; C8='Capacitor_SMD:C_0805_2012Metric'
S23='Package_TO_SOT_SMD:SOT-23'; S5='Package_TO_SOT_SMD:SOT-23-5'; S6='Package_TO_SOT_SMD:SOT-23-6'; TPF='TestPoint:TestPoint_Pad_D1.5mm'
PARTS=[]; _n={}; _g=['']; HERE=os.path.dirname(os.path.abspath(__file__)); PL=json.load(open(HERE+'/places.json')) if os.path.exists(HERE+'/places.json') else {}
def G(t): _g[0]=t
def add(pre,lib,sym,val,fp,pins,block,on='bone',xy=None,rot=0,side='F',kind=None,mpn='',ref=None,nobom=False,near=None):
    if not ref: _n[pre]=_n.get(pre,0)+1; ref=f'{pre}{_n[pre]}'
    if xy is None and ref in PL: xy=tuple(PL[ref][:2]); rot=PL[ref][2]
    PARTS.append(dict(ref=ref,key=ref,lib=lib,sym=sym,value=val,fp=fp,pins={str(k):v for k,v in pins.items()},block=block,on=on,board=on,xy=xy,pos=Y.at(on,*xy) if xy else None,rot=rot,lrot=rot,side=side,kind=kind or pre,mpn=mpn,nobom=nobom,grp=_g[0],near=near or [],note='')); return ref
RM={'1k':'RC0603FR-071KL','4.7k':'RC0603FR-074K7L','10k':'RC0603FR-0710KL','5.1k':'RC0603FR-075K1L','220R':'RC0603FR-07220RL','510R':'RC0603FR-07510RL','100R':'RC0603FR-07100RL'}
CM={'100n':('C0603C104K4RACTU',C3),'1u':('CL10B105KA8NNNC',C3),'10u 10V':('CC0805KRX5R6BB106',C8)}
def R(v,a,b,bl,near=None,**k): return add('R','Device','R',v,R3,{1:a,2:b},bl,mpn=RM[v],near=near,**k)
def C(v,a,bl,near=None,b='GND',**k): return add('C','Device','C',v,CM[v][1],{1:a,2:b},bl,mpn=CM[v][0],near=near,**k)
FEET={f['foot']+str(i%2):f for i,f in enumerate(Y.J['bone']['feet'])}
# ==== floor: power comes in ====
K='PWR'; F='floor'
G('Floor board. USB-C input (5 V): fuse and surge protection. The figure has no battery')
add('J','Connector','USB_C_Receptacle_USB2.0_16P','USB-C','Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
    {**{a:'GND_F' for a in('A1','A12','B1','B12','S1')},**{a:'VBUS' for a in('A4','A9','B4','B9')},'A5':'CC1','B5':'CC2','A6':'USB_DP_F','B6':'USB_DP_F','A7':'USB_DM_F','B7':'USB_DM_F','A8':None,'B8':None},K,F,(0,28.32),180,kind='USB',mpn='USB4105-GF-A')
R('5.1k','CC1','GND_F',K,['J1'],on=F); R('5.1k','CC2','GND_F',K,['J1'],on=F)
add('U','Power_Protection','USBLC6-2SC6','USBLC6-2SC6',S6,{1:'USB_DP_F',6:'USB_DP_F',3:'USB_DM_F',4:'USB_DM_F',2:'GND_F',5:'VBUS'},K,F,(12.0,27.5),90,kind='IC',mpn='USBLC6-2SC6')
add('F','Device','Polyfuse','PTC 1.1A 16V','Fuse:Fuse_1812_4532Metric',{1:'VBUS',2:'5V_F'},K,F,(-12.5,27.5),180,kind='F',mpn='MF-MSMF110/16X-2')
add('D','Diode','SMF5V0A','SMF5.0A','Diode_SMD:D_SMF',{1:'5V_F',2:'GND_F'},K,F,(-20.5,27.5),0,kind='DP',mpn='SMF5.0A')
C('10u 10V','5V_F',K,b='GND_F',on=F,xy=(-26.0,27.5),rot=0)
G('Two buttons at the back of the floor, only to write the first program')
for n,x in(('BOOT',24.0),('EN',34.0)): add('SW','Switch','SW_Push',n,'Button_Switch_SMD:SW_SPST_TL3342',{1:n+'_F',2:'GND_F'},K,F,(x,27.4),0,kind='TACT',mpn='TL3342F160QG')
G('Feet. The skeleton stands through two slots of the floor. Eight solder joints under the floor hold it, and carry power, USB and the two buttons')
for s,x,a,b in(('L',-12,('5V_F','5V_F','GND_F','GND_F'),('5V','5V','GND','GND')),('R',12,('USB_DP_F','USB_DM_F','BOOT_F','EN_F'),('USB_DP','USB_DM','BOOT','EN'))):
    add('J','Connector_Generic','Conn_01x04',f'floor, foot {s}',L+':Floor_Slot',dict(zip('1234',a)),K,F,(x,Y.J['bone']['plane_y']),0,kind='SLOT',nobom=True,ref='J'+{'L':'2','R':'3'}[s])
    add('J','Connector_Generic','Conn_01x04',f'skeleton, foot {s}',L+':Foot',dict(zip('1234',b)),K,'bone',(x,-1.3),0,kind='FOOT',nobom=True,ref='J'+{'L':'4','R':'5'}[s])
_n['J']=5
G('Skeleton: 3.3 V for everything but the amplifier and the light of the display')
C('10u 10V','5V',K,xy=(12.2,62.2),rot=90); add('U','Regulator_Linear','AP2112K-3.3','AP2112K-3.3',S5,{1:'5V',2:'GND',3:'5V',4:None,5:'3V3'},K,xy=(9.5,71.0),rot=0,kind='IC',mpn='AP2112K-3.3TRG1')
C('1u','5V',K,['U2']); C('10u 10V','3V3',K,['U2'])
G('Pads on the back: 5 V and GND to try everything before the floor is on, and test points')
for n,x in(('5V',-5.0),('GND',5.0)): add('TP','Connector','TestPoint',n,'TestPoint:TestPoint_Pad_D2.5mm',{1:n},K,xy=(x,81.0),side='B',kind='TP',nobom=True)
for i,n in enumerate(('3V3','GND','UART_TX')): add('TP','Connector','TestPoint',n,TPF,{1:n},K,xy=(-7.5+5*i,92.0),side='B',kind='TP',nobom=True)
# ==== the brain ====
K='MCU'
TOUCH={'heart':13,'boot_L':12,'boot_L_2':11,'crown':10,'crown_3':9,'glove_L':8,'crown_2':7,'glove_R':6,'boot_R_2':5,'boot_R':4}       # which gold goes to which GPIO
GPIO={0:'BOOT',1:'LCD_BL',2:'LCD_RST',38:'I2C_SDA',39:'I2C_SCL',40:'LCD_MOSI',41:'LCD_DC',42:'LCD_SCK',44:'LCD_CS',43:'UART_TX',14:'AMP_EN',21:'I2S_DIN',47:'I2S_BCLK',48:'I2S_LRC',19:'USB_DM',20:'USB_DP',**{g:None for g in(3,15,16,17,18,35,36,37,45,46)}}
for n,g in TOUCH.items(): GPIO[g]='TOUCH_'+n
S3PIN={4:4,5:5,6:6,7:7,8:15,9:16,10:17,11:18,12:8,13:19,14:20,15:3,16:46,17:9,18:10,19:11,20:12,21:13,22:14,23:21,24:47,25:48,26:45,27:0,28:35,29:36,30:37,31:38,32:39,33:40,34:41,35:42,36:44,37:43,38:2,39:1}
G('ESP32-S3 (GPIO 35-37 are used inside the module by the PSRAM). No radio is used. GPIO 3, 45 and 46 have a meaning at reset and stay open')
add('U','RF_Module','ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N16R8',L+':ESP32-S3-WROOM-1_no_radio',{1:'GND',40:'GND',41:'GND',2:'3V3',3:'EN',**{p:GPIO[g] for p,g in S3PIN.items()}},K,xy=(0,106.5),rot=270,kind='S3',mpn='ESP32-S3-WROOM-1-N16R8')
C('10u 10V','3V3',K,['U3']); C('100n','3V3',K,['U3']); R('10k','3V3','EN',K,['U3']); C('1u','EN',K,['U3']); R('10k','3V3','BOOT',K,['U3'])
# ==== the skin ====
K='SKIN'
G('The tongue of the folded skin goes in here. Its contacts look up, so contacts 1, 3, 5 ... are the upper row. T0 to T15 are the taps of the line along the edges')
PIN={p['pin']:p['net'] for p in Y.J['mesh']['pins']}; TAPS=[PIN[i] for i in range(1,29) if PIN[i][0]=='T']
FFC='Conn_01x28_MountingPin'
add('J','Connector_Generic_MountingPin',FFC,'SKIN, tongue',L+':Molex_0525592852',{**{i:(n if n=='GND' else 'S_'+n if n[0]=='T' else 'G_'+n) for i,n in PIN.items()},'MP':'GND'},K,xy=(0,128.7),rot=180,kind='FPC',mpn='0525592852')
G('Closed edges: the reader pulls one tap low and looks at the next. If that is low too, all edges between them are soldered. Pull-ups of 100k are inside. I2C address 0x20')
PINS=[4,5,6,7,8,9,10,11,13,14,15,16,17,18,19,20]                        # P00..P07, P10..P17
TAPMAP=['T0','T15','T14','T13','T12','T11','T10','T9','T8','T7','T6','T5','T4','T3','T2','T1']      # tap at P00, P01 ... P17: the order in which they arrive
add('U','Interface_Expansion','TCA9555PWR','TCA9555PWR','Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',{1:None,21:'GND',2:'GND',3:'GND',12:'GND',24:'3V3',22:'I2C_SCL',23:'I2C_SDA',**{p:'E_'+t for p,t in zip(PINS,TAPMAP)}},K,xy=(19.4,109.6),rot=0,kind='IC',mpn='TCA9555PWR')
C('100n','3V3',K,['U4']); R('4.7k','3V3','I2C_SDA',K,['U4']); R('4.7k','3V3','I2C_SCL',K,['U4'])
G('1k in each tap: the rivets can be touched from outside, and a finger can carry static electricity')
for j,x in enumerate((8.6,11.6,14.6,17.6)):
    q=TAPMAP[4*j:4*j+4]; add('RN','Device','R_Pack04','4 x 1k','Resistor_SMD:R_Array_Convex_4x0402',{**{1+i:'S_'+t for i,t in enumerate(q)},**{8-i:'E_'+t for i,t in enumerate(q)}},K,xy=(x,121.0),rot=270,kind='RN',mpn='YC124-JR-071KL')
G('Ten golden areas to touch, each through 510 ohm to a touch input')
for n,g in TOUCH.items(): R('510R','G_'+n,'TOUCH_'+n,K,['U3'])
# ==== display ====
K='LCD'
lcd={1:'LCD_K',2:'LCD_A',4:'GND',5:'3V3',6:'3V3',7:'3V3',8:'GND',9:'LCD_RST',10:'LCD_CS',11:'LCD_SCK',12:'LCD_DC',13:'3V3',14:'LCD_MOSI',**{p:'GND' for p in range(15,23)}}
G('Display NHD-1.5-240240AF-CSXP, 4-wire SPI (IM2-0 = 110: pin 11 is the clock, pin 12 data or command). Its cable leaves below, contacts look up: contacts 1, 3, 5 ... are the upper row')
add('J','Connector_Generic_MountingPin',FFC,'DISPLAY',L+':Molex_0525592852',{**{i:lcd.get(i) for i in range(1,29)},'MP':'GND'},K,xy=(0,91.3),rot=180,kind='FPC',mpn='0525592852')
C('10u 10V','3V3',K,['J7']); C('100n','3V3',K,['J7']); R('10k','3V3','LCD_CS',K,['J7']); R('10k','3V3','LCD_RST',K,['J7'])
G('Light of the display: one resistor holds it below 12 mA, whatever the program does (the display could take 100). PWM, off while booting')
R('220R','5V','LCD_A',K,xy=(16.6,96.8),rot=0); add('Q','Transistor_FET','AO3400A','AO3400A',S23,{1:'BL_G',2:'GND',3:'LCD_K'},K,xy=(16.6,93.2),rot=0,kind='Q',mpn='AO3400A'); R('100R','LCD_BL','BL_G',K,['Q1']); R('10k','LCD_BL','GND',K,['Q1'])
# ==== sound and balance ====
K='SOUND'
G('Class D amplifier. GAIN to 5 V = 6 dB, SD_MODE low = off (10k, and 100k inside the chip)')
add('U','Audio','MAX98357A','MAX98357AETE+T','Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm',{1:'I2S_DIN',2:'5V',3:'GND',4:'AMP_EN',7:'5V',8:'5V',9:'SPK_P',10:'SPK_N',11:'GND',14:'I2S_LRC',15:'GND',16:'I2S_BCLK',17:'GND'},K,xy=(-9.0,70.6),rot=0,kind='IC',mpn='MAX98357AETE+T')
R('10k','AMP_EN','GND',K,['U5']); C('10u 10V','5V',K,['U5']); C('100n','5V',K,['U5'])
G('Speaker, 28 mm, 8 ohm: glued on the back, its two wires are soldered to these pads')
add('LS','Device','Speaker','8R 2W, on wires',L+':Speaker_Pads',{1:'SPK_P',2:'SPK_N'},K,xy=(-9.5,70.4),rot=0,side='B',kind='LS',nobom=True)
G('Balance: which way is down. I2C address 0x18')
add('U','Sensor_Motion','BMA456','BMA456',L+':Bosch_LGA-12_2x2mm_P0.5mm',{1:'GND',2:'I2C_SDA',3:'3V3',4:None,5:None,6:None,7:'3V3',8:'GND',9:'GND',10:'3V3',11:None,12:'I2C_SCL'},K,xy=(0,79.0),rot=0,kind='IC',mpn='BMA456')
C('100n','3V3',K,['U6']); C('100n','3V3',K,['U6'])
FID=[('bone',-21.8,131.4),('bone',21.8,90.8),('floor',-44.0,27.5),('floor',52.0,-34.0)]
PWR_FLAGS=['GND','GND_F','VBUS','5V_F','5V']
SRC_SYM=sorted({(p['lib'],p['sym']) for p in PARTS}); SRC_FP=sorted({p['fp'] for p in PARTS}|{'Fiducial:Fiducial_1mm_Mask2mm'})
for p in PARTS: p['lib']=L; p['fp']=L+':'+p['fp'].split(':')[1]
wire=lambda n:n
if __name__=='__main__':
    print(len(PARTS),'parts',sum(not p['nobom'] for p in PARTS),'on the parts list, without a place:',[p['ref'] for p in PARTS if p['xy'] is None])
    json.dump(dict(note='made by hardware/tools/design.py: the firmware and the schematic use it. tap[i] sits at input i of the TCA9555 (P00..P07, P10..P17)',tap=TAPMAP,touch=TOUCH,gpio={v:k for k,v in GPIO.items() if v and v[:5]!='TOUCH'}),open(HERE+'/../../shape/data/pins.json','w'),indent=1)
