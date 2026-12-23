"""cars.py: the traffic of the city scene. Blender paints it as glowing blocks; near the camera those read as toy bricks. The pattern is a formula (bl/city3b.py, material 'cars'),
so every car's exact place on the road is known: the near blocks are painted out and a small shaded car (body, cabin, glass, lamps, light on the asphalt) is drawn in the same spot
through the render's own camera (bl/campath3_*.json). Far away the lights stay lights."""
import json,cv2,numpy as np,functools
import ppl3
W,H=1080,1920; PL=json.load(open('bl/tex/plan.json')); ax=np.array(PL['axis'],float); _d=np.gradient(ax,axis=0); _d/=np.linalg.norm(_d,axis=1)[:,None]; nn=np.c_[_d[:,1],-_d[:,0]]; Ls=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ax,axis=0),axis=1))]; OFF=(3.4,6.8,10.2,13.6,-3.4,-6.8,-10.2,-13.6)
ss=lambda x,a,b: (lambda k:k*k*(3-2*k))(np.clip((x-a)/(b-a),0,1))
def _rot(x,k): return ((x<<k)|(x>>(32-k)))&0xffffffff
@functools.lru_cache(None)
def h3(x,y,z):
    """Blender's white noise (Jenkins hash), so exactly the same cells hold a car"""
    M=0xffffffff; u=[int(np.frombuffer(np.float32(v).tobytes(),np.uint32)[0]) for v in (x,y,z)]; k=(0xdeadbeef+12+13)&M; a,b,c=(k+u[0])&M,(k+u[1])&M,(k+u[2])&M
    c^=b; c=(c-_rot(b,14))&M; a^=c; a=(a-_rot(c,11))&M; b^=a; b=(b-_rot(a,25))&M; c^=b; c=(c-_rot(b,16))&M; a^=c; a=(a-_rot(c,4))&M; b^=a; b=(b-_rot(a,14))&M; c^=b; c=(c-_rot(b,24))&M
    return c/0xffffffff
def frame_at(q,L):
    p=np.array([np.interp(L,Ls,ax[:,0]),np.interp(L,Ls,ax[:,1])]); n=np.array([np.interp(L,Ls,nn[:,0]),np.interp(L,Ls,nn[:,1])]); p2=np.array([np.interp(L+2,Ls,ax[:,0]),np.interp(L+2,Ls,ax[:,1])]); d=p2-p; d/=np.linalg.norm(d)+1e-9; return p+n*OFF[q],d,n
def proj(P,e,R,l): v=np.asarray(P,float)-e; Z=-(v@R[:,2]); f=l/36*W; return np.stack([(v@R[:,0])/Z*f+W/2,-(v@R[:,1])/Z*f+H/2],-1),Z,f
def cells(t):
    for q in range(8):
        sg=1 if q<4 else -1; sp=75+((q*.37)%1)*40; base=t*sg*sp-15*q*3.7
        for n in range(int(np.floor((Ls[3]-base)/15)),int(np.ceil((Ls[-1]-base)/15))):
            if h3(float(n),float(q),3.)>.38: yield q,n,15*n+base,sg
