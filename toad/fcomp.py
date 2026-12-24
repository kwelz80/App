# Field scene compositor: green field toad, food replaces the red fez, original text removed.
import cv2, numpy as np, json, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from text import build
rng=np.random.default_rng(3)
H,W=1280,720; OFF=400; N=362
SH=json.load(open('fshift.json')); ssky,sfld=SH['sky'],SH['field']
sky=cv2.cvtColor(cv2.imread('fsky.png'),cv2.COLOR_BGR2RGB).astype(np.float32)
mos=cv2.cvtColor(cv2.imread('fmos.png'),cv2.COLOR_BGR2RGB).astype(np.float32)
MY0,MY1=400,820
rowb=np.clip((np.arange(H)-425)/25,0,1).astype(np.float32)[:,None,None]   # 0 = sky layer, 1 = field layer
def plate(i):
    P=np.zeros((H,W,3),np.float32)
    P[0:470]=cv2.warpAffine(sky,np.float32([[1,0,ssky[i-1]],[0,1,0]]),(W,470),borderMode=cv2.BORDER_REPLICATE)
    Fm=np.zeros((H,W,3),np.float32)
    Fm[MY0:MY1]=cv2.warpAffine(mos,np.float32([[1,0,sfld[i-1]-OFF],[0,1,0]]),(W,MY1-MY0),borderMode=cv2.BORDER_REPLICATE)
    return P*(1-rowb)+Fm*rowb
tm=np.zeros((H,W),np.float32); tm[205:575,130:600]=1; tm=cv2.GaussianBlur(tm,(0,0),8)[...,None]
# ---- text: "The answer is:" in the clip's red/white serif style, food name in gold chrome
os.environ.setdefault('TOP','292')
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
Rrgb,Ra=red_line('The answer is:',46,220); Rrgb=Rrgb*Ra[...,None]
# ---- food image
_im=Image.open(os.environ['IMG']).convert('RGBA'); _rot=float(os.environ.get('ROT','0'))
if _rot: _im=_im.convert('RGBa').rotate(_rot,resample=Image.BICUBIC,expand=True).convert('RGBA')
sw=np.asarray(_im).astype(float); ys,xs=np.where(sw[...,3]>200); sx0,sx1,sy0,sy1=xs.min(),xs.max(),ys.min(),ys.max()
# ---- fez track, smoothed (fez enters from the right edge, so use its left edge + steady width there)
tr=json.load(open('ffez.json'))
wmed=float(np.median([r[2] for r in tr[59:320] if r]))
hmed=float(np.median([r[3] for r in tr[59:320] if r]))
cx=[];ww=[];bt=[]; last=None
for k in range(N):
    r=tr[k] if k<328 else None
    if r and (r[2]<0.8*wmed or r[3]<0.8*hmed): r=[r[0],r[1]+r[3]-hmed if r[3]<0.8*hmed else r[1],wmed,hmed]
    if r is None: r=last if last else None
    if r is None: cx.append(np.nan); ww.append(wmed); bt.append(np.nan); continue
    x,y,w,h=r; last=r; cx.append(x+w/2); ww.append(wmed); bt.append(y+h)
cx=np.array(cx); bt=np.array(bt); fi=int(np.argmax(~np.isnan(cx)))
cx[:fi]=cx[fi]+(fi-np.arange(fi))*(cx[fi]-cx[fi+6])/6; bt[:fi]=bt[fi]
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
FIN0,FIN1=12,30; D0,D1=326,342; RT0,RT1=30,50; REV0,REV1=80,125
WS=float(os.environ.get('WSCALE','2.1')); DROP=float(os.environ.get('DROP','0.1')); EUP=float(os.environ.get('EUP','0.5')); EX=float(os.environ.get('EX','0.62'))
out=cv2.VideoWriter('noaudio.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(W,H))
frames=[int(a) for a in sys.argv[1:]] or range(1,N+1)
for i in frames:
    f=cv2.cvtColor(cv2.imread('ffull/%03d.png'%i),cv2.COLOR_BGR2RGB).astype(np.float32)
    j=i-1; P=plate(i)
    f=P*tm+f*(1-tm)   # remove original text
    if FIN0<=i<D1+12:
        # erase hat with background
        em=np.zeros((H,W),np.float32); hh=hmed
        cv2.ellipse(em,(int(cx[j]),int(bt[j]-EUP*hh)),(int(EX*ww[j]),int(0.56*hh)),0,0,360,1,-1)
        em=cv2.GaussianBlur(em,(0,0),4)[...,None]
        if i<FIN1: em=em*min(1,(i-FIN0+4)/(FIN1-FIN0))
        f=P*em+f*(1-em)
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
