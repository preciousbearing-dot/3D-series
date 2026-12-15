"""Hero in the studio style (Kunle): big head with big brown eyes, thick brows, ears, small nose, spiky hair,
rubber-hose limbs, real hands, mustard cardigan over a cream tee, blue jeans, cream sneakers.
build(root, pose) creates posed objects parented to an empty at the pelvis. Local frame: x right, y forward, z up."""
import bpy, math
from mathutils import Vector as V, Matrix, Euler
import bl

SKIN = (.55, .33, .2)
def mats():
    return dict(
        skin=bl.mat('skin', SKIN, .48, sss=.25, spec=.45), lip=bl.mat('lip', (.42, .2, .14), .5),
        eyeW=bl.mat('eyeW', (.92, .9, .87), .15, coat=.6), iris=bl.mat('iris', (.42, .22, .08), .2, coat=.8),
        pupil=bl.mat('pupil', (.03, .02, .02), .1, coat=1.0), lid=bl.mat('lid', (.15, .08, .05), .6),
        brow=bl.mat('brow', (.17, .1, .07), .8), hair=bl.mat('hair', (.16, .09, .06), .6),
        blush=bl.mat('blush', (.85, .45, .42), .6),
        tee=bl.mat('tee', (.93, .91, .84), .9, sheen=.4), cardi=bl.mat('cardi', (.85, .64, .16), .85, sheen=.6),
        cardiDk=bl.mat('cardiDk', (.66, .47, .1), .8), button=bl.mat('button', (.4, .25, .12), .35, coat=.5),
        jeans=bl.mat('jeans', (.22, .32, .47), .85, sheen=.3), shoe=bl.mat('shoe', (.93, .92, .87), .6), sole=bl.mat('sole', (.78, .76, .7), .7))

# ---------------------------------------------------------------- poses
STAND = dict(lean=0.0, head=(0, 0, 0), look=(0, 0), brow=0.0, mouth=0.0, lids=1.0,
             handR=(.235, .03, -.06), elbowR=(.225, -.02, .2), handL=(-.235, .03, -.06), elbowL=(-.225, -.02, .2), curlR=.35, curlL=.35,
             footR=(.1, .02, -.86), kneeR=(.1, .05, -.45), footL=(-.1, .02, -.86), kneeL=(-.1, .05, -.45))
SEATED = dict(STAND, footR=(.13, .5, -.3), kneeR=(.13, .42, .06), footL=(-.13, .5, -.3), kneeL=(-.13, .42, .06),
              handR=(.17, .4, .36), elbowR=(.26, .12, .3), handL=(-.17, .4, .36), elbowL=(-.26, .12, .3), curlR=.75, curlL=.75)
def P(base, **k): d = dict(base); d.update(k); return d

