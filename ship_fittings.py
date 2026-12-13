"""Small-scale joinery, rigging and deck stores shared by the voyage and inspection models."""
from math import cos, pi, sin, tau

from pygame import Vector3 as V

from ships import RAMPS, stroke_angle


def ring(x, y, z, radius, count):
    return [V(x + radius*cos(tau*i/count), y + radius*sin(tau*i/count), z) for i in range(count)]


def vessel(m, x, y, z, profile, viewer):
    """Turn a jar or woven basket from successive (height, radius, material) courses."""
    previous = None
    for height, radius, ramp in profile:
        lip = ring(x, y, z+height, radius, 12 if viewer else 7)
        if previous:
            for i in range(len(lip)):
                m.face((previous[i-1], previous[i], lip[i], lip[i-1]), ramp, "cargo")
        previous = lip
    m.face(lip, "pitch", "cargo")


def water_jar(m, x, y, z, viewer):
    vessel(m, x, y, z, ((0, .74, None), (1.65, 1.25, "jar"), (2.32, 1.13, "jar"),
                         (2.94, .46, "jar"), (3.15, .46, "jar"), (3.32, .61, "ochre")), viewer)
    for side in (-1, 1):
        m.prism((x, y+side*.49, z+2.99), (x, y+side*1.25, z+2.24), .18, "jar", "cargo", 3)


def coil(m, x, y, z, radius, viewer):
    for j in range(3 if viewer else 1):
        loop = ring(x, y, z+j*.16, radius-j*.14, 14 if viewer else 8)
        for i, p in enumerate(loop):
            q = loop[i-1]
            m.face((q, p, p+(0, 0, .19), q+(0, 0, .19)), "rope", "cargo")
            m.face((q, p, p.lerp(V(x,y,p.z), .2), q.lerp(V(x,y,q.z), .2)), "spar", "cargo")


def bale(m, x, y, z, width, depth, height, ramp):
    m.box((x,y,z), (width,depth,height), ramp, "cargo")
    for dx in (-.28*width, .28*width):
        m.box((x+dx,y,z), (.16,depth+.07,height+.08), "rope", "cargo")
    m.box((x,y,z), (width+.08,.17,height+.1), "rope", "cargo")


def raft_logs(m, length, count, spacing, radius, viewer):
    for i in range(count):
        offset = i - (count-1)/2
        y = offset*spacing
        stern = -length*.5 + abs(offset)*.35 + .26*sin(i*7)
        bow = length*.5 - abs(offset)**1.7*.6 + .4*cos(i*4)
        wood = "log" if i % 2 else "log_b"
        m.prism((stern,y,.2), (bow,y,.2), radius, wood, "floor", 9 if viewer else 5)
        for x in (stern-.02, bow+.02):
            # Pale end grain inside a rim of bark.
            arc = [V(x,y+.86*cos(j*pi/8),.2+.86*sin(j*pi/8)) for j in range(9)]
            m.face(arc, "spar", "cargo")
        for x in (-8, 0, 8):
            for twist in (-1,1):
                a = V(x-.56, y-twist*.95, .74)
                b = V(x+.56, y+twist*.95, .74)
                crown = V(x, y, 1.92)
                for foot in (a, b):
                    m.prism(foot, crown, .125, "rope", "cargo", 3)
    for x in (-8,0,8):
        m.prism((x,-8,1.28), (x,8,1.28), .48, "oak_b", "cargo")
    for i in range(5):
        m.box((-4.55+i*.92,0,1.32), (.83,10.6,.24), "planks" if i%2 else "rail", "cargo")
    water_jar(m, -2.35, -3.2, 1.56, viewer)
    bale(m, -2.4, 3.2, 1.56, 3.7, 3.2, 2.15, "bale")
    coil(m, 1.86, -2.8, 1.35, 1.2, viewer)
    for side in (-1,1):
        m.prism((4,side*3.1,1.3), (4,0,5), .24, "oak_b", "detail")
    for z in (4.65, 5.05, 5.45):
        m.box((4,0,z), (1.23,1.32,.24), "rope", "detail")


