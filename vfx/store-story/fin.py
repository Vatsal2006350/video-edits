"""fin.py: shared finishing for rendered shots and plates: bloom, haze, grain, chromatic edge, flash."""
import cv2,numpy as np
from fx import *
def bloom(f,th=150,amt=.55,sig=(6,22,70),tint=(1,1,1)):
    f=f.astype(np.float32); h=np.maximum(f-th,0); s=cv2.resize(h,(W//4,H//4),interpolation=cv2.INTER_AREA); o=0
    for g,w in zip(sig,(.5,.32,.28)): o=o+cv2.GaussianBlur(s,(0,0),g/4)*w
    g=cv2.resize(o,(W,H),interpolation=cv2.INTER_LINEAR)*np.array(tint,np.float32)*amt*2.4; return 255-(255-np.minimum(f,255))*(1-np.clip(g,0,255)/255)
def ca(f,k):
    if k<.05: return f
    f=f.astype(np.float32); o=f.copy(); z=1+k/540; o[...,2]=warp(f[...,2],sim(z,W/2,H/2,W/2,H/2)); o[...,0]=warp(f[...,0],sim(1/z,W/2,H/2,W/2,H/2)); return o
_G=[np.random.default_rng(i).normal(0,1,(H//2,W//2,1)).astype(np.float32) for i in range(6)]
def grain(f,i,amt=2.0): g=cv2.resize(_G[i%6],(W,H),interpolation=cv2.INTER_LINEAR)[...,None]; l=f.mean(2,keepdims=True)/255; return f+g*amt*(1.15-.6*l)
