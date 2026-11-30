
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler
sc = bpy.context.scene
vl = bpy.context.view_layer

def mat(name, rgb, rough=0.7):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*rgb, 1)
    return m
MATS = {n: mat(n, c, r) for n, c, r in [
    ('Skin', (0.80,0.55,0.40), .55), ('Top', (0.48,0.25,0.9), .85), ('TopArm', (0.48,0.25,0.9), .85),
    ('Bottom', (0.14,0.15,0.17), .9), ('BotLeg', (0.14,0.15,0.17), .9), ('Shoe', (0.95,0.95,0.95), .6), ('Belt', (0.12,0.08,0.05), .6),
    ('Hair', (0.08,0.06,0.05), .55), ('EyeWhite', (0.97,0.97,0.97), .3), ('Iris', (0.18,0.10,0.05), .3),
    ('Lip', (0.70,0.28,0.26), .5), ('MouthIn', (0.25,0.05,0.06), .6)]}
MORDER = ['Skin','Top','TopArm','Bottom','BotLeg','Shoe','Belt']

def activate(o):
    for x in vl.objects: x.select_set(False)
    o.select_set(True); vl.objects.active = o

def make_obj(name, bm, loc, mats, col):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(MATS[m])
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); ob.location = loc; col.objects.link(ob)
    return ob

def sphere(bm, r, sc3, c, seg=(12, 8)):
    g = bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=1.0)
    for v in g['verts']: v.co = Vector((v.co.x*sc3[0], v.co.y*sc3[1], v.co.z*sc3[2])) * r + Vector(c)
    return g['verts']

