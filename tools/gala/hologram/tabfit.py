import cv2, numpy as np, json, math
from scipy.optimize import minimize
im=cv2.imread("/home/claude/yadl/f0_4k.png").astype(np.int16)
B,G,R=im[...,0],im[...,1],im[...,2]
red=((R-G)>45)&((R-B)>25)
H_,W_=red.shape; yy,xx=np.mgrid[0:H_,0:W_]
def near_line(x1,y1,x2,y2,d=12):
    a=y2-y1; b=x1-x2; c=x2*y1-x1*y2; return np.abs(a*xx+b*yy+c)/np.hypot(a,b)<d
for L in [(0,1238,1975,1770),(50,1926,1701,1145),(880,1557,950,1172)]: red&=~near_line(*L)
red[:950]=False; red[2160:]=False
dt_=cv2.distanceTransform((~red).astype(np.uint8),cv2.DIST_L2,3)
dt_=np.minimum(dt_,25)
d=json.load(open("/home/claude/holo/data/k_1h.json"))
K=np.array([[x[0]/3600000+7,float(x[1]),float(x[2]),float(x[3]),float(x[4])] for x in d])
t0=(np.datetime64('2026-12-01T00:00')-np.datetime64('1970-01-01T00:00')).astype('timedelta64[h]').astype(float)
K[:,0]-=t0     # hours since Dec 1 00:00 local
sel=(K[:,0]>=3*24+12)&(K[:,0]<=10*24+16)        # Dec 4 12:00 .. Dec 11 16:00 local
Kr=K[sel]; Kr=Kr[Kr[:,4]<Kr[:,1]]               # red candles only
# sample points along each red candle (wick+body)
pts=[]
for to,o,h,l,c in Kr:
    for f in np.linspace(0,1,9): pts.append((to+0.5, l+(h-l)*f))
pts=np.array(pts)
M0=json.load(open("/home/claude/yadl/tabmap.json")); th=M0["th"]; at=M0["at"]; ap=M0["ap"]
def chart2img(P, h):
    # h: 8 homography params on normalised chart coords
    u=(P[:,0]-120)/100.0; v=(P[:,1]-46000)/5000.0
    Hm=np.array([[h[0],h[1],h[2]],[h[3],h[4],h[5]],[h[6],h[7],1.0]])
    q=np.c_[u,v,np.ones(len(u))]@Hm.T; return q[:,:2]/q[:,2:3]
# initial from affine fit: x' = (t - at1)/at0, y' = (p - ap1)/ap0, image = rot(th)(x',y')
c,s=math.cos(th),math.sin(th)
A0=np.array([[100/at[0],0,(120-at[1])/at[0]],[0,5000/ap[0],(46000-ap[1])/ap[0]],[0,0,1]])
Rm=np.array([[c,-s,0],[s,c,0],[0,0,1]]); Hi=Rm@A0; Hi/=Hi[2,2]
h0=np.array([Hi[0,0],Hi[0,1],Hi[0,2],Hi[1,0],Hi[1,1],Hi[1,2],0,0])
def cost(h):
    q=chart2img(pts,h); x=np.clip(q[:,0],0,W_-1).astype(int); y=np.clip(q[:,1],0,H_-1).astype(int)
    return float(np.mean(dt_[y,x]))
print("init cost", cost(h0))
best=h0
for it in range(3):
    r=minimize(cost,best,method="Nelder-Mead",options=dict(maxiter=4000,xatol=1e-4,fatol=1e-3))
    best=r.x; print("cost", r.fun)
json.dump(dict(h=list(best)),open("/home/claude/yadl/tabH.json","w"))
# visual check: draw all candles (red+teal) predicted over the tablet image
vis=cv2.imread("/home/claude/yadl/f0_4k.png")
Ka=K[(K[:,0]>=3*24+12)&(K[:,0]<=10*24+16)]
for to,o,h,l,cl in Ka:
    q=chart2img(np.array([[to+0.5,h],[to+0.5,l]]),best).astype(int)
    cv2.line(vis,tuple(q[0]),tuple(q[1]),(255,0,0) if cl>=o else (0,255,255),2)
cv2.imwrite("/home/claude/holo/peek/tabfit.jpg", cv2.resize(vis[900:2250,:],None,fx=0.5,fy=0.5))