PAINT=((.80,.80,.80),(.74,.76,.78),(.50,.50,.49),(.27,.26,.26),(.075,.07,.07),(.06,.055,.055),(.20,.11,.07),(.10,.09,.33))
S_=3
def cars(f,j,kind='openC',t=None,ng=None):
    """f: composed picture before people and titles, j: frame of that Blender take"""
    if kind=='openC' and j<130: return f
    t=j/30. if t is None else t; ng=float(ss(t,4.3,4.9)) if ng is None else ng
    if ng<.02: return f
    e,R,l=ppl3.cam(kind,j); L=[]
    for q,n,b,sg in cells(t):
        c=b+15*(.74 if sg>0 else .26); 
        if not 4<c<Ls[-1]-3: continue
        p,d,nv=frame_at(q,c); P,Z,fo=proj([p[0],p[1],.8],e,R,l)
        if Z<2: continue
        k=fo/Z; w=float(ss(k,3.3,4.7))
        if k<2.1 or not(-30<P[0]<W+30 and -30<P[1]<H+30): continue
        XS=np.linspace(.36,1.03,9) if sg>0 else np.linspace(.64,-.03,9); G_=[frame_at(q,b+15*x) for x in XS]; A,_,_=proj([[*o[0],.8] for o in G_],e,R,l); B1,_,_=proj([[*(o[0]+o[2]*1.75),.8] for o in G_],e,R,l); B2,_,_=proj([[*(o[0]-o[2]*1.75),.8] for o in G_],e,R,l); L.append((Z,q,n,sg,c,w,k,A,B1,B2))
    if not L: return f
    al=np.concatenate([a[7] for a in L]); x0,x1=int(max(0,al[:,0].min()-34)),int(min(W,al[:,0].max()+34)); y0,y1=int(max(0,al[:,1].min()-34)),int(min(H,al[:,1].max()+34))
    if x1-x0<20 or y1-y0<20: return f
    s=np.clip(f[y0:y1,x0:x1],0,255).astype(np.float32); b_,g_,r_=s[...,0],s[...,1],s[...,2]; lum_=.114*b_+.587*g_+.299*r_; isr=(r_>84)&(r_-g_>32)&((g_<.36*r_)|((g_<.87*r_)&(b_>.34*r_))); isw=(np.minimum(np.minimum(r_,g_),b_)>112)&(r_-b_<84); h,w_=r_.shape
    lm=np.zeros((h,w_),np.float32); lx=np.zeros((h,w_),np.uint8); K=[]
    def at(M,P): x=np.rint(P[:,0]-x0).astype(int); y=np.rint(P[:,1]-y0).astype(int); i=(x>1)&(x<w_-2)&(y>1)&(y<h-2); return M[np.clip(y,1,h-2),np.clip(x,1,w_-2)],i
    i3=np.ones((3,3),np.uint8); Lr,Lw=[cv2.dilate(o.astype(np.uint8),i3)>0 for o in (isr,isw)]; ll=cv2.GaussianBlur(lum_,(0,0),.8); rr=cv2.GaussianBlur(r_-g_,(0,0),.8)
    for Z,q,n,sg,c,w,k,A,B1,B2 in L:                                                        # how much of the block is really in view (a roof may stand in front): lit in its middle, asphalt beside it
        M=Lr if sg>0 else Lw; o,i=at(M,A); c0,_=at(ll,A); s1,_=at(ll,B1); s2,_=at(ll,B2); rc,_=at(rr,A); r1,_=at(rr,B1); r2,_=at(rr,B2); ok=i&o&(((np.minimum(r1,r2)<.80*rc)|(np.minimum(s1,s2)<.78*c0)) if sg>0 else ((s1<c0-9)|(s2<c0-9))&(np.minimum(s1,s2)<150)); K.append(float(ok[2:].mean()))
        z=np.zeros((h,w_),np.uint8); pts=np.rint((A-[x0,y0])*8).astype(np.int32); th=int(max(4,round(1.1*k+7)))
        for u_ in range(8):
            if ok[u_] and ok[u_+1]: cv2.line(z,tuple(map(int,pts[u_])),tuple(map(int,pts[u_+1])),1,th,cv2.LINE_8,3)
        z&=cv2.dilate((isr if sg>0 else isw).astype(np.uint8),np.ones((7,7),np.uint8)); lx|=z; lm=np.maximum(lm,z*float(ss(w,0,.55)))
    G_=[frame_at(0,x) for x in np.linspace(5,420,90)]; ed=[proj([[*(o[0]+o[2]*w0),.8] for o in G_],e,R,l) for w0 in (-19.5,12.5)]; g_ok=(ed[0][1]>2)&(ed[1][1]>2); road=np.zeros((h,w_),np.uint8); cv2.fillPoly(road,[np.rint(np.clip(np.r_[ed[0][0][g_ok],ed[1][0][g_ok][::-1]]-[x0,y0],-4000,4000)).astype(np.int32)],1); lx|=cv2.dilate((isr|(isw&(r_-b_<38)&(b_>150))).astype(np.uint8),i3)&road
    bg=cv2.inpaint(s.round().astype(np.uint8),cv2.dilate(lx,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))),3,cv2.INPAINT_TELEA).astype(np.float32); sm=np.clip(cv2.GaussianBlur(cv2.dilate(lm,i3),(0,0),.9)[...,None]*1.25,0,1); out=s*(1-sm)+bg*sm; base=cv2.GaussianBlur(bg,(0,0),6)
    E=float(np.interp(t,(4.3,4.7,5.3),(236,190,118)))*(1. if kind!='end' else 1-.6*float(ss(j/30.,.35,1.15))); hz=float(np.interp(t,(4.3,4.8,5.4),(.44,.26,.15))); col=np.zeros((h*S_,w_*S_,3),np.uint8); alp=np.zeros((h*S_,w_*S_),np.uint8); yy,xx=np.mgrid[0:h,0:w_].astype(np.float32); add=np.zeros_like(out); core=[]; shade=np.ones((h,w_),np.float32)
    for (Z,q,n,sg,c,w,k,A,B1,B2),vis in sorted(zip(L,K),key=lambda o:-o[0][0]):
        v=w*float(ss(vis,.55,.95))*float(ss(ng,.03,.30)); 
        if v<.02: continue
        p,d,nv=frame_at(q,c); d=d*sg; al_=np.array(PAINT[int(h3(float(n),float(q),7.)*7.999)]); cx,cy=(A[4]-[x0,y0]); near=base[int(np.clip(cy,0,h-1)),int(np.clip(cx,0,w_-1))]
        def P3(sv,wv,zv): return np.array([p[0]+d[0]*sv+nv[0]*wv,p[1]+d[1]*sv+nv[1]*wv,zv])
        def poly(pts,rgb):
            Q,Zq,_=proj([P3(*o) for o in pts],e,R,l); Q=np.rint((Q-[x0,y0]+.5)*S_*16-8).astype(np.int32); cc=np.asarray(rgb,float)*(1-hz)+near*hz; cc=np.clip(cc*v,0,255); cv2.fillConvexPoly(col,Q,[float(o) for o in cc],cv2.LINE_8,4); cv2.fillConvexPoly(alp,Q,255*v,cv2.LINE_8,4)
        tint=np.array([1.02,.98,1.]); top=al_*E*tint; side=al_*E*.60*tint; back=al_*E*.44*tint; glass=np.array([.115,.10,.095])*E; gtop=np.array([.20,.18,.17])*E
        cs=np.sign((e[:2]-p)@nv) or 1.; ce=np.sign((e[:2]-p)@d) or 1.; a_,b1=.92*cs,2.25*ce                                                          # the side and the end that face the camera
        q0,_,_=proj([P3(0,0,.05)],e,R,l); q0=q0[0]-[x0,y0]; ex,_,_=proj([P3(2.4,0,.05)],e,R,l); u=ex[0]-[x0,y0]-q0; lu=np.linalg.norm(u)+1e-6; u=u/lu; U=(xx-q0[0])*u[0]+(yy-q0[1])*u[1]; V=-(xx-q0[0])*u[1]+(yy-q0[1])*u[0]; shade*=1-.46*v*np.exp(-((U/(lu*1.15))**2+(V/(1.25*k*max(.35,abs(u[1]))+1))**2)*1.1)
        poly([(-2.25,a_,.28),(2.25,a_,.28),(2.25,a_,.88),(-2.25,a_,.88)],side); poly([(b1,-.92,.28),(b1,.92,.28),(b1,.92,.88),(b1,-.92,.88)],back); poly([(-2.25,-.92,.88),(2.25,-.92,.88),(2.25,.92,.88),(-2.25,.92,.88)],top)
        r0,r1,g0,g1=-1.25,.35,-1.85,1.05; poly([(g0,.80*cs,.88),(g1,.80*cs,.88),(r1,.66*cs,1.42),(r0,.66*cs,1.42)],glass); gg,rr_=(g1,r1) if ce>0 else (g0,r0); poly([(gg,-.80,.88),(gg,.80,.88),(rr_,.66,1.42),(rr_,-.66,1.42)],gtop); poly([(r0,-.66,1.42),(r1,-.66,1.42),(r1,.66,1.42),(r0,.66,1.42)],top*1.05)
        lamp=float(ss(ng,.05,.7))*v
        for wv in (-.66,.66):
            o,_,_=proj([P3(b1,wv,.70)],e,R,l); o=o[0]-[x0,y0]; e2=(xx-o[0])**2+(yy-o[1])**2; r1_=max(1.22,.135*k); core.append((e2,r1_,lamp,sg)); far=1-float(ss(k,4.8,7.5)); hs=max(2.3,.36*k); add+=np.exp(-e2/(2*hs*hs))[...,None]*(np.array([26,18,225],np.float32)*(.58+.34*far) if sg>0 else np.array([156,168,178],np.float32)*(.50+.22*far))*lamp
        o,_,_=proj([P3(ce*(4.4 if sg>0 else 6.2),0,.05)],e,R,l); o=o[0]-[x0,y0]; U=(xx-o[0])*u[0]+(yy-o[1])*u[1]; V=-(xx-o[0])*u[1]+(yy-o[1])*u[0]; lg=lu/2.4; add+=np.exp(-((U/(1.9*lg+1.2))**2+(V/(1.05*k*.8+1))**2))[...,None]*(np.array([8,6,74],np.float32) if sg>0 else np.array([44,54,62],np.float32))*lamp
    A_=cv2.resize(alp,(w_,h),interpolation=cv2.INTER_AREA).astype(np.float32)[...,None]/255; C_=cv2.resize(col,(w_,h),interpolation=cv2.INTER_AREA).astype(np.float32); out=out*shade[...,None]; out=out*(1-A_)+C_
    for e2,r1_,lamp,sg in core: g=(np.exp(-(e2/(2*r1_*r1_))**1.4)*lamp)[...,None]; out+=(np.array([132,112,255] if sg>0 else [244,250,255],np.float32)-out)*g
    out=255-(255-np.clip(out,0,255))*(1-np.clip(add,0,255)/255.); f=f.copy(); f[y0:y1,x0:x1]=out; return f
