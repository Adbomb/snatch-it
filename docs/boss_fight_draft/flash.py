import sys,glob
from PIL import Image
import numpy as np
fs=sorted(glob.glob(sys.argv[1]+'/*.jpg')+glob.glob(sys.argv[1]+'/*.png'));fps=int(sys.argv[2]);t0=float(sys.argv[3])
L=[];R=[]
for f in fs:
    a=np.asarray(Image.open(f).convert('RGB').resize((64,36))).astype(float)/255
    lin=a**2.2;L.append((lin@[.2126,.7152,.0722]));R.append(((a[...,0]>.8)&(a[...,1]<.25)&(a[...,2]<.25)).mean())
L=np.array(L);ev=[]
# вспышка: пара противоположных скачков яркости >=0.1 на >=25% кадра (темная сторона <0.8)
d=[];
for i in range(1,len(L)):
    up=((L[i]-L[i-1])>.1)&(L[i-1]<.8);dn=((L[i-1]-L[i])>.1)&(L[i]<.8)
    s=0
    if up.mean()>.25:s=1
    if dn.mean()>.25:s=-1
    if s:d.append((round(t0+i/fps,2),s,round(max(up.mean(),dn.mean()),2)))
print('скачки',d);print('средняя',[(round(t0+i/fps,2),round(float(L[i].mean()),2)) for i in range(0,len(L),15)]);print('красный макс',max(R))
