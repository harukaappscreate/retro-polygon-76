# 3D shapes of two parts that KiCad does not have, made from the numbers of the makers' drawings. The display and the speaker are not on the board, so they are not here
K=1/2.54; v='%.3f %.3f %.3f'
def box(x0,y0,z0,x1,y1,z1,c):
    p=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return "Shape { appearance Appearance { material Material { diffuseColor "+v%c+" specularColor .3 .3 .3 shininess .3 } } geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ "+', '.join(v%tuple(q*K for q in a) for a in p)+" ] } coordIndex [ "+' '.join(' '.join(map(str,q))+' -1' for q in f)+" ] } }\n"
def save(n,*s): open(f'../lib/PolyParts.3dshapes/{n}.wrl','w').write('#VRML V2.0 utf8\n# RETRO POLYGON 76, (c) 2026 haruka_apps, MIT License\n'+''.join(s))
BK=(.09,.09,.10); S=(.72,.72,.74); W=(.86,.84,.78)
# Molex 0525592852, upright: housing 18.9 x 2.3 x 3.9 mm with a slot for the cable, 28 feet in two rows, a nail at each end
save('Molex_0525592852',box(-9.45,-1.15,.1,9.45,-.35,3.9,W),box(-9.45,.35,.1,9.45,1.15,3.9,W),box(-9.45,-.35,.1,-7.4,.35,3.9,W),box(7.4,-.35,.1,9.45,.35,3.9,W),box(-7.4,-.35,.1,7.4,.35,1.3,W),*(box((n-1)*.5-6.75-.1,-2.0 if n%2 else 1.15,0,(n-1)*.5-6.75+.1,-1.15 if n%2 else 2.0,.15,S) for n in range(1,29)),*(box(s*7.75-.25,a,0,s*7.75+.25,b,.15,S) for s in(-1,1) for a,b in((-2.0,-1.15),(1.15,2.0))))
save('BMA456',box(-1,-1,0,1,1,.65,BK),box(-.8,-.8,.65,-.6,-.6,.66,W))
