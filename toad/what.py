# Template-track the bowler hat through the winter clip (from a manual box on frame 200).
import cv2, numpy as np, json
REF=200; BX=(175,628,197,134)   # x,y,w,h of hat on frame 200
rd=lambda i: cv2.imread('wfull/%03d.png'%i)
x,y,w,h=BX; tpl0=rd(REF)[y:y+h,x:x+w].astype(np.float32)
res={REF:[x,y,w,h,1.0]}
def step(i,prev):
    px,py,pw,ph,_=prev; f=rd(i).astype(np.float32); best=None
    for sc in np.linspace(0.94,1.06,7):
        nw=int(round(pw*sc)); nh=int(round(ph*sc))
        if nw<12 or nh<8: continue
        t=cv2.resize(tpl0,(nw,nh),interpolation=cv2.INTER_AREA)
        cx,cy=px+pw/2,py+ph/2; R=max(30,int(0.3*nw))
        x0=int(max(0,cx-nw/2-R)); y0=int(max(0,cy-nh/2-R)); x1=int(min(720,cx+nw/2+R)); y1=int(min(1280,cy+nh/2+R))
        win=f[y0:y1,x0:x1]
        if win.shape[0]<nh or win.shape[1]<nw: continue
        r=cv2.matchTemplate(win,t,cv2.TM_CCOEFF_NORMED); _,mv,_,ml=cv2.minMaxLoc(r)
        if best is None or mv>best[4]: best=[x0+ml[0],y0+ml[1],nw,nh,float(mv)]
    return best
p=res[REF]
for i in range(REF+1,463): p=step(i,p); res[i]=p
p=res[REF]
for i in range(REF-1,29,-1): p=step(i,p); res[i]=p
out=[res.get(i) for i in range(1,463)]
json.dump(out,open('whtrack.json','w'))
for i in (30,40,60,100,150,200,250,300,350,400,425,430,440): print(i,[round(v,2) if isinstance(v,float) else v for v in out[i-1]])