def build(gender):
    F = gender == 'F'
    S = 0.95 if F else 1.0
    tag = gender
    col = sc.collection
    P = lambda x, y, z: (x*S, y*S, z*S)
    if not F:
        V = [('pelvis',0,0,.95,.18,.12),('waist',0,0,1.12,.165,.11),('chest',0,0,1.30,.195,.125),('nb',0,0,1.46,.075,.075),('nt',0,.01,1.60,.056,.06)]
        arm = (.215,1.40,.068); leg = (.10,.93,.10); k = 1.0
    else:
        V = [('pelvis',0,0,.95,.19,.125),('waist',0,0,1.13,.13,.095),('chest',0,0,1.30,.16,.11),('nb',0,0,1.46,.062,.062),('nt',0,.01,1.60,.048,.052)]
        arm = (.19,1.40,.056); leg = (.10,.93,.095); k = .88
    ax, az, ar = arm; lx, lz, lr = leg
    for s, side in ((-1,'L'),(1,'R')):
        V += [('sh'+side,s*ax,0,az,ar,ar),('el'+side,s*(ax+.10),0,1.15,.05*k+.003,.05*k+.003),('wr'+side,s*(ax+.17),.03,.92,.036*k+.002,.036*k+.002),
              ('ha'+side,s*(ax+.195),.04,.80,.02,.047),('th'+side,s*(ax+.175),.085,.84,.015,.015),
              ('hp'+side,s*lx,0,lz,lr,lr),('kn'+side,s*(lx+.005),.015,.50,.07*k+.003,.07*k+.003),('an'+side,s*(lx+.005),0,.10,.048,.048),
              ('ft'+side,s*(lx+.005),.07,.045,.048,.052),('to'+side,s*(lx+.005),.17,.035,.052,.03)]
    idx = {v[0]: i for i, v in enumerate(V)}
    E = [('pelvis','waist'),('waist','chest'),('chest','nb'),('nb','nt')]
    for side in 'LR':
        E += [('chest','sh'+side),('sh'+side,'el'+side),('el'+side,'wr'+side),('wr'+side,'ha'+side),('wr'+side,'th'+side),
              ('pelvis','hp'+side),('hp'+side,'kn'+side),('kn'+side,'an'+side),('an'+side,'ft'+side),('ft'+side,'to'+side)]
    me = bpy.data.meshes.new('skin_'+tag)
    me.from_pydata([P(v[1],v[2],v[3]) for v in V], [(idx[a],idx[b]) for a,b in E], [])
    ob = bpy.data.objects.new('skin_'+tag, me); col.objects.link(ob)
    md = ob.modifiers.new('Skin','SKIN'); md.branch_smoothing = 0.6; md.use_smooth_shade = True
    ss = ob.modifiers.new('Sub','SUBSURF'); ss.levels = 1; ss.render_levels = 1
    for i, v in enumerate(V):
        sv = me.skin_vertices[0].data[i]; sv.radius = (v[4]*S, v[5]*S)
        if i == 0: sv.use_root = True
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new(); bm.from_mesh(ev)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.meshes.remove(ev)
    HC = (0, .01*S, 1.67*S)
    SX, SY, SZ = .088*S, .10*S, .115*S
    def ysurf(x, z):
        dz = (z - HC[2]); t = max(0.0, -dz/SZ)
        sxx = SX*(1 - .22*t*t); syy = SY*(1 - .12*t)
        q = 1 - (x/sxx)**2 - (dz/SZ)**2
        return HC[1] + syy*math.sqrt(max(q, 0.0))
    g = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    for v in g['verts']:
        p = v.co.copy(); t = max(0.0, -p.z)
        v.co = Vector((p.x*SX*(1 - .22*t*t), p.y*SY*(1 - .12*t), p.z*SZ)) + Vector(HC)
    for s in (-1, 1):
        sphere(bm, 1.0, (.008*S, .022*S, .03*S), P(s*.098,.0,1.665), (8,6))
    sphere(bm, 1.0, (.012*S, .016*S, .02*S), (0, ysurf(0, 1.645*S) - .004*S, 1.645*S), (10,8))
    if F:
        for s in (-1, 1): sphere(bm, 1.0, (.055*S, .06*S, .055*S), P(s*.058,.078,1.32), (12,8))
    before = set(bm.faces)
    bg = bmesh.ops.create_cone(bm, cap_ends=False, segments=20, radius1=1.0, radius2=1.0, depth=.065*S)
    bz = .975*S
    brx, bry = (.178 if not F else .172)*S, (.128 if not F else .125)*S
    for v in bg['verts']: v.co = Vector((v.co.x*brx, v.co.y*bry, v.co.z + bz))
    belt_faces = set(bm.faces) - before
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        if f in belt_faces: f.material_index = MORDER.index('Belt'); f.smooth = True; continue
        c = f.calc_center_median(); x, z = abs(c.x)/S, c.z/S
        m = 'Skin'
        if z < .12: m = 'Shoe'
        elif z < .50 and x < .17: m = 'BotLeg'
        elif z < .97 and x < .19: m = 'Bottom'
        elif z < .97: m = 'Skin'
        elif z < 1.47 and x < (ax+.035): m = 'Top'
        elif z < 1.47 and x >= (ax+.035): m = 'Top' if z > 1.15 else ('TopArm' if z > .93 else 'Skin')
        if z >= 1.47: m = 'Skin'
        f.material_index = MORDER.index(m); f.smooth = True
    body = bpy.data.meshes.new('body_'+tag); bm.to_mesh(body); bm.free()
    bo = bpy.data.objects.new('Body_'+tag, body); col.objects.link(bo)
    for n in MORDER: body.materials.append(MATS[n])
    arm_d = bpy.data.armatures.new('Rig_'+tag); rig = bpy.data.objects.new('Rig_'+tag, arm_d); col.objects.link(rig)
    vl.update(); activate(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name, a, b, parent=None):
        e = arm_d.edit_bones.new(name); e.head = Vector(P(*a)); e.tail = Vector(P(*b))
        if parent: e.parent = arm_d.edit_bones[parent]
        return e
    bone('Hips',(0,0,.95),(0,0,1.12)); bone('Spine',(0,0,1.12),(0,0,1.46),'Hips'); bone('Neck',(0,0,1.46),(0,.01,1.58),'Spine'); bone('Head',(0,.01,1.58),(0,.01,1.80),'Neck')
    for s, side in ((-1,'L'),(1,'R')):
        bone('UpperArm_'+side,(s*ax,0,az),(s*(ax+.10),0,1.15),'Spine'); bone('LowerArm_'+side,(s*(ax+.10),0,1.15),(s*(ax+.17),.03,.92),'UpperArm_'+side)
        bone('Hand_'+side,(s*(ax+.17),.03,.92),(s*(ax+.195),.04,.78),'LowerArm_'+side)
        bone('UpperLeg_'+side,(s*lx,0,lz),(s*(lx+.005),.015,.50),'Hips'); bone('LowerLeg_'+side,(s*(lx+.005),.015,.50),(s*(lx+.005),0,.10),'UpperLeg_'+side)
        bone('Foot_'+side,(s*(lx+.005),0,.10),(s*(lx+.005),.17,.035),'LowerLeg_'+side)
    bpy.ops.object.mode_set(mode='OBJECT')
    for x in vl.objects: x.select_set(False)
    bo.select_set(True); rig.select_set(True); vl.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    # ---- face parts (bone-parented to Head) ----
    face = []
    ez = 1.678*S
    for s, side in ((-1,'L'),(1,'R')):
        ex = s*.036*S; ey = ysurf(abs(ex), ez) - .006*S
        r = .0185*S
        bm = bmesh.new()
        sphere(bm, r, (1,1,1), (0,0,0), (14,10))
        n0 = len(bm.faces)
        sphere(bm, .0105*S, (1,.3,1), (0,.0168*S,0), (12,6))
        sphere(bm, .0028*S, (1,1,1), (s*.0035*S,.0205*S,.004*S), (6,4))
        bm.faces.ensure_lookup_table()
        for i, f in enumerate(bm.faces):
            f.material_index = 0 if i < n0 else (1 if i < n0 + 12*6 else 0)
        face.append(make_obj('eye_'+side, bm, (ex, ey, ez), ['EyeWhite','Iris'], col))
        bm = bmesh.new()
        sphere(bm, .0202*S, (1,1,1), (0,0,0), (14,8))
        bm.faces.ensure_lookup_table()
        for f in list(bm.faces):
            if f.calc_center_median().z < -0.0005*S: bm.faces.remove(f)
        lid = make_obj('lid_'+side, bm, (ex, ey, ez), ['Skin'], col); lid.rotation_euler = (math.radians(60), 0, 0)
        face.append(lid)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co = Vector((v.co.x*.034*S, v.co.y*.006*S, v.co.z*.0075*S))
        bz_ = 1.716*S; bx = s*.037*S
        face.append(make_obj('brow_'+side, bm, (bx, ysurf(abs(bx), bz_) + .002*S, bz_), ['Hair'], col))
    # mouth with shape keys
    N, zc = 9, 1.6275*S
    rows = [.0058, .0006, -.0006, -.0058]
    def mp(i, r, key):
        xn = (i - 4)/4.0; x = xn*.024*S; zz = rows[r]*S; ax_ = abs(xn)
        if key == 'Basis': zz += .0012*S*ax_**2
        if key == 'Smile': x *= 1.14; zz += .0065*S*ax_**2 + (.0012*S if r < 2 else .0)
        if key == 'Open':
            if r >= 2: zz -= .0150*S*(1 - .55*xn*xn)
            if r == 3: zz -= .002*S
            zz += .003*S*ax_**2
        if key == 'O':
            x *= .5
            if r >= 2: zz -= .0075*S
            if r < 2: zz += .0025*S
        if key == 'Sad': zz -= .005*S*ax_**2; zz += .0012*S*ax_**2
        z = zc + zz
        return (x, ysurf(abs(x), z) + .0018*S, z)
    me = bpy.data.meshes.new('mouth_'+tag)
    verts = [mp(i, r, 'Basis') for r in range(4) for i in range(N)]
    faces = []; fm = []
    for r in range(3):
        for i in range(N-1):
            a = r*N + i; faces.append((a, a+1, a+1+N, a+N)); fm.append(0 if r != 1 else 1)
    me.from_pydata(verts, [], faces)
    for m in ('Lip','MouthIn'): me.materials.append(MATS[m])
    for p, mi in zip(me.polygons, fm): p.material_index = mi; p.use_smooth = True
    mo = bpy.data.objects.new('mouth', me); col.objects.link(mo)
    mo.shape_key_add(name='Basis')
    for key in ('Smile','Open','O','Sad'):
        sk = mo.shape_key_add(name=key, from_mix=False); sk.value = 0.0
        for r in range(4):
            for i in range(N): sk.data[r*N + i].co = mp(i, r, key)
    face.append(mo)
    # parent to Head bone
    hb = rig.data.bones['Head']
    inv = (rig.matrix_world @ hb.matrix_local @ Matrix.Translation((0, hb.length, 0))).inverted()
    for o in face:
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'Head'; o.matrix_parent_inverse = inv
        o.name = o.name + '_' + tag
    return bo, rig

bm_, rm_ = build('M')
bf_, rf_ = build('F')
