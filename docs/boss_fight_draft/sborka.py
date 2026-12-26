# -*- coding: utf-8 -*-
"""Музыка владельца («Beneath The Crushing Weight», 144 уд/мин, соль-диез минор) → дорожка music.npy длиной с бой (44100, стерео).
Куски: (T боя начало, T конец, секунда трека на начале, скорость, способ, дБ начало, дБ конец)."""
import numpy as np, scipy.io.wavfile as W, scipy.signal as S, subprocess, sys
SR=44100; DUR=43.753; N=int(round(DUR*SR)); PAD=3*SR
x=W.read('t44.wav')[1].astype(float)/32768
def cut(a,b): return x[int(round(a*SR)):int(round(b*SR))].copy()
def lp(y,f,o=4): return S.sosfilt(S.butter(o,f,'low',fs=SR,output='sos'),y,axis=0)
def fade(y,a,b):
    i,j=int(a*SR),int(b*SR); y=y.copy()
    if i: y[:i]*=np.sin(np.linspace(0,np.pi/2,i))[:,None]
    if j: y[-j:]*=np.cos(np.linspace(0,np.pi/2,j))[:,None]
    return y
out=np.zeros((N+PAD,2))
def put(t,y,g0=0.,g1=None):
    g=10**(np.linspace(g0,g0 if g1 is None else g1,len(y))/20)[:,None]; i=int(round(t*SR)); out[i:i+len(y)]+=y*g
X=.02                                                       # стык: 20 мс внахлёст
O1,O2,O3=13.418-6.234,128.419-19.428,131.752-22.856           # удар трека = удар сцены
S1=12.349; H=21.42; Q=29.505
put(0,fade(cut(O1,S1+O1),.9,X),2.5)                          # 0:07–0:20 гул и тиканье грозы → барабаны вступают на УДАРЕ 1
put(S1-X,fade(cut(S1-X+O2,H+O2),X,.05),0)                    # 2:01–2:10 нагнетание: луч, рывки; сильная доля — на ПАДЕНИИ пса
put(H-.05,fade(cut(H-.05+O3,Q+O3-.004),.05,.012),0)          # пауза трека, затакт, ПИК 2:11,8 — на огромной молнии
i1,ih,fl,vic,fc=30.656,32.943,36.490,39.249,43.220
q=138.418                                                    # следующий удар трека придержан до BAM
n=ih-i1; y=cut(q-n/2-.02,q); y=S.resample(y,len(y)*2); y=lp(y,np.array(1100)); put(ih-len(y)/SR,fade(y,.12,.01),-4,-1)  # слоу-мо: та же музыка вдвое медленнее, на октаву ниже
put(ih,fade(cut(q-.004,q+fl-ih+.01),.002,.03),1.5,.5)        # BAM и поимка — пик дальше с того же удара
put(fl,fade(cut(155.95,157.35),.004,1.0),-5,-9)              # поймал: послезвучие 2:36
v=162.585-.018; put(vic,fade(cut(v,v+DUR-vic+1.2),.004,1.),2.5,2.5)   # CAUGHT!: мажорная развязка 2:42,6 (си — ми — си)
np.save('music.npy',out.astype(np.float32)); W.write('music.wav',SR,(np.clip(out[:N]*.7,-1,1)*32767).astype(np.int16))
