import math, sys
from mathutils import Vector as V
from anim import Clip, ss, lerp
S=math.sin; C=math.cos; PI=math.pi
def rotx(d,a):
    a=math.radians(a); return V((0,d.y*C(a)-d.z*S(a),d.y*S(a)+d.z*C(a)))
def tailwave(f,T,amp,up=0.0,phase=0.0):
    return {f"tail_0{i+1}":(up*(1 if i==0 else 0.4), 0, amp*S(2*PI*(f/T)+phase-0.7*i)) for i in range(4)}

class Gait(Clip):
    def __init__(s,name,T,duty,L,h,fold,hfold,offs,bob,extra=None):
        super().__init__(name,T); s.T=T; s.duty=duty; s.L=L; s.h=h; s.fold=fold; s.hfold=hfold; s.offs=offs; s.bob=bob; s.extra=extra
    def leg(s,k,f,rest):
        wrist0,paw0,knee0=rest[k]
        p=(f/s.T+s.offs[k])%1.0
        d=paw0-wrist0
        if p<s.duty:
            t=p/s.duty; dy=-s.L/2+s.L*t; lift=0; a=0
        else:
            t=(p-s.duty)/(1-s.duty); dy=s.L/2-s.L*ss(t); lift=s.h*S(PI*t)+0.03*S(PI*min(1,t*2))
            a=(s.fold if k[0]=="F" else s.hfold)*S(PI*min(1,t*1.15))
        wrist=wrist0+V((0,dy,lift)); paw=wrist+rotx(d,a)
        paw.z=max(paw.z,paw0.z)
        return paw,wrist
    def root(s,f):
        ph=2*PI*f/s.T
        return (0,0,s.bob[0]*C(2*ph)+s.bob[1]), (s.bob[2]*S(ph),0,0)
    def body(s,f):
        ph=2*PI*f/s.T
        b={"neck_01":(-s.bob[2]*0.6*S(ph),0,0),"head":(2*C(2*ph),0,0),"ear_l":(-8,0,0),"ear_r":(-8,0,0)}
        b.update(tailwave(f,s.T,6,up=-5))
        for k,toe in (("FL","finger_l"),("FR","finger_r"),("HL","toe_l"),("HR","toe_r")):
            p=(f/s.T+s.offs[k])%1.0
            if p>=s.duty: b[toe]=(25*S(PI*(p-s.duty)/(1-s.duty)),0,0)
        if s.extra: b.update(s.extra(f,ph))
        return b

walk=Gait("A_Wolf_Walk",36,0.62,0.30,0.06,85,35,{"HL":0.0,"FL":0.25,"HR":0.5,"FR":0.75},(0.008,0,1.0))
trot=Gait("A_Wolf_Trot",16,0.45,0.50,0.09,100,45,{"HL":0.0,"FR":0.0,"HR":0.5,"FL":0.5},(0.015,0,1.5))
def gallop_extra(f,ph):
    fl=8*S(ph)
    return {"spine_01":(fl,0,0),"spine_02":(fl*0.7,0,0),"neck_01":(-fl*0.8,0,0),"ear_l":(-25,0,0),"ear_r":(-25,0,0),
            "tail_01":(-10+6*S(ph),0,0),"tail_02":(5*S(ph+1),0,0)}
run=Gait("A_Wolf_Run",13,0.36,0.80,0.13,110,55,{"HL":0.0,"HR":0.12,"FL":0.5,"FR":0.62},(0.03,-0.01,6.0),gallop_extra)

class Idle(Clip):
    def __init__(s): super().__init__("A_Wolf_Idle",60)
    def root(s,f): return (0,0,0.004*S(2*PI*f/60)),(0,0,0)
    def body(s,f):
        ph=2*PI*f/60
        b={"spine_02":(1.2*S(ph),0,0),"neck_01":(1.5*S(ph-0.6),0,0),"head":(-1*S(ph-1),0,3*S(ph*0.5)),
           "jaw":(-2-1.5*(0.5+0.5*S(ph)),0,0)}
        tw=ss((f-38)/3)*(1-ss((f-44)/4))  # ear flick
        b["ear_l"]=(-25*tw,0,0); b["ear_r"]=(0,0,0)
        b.update(tailwave(f,60,7,up=-8))
        return b

class Crouch(Clip):  # telegraph: drop low, snarl, then hold with a tremble (loop the tail end)
    def __init__(s): super().__init__("A_Wolf_Telegraph",30,loop=False)
    def k(s,f): return ss(f/8)
    def root(s,f):
        k=s.k(f); tr=0.003*S(f*2.3)*k
        return (0,0.03*k,-0.11*k+tr),(-6*k,0,0)
    def body(s,f):
        k=s.k(f)
        b={"neck_01":(-12*k,0,0),"neck_02":(-6*k,0,0),"head":(14*k,0,0),"jaw":(-14*k,0,0),
           "ear_l":(-45*k,0,0),"ear_r":(-45*k,0,0),"tail_01":(2*k,0,0),"tail_02":(8*k,0,0),"tail_03":(8*k,0,0)}
        return b
    def leg(s,k_,f,rest): return (rest[k_][1].copy(), rest[k_][0].copy())

