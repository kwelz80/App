# Prep for the field clip (green field, fez toad): pan tracks, fez track, text-free plates.
# Run in the work dir after frames are in ffull/. Writes fshift.json, ffez.json, fsky.png, fmos.png.
import cv2, numpy as np, json, os
N=362; OFF=400; H=1280; W=720; MW=W+OFF
rd=lambda i: cv2.imread('ffull/%03d.png'%i)
gr=lambda f: cv2.cvtColor(f,cv2.COLOR_BGR2GRAY).astype(np.float32)
if not os.path.exists('fshift.json'):
    sky=[0.0]; fld=[0.0]; prev=gr(rd(1)); win=cv2.createHanningWindow((140,520),cv2.CV_32F)
    for i in range(2,N+1):
        g=gr(rd(i))
        sky.append(sky[-1]+cv2.phaseCorrelate(prev[0:200],g[0:200])[0][0])
        fld.append(fld[-1]+cv2.phaseCorrelate(prev[750:1270,0:140],g[750:1270,0:140],win)[0][0])
        prev=g
    json.dump({'sky':sky,'field':fld},open('fshift.json','w'))
S=json.load(open('fshift.json')); fld=S['field']
if not os.path.exists('ffez.json'):
    tr=[]
    for i in range(1,N+1):
        h=cv2.cvtColor(rd(i),cv2.COLOR_BGR2HSV)
        m=(((h[...,0]<8)|(h[...,0]>172))&(h[...,1]>130)&(h[...,2]>70)).astype(np.uint8); m[:500]=0; m[900:]=0
        n,l,st,_=cv2.connectedComponentsWithStats(m)
        if n>1 and st[1:,4].max()>400: k=1+np.argmax(st[1:,4]); tr.append([int(v) for v in st[k][:4]])
        else: tr.append(None)
    json.dump(tr,open('ffez.json','w'))
# sky plate: frame 1, rows 0-470
cv2.imwrite('fsky.png',rd(1)[0:470])
# field mosaic rows 400-820 in scene coords (X = x - shift + OFF), toad- and text-free pixels only
Y0,Y1=400,820
acc=np.zeros((Y1-Y0,MW,3)); cnt=np.zeros((Y1-Y0,MW))
for i in range(1,331):
    f=rd(i)[Y0:Y1].astype(np.float32); v=np.zeros((Y1-Y0,W),np.float32)
    if i<=6: v[:]=1
    else: v[:,0:140]=1
    M=np.float32([[1,0,OFF-fld[i-1]],[0,1,0]])
    vw=cv2.warpAffine(v,M,(MW,Y1-Y0),flags=cv2.INTER_NEAREST)
    acc+=cv2.warpAffine(f,M,(MW,Y1-Y0))*vw[...,None]; cnt+=vw
cv2.imwrite('fmos.png',(acc/np.maximum(cnt,1)[...,None]).astype(np.uint8))
print('field prep done', 'uncovered cols', int((cnt.max(0)==0).sum()))
