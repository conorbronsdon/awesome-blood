"""Draws social-preview.png: the word Blood made of blood cells, with a few drips.

Usage: python3 social_preview.py OUT.png [SAMPLES]   (needs: pip install numpy pillow scipy; run it from this folder)
SAMPLES is the smoothing: 4 is slow and clean, 2 is quick. The cells and the light follow src/bloodcells.blood.
"""
import sys, numpy as np
from PIL import Image, ImageDraw
W,H=1280,640; K=W/1920
rng,loose=np.random.default_rng(7),np.random.default_rng(9)
GL={}
for line in open('glyphs.txt'):
    v=list(map(int,line.split())); at=4; cs=[]
    for _ in range(v[3]):
        n=v[at]; cs.append(np.array(v[at+1:at+1+2*n],float).reshape(-1,2)/1e4); at+=1+2*n
    GL[v[0],v[1]]=(v[2]/1e4,cs)
def text_mask(items,w,h,scale,ss=4):
    tot=np.zeros((h*ss,w*ss),np.int8)
    for font,s,x,y,size,tr in items:
        for ch in s:
            adv,cs=GL[font,ord(ch)]
            for c in cs:
                p=np.c_[x+c[:,0]*size,y-c[:,1]*size]*scale*ss
                area=np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1])
                im=Image.new('1',(w*ss,h*ss)); ImageDraw.Draw(im).polygon([tuple(q) for q in p],fill=1)
                tot+=np.array(im).astype(np.int8)*(1 if area>0 else -1)
            x+=(adv+tr)*size
    return (tot!=0).reshape(h,ss,w,ss).mean((1,3)),x
unit=lambda a:np.array(a,float)/np.linalg.norm(a)
ramp=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
KEY,WIN,STR=unit([-.55,.75,.65]),unit([-.5,.72,.55]),unit([.75,-.35,.45])
RED,GLOSS=np.array([.70,.012,.030]),.85
def shade(N,base,gloss):
    L=.20+.95*np.clip((N@KEY+.35)/1.35,0,1)+.22*(.5+.5*N[:,1])
    R=np.stack([2*N[:,2]*N[:,0],2*N[:,2]*N[:,1],2*N[:,2]**2-1],-1)
    s=(ramp(.80,.93,R@WIN)+.35*ramp(.93,.985,R@STR)+.45*(1-np.clip(N[:,2],0,1))**4)*gloss
    return base*L[:,None]+s[:,None]*np.array([1,.95,.92])
def surf(P,ax):
    a=P@ax; r2=(P*P).sum(-1)-a*a; up=abs(a)
    return np.where(r2>=1,up+r2-.999,up-2*np.sqrt(np.clip(1-r2,0,None))*(.075+.50065*r2-.2807*r2*r2))
