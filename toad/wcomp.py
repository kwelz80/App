# Winter scene compositor: snowy forest toad, food replaces the bowler hat, original text removed.
import cv2, numpy as np, json, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from text import build
rng=np.random.default_rng(3)
H,W=1280,720; OFF=240; N=462
s=json.load(open('wshift.json'))
mos=cv2.cvtColor(cv2.imread('wmosaic.png'),cv2.COLOR_BGR2RGB).astype(np.float32)
bg=cv2.cvtColor(cv2.imread('wbg.png'),cv2.COLOR_BGR2RGB).astype(np.float32)
Y0,Y1=270,610
tm=np.zeros((Y1-Y0,W),np.float32); tm[25:315,60:650]=1; tm=cv2.GaussianBlur(tm,(0,0),8)[...,None]
def shifted(img,i,h):
    M=np.float32([[1,0,s[i-1]-OFF],[0,1,0]]); return cv2.warpAffine(img,M,(W,h),flags=cv2.INTER_LINEAR)
# ---- text: "The answer is:" in the clip's red/white serif style, food name in gold chrome
os.environ.setdefault('TOP','372')
T,(ty0,ty1)=build(); Trgb=T[...,:3].astype(float); Ta=T[...,3].astype(float)/255
def red_line(txt,size,y):
    f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',size)
    m=Image.new('L',(W,H)); d=ImageDraw.Draw(m); w=d.textlength(txt,font=f); d.text(((W-w)/2,y),txt,font=f,fill=255)
    m=np.asarray(m).astype(float)/255
    st=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))).astype(float)/255
    sh=np.asarray(Image.fromarray((st*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(float)/255
    sh=np.roll(sh,(3,3),(0,1))*0.6
    rgb=np.zeros((H,W,3)); a=np.zeros((H,W))
    for c,al in (((40,0,0),sh),((255,255,255),st),((228,30,45),m)):
        rgb=np.array(c)*al[...,None]+rgb*(1-al[...,None]); a=al+a*(1-al)
    return rgb*a[...,None]/np.maximum(a,1e-4)[...,None]*1.0, a
Rrgb,Ra=red_line('The answer is:',46,300); Rrgb=Rrgb*Ra[...,None]
# ---- food image
_im=Image.open(os.environ['IMG']).convert('RGBA'); _rot=float(os.environ.get('ROT','0'))
if _rot: _im=_im.convert('RGBa').rotate(_rot,resample=Image.BICUBIC,expand=True).convert('RGBA')
sw=np.asarray(_im).astype(float); ys,xs=np.where(sw[...,3]>200); sx0,sx1,sy0,sy1=xs.min(),xs.max(),ys.min(),ys.max()
# ---- hat track, smoothed
tr=json.load(open('whtrack.json'))
first=next(k for k,r in enumerate(tr) if r)
cx=[];ww=[];bt=[]
for k in range(N):
    r=tr[max(k,first)] if k<425 else tr[424]
    x,y,w,h,_=r; cx.append(x+w/2); ww.append(w); bt.append(y+h)
def smooth(v,k=9):
    v=np.array(v,float); p=k//2
    med=np.array([np.median(v[max(0,i-2):i+3]) for i in range(len(v))])
    return np.convolve(np.pad(med,p,mode='edge'),np.ones(k)/k,mode='valid')
cx,ww,bt=smooth(cx),smooth(ww,15),smooth(bt)
def noise(scale,seed):
    r=np.random.default_rng(seed).random((H//scale+2,W//scale+2)).astype(np.float32)
    return cv2.resize(r,(W,H),interpolation=cv2.INTER_CUBIC)
nx,ny,nb=noise(40,1)-0.5,noise(40,2)-0.5,noise(12,3)
gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
def dissolve(rgb,a,t):
    # grainy break-up like the toad's own exit
    amp=t*40; mx=gx+nx*amp; my=gy+ny*amp-t*10
    rgb=cv2.remap(rgb.astype(np.float32),mx,my,cv2.INTER_LINEAR); a=cv2.remap(a.astype(np.float32),mx,my,cv2.INTER_LINEAR)
    k=np.clip((nb-(t*1.2-0.1))*6,0,1); a2=a*k
    return rgb*(a2/np.maximum(a,1e-4))[...,None], a2
def sparkles(img,edge_x):
    for k in range(40):
        y=ty0-10+rng.random()*(ty1-ty0+20); x=edge_x+rng.normal(0,25); r=rng.random()*6+2; c=(255,255,230)
        cv2.line(img,(int(x-r),int(y)),(int(x+r),int(y)),c,1,cv2.LINE_AA); cv2.line(img,(int(x),int(y-r)),(int(x),int(y+r)),c,1,cv2.LINE_AA)
FIN0,FIN1=26,44; D0,D1=427,441; RT0,RT1=40,60; REV0,REV1=100,145
WS=float(os.environ.get('WSCALE','1.1')); DROP=float(os.environ.get('DROP','0.0')); EUP=float(os.environ.get('EUP','0.5')); EX=float(os.environ.get('EX','0.56'))
out=cv2.VideoWriter('noaudio.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(W,H))
frames=[int(a) for a in sys.argv[1:]] or range(1,N+1)
for i in frames:
    f=cv2.cvtColor(cv2.imread('wfull/%03d.png'%i),cv2.COLOR_BGR2RGB).astype(np.float32)
    j=i-1
    if i>=30:   # remove original text
        f[Y0:Y1]=shifted(mos,i,Y1-Y0)*tm+f[Y0:Y1]*(1-tm)
    if FIN0<=i<D1+2:
        # erase hat with background
        em=np.zeros((H,W),np.float32); hh=ww[j]*0.68
        cv2.ellipse(em,(int(cx[j]),int(bt[j]-EUP*hh)),(int(EX*ww[j]),int(0.56*hh)),0,0,360,1,-1)
        em=cv2.GaussianBlur(em,(0,0),4)[...,None]
        if i<FIN1: em=em*min(1,(i-FIN0+4)/(FIN1-FIN0))
        f=shifted(bg,i,H)*em+f*(1-em)
        # food
        w=ww[j]*WS; sc=w/(sx1-sx0); S=cv2.resize(sw,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA)
        ox=int(round(cx[j]-(sx0+(sx1-sx0)/2)*sc)); oy=int(round(bt[j]+DROP*ww[j]-sy1*sc))
        L=np.zeros((H,W,3),np.float32); La=np.zeros((H,W),np.float32)
        y0,x0=max(oy,0),max(ox,0); y1,x1=min(oy+S.shape[0],H),min(ox+S.shape[1],W)
        sub=S[y0-oy:y1-oy,x0-ox:x1-ox]; La[y0:y1,x0:x1]=sub[...,3]/255; L[y0:y1,x0:x1]=sub[...,:3]*La[y0:y1,x0:x1,None]
        if i<FIN1: k=max(0,(i-FIN0)/(FIN1-FIN0)); L*=k; La*=k
        if i>=D0: L,La=dissolve(L,La,min(1,(i-D0)/(D1-D0)))
        f=L+f*(1-La[...,None])
    if i>=RT0:
        k=min(1,(i-RT0)/(RT1-RT0)); f=Rrgb*k+f*(1-Ra[...,None]*k)
    if i>=REV0:
        A=Ta.copy(); R=Trgb.copy()
        if i<=REV1:
            t=(i-REV0)/(REV1-REV0); wipe=np.clip((40+t*680-gx)/60,0,1); A=A*wipe; R=R*wipe[...,None]
        f=R+f*(1-A[...,None])
        if i<=REV1+3:
            g=np.clip(f,0,255).astype(np.uint8).copy(); sparkles(g,40+min(1,(i-REV0)/(REV1-REV0))*680); f=g.astype(np.float32)
    f=np.clip(f,0,255).astype(np.uint8)
    if len(sys.argv)>1: cv2.imwrite('prev_%03d.png'%i,cv2.cvtColor(f,cv2.COLOR_RGB2BGR))
    else: out.write(cv2.cvtColor(f,cv2.COLOR_RGB2BGR))
out.release()