def build(name, root_mw, pose, coll=None, face=True):
    M = mats(); pz = pose
    root = bl.empty(name, coll=coll); root.matrix_world = root_mw
    objs = []
    def add(ob): ob.parent = root; objs.append(ob); return ob
    lean = pz['lean']
    # torso: pelvis at origin, chest up to .5, shoulders at z .47
    sp = Matrix.Rotation(lean, 4, 'X')        # lean forward (+) tips toward +y
    def S_(p): return sp @ V(p)
    chest = S_((0, 0, .3))
    t = bl.prim('sphere', name + '_torso', loc=S_((0, -.005, .25)), scale=(.17, .12, .3), m=M['tee'], coll=coll); t.rotation_euler = (lean, 0, 0); add(t)
    # cardigan: open front panels + back, slightly larger shell
    for s in (-1, 1):
        c = bl.prim('sphere', name + f'_cardi{s}', loc=S_((s * .07, -.008, .23)), scale=(.115, .135, .31), m=M['cardi'], coll=coll)
        c.rotation_euler = (lean, 0, -s * .12); add(c)
        for k in range(4):
            b = bl.prim('sphere', name + f'_btn{s}{k}', loc=S_((s * .028, .128 - .004 * k, .38 - .085 * k)), scale=(.011, .006, .011), m=M['button'], coll=coll)
            b.rotation_euler = (lean, 0, 0)
            if s > 0: add(b)
            else: bpy.data.objects.remove(b)
    hips = bl.prim('sphere', name + '_hips', loc=(0, 0, -.02), scale=(.16, .11, .1), m=M['jeans'], coll=coll); add(hips)
    neck = bl.prim('cyl', name + '_neck', loc=S_((0, 0, .56)), scale=(.045, .045, .06), m=M['skin'], coll=coll); neck.rotation_euler = (lean, 0, 0); add(neck)
    # arms (rubber hose), sleeves in cardigan colour, cuffs darker
    for s, k in ((1, 'R'), (-1, 'L')):
        sh = S_((s * .17, 0, .45)); el = V(pz['elbow' + k]); hd = V(pz['hand' + k])
        mid1 = sh.lerp(el, .5); mid2 = el.lerp(hd, .5)
        add(bl.tube(name + '_arm' + k, [sh, mid1, el, mid2, hd], .048, M['cardi'], coll, taper=[1.1, 1, .95, .9, .85]))
        cuff = hd - (hd - el).normalized() * .025
        cu = bl.prim('cyl', name + '_cuff' + k, loc=cuff, scale=(.044, .044, .022), m=M['cardiDk'], coll=coll)
        cu.rotation_euler = (hd - el).to_track_quat('Z', 'Y').to_euler(); add(cu)
        add(bl.prim('sphere', name + '_sho' + k, loc=sh, scale=(.06, .06, .06), m=M['cardi'], coll=coll))
        hand(name + '_hand' + k, hd, (hd - el).normalized(), s, pz['curl' + k], M, coll, add)
    # legs
    for s, k in ((1, 'R'), (-1, 'L')):
        hp = V((s * .085, 0, -.03)); kn = V(pz['knee' + k]); ft = V(pz['foot' + k])
        add(bl.tube(name + '_leg' + k, [hp, hp.lerp(kn, .5), kn, kn.lerp(ft, .5), ft + V((0, 0, .06))], .06, M['jeans'], coll, taper=[1.1, 1, .95, .85, .8]))
        sh_ = bl.prim('sphere', name + '_shoe' + k, loc=ft + V((0, .05, .025)), scale=(.055, .12, .045), m=M['shoe'], coll=coll); add(sh_)
        so = bl.prim('sphere', name + '_sole' + k, loc=ft + V((0, .05, .0)), scale=(.057, .122, .02), m=M['sole'], coll=coll); add(so)
    # head
    hy, hp_, hr = pz['head']
    hm = Matrix.Translation(S_((0, .0, .74))) @ Euler((lean * .5 + hp_, hr, hy)).to_matrix().to_4x4()
    hroot = bl.empty(name + '_head', coll=coll); hroot.parent = root; hroot.matrix_parent_inverse = Matrix(); hroot.matrix_basis = hm
    head(name, hroot, pz, M, coll, face)
    return root

def hand(name, wrist, d, side, curl, M, coll, add):
    """palm + 4 fingers + thumb; d = forearm direction; palm faces inward (toward body centre)."""
    q = d.to_track_quat('Z', 'X'); R = q.to_matrix()
    ax = R @ V((1, 0, 0)); ay = R @ V((0, 1, 0)); az = d
    palm_c = wrist + az * .05
    pm = bl.prim('sphere', name + '_palm', loc=palm_c, scale=(.046, .026, .056), m=M['skin'], coll=coll)
    pm.rotation_euler = q.to_euler(); add(pm)
    for i, off in enumerate((-.027, -.009, .009, .027)):
        base = palm_c + az * .045 + ax * off
        L = (.05, .056, .053, .043)[i]
        a1 = base + az * L * .5 - ay * curl * L * .35 * side * 0 + ay * curl * L * .3
        a2 = a1 + az * L * .5 * (1 - curl * .6) + ay * curl * L * .45
        add(bl.tube(name + f'_f{i}', [base, a1, a2], .0105, M['skin'], coll, taper=[1, .95, .85], res=6))
    tb = palm_c + ax * (-side * .0) + ay * .02 - az * .005 + ax * .035 * side * -1
    t1 = tb + az * .03 + ay * .03; t2 = t1 + az * .025 + ay * (.01 + .02 * curl)
    add(bl.tube(name + '_thumb', [tb, t1, t2], .012, M['skin'], coll, taper=[1.1, 1, .85], res=6))