def rails(m, shape, viewer, paint, height, wood="rail"):
    """Bend a painted wale and cap rail to the sheer of each hull."""
    for side in (-1, 1):
        rail = [V(p.x, side*p.y, p.z+height) for p in shape.gunwale]
        for fraction, color in ((.46, "pitch"), (.79, "ochre"), (.94, wood)):
            run = [a.lerp(b, fraction) for a,b in zip(shape.waterline, shape.gunwale)]
            m.marks.append(([V(p.x, side*p.y, p.z) for p in run], side, RAMPS[color][-1]))
        for i, (a, b) in enumerate(zip(rail, rail[1:])):
            u = a - (0,0,height)
            v = b - (0,0,height)
            m.face((u, v, v-(0,0,.68), u-(0,0,.68)), paint, "outboard")
            if height > .35 and (viewer or i%2 == 0):
                m.box(u-(0,0,.23), (.34,.34,height+.26), wood, "detail")
            if viewer:
                m.prism(a, b, .19, wood, "detail", 3)
        if not viewer:
            m.marks.append((rail, side, RAMPS[wood][-1]))


def rigging(m, viewer, ratlines=False):
    for base, head in m.masts:
        span = head.z-base.z
        if span < 14:
            continue
        eye = head.lerp(base, .14)
        for side in (-1,1):
            feet = []
            for j in range(3 if viewer or ratlines else 2):
                g = min(m.gunwale[1:-1], key=lambda p: abs(p.x-base.x+span*(.045+.085*j)))
                end = V(g.x,side*g.y,g.z)
                if end in feet:
                    continue
                feet.append(end)
                m.lines.append((eye,end,None))
                m.box(end, (.46,.46,.64), "pitch", "detail")
            if ratlines and len(feet) > 1:
                for i in range(1, 16, 1 if viewer else 3):
                    m.lines.append((feet[0].lerp(eye,i/19),feet[-1].lerp(eye,i/19),None))
        for f in (.76,.81,.86):
            p = base.lerp(head, f)
            m.box(p+(.42,0,0), (1.2,1.05,.26), "rope", "detail")
    if not viewer:
        for ps, ramp, layer, rig in m.faces:
            if layer == "yard" and ramp == "spar":
                _, head = min(m.masts, key=lambda mast: mast[0].distance_squared_to(rig.pivot))
                for end in ps[:2]:
                    m.lines.append((end,head,rig))


def thwarts(m, shape, positions, paint):
    for x in positions:
        p = shape.at(x)
        m.box((x,0,p.z-1), (1.26,p.y*1.86,.34), "oak_b", "detail", "planks")
        for side in (-1,1):
            m.box((x,side*p.y,p.z-.6), (.6,.54,1.27), paint, "detail")


def net(m, x, y, z, width, depth, viewer):
    """Folded net with a knotted top and floats along its edges."""
    m.box((x,y,z), (width,depth,.77), "rope", "cargo")
    for sign in (-1,1):
        for i in range(1,10 if viewer else 6):
            t = i/(10 if viewer else 6)
            a = V(x-width/2, y+sign*depth*(t-.5), z+.8)
            b = V(x+width*(.5-t), y+sign*depth/2, z+.8)
            m.prism(a,b,.055,"pitch_b","cargo",3)
            m.prism(V(2*x-a.x,2*y-a.y,a.z), V(2*x-b.x,2*y-b.y,b.z),.055,"pitch_b","cargo",3)
        for i in range(4):
            m.box((x+width*(i/4-.375),y+sign*depth/2,z+.68), (.42,.3,.38), "ochre","cargo")


def hooped_cask(m, x, y, z, radius, length):
    m.prism((x,y-length/2,z), (x,y+length/2,z), radius, "cask", "cargo")
    for sign in (-1,1):
        at = y+sign*length*.33
        m.prism((x,at-.14,z), (x,at+.14,z), radius+.08,"iron","cargo")


def sail_bands(m, columns, colors):
    """Dye selected cloths on the course. Leave the reduced jury rig alone."""
    panels = [i for i,(_,_,layer,_) in enumerate(m.faces) if layer == "sail"]
    if len(panels) < columns*2:
        return
    for j,index in enumerate(panels):
        color = colors.get(j%columns)
        if color:
            points, _, layer, rig = m.faces[index]
            m.faces[index] = points, color, layer, rig


