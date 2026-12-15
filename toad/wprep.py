# Prep for the winter clip: camera pan, text-free forest mosaic, toad-free background.
# Run in the work dir after frames are in wfull/. Writes wshift.json (if missing), wmosaic.png, wbg.png, wbgv.npy.
import cv2, numpy as np, json, os
N=462; OFF=240; MW=720+OFF+10; H=1280
rd=lambda i: cv2.imread('wfull/%03d.png'%i)
if not os.path.exists('wshift.json'):
    prev=None; s=[0.0]
    for i in range(1,N+1):
        g=cv2.cvtColor(rd(i),cv2.COLOR_BGR2GRAY)[20:260].astype(np.float32)
        if prev is not None: s.append(s[-1]+cv2.phaseCorrelate(prev,g)[0][0])
        prev=g
    json.dump(s,open('wshift.json','w'))
s=json.load(open('wshift.json'))
Y0,Y1,X0,X1=270,610,70,640
acc=np.zeros((Y1-Y0,MW,3)); cnt=np.zeros((Y1-Y0,MW))
bacc=np.zeros((H,MW,3)); bcnt=np.zeros((H,MW))
for i in range(1,426):
    f=rd(i).astype(np.float32)
    M=np.float32([[1,0,OFF-s[i-1]],[0,1,0]])
    v=np.ones((Y1-Y0,720),np.float32)
    if i>=30: v[:,X0:X1]=0
    acc+=cv2.warpAffine(f[Y0:Y1],M,(MW,Y1-Y0))*cv2.warpAffine(v,M,(MW,Y1-Y0),flags=cv2.INTER_NEAREST)[...,None]
    cnt+=cv2.warpAffine(v,M,(MW,Y1-Y0),flags=cv2.INTER_NEAREST)
    if i<19:
        bacc+=cv2.warpAffine(f,M,(MW,H)); bcnt+=cv2.warpAffine(np.ones((H,720),np.float32),M,(MW,H),flags=cv2.INTER_NEAREST)
cv2.imwrite('wmosaic.png',(acc/np.maximum(cnt,1)[...,None]).astype(np.uint8))
cv2.imwrite('wbg.png',(bacc/np.maximum(bcnt,1)[...,None]).astype(np.uint8)); np.save('wbgv.npy',(bcnt>0).astype(np.float32))
print('prep done')