def head(name, hroot, pz, M, coll, face=True):
    objs = []
    def add(ob, loc=None):
        ob.parent = hroot; ob.matrix_parent_inverse = Matrix(); return ob
    R = .16
    sk = bl.prim('sphere', name + '_skull', loc=(0, 0, 0), scale=(R * .95, R, R * 1.12), m=M['skin'], coll=coll); add(sk)
    jaw = bl.prim('sphere', name + '_jaw', loc=(0, .025, -.07), scale=(R * .78, R * .8, R * .78), m=M['skin'], coll=coll); add(jaw)
    for s in (-1, 1):
        e = bl.prim('sphere', name + f'_ear{s}', loc=(s * R * .95, -.01, -.005), scale=(.022, .03, .042), m=M['skin'], coll=coll); add(e)
    if not face: return
    nose = bl.prim('sphere', name + '_nose', loc=(0, R * .99, -.035), scale=(.024, .022, .03), m=M['skin'], coll=coll); add(nose)
    lx, ly = pz['look']; br = pz['brow']; lids = pz['lids']
    for s in (-1, 1):
        ex, ez = s * .058, .022
        w = bl.prim('sphere', name + f'_eyeW{s}', loc=(ex, R * .86, ez), scale=(.044, .03, .052), m=M['eyeW'], coll=coll); add(w)
        ix, iz = ex + lx * .012, ez + ly * .012
        ir = bl.prim('sphere', name + f'_iris{s}', loc=(ix, R * .86 + .026, iz), scale=(.027, .01, .029), m=M['iris'], coll=coll); add(ir)
        pu = bl.prim('sphere', name + f'_pupil{s}', loc=(ix, R * .86 + .033, iz), scale=(.013, .006, .014), m=M['pupil'], coll=coll); add(pu)
        hl = bl.prim('sphere', name + f'_hl{s}', loc=(ix + .008, R * .86 + .039, iz + .011), scale=(.006, .003, .006),
                     m=bl.mat('hl', (1, 1, 1), .2, emit=(1, 1, 1), emit_k=3.0), coll=coll); add(hl)
        # upper lid line and lid skin (lids: 1 open, 0 closed)
        lid = bl.tube(name + f'_lid{s}', [(ex - .046, R * .86 + .012, ez + .02 + .022 * lids), (ex, R * .86 + .034, ez + .036 + .02 * lids), (ex + .046, R * .86 + .012, ez + .02 + .022 * lids)], .0055, M['lid'], coll); add(lid)
        bz = ez + .085 + .02 * br
        brow = bl.tube(name + f'_brow{s}', [(ex - s * .045, R * .9, bz - .01 - .012 * br * (s > 0) * 0), (ex, R * .93, bz + .008), (ex + s * .045, R * .88, bz - .006 + .01 * br)], .012, M['brow'], coll, taper=[.7, 1.1, .8]); add(brow)
        bs = bl.prim('sphere', name + f'_blush{s}', loc=(s * .095, R * .8, -.05), scale=(.03, .006, .018), m=M['blush'], coll=coll); bs.rotation_euler = (0, 0, s * .5); add(bs)
    mo = pz['mouth']
    if mo > .15:
        m_ = bl.prim('sphere', name + '_mouth', loc=(0, R * .9, -.095), scale=(.03, .012, .012 + .03 * mo), m=bl.mat('mouthIn', (.12, .02, .02), .6), coll=coll); add(m_)
    else:
        add(bl.tube(name + '_mouth', [(-.03, R * .87, -.09), (0, R * .9, -.098), (.03, R * .87, -.09)], .005, M['lip'], coll))
    # spiky hair: a cap + cones fanning out
    cap = bl.prim('sphere', name + '_hcap', loc=(0, -.01, .045), scale=(R * 1.0, R * 1.03, R * .95), m=M['hair'], coll=coll); add(cap)
    import random; rnd = random.Random(5)
    for i in range(22):
        a = rnd.uniform(-math.pi, math.pi); el = rnd.uniform(.35, 1.25)
        if math.cos(a) > .6 and el < .7: continue          # keep the face clear
        d = V((math.sin(a) * math.cos(el), math.cos(a) * math.cos(el) * .8 - .1, math.sin(el))).normalized()
        base = V((0, -.01, .05)) + d * R * .85
        ln = rnd.uniform(.08, .13)
        c = bl.prim('cone', name + f'_spike{i}', loc=base + d * ln * .5, scale=(.045, .045, ln * .5), m=M['hair'], coll=coll, vertices=12)
        c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); add(c)