def planted(rest,k,dyz=(0,0)):
    w0,p0,_=rest[k]; return p0+V((0,dyz[0],dyz[1])), w0+V((0,dyz[0],dyz[1]))

class Lunge(Clip):
    def __init__(s): super().__init__("A_Wolf_Lunge",26,loop=False)
    # 0-5 coil, 5-10 spring up and forward, 10-14 bite (jaw snaps at 12), 14-26 land and stand
    def phase(s,f):
        coil=ss(f/5)*(1-ss((f-5)/4)); fly=ss((f-5)/4)*(1-ss((f-14)/6)); land=ss((f-14)/5)*(1-ss((f-19)/7))
        return coil,fly,land
    def root(s,f):
        c,fl,l=s.phase(f)
        return (0,0.04*c-0.10*fl,-0.10*c+0.12*fl-0.06*l),(-8*c+14*fl-5*l,0,0)
    def body(s,f):
        c,fl,l=s.phase(f)
        jo=ss((f-6)/4)*(1-ss((f-11.5)/1.5))
        return {"neck_01":(-10*c+4*fl,0,0),"head":(10*c-8*fl,0,0),"jaw":(-38*jo-6*c,0,0),
                "ear_l":(-50*(c+fl),0,0),"ear_r":(-50*(c+fl),0,0),"tail_01":(2*c+10*fl,0,0),"tail_02":(8*c,0,0),"tail_03":(8*c,0,0),
                "spine_01":(-6*c+5*fl,0,0)}
    def leg(s,k,f,rest):
        c,fl,l=s.phase(f)
        w0,p0,_=rest[k]
        if k[0]=="F":  # front paws reach forward and up
            off=V((0,-0.22*fl,0.20*fl)); w=w0+off; p=w+rotx(p0-w0,-25*fl)
        else:          # hind legs push back, toes last to leave
            off=V((0,0.12*fl,0.06*fl)); w=w0+off; p=w+rotx(p0-w0,30*fl)
        p.z=max(p.z,p0.z); return p,w

class Hit(Clip):
    def __init__(s): super().__init__("A_Wolf_Hit",12,loop=False)
    def k(s,f): return ss(f/2.5)*(1-ss((f-3)/8))
    def root(s,f): k=s.k(f); return (0,0.05*k,0.01*k),(8*k,0,0)
    def body(s,f):
        k=s.k(f)
        return {"neck_01":(14*k,0,0),"head":(12*k,0,-10*k),"jaw":(-20*k,0,0),"ear_l":(-50*k,0,0),"ear_r":(-50*k,0,0),"tail_01":(-25*k,0,0)}
    def leg(s,k_,f,rest): return (rest[k_][1].copy(), rest[k_][0].copy())

class Howl(Clip):
    def __init__(s): super().__init__("A_Wolf_Howl",75,loop=False)
    def k(s,f): return ss((f-4)/12)*(1-ss((f-60)/12))
    def root(s,f): k=s.k(f); return (0,0.02*k,-0.02*k),(-4*k,0,0)
    def body(s,f):
        k=s.k(f); jo=ss((f-14)/6)*(1-ss((f-55)/6)); v=0.5+0.5*S(f*0.35)
        return {"neck_01":(30*k,0,0),"neck_02":(18*k,0,0),"head":(30*k,0,0),"jaw":(-(22+6*v)*jo,0,0),
                "ear_l":(-20*k,0,0),"ear_r":(-20*k,0,0),"tail_01":(-22*k,0,0),"spine_02":(6*k,0,0)}
    def leg(s,k_,f,rest): return (rest[k_][1].copy(), rest[k_][0].copy())

class Death(Clip):  # FK only: legs relax, body rolls onto its right side
    def __init__(s): super().__init__("A_Wolf_Death",30,loop=False)
    fk=True
    def k(s,f): return ss((f-3)/14)
    def root(s,f):
        k=s.k(f); buck=ss(f/3)*(1-ss((f-3)/5))
        return (0.34*k,0.03*buck,0.02*buck+0.19*k+0.03*ss((f-17)/3)*(1-ss((f-20)/5))),(6*buck,-88*k,0)
    def body(s,f):
        k=s.k(f); b={}
        for sd in "lr":
            b[f"upperarm_{sd}"]=(18*k,0,0); b[f"lowerarm_{sd}"]=(-25*k,0,0); b[f"hand_{sd}"]=(20*k,0,0)
            b[f"thigh_{sd}"]=(22*k,0,0); b[f"calf_{sd}"]=(15*k,0,0); b[f"foot_{sd}"]=(10*k,0,0)
        b.update({"neck_01":(-10*k,0,-10*k),"head":(-8*k,0,0),"jaw":(-10*k,0,0),"ear_l":(-30*k,0,0),"ear_r":(-30*k,0,0),
                  "tail_01":(-15*k,0,10*k),"tail_02":(0,0,10*k)})
        return b
CLIPS=[Idle(),walk,trot,run,Crouch(),Lunge(),Hit(),Howl(),Death()]
