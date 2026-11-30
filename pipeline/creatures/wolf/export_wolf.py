import bpy, os
OUT="/home/claude/wolf/export"
bpy.ops.wm.open_mainfile(filepath="/home/claude/wolf/rig/wolf_anim.blend")
sc=bpy.context.scene
arm=bpy.data.objects["Armature"]; me=bpy.data.objects["SK_Wolf"]
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
# centimetres (Space Piece recipe): geometry x100, scene unit 0.01, FBX_SCALE_NONE
bpy.ops.object.select_all(action='DESELECT')
for o in (arm,me): o.select_set(True)
bpy.context.view_layer.objects.active=arm
arm.scale=(100,100,100)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
me.select_set(True); bpy.context.view_layer.objects.active=me
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
print("me scale",tuple(me.scale),"dims",tuple(round(x,1) for x in me.dimensions))
for a in bpy.data.actions:
    fcs=[]
    for L in getattr(a,'layers',[]):
        for st in L.strips:
            for cb in st.channelbags: fcs+=list(cb.fcurves)
    if not fcs and hasattr(a,'fcurves'): fcs=list(a.fcurves)
    n=0
    for fc in fcs:
        if fc.data_path.endswith(".location"):
            for k in fc.keyframe_points:
                k.co[1]*=100; k.handle_left[1]*=100; k.handle_right[1]*=100; n+=1
    print("scaled",a.name,n)
sc.unit_settings.scale_length=0.01
# textures out
for img in bpy.data.images:
    if img.size[0]>0 and img.name.split("_")[0] in ("Color","NormalGL","ORM"):
        nm={"Color":"T_Wolf_D","NormalGL":"T_Wolf_N","ORM":"T_Wolf_ORM"}[img.name.split("_")[0]]
        img.filepath_raw=os.path.join(OUT,nm+".png"); img.file_format='PNG'; img.save()
common=dict(apply_scale_options="FBX_SCALE_NONE",global_scale=1.0,primary_bone_axis="Y",secondary_bone_axis="X",add_leaf_bones=False)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); me.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"SK_Wolf.fbx"),use_selection=True,object_types={"ARMATURE","MESH"},bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP',**common)
me.select_set(False)
for a in [x for x in bpy.data.actions if x.name.startswith("A_Wolf_")]:
    arm.animation_data.action=a
    sc.frame_start,sc.frame_end=int(a.frame_range[0]),int(a.frame_range[1])
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,a.name+".fbx"),use_selection=True,object_types={"ARMATURE"},
        bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0.0,**common)
print(sorted(os.listdir(OUT)))