def awning(m, x, z, length, half, cloth, stripe, viewer):
    """Canvas stretched over a succession of bent hoops, with a hanging valance."""
    panels = 8 if viewer else 4
    for end in (-1, 1):
        for side in (-1,1):
            m.box((x+end*length*.48,side*half,z), (.29,.29,4.35), "spar", "detail")
    def crown(u, v):
        return V(x + length*(u-.5), half*v, z+4.18+1.4*(1-v*v)-.23*sin(u*pi))
    for j in range(panels):
        lo, hi = j/panels, (j+1)/panels
        tint = stripe if j%2 else cloth
        for k in range(6):
            a, b = k/3-1, (k+1)/3-1
            m.face((crown(lo,a), crown(lo,b), crown(hi,b), crown(hi,a)), tint, "detail")
        for side in (-1,1):
            a, b = crown(lo,side), crown(hi,side)
            m.face((a,b,b-(0,0,.57),a.lerp(b,.5)-(0,0,.88),a-(0,0,.57)),tint,"detail")


def gallery(m, x0, x1, base, height, half, wood, paint, viewer, roof="planks"):
    """Panelled gallery with open lights, projecting sill and post-and-rail parapet."""
    centre = (x0+x1)/2
    length = x1-x0
    z = base+height
    m.box((centre,0,base),(length,2*half,height),wood,"detail",roof)
    for level, band, tone in ((base,.37,"pitch_b"),(z-.83,.63,paint),(z-.2,.24,"ochre")):
        m.box((centre,0,level),(length+.43,2*half+.46,band),tone,"detail")
    bays = max(3,round(length/2.5))
    span = length/bays
    m.box((x0 if x0 < 0 else x1,0,z+1.49),(.41,2*half,.32),"rail","detail")
    for side in (-1,1):
        y = side*(half+.13)
        m.box((centre,y,z+1.49),(length+.35,.38,.32),"rail","detail")
        for i in range(bays+1):
            x = x0+i*span
            m.box((x,y,base-.12),(.32,.44,height+1.98),"spar","detail")
            if i == bays:
                continue
            middle = x+span/2
            m.box((middle,y,base+height*.27),(span*.67,.12,height*.44),"pitch","detail")
            if viewer:
                m.box((middle,y+side*.1,base+height*.27),(.13,.15,height*.44),"rail","detail")
                m.box((middle,y+side*.08,base+height*.25),(span*.83,.24,.14),"ochre","detail")
        if viewer:
            for j in range(1,5):
                m.box((centre,half*(j/5)*side,z), (length,.06,.044),"oak","detail")


def stitched_posts(m, shape, viewer):
    for p in (shape.bow,shape.stern):
        sign = 1 if p.x>0 else -1
        for j in range(4 if viewer else 2):
            at = p + (sign*(.43+.16*j)+.36,0,.45+.26*j)
            m.box(at,(1.48,.64,.15),"rope","detail")


def hatch(m, x, z, width, depth, viewer):
    m.box((x,0,z), (width,depth,.82), "oak_b", "cargo", "pitch")
    for j in range(7 if viewer else 4):
        dx = (j/(6 if viewer else 3)-.5)*(width-.3)
        m.box((x+dx,0,z+.82), (.2,depth,.15), "rail","cargo")
    for j in range(5):
        m.box((x,depth*(j-2)*.24,z+.91), (width,.2,.11), "spar","cargo")


def stern_lights(m, x, z, half, paint, viewer):
    """Stern windows set in a projecting frame across the transom."""
    for dz in (-.18, 1.94):
        m.box((x,0,z+dz),(.65,half*2,.24),"ochre","detail")
    for i in range(-2,3):
        y = half*.36*i
        m.box((x,y,z),(.39,half*.29,1.9),"pitch","detail")
        m.box((x-.17,y,z),(.25,.15,1.9),paint,"detail")
        if viewer:
            m.box((x-.22,y,z+.98),(.22,half*.29,.16),"spar","detail")


