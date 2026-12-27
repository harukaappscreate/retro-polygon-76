# The words on the schematics
B='retro-polygon-76-bones'; K='retro-polygon-76-skin'
WORDS={B:dict(
 sheets=[('PWR','Power','power','Power: USB-C on the floor, the feet, 3.3 V in the skeleton',(255,236,214)),('MCU','Brain','brain','Brain: ESP32-S3-WROOM-1-N16R8',(222,236,255)),
  ('SKIN','Skin','tongue','The tongue of the skin: which edges are closed, and which gold is touched',(255,244,204)),('LCD','Display','display','Display: 1.5 inch, 240 x 240, and its light',(226,244,226)),('SOUND','Sound and balance','sound','Amplifier, speaker, acceleration sensor',(255,226,226))],
 pos=dict(PWR=(35,60,92,40),MCU=(170,60,84,40),SKIN=(300,60,88,48),LCD=(300,136,88,28),SOUND=(170,132,84,32)),
 desc=dict(PWR=['Floor: USB-C 5 V, fuse 1.1 A, surge diode, ESD,','two buttons for the first program','Two feet with 8 solder joints: power, USB, buttons','Skeleton: AP2112K, 3.3 V'],MCU=['ESP32-S3-WROOM-1-N16R8','Faces, four voices, game','Ten touch inputs'],
  SKIN=['28 contacts from the tongue of the skin','TCA9555 reads 16 taps of one line that runs','along 72 edges: 15 links','510 ohm in each touch wire,','1k in each tap'],LCD=['Newhaven NHD-1.5-240240AF-CSXP','4-wire SPI, light below 12 mA'],SOUND=['MAX98357A, 28 mm speaker, 8 ohm','BMA456: does it stand or lie?']),
 arrows=[(127,78,170,78,'3V3, USB',138,76),(300,80,254,80,'10 x touch, I2C',256,78),(254,96,300,142,'SPI',282,120),(212,100,212,132,'I2S, I2C',215,118)],
 line='A flat circuit board that folds into a low-poly figure. This is the rigid part: skeleton, floor and two ears.',notes_y=196,
 notes=['Not built, not tested. No warranty.','The skin is a second project: retro-polygon-76-skin. Its 28 contacts meet J6 one to one.','Floor and skeleton are two boards until the feet are soldered. The wires of the floor end in _F: 5V_F is joined to 5V, GND_F to GND, and so on.',
  'S_T0 to S_T15 are the taps as they come from the skin, E_T0 to E_T15 the same behind 1k. G_x is a golden area, TOUCH_x the same behind 510 ohm.','GPIO 3, 45 and 46 have a meaning at reset and stay open.']),
K:dict(
 sheets=[('TONGUE','Tongue and gold','tongue','The tongue, and ten golden areas that feel a finger',(255,244,204)),('EDGES','Edges','edges','72 edges on one line: solder closes them, one after the other',(222,236,255))],
 pos=dict(TONGUE=(35,60,92,40),EDGES=(170,60,92,40)),
 desc=dict(TONGUE=['28 contacts, 0.5 mm apart','The tongue is cut out of the window of the face','Ten golden areas, one wire each'],EDGES=['One line runs along the outline of the sheet.','At 72 edges it is open. Solder closes it.','16 taps make 15 links']),
 arrows=[(170,80,127,80,'16 taps',142,78)],line='A flat circuit board that folds into a low-poly figure. This is its flexible skin, 76 faces in one piece. It carries no parts.',notes_y=130,
 notes=['Not built, not tested. No warranty.','SE = an edge with two rivets (plated holes) and a bridge of copper on the tab that slides under it. As delivered all of them are open.','A soldered edge joins contacts 1, 3 and 2. If all edges between two taps are soldered, the two taps are joined.',
  'Seven more edges are too short for two rivets. They only hold and are not in this schematic (in the board file: Seam_29, 58, 59, 74, 75, 78, 79).','The line is open at one place between T15 and T0 on purpose. A closed ring could be read from both sides.'])}
