"""Original, embedded colour/normal/roughness maps, scaled in estimated metres.
References guide the material families; these are not rectified photo textures.
"""
import numpy as np
import teaching2_detail as P


def apply(H):
    P.H=H;M=H.M;rng=np.random.default_rng(202611152)
    yy,xx=np.mgrid[:512,:1024];row=yy//64;sx=(xx+(row%2)*64)%128;sy=yy%64;col=((xx+(row%2)*64)//128)%8
    joint=(sx<3)|(sy<4);grain=rng.normal(0,.006,xx.shape);factor=rng.uniform(.96,1.04,(8,8))[row,col]
    rgb=np.array([.57,.355,.31])[None,None,:]*factor[:,:,None]+grain[:,:,None]
    rgb[joint]=np.array([.49,.46,.41])+grain[joint,None]
    bevel=np.clip(np.minimum.reduce([sx-3,127-sx,sy-4,63-sy])/3,0,1)
    M['brick']=P.textured('Handan field fine brick 240x63mm',rgb,bevel*.0012+grain*.003,np.clip(.84+grain,0,1),(1.92,.504))
    for key,name,col,rough in [('ivory','Handan mineral plaster',(.75,.755,.70),.91),('white','Handan pale stone coping',(.77,.78,.74),.89),('stone','Handan weathered granite',(.47,.49,.46),.92),('pink','Handan terracotta curb',(.52,.36,.31),.93)]:
        yy,xx=np.mgrid[:256,:256];noise=rng.normal(0,.011,xx.shape)
        weather=np.sin(xx*.17)*.004+np.sin(yy*.05+np.cos(xx*.03))*.007
        rgb=np.array(col)[None,None,:]+(noise+weather)[:,:,None]
        M[key]=P.textured(name,rgb,noise*.006,np.clip(rough+noise,0,1),(1.6,1.6))
    # 32 x 32 small pavers, red bands one small tile wide every eight tiles.
    yy,xx=np.mgrid[:1024,:1024];iy=yy//32;ix=xx//32
    joint=(xx%32<1)|(yy%32<1);red=(iy%8==0)|(ix%8==0)
    factor=rng.uniform(.94,1.06,(32,32))[iy,ix];grain=rng.normal(0,.010,xx.shape)
    rgb=np.where(red[:,:,None],np.array([.52,.39,.35]),np.array([.57,.58,.53]))*factor[:,:,None]+grain[:,:,None]
    rgb[joint]=[.36,.37,.32]
    edge=np.minimum.reduce([xx%32,31-xx%32,yy%32,31-yy%32]);height=np.clip(edge/2,0,1)*.0015+grain*.004
    M['court_paving']=P.textured('Court small pavers 230mm red grid',rgb,height,np.clip(.94+grain,0,1),(7.36,7.36))
    # Exterior north pavement: small grey rectangular running-bond pavers.
    yy,xx=np.mgrid[:512,:512];u=xx/512*12;v=yy/512*24;row=np.floor(v).astype(int)
    u=u+(row%2)*.5;ix=np.floor(u).astype(int)%12;fx=u%1;fy=v%1
    joint=(fx<.024)|(fy<.045);noise=rng.normal(0,.008,xx.shape)
    factor=rng.uniform(.96,1.04,(24,12))[row,ix]
    rgb=np.array([.55,.56,.53])[None,None,:]*factor[:,:,None]+noise[:,:,None];rgb[joint]=[.34,.35,.32]
    h=np.clip(np.minimum(fx/.035,fy/.065),0,1)*.0011
    M['walk_paving']=P.textured('Handan exterior grey 240x120mm pavers',rgb,h,np.clip(.94+noise,0,1),(2.88,2.88))
    yy,xx=np.mgrid[:256,:256];noise=rng.normal(0,.025,xx.shape)
    rgb=np.array([.24,.31,.14])[None,None,:]+noise[:,:,None]
    M['lawn']=P.textured('Court mixed grass cover',rgb,noise*.025,np.full(xx.shape,.98),(2,2))
    for i,col in enumerate([(.12,.23,.08),(.18,.29,.11),(.23,.34,.13),(.10,.24,.14)]):
        noise=rng.normal(0,.012,xx.shape)
        M['greens'][i]=P.textured('Handan foliage grain '+str(i),np.array(col)[None,None,:]+noise[:,:,None],noise*.002,np.full(xx.shape,.92),(.75,.75))