def braces(m, shape, locations, wood):
    """External riders following the changing flare of the planking."""
    for x in locations:
        top = shape.at(x)
        keel = shape.waterline[shape.gunwale.index(top)]
        for side in (-1,1):
            a, b = keel.lerp(top,.18), keel.lerp(top,.96)
            a.y, b.y = side*(a.y+.09), side*(b.y+.09)
            m.face((a-(.32,0,0), a+(.32,0,0), b+(.32,0,0), b-(.32,0,0)), wood, "outboard")


def merchant_mark(m, paths, color, columns):
    """Follow individual panels on the first sail through bracing and luffing."""
    panels = [ps for ps,_,layer,_ in m.faces if layer == "sail"]
    if len(panels) < columns*4:
        return
    rows = 0
    while rows*columns < len(panels):
        if rows and panels[rows*columns][0] != panels[(rows-1)*columns][3]:
            break
        rows += 1
    if rows < 4:
        return

    def cloth(u, v):
        col, row = int(u*columns), int(v*rows)
        a,b,c,d = panels[row*columns+col]
        return a.lerp(b,u*columns-col).lerp(d.lerp(c,u*columns-col),v*rows-row)

    rig = next(rig for _,_,layer,rig in m.faces if layer == "sail")
    for path in paths:
        m.trims.append(([cloth(*p) for p in path], RAMPS[color][2], rig))


def junk_house(m, viewer):
    gallery(m, -24, -14, 8.8, 4, 5.58, "teak_b","vermilion",viewer,"ochre")
    stern_lights(m,-24.12,9.78,5.48,"ochre",viewer)
    # Flared eaves along the open terrace leave the upper steering station clear.
    for side in (-1,1):
        for i in range(10):
            x = -24+i
            def eave(u):
                return V(u,side*6.86,12.76 + .93*((u+19)/5)**4)
            m.face(((x,side*5.45,12.8),(x+1,side*5.45,12.8),eave(x+1),eave(x)),
                   "ochre" if i%2 else "thatch","detail")
            m.face((eave(x),eave(x+1),eave(x+1)-(0,0,.4),eave(x)-(0,0,.4)),"vermilion","detail")
        # A painted eye against a white disk on either cheek.
        p = m.waterline[-2].lerp(m.gunwale[-2],.72)
        p.y = side*(p.y+.26)
        for radius, color, depth in ((1.24,"pitch",0),(.98,"robe",.07),(.53,"pitch",.14)):
            m.face([p+(radius*cos(tau*j/14),side*depth,radius*sin(tau*j/14)) for j in range(14)],
                   color,"outboard")


def galley_banks(m, shape, viewer):
    # A narrow gangway divides the rowing benches. Each sweep has a loom, a
    # broader blade, and an inboard grip in line with its own fulcrum.
    m.box((2,0,2.38),(44,1.58,.36),"teak","detail","planks")
    stroke = stroke_angle()
    for j in range(16):
        x = -18+40*j/15
        rail = shape.at(x)
        m.box((x+.48,0,2.24),(.89,rail.y*1.76,.31),"oak_b","detail","rail")
        for side in (-1,1):
            pivot = V(x,side*rail.y,rail.z+.12)
            tip = V(x-3.15,side*(rail.y+9),-.2)
            if stroke is not None:
                # Sweep aft submerged and feather forward above the water.
                reach = (tip-pivot).length()
                dx = 3.9*cos(stroke)
                dz = .32 - 1.12*sin(stroke) - pivot.z
                tip = pivot + V(dx, side*(reach**2-dx**2-dz**2)**.5, dz)
            grip = pivot+(pivot-tip)*.25
            root = pivot.lerp(tip,.72)
            m.face((grip,root,root+(.4,0,0),grip+(.4,0,0)),"spar","outboard")
            m.face((root,tip-(.31,0,0),tip+(.82,0,0),root+(.4,0,0)),"oak","outboard")
            if viewer:
                m.box(pivot-(0,0,.22),(.64,.44,.73),"oak_b","detail")
            m.person(x+1.45,side*(rail.y-2.25),1.86,"madder" if j%4==0 else None,"row","tunic" if j%2 else "robe")
