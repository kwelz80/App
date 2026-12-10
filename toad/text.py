from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np
F='/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
W,H=720,1280
def line_mask(txt,size,track):
    f=ImageFont.truetype(F,size)
    ws=[f.getbbox(c)[2]-f.getbbox(c)[0] for c in txt]
    adv=[f.getlength(c) for c in txt]
    tw=int(sum(adv)+track*(len(txt)-1))
    m=Image.new('L',(tw+40,size+40),0); d=ImageDraw.Draw(m)
    x=20
    for c,a in zip(txt,adv):
        d.text((x,20),c,font=f,fill=255); x+=a+track
    bb=m.getbbox(); return m.crop(bb)
def build():
    import os, json as _j
    spec=_j.loads(os.environ.get('LINES','[["CHICKEN PATTY",66,2],["SANDWICH",84,3]]'))
    gap=int(os.environ.get('GAP','16')); top=int(os.environ.get('TOP','384')); maxw=560
    ls=[]
    for t_,sz,tk in spec:
        l=line_mask(t_,sz,tk); sc=min(1,maxw/l.width)
        ls.append(l.resize((int(l.width*sc),int(l.height*sc)),Image.LANCZOS))
    M=Image.new('L',(W,H),0); y=top; starts=[]
    for l in ls:
        M.paste(l,((W-l.width)//2,y)); starts.append((y,y+l.height)); y+=l.height+gap
    bottom=y-gap
    m=np.asarray(M).astype(float)/255
    # gradient fill per line: pale yellow -> gold -> orange, with bright band
    yy=np.arange(H)[:,None]*np.ones((1,W))
    def grad(y0,y1):
        t=np.clip((yy-y0)/(y1-y0),0,1)
        stops=[(0,(255,252,215)),(0.45,(255,214,90)),(0.55,(240,150,30)),(1,(255,200,80))]
        out=np.zeros((H,W,3))
        for (a,ca),(b,cb) in zip(stops,stops[1:]):
            sel=(t>=a)&(t<=b); u=((t-a)/(b-a))[...,None]
            out[sel]=(np.array(ca)*(1-u)+np.array(cb)*u)[sel]
        return out
    fill=np.zeros((H,W,3))
    for k,(a0,a1) in enumerate(starts):
        lo=0 if k==0 else (starts[k-1][1]+a0)//2
        hi=H if k==len(starts)-1 else (a1+starts[k+1][0])//2
        fill[lo:hi]=grad(a0,a1)[lo:hi]
    def dil(mask,r):
        im=Image.fromarray((mask*255).astype(np.uint8))
        return np.asarray(im.filter(ImageFilter.MaxFilter(r))).astype(float)/255
    def blur(mask,r):
        im=Image.fromarray((np.clip(mask,0,1)*255).astype(np.uint8))
        return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(float)/255
    inner=dil(m,5)          # thin white rim
    outer=dil(m,13)         # purple/blue outline
    glow=blur(dil(m,15),9)
    # outline gradient: blue top-left to purple bottom
    t=np.clip((yy-top)/(bottom-top),0,1)[...,None]
    oc=np.array((90,120,255))*(1-t)+np.array((150,40,170))*t
    rgb=np.zeros((H,W,3)); a=np.zeros((H,W))
    def over(c,al):
        nonlocal rgb,a
        al=al[...,None] if al.ndim==2 else al
        rgb=c*al+rgb*(1-al); a=al[...,0]+a*(1-al[...,0])
    over(np.array((255,235,255))*np.ones((H,W,3)),glow*0.75)
    over(oc,outer)
    over(np.array((255,255,255))*np.ones((H,W,3)),inner)
    over(fill,m)
    # top highlight bevel
    sh=blur(m,2)-np.roll(blur(m,2),3,axis=0)
    hl=np.clip(sh,0,1)*m
    rgb=rgb+hl[...,None]*120
    rgb=np.clip(rgb,0,255)
    return np.dstack([rgb,a*255]).astype(np.uint8), (top,bottom)
if __name__=='__main__':
    t,_=build(); Image.fromarray(t).save('text.png'); print(_)
