import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/home/claude/wolf/rig/wolf_heat.blend")
m=bpy.data.objects["SK_Wolf"]; VG=m.vertex_groups
names=[g.name for g in VG]; idx={n:i for i,n in enumerate(names)}
def ss(a,b,x):
    t=min(max((x-a)/(b-a),0.0),1.0); return t*t*(3-2*t)
def side_parent(n):
    if any(n.startswith(p) for p in ("scapula","upperarm","lowerarm","hand","finger")): return "spine_03"
    if any(n.startswith(p) for p in ("thigh","calf","foot","toe")): return "pelvis"
    if n.startswith("ear"): return "head"
    return None
W=[]
for v in m.data.vertices:
    w={names[g.group]:g.weight for g in v.groups if g.weight>1e-4}
    x,y,z=v.co
    # 1) no left bones on the right side and vice versa
    for n in list(w):
        s= 1 if n.endswith("_l") else -1 if n.endswith("_r") else 0
        if s:
            k=ss(0.0,-0.03,x*s)  # 1 when well on the wrong side
            if k>0:
                p=side_parent(n); mv=w[n]*k; w[n]-=mv; w[p]=w.get(p,0)+mv
    # 2) shoulder ruff follows the spine/neck, not the shoulder blade
    for s in ("l","r"):
        n=f"scapula_{s}"
        if n in w and z>0.58:
            k=ss(0.58,0.64,z); mv=w[n]*k; w[n]-=mv
            t="neck_01" if y<-0.22 else "spine_03"; w[t]=w.get(t,0)+mv
    # 3) head / neck / jaw / ears by rule
    if y<-0.30 and z>0.42:
        f=ss(-0.30,-0.36,y)
        wh=ss(-0.36,-0.43,y)
        r={"neck_02":(1-wh),"head":wh}
        # ears
        e=ss(0.675,0.71,z)*ss(0.015,0.035,abs(x))*ss(-0.30,-0.34,y)
        if e>0:
            en="ear_l" if x>0 else "ear_r"; mv=r["head"]*e if r["head"]>0 else 0
            mv=e*(r["head"]+r["neck_02"]); tot=r["head"]+r["neck_02"]
            r={k:val*(1-e) for k,val in r.items()}; r[en]=e*tot
        # lower jaw: below the mouth line, in front of the jaw hinge, above the throat
        mouth=0.533+0.08*min(0.0,(y+0.47))  # dips slightly toward the front
        j=ss(mouth+0.004,mouth-0.012,z)*ss(-0.41,-0.455,y)*ss(0.43,0.46,z)
        if j>0:
            mv=r.get("head",0)*j; r["head"]=r.get("head",0)-mv; r["jaw"]=r.get("jaw",0)+mv
        w={k:val*(1-f) for k,val in w.items()}
        for k,val in r.items(): w[k]=w.get(k,0)+val*f
    tot=sum(w.values()) or 1
    w={k:val/tot for k,val in w.items() if val/tot>0.01}
    # keep 4 biggest
    w=dict(sorted(w.items(),key=lambda kv:-kv[1])[:4]); tot=sum(w.values())
    W.append({k:val/tot for k,val in w.items()})
for g in VG: g.remove([v.index for v in m.data.vertices])
for i,w in enumerate(W):
    for k,val in w.items(): VG[k].add([i],val,'REPLACE')
# a little smoothing along the mesh (2 passes, neighbours) to soften rule edges
import bmesh
bm=bmesh.new(); bm.from_mesh(m.data); bm.verts.ensure_lookup_table()
nb=[[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
for it in range(2):
    new=[]
    for i,w in enumerate(W):
        acc=dict((k,val*0.5) for k,val in w.items())
        for j in nb[i]:
            for k,val in W[j].items(): acc[k]=acc.get(k,0)+0.5*val/len(nb[i])
        # never let side bones bleed across the middle after smoothing
        x=m.data.vertices[i].co.x
        for k in list(acc):
            if (k.endswith("_l") and x<-0.03) or (k.endswith("_r") and x>0.03): acc.pop(k)
        acc=dict(sorted(acc.items(),key=lambda kv:-kv[1])[:4]); t=sum(acc.values())
        new.append({k:val/t for k,val in acc.items() if val/t>0.01})
    W=new
for g in VG: g.remove([v.index for v in m.data.vertices])
for i,w in enumerate(W):
    t=sum(w.values())
    for k,val in w.items(): VG[k].add([i],val/t,'REPLACE')
bpy.ops.wm.save_as_mainfile(filepath="/home/claude/wolf/rig/wolf_rigged.blend")
print("done")