def cell(img,cx,cy,r,ax,ss,shadow=.34,base=RED,gloss=GLOSS):
    cx,cy,r=cx*K,cy*K,r*K
    def box(x,y,R): return max(0,int(x-R)),min(W,int(x+R)+2),max(0,int(y-R)),min(H,int(y+R)+2)
    sr=r*1.7; sx,sy=cx+r*.3,cy+r*.48; x0,x1,y0,y1=box(sx,sy,sr)
    if x1>x0 and y1>y0:
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
        q=np.clip(1-((X-sx)**2+(Y-sy)**2)/sr**2,0,1); a=(shadow*q*q)[...,None]
        img[y0:y1,x0:x1]+=(np.array([.16,.03,.03])-img[y0:y1,x0:x1])*a
    x0,x1,y0,y1=box(cx,cy,r+1)
    if x1<=x0 or y1<=y0: return
    X,Y=np.meshgrid((np.arange((x1-x0)*ss)+.5)/ss+x0,(np.arange((y1-y0)*ss)+.5)/ss+y0)
    u,v=(X-cx)/r,(cy-Y)/r; d=1-u*u-v*v; ok=d>0; u,v,top=u[ok],v[ok],np.sqrt(d[ok])
    z=np.full(u.shape,-9.); lo=np.zeros_like(u); hi=lo.copy(); found=np.zeros(u.shape,bool); step=top/14
    for i in range(29):
        zz=top-i*step; h=(surf(np.stack([u,v,zz],-1),ax)<0)&~found
        lo[h]=zz[h]; hi[h]=(zz+step)[h]; found|=h
    for _ in range(7):
        m=(lo+hi)/2; h=surf(np.stack([u,v,m],-1),ax)<0; lo=np.where(h,m,lo); hi=np.where(h,hi,m)
    z=(lo+hi)/2; P=np.stack([u,v,z],-1); e=.012
    N=np.stack([surf(P+e*np.eye(3)[i],ax)-surf(P-e*np.eye(3)[i],ax) for i in range(3)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
    col=np.zeros(ok.shape+(3,)); al=np.zeros(ok.shape)
    c=shade(N,base,gloss); c[~found]=0; col[ok]=c; al[ok]=found
    f=lambda a:a.reshape(y1-y0,ss,x1-x0,ss,-1).sum((1,3))
    n=f(al); c=f(col)/np.maximum(n,1); a=n/ss**2
    img[y0:y1,x0:x1]+=(c-img[y0:y1,x0:x1])*a
def drip(img,x,top,length,thin,bulb,ss):
    """A strand that runs down from a letter, wide where it leaves and round at the end."""
    yc=top+length-bulb
    def width(y):
        up=thin+thin*2.2*np.exp(-np.clip(y-top,0,None)/(thin*1.6))+(bulb-thin)*np.exp(-((yc-y)/(bulb*1.35))**2)
        return np.where(y<=yc,up,np.sqrt(np.clip(bulb**2-(y-yc)**2,0,None)))
    R=thin*3.4+bulb; x0,x1=int((x-R)*K),int((x+R)*K)+2; y0,y1=int(top*K),min(H,int((top+length+bulb)*K)+2)
    X,Y=np.meshgrid((np.arange((x1-x0)*ss)+.5)/ss+x0,(np.arange((y1-y0)*ss)+.5)/ss+y0); X,Y=X/K,Y/K
    f=lambda a:a.reshape(y1-y0,ss,x1-x0,ss,-1).mean((1,3))
    soft=f(np.clip(1-((X-x-bulb*.35)/(width(Y-bulb*.5)*1.6+1e-6))**2,0,1)*(Y>top))
    img[y0:y1,x0:x1]+=(np.array([.16,.03,.03])-img[y0:y1,x0:x1])*soft*.30
    w=width(Y); ok=(abs(X-x)<w)&(Y>=top); e=.5; slope=(width(Y+e)-width(Y-e))/(2*e)
    N=np.stack([(X-x)[ok],(w*slope)[ok],np.sqrt(np.clip(w*w-(X-x)**2,0,None))[ok]],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
    col=np.zeros(ok.shape+(3,)); col[ok]=shade(N,RED,GLOSS); n=f(ok.astype(float)); c=f(col)/np.maximum(n,1e-9)
    img[y0:y1,x0:x1]+=(c-img[y0:y1,x0:x1])*n
def axis(lo=.22,hi=.84):
    t=rng.uniform(0,6.283); l=rng.uniform(lo,hi); return np.array([np.sin(l)*np.cos(t),np.sin(l)*np.sin(t),np.cos(l)])
def relax(P,ok,reach,rounds=220,push=.25):
    from scipy.spatial import cKDTree
    for _ in range(rounds):
        i,j=cKDTree(P).query_pairs(reach,output_type='ndarray').T
        d=P[i]-P[j]; l=np.linalg.norm(d,axis=1)+1e-3; f=d*((reach-l)/l*push)[:,None]
        M=np.zeros_like(P); np.add.at(M,i,f); np.add.at(M,j,-f)
        for t in (M,M*[1,0],M*[0,1]):
            g=ok(P+t); P=np.where(g[:,None],P+t,P); M=np.where(g[:,None],0,M)
    return P
def paper(c=(.885,.845,.775),fx=.55,fy=.42,fall=.28):
    X,Y=np.meshgrid(np.arange(W)/W,np.arange(H)/H)
    d=1-fall*np.clip(((X-fx)*1.5)**2+((Y-fy)**2)*1.2,0,1); return d[...,None]*np.array(c)
def ink(img,items,col): 
    m,_=text_mask(items,W,H,K); img+=(np.array(col)-img)*m[...,None]
def fill_word(items,r,gap=1.36,keep=.8,reach=1.62):
    m,_=text_mask(items,1920,960,1,2); m=m>.5; A=np.arange(12)*np.pi/6; ring=np.r_[[[0,0]],np.c_[np.cos(A),np.sin(A)]*r*keep]
    def ok(P):
        q=(P[:,None]+ring).astype(int); q[...,0]=q[...,0].clip(0,1919); q[...,1]=q[...,1].clip(0,959); return m[q[...,1],q[...,0]].all(1)
    g=r*gap; rows=np.arange(int(960/(g*.866))); cols=np.arange(int(1920/g))
    P=np.array([((c+.5*(k%2))*g,k*g*.866) for k in rows for c in cols]); P+=rng.uniform(-.17,.17,P.shape)*g
    return relax(P[ok(P)],ok,r*reach)
INK=(.02,.008,.01)
DRIPS=[(258,116,9,17),(588,84,7.5,14),(1218,104,8.5,16)] # across, length, strand and end width
def card(ss,r=17.5,falling=60):
    img=paper(); base=724
    ink(img,[(0,'Awesome',88,222,226,-.035)],INK)
    letters=[(0,'Blood',70,base,640,.004)]
    m=text_mask(letters,1920,960,1,2)[0]>.5
    for x,l,t,b in DRIPS:
        top=np.nonzero(m[:,x])[0].max()-r*.9; drip(img,x,top,l,t,b,ss)
    P=fill_word(letters,r,1.30,.74,1.56); P=P[np.argsort(-P[:,1])]
    for x,y in P: cell(img,x,y,r,axis(.15,.75),ss,.30,RED*rng.uniform(.82,1.08),.72)
    # Loose cells falling into the word.
    F=[]
    while len(F)<falling:
        x=loose.uniform(1225,1850); y=400-abs(loose.normal(0,180)); q=r*loose.choice([.75,1,1,1.25,1.6])
        if y<-10 or m[max(0,int(y-2.2*q)):int(y+2.2*q),max(0,int(x-2.2*q)):int(x+2.2*q)].any(): continue
        if any(np.hypot(x-a,y-b)<(q+c)*1.35 for a,b,c in F): continue
        F.append((x,y,q))
    for x,y,q in sorted(F,key=lambda f:f[2]): cell(img,x,y,q,axis(.3,1.25),ss,.22,RED,.8)
    ink(img,[(1,'Projects written in Blood, checked every week for breakage.',94,902,66.2,-.014)],INK)
    return img
if __name__=='__main__':
    img=card(int(sys.argv[2]) if len(sys.argv)>2 else 4)
    o=np.clip(img,0,1)**.4545*255+rng.uniform(-.5,.5,(H,W,1))
    Image.fromarray(o.clip(0,255).round().astype('uint8')).save(sys.argv[1],optimize=True)
