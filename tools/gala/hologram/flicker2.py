import cv2, numpy as np, json
import sys
D=sys.argv[1]; A0=int(sys.argv[2])
S=0.25
def load(d,i): return cv2.resize(cv2.imread(f"W60/{d}/f{i:04d}.jpg"),None,fx=S,fy=S,interpolation=cv2.INTER_AREA).astype(np.int16)
def osc(a,b,c):
    d1=b-a; d2=c-b; m=np.minimum(np.abs(d1),np.abs(d2)); m[(d1*d2)>=0]=0; return m.max(2)
O=[load(D,i) for i in (A0,A0+1)]; F=[load("frames",i) for i in (354,355)]
heat=np.zeros(O[0].shape[:2],np.float32); res=[]
for i in range(A0+2,2454):
    O.append(load(D,i)); F.append(load("frames",i))
    e=np.clip(osc(*O[-3:]).astype(np.float32)-osc(*F[-3:])-5,0,None)
    heat+=e; res.append((i-1, float(e.mean()), float((e>12).sum())))
    O.pop(0); F.pop(0)
res=np.array(res); np.save(f"W60/flick_{D}.npy",res)
top=res[np.argsort(-res[:,2])[:20]]
print([(round(r[0]/60,2), int(r[2])) for r in top])
print("median px", np.median(res[:,2]), "mean", res[:,2].mean())
h=np.clip(heat/np.percentile(heat,99.5)*255,0,255).astype(np.uint8)
f=cv2.resize(cv2.imread("W60/"+D+"/f1200.jpg"),None,fx=S,fy=S)
cv2.imwrite(f"peek/osc_{D}.jpg", np.hstack([cv2.applyColorMap(h,cv2.COLORMAP_JET), f]))
