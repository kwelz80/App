import cv2, numpy as np, json, sys, os
from PIL import Image
from text import build
rng=np.random.default_rng(3)
H,W=1280,720
T,(ty0,ty1)=build()
Trgb=T[...,:3].astype(float); Ta=T[...,3].astype(float)/255   # premultiplied rgb
plate=np.median(np.stack([cv2.cvtColor(cv2.imread('full/%03d.png'%k),cv2.COLOR_BGR2RGB) for k in range(383,391)]),axis=0).astype(float)
# feathered patch mask for removing TACOS
pm=np.zeros((H,W)); pm[378:540,30:690]=1
pm=cv2.GaussianBlur(pm,(0,0),5)
NOFOOD=os.environ.get('NOFOOD')=='1'
tp=np.zeros((H,W)); tp[40:545,20:700]=1; tp=cv2.GaussianBlur(tp,(0,0),6)
# sandwich
_im=Image.open(os.environ['IMG']).convert('RGBA')
_rot=float(os.environ.get('ROT','0'))
if _rot:
    _pm=_im.convert('RGBa').rotate(_rot,resample=Image.BICUBIC,expand=True)
    _im=_pm.convert('RGBA')
sw=np.asarray(_im).astype(float)
ys,xs=np.where(sw[...,3]>200); sx0,sx1,sy0,sy1=xs.min(),xs.max(),ys.min(),ys.max()
# track smoothing
tr=json.load(open('track.json'))
cx=[];ww=[];bt=[]
for i,r in enumerate(tr):
    if r is None or i>=346: r=tr[345]
    x,y,w,h,a=r; cx.append(x+w/2); ww.append(w); bt.append(y+h)
def smooth(v,k=9):
    v=np.array(v,float); p=k//2
    med=np.array([np.median(v[max(0,i-2):i+3]) for i in range(len(v))])
    pad=np.pad(med,p,mode='edge'); return np.convolve(pad,np.ones(k)/k,mode='valid')
cx,ww,bt=smooth(cx),smooth(ww),smooth(bt)
# noise fields for melt
def noise(scale,seed):
    r=np.random.default_rng(seed).random((H//scale+2,W//scale+2)).astype(np.float32)
    return cv2.resize(r,(W,H),interpolation=cv2.INTER_CUBIC)
nx,ny,nb=noise(40,1)-0.5,noise(40,2)-0.5,noise(25,3)
gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
def melt(rgb,a,t,phase):
    # t 0..1 : warp, orange tint, burn away
    amp=t*60
    mx=gx+nx*amp*2+np.sin(gy/17+phase)*t*12; my=gy+ny*amp*2+t*20
    rgb=cv2.remap(rgb.astype(np.float32),mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR)
    a=cv2.remap(a.astype(np.float32),mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR)
    burn=np.clip((nb-(t*1.3-0.15))*5,0,1)
    a2=a*burn
    rgb=rgb*(a2/np.maximum(a,1e-4))[...,None]
    tint=np.array((255,140,20),np.float32)
    rgb=rgb*(1-0.5*t)+tint*a2[...,None]*0.5*t
    return rgb,a2
# reveal sparkles
star_pts=rng.random((400,3))
def sparkles(img,edge_x,strength):
    for k in range(40):
        y=ty0-10+rng.random()*(ty1-ty0+20); x=edge_x+rng.normal(0,25)
        r=rng.random()*6+2
        c=(255,255,230)
        cv2.line(img,(int(x-r),int(y)),(int(x+r),int(y)),c,1,cv2.LINE_AA)
        cv2.line(img,(int(x),int(y-r)),(int(x),int(y+r)),c,1,cv2.LINE_AA)
        cv2.circle(img,(int(x),int(y)),1,c,-1,cv2.LINE_AA)
REV0,REV1=int(os.environ.get('REV0','101')),int(os.environ.get('REV1','146')); SM0,SM1=347,363; TM0,TM1=357,377
out=cv2.VideoWriter('noaudio.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(W,H))
frames=[int(a) for a in sys.argv[1:]] or range(1,391)
for i in frames:
    f=cv2.cvtColor(cv2.imread('full/%03d.png'%i),cv2.COLOR_BGR2RGB).astype(float)
    j=i-1; hb=bt[j]+0.22*ww[j]
    if NOFOOD:
        # remove all original top text but keep the toad's hat
        hm=np.zeros((H,W),np.float32)
        cv2.ellipse(hm,(int(cx[j]),int(hb-0.52*ww[j])),(int(0.64*ww[j]),int(0.6*ww[j])),0,0,360,1,-1)
        if i>=98: hm[:514]=0
        hm=cv2.GaussianBlur(hm,(0,0),3)
        p=tp*(1-hm)
        f=plate*p[...,None]+f*(1-p[...,None])
    elif 98<=i<=380:
        f=plate*pm[...,None]+f*(1-pm[...,None])
    em=np.zeros((H,W),np.float32)
    if not NOFOOD: cv2.ellipse(em,(int(cx[j]),int(hb-float(os.environ.get('EUP','0.49'))*ww[j])),(int(float(os.environ.get('EX','0.63'))*ww[j]),int(0.52*ww[j])),0,0,360,1,-1)
    em=cv2.GaussianBlur(em,(0,0),4)[...,None]
    f=plate*em+f*(1-em)
    # sandwich layer (premultiplied full-frame)
    w=ww[j]*float(os.environ.get('WSCALE','1.3')); scale=w/(sx1-sx0)
    S=cv2.resize(sw,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
    ox=int(round(cx[j]-(sx0+(sx1-sx0)/2)*scale)); oy=int(round(hb+float(os.environ.get('DROP','0.02'))*ww[j]-sy1*scale))
    L=np.zeros((H,W,3),np.float32); La=np.zeros((H,W),np.float32)
    y0,x0=max(oy,0),max(ox,0); y1,x1=min(oy+S.shape[0],H),min(ox+S.shape[1],W)
    sub=S[y0-oy:y1-oy,x0-ox:x1-ox]
    La[y0:y1,x0:x1]=sub[...,3]/255; L[y0:y1,x0:x1]=sub[...,:3]*La[y0:y1,x0:x1,None]
    if i>=SM0:
        t=min(1,(i-SM0)/(SM1-SM0)); L,La=melt(L,La,t,i*0.3)
    if i<SM1+2 and not NOFOOD:
        f=L+f*(1-La[...,None])
    # text
    if i>=REV0 and i<TM1+2:
        A=Ta.copy(); R=Trgb.copy()
        if i<=REV1:
            t=(i-REV0)/(REV1-REV0)
            ex=40+t*680
            wipe=np.clip((ex-gx)/60,0,1)
            A=A*wipe; R=R*wipe[...,None]
        if i>=TM0:
            t=min(1,(i-TM0)/(TM1-TM0)); R,A=melt(R,A,t,i*0.5)
        f=R+f*(1-A[...,None])
        if i<=REV1+3:
            g=np.clip(f,0,255).astype(np.uint8).copy(); sparkles(g,40+min(1,(i-REV0)/(REV1-REV0))*680,1); f=g.astype(float)
    f=np.clip(f,0,255).astype(np.uint8)
    if len(sys.argv)>1: cv2.imwrite('prev_%03d.png'%i,cv2.cvtColor(f,cv2.COLOR_RGB2BGR))
    else: out.write(cv2.cvtColor(f,cv2.COLOR_RGB2BGR))
out.release()
