"""Static deck clearances and distance-based footsteps for the rotating ship viewer."""
from functools import lru_cache
from heapq import heappop, heappush
from math import ceil, hypot, pi, sin

import numpy as np
from pygame import Vector3 as V

STEP = .3
CLEARANCE = 2.4
PLANS = {}


class Deck:
    def __init__(self, m, z, key):
        self.z = z
        # The floor is laid between the interpolated inner edges, below the rail.
        boards = [ps for ps, _, layer, _ in m.faces if layer == "floor"]
        edge = boards[-1][len(boards[-1])//2:][::-1]
        xs = np.arange(ceil(edge[0].x/STEP), edge[-1].x/STEP)*STEP
        width = np.interp(xs, [p.x for p in edge], [p.y for p in edge])
        ys = np.arange(-ceil(max(width)/STEP), ceil(max(width)/STEP)+1)*STEP
        clear = abs(ys[None,:]) < width[:,None] - .88
        if key == "galley":
            # Use the raised gangway between the two banks of seated rowers.
            clear &= (abs(ys[None,:]) <= .36) & (xs[:,None] > -24) & (xs[:,None] < 30)
        for ps, ramp, layer, _ in m.faces:
            if layer not in ("cargo", "detail", "mast"):
                continue
            if max(p.z for p in ps) <= z+.22 or min(p.z for p in ps) > z+4.65:
                continue
            if key == "galley" and layer == "detail":
                continue
            # Raked masts are only solid at the portion intersecting a sailor.
            if layer == "mast":
                ps = [p.lerp(q, min(1, max(0, (h-p.z)/(q.z-p.z))))
                      for p,q in ((ps[0],ps[1]),(ps[3],ps[2])) for h in (z,z+4.65)]
            x, y = zip(*[(p.x,p.y) for p in ps])
            margin = .76 if layer != "mast" else .93
            lo,hi = xs.searchsorted([min(x)-margin,max(x)+margin])
            left,right = ys.searchsorted([min(y)-margin,max(y)+margin])
            clear[lo:hi,left:right] = False
        self.cells = set(zip(*[a.tolist() for a in np.nonzero(clear)]))
        self.origin = xs[0],ys[0]
        self.xy = {c: (float(xs[c[0]]),float(ys[c[1]])) for c in self.cells}
        self.neighbours = {}
        for i,j in self.cells:
            self.neighbours[i,j] = [((i+a,j+b), hypot(a,b)) for a in (-1,0,1) for b in (-1,0,1)
                                    if (a or b) and (i+a,j+b) in self.cells
                                    and (i+a,j) in self.cells and (i,j+b) in self.cells]

    def point(self, c):
        return V(*self.xy[c], self.z)

    @lru_cache(maxsize=512)
    def nearest(self, x, y):
        return min(self.cells, key=lambda c: (self.xy[c][0]-x)**2+(self.xy[c][1]-y)**2)

    @lru_cache(maxsize=128)
    def reachable(self, start):
        return self.search(start, ())

    def search(self, start, blocked):
        dist = {start: 0}
        prev = {}
        queue = [(0,start)]
        while queue:
            cost, p = heappop(queue)
            if cost > dist[p]:
                continue
            for q, step in self.neighbours[p]:
                if blocked and (q in blocked or (p[0],q[1]) in blocked or (q[0],p[1]) in blocked):
                    continue
                if cost+step < dist.get(q, float('inf')):
                    dist[q] = cost+step
                    prev[q] = p
                    heappush(queue, (cost+step,q))
        return dist,prev

    def visible(self, a, b, blocked):
        n = 2*max(abs(a[0]-b[0]),abs(a[1]-b[1]))
        for i in range(1,n):
            c = round(a[0]+(b[0]-a[0])*i/n), round(a[1]+(b[1]-a[1])*i/n)
            if c not in self.cells or c in blocked:
                return False
        return True

    def route(self, start, dest, limit):
        return self.path(self.nearest(start.x,start.y),dest.x,dest.y,limit)

    @lru_cache(maxsize=512)
    def path(self, start, x, y, limit):
        return self.trace(start, x, y, limit, ())

    def trace(self, start, x, y, limit, blocked):
        dist, prev = self.search(start, blocked) if blocked else self.reachable(start)
        goal = min((c for c in dist if dist[c]*STEP <= limit),
                   key=lambda c: (self.xy[c][0]-x)**2+(self.xy[c][1]-y)**2)
        cells = [goal]
        while goal != start:
            goal = prev[goal]
            cells.append(goal)
        # Keep only bends required to clear an obstacle.
        route = [self.point(start)]
        while len(cells)>1:
            i = next(i for i,c in enumerate(cells[:-1]) if self.visible(cells[-1],c,blocked))
            route.append(self.point(cells[i]))
            cells = cells[:i+1]
        return Path(route)


class Muster:
    """Reserve swept paths and work space once, independently of playback speed."""

    def __init__(self, deck, starts, ladders, relief):
        self.deck = deck
        self.blocked = set()
        self.routes = {}
        self.climbers = []
        self.relief = []
        # The watch already on deck has priority. Keep later starting points free.
        for i,(x,y,tx,ty) in enumerate(starts):
            others = set()
            for px,py,_,_ in starts[i+1:]:
                self.reserve(others, V(px,py,deck.z))
            route = deck.trace(deck.nearest(x,y),tx,ty,19,self.blocked | others)
            self.routes[x,y] = route
            self.claim(route)
        for side in (1,-1) if relief else ():
            start = self.free(-5,side*4)
            route = deck.trace(start,11 if side>0 else -10,side*4,15,self.blocked)
            if route.length < 2:
                route = deck.trace(start,-12 if side>0 else 10,side*4,9,self.blocked)
            self.relief.append(route)
            self.claim(route)
        for x,y,side in ladders:
            # Work backwards from a clear ladder landing so the same space is
            # still available when the crew descend and the lines are taut.
            base = self.free(x,y)
            approach = deck.trace(base,x-1.4,y,2,self.blocked)
            station = approach.points[-1]
            cell = deck.nearest(station.x,station.y)
            route = deck.trace(cell,-5,side*4,12,self.blocked)
            if route.length < 2:
                alternatives = [deck.trace(cell,station.x+dx,station.y+dy,6,self.blocked)
                                for dx,dy in ((5,0),(-5,0),(0,-side*5))]
                route = max([route]+alternatives,key=lambda p:p.length)
            self.climbers.append((route, approach))
            self.claim(route)
            self.claim(approach)

    def free(self, x, y):
        # Skip isolated pockets with no room to take a step.
        available = self.deck.cells-self.blocked
        def distance(c):
            px,py = self.deck.xy[c]
            return (px-x)**2+(py-y)**2
        while available:
            start = min(available,key=distance)
            connected,_ = self.deck.search(start,self.blocked)
            if max(connected.values())*STEP >= 2.1 or len(connected) == len(available):
                return start
            available.difference_update(connected)
        raise ValueError("No clear muster station on deck")

    def reserve(self, cells, point):
        # Allow for shoulder width, the swinging foot and rounded corners.
        i = round((point.x-self.deck.origin[0])/STEP)
        j = round((point.y-self.deck.origin[1])/STEP)
        radius = ceil(CLEARANCE/STEP)
        for a in range(i-radius,i+radius+1):
            for b in range(j-radius,j+radius+1):
                xy = self.deck.xy.get((a,b))
                if xy and (xy[0]-point.x)**2+(xy[1]-point.y)**2 < CLEARANCE**2:
                    cells.add((a,b))

    def claim(self, path):
        count = max(1,ceil(path.length/.5))
        for i in range(count+1):
            self.reserve(self.blocked,path.at(path.length*i/count))


@lru_cache(maxsize=64)
def muster_plan(deck, starts, ladders, relief):
    return Muster(deck, starts, ladders, relief)


def lay_out(m, key, z):
    if key == "galley":
        z = 2.74
    if key not in PLANS:
        PLANS[key] = Deck(m,z,key)
    m.deck = PLANS[key]
    for foot,pose,*_ in m.figures:
        if pose not in ("row","steer") and foot.z < z+2:
            foot.update(m.deck.point(m.deck.nearest(foot.x,foot.y)))


class Path:
    def __init__(self, points):
        # Cut a shallow curve through each grid corner, within the safety margin.
        rounded = [points[0]]
        for a,b,c in zip(points,points[1:],points[2:]):
            left = b.lerp(a,min(.4,.36/a.distance_to(b)))
            right = b.lerp(c,min(.4,.36/c.distance_to(b)))
            for t in (0,.25,.5,.75,1):
                rounded.append(left.lerp(b,t).lerp(b.lerp(right,t),t))
        if len(points)>1:
            rounded.append(points[-1])
        self.points = rounded
        self.segments = [(a,b,a.distance_to(b)) for a,b in zip(rounded,rounded[1:])]
        self.length = sum(length for _,_,length in self.segments)

    def at(self, distance):
        for a,b,length in self.segments:
            if distance <= length:
                return a.lerp(b, max(0,distance/length))
            distance -= length
        return V(self.points[-1])

    def walk(self, man, progress, reverse=False):
        if self.length < .01:
            man.foot = V(self.points[0])
            man.pose = "stand"
            return man
        # Ease into and out of the walk with a nearly constant speed in between.
        t = min(1,max(0,progress))
        u = min(t,1-t)
        u = (u*u/.36 if u < .18 else u-.09)/.82
        travel = (u if t < .5 else 1-u)*self.length
        def sample(d):
            return self.at(self.length-d if reverse else d)
        man.foot = sample(travel)
        tangent = sample(travel+.55)-sample(travel-.55)
        man.forward = tangent.normalize() if tangent.length_squared() else V(1,0,0)
        man.facing = 1 if man.forward.x >= 0 else -1
        steps = max(2, round(self.length/1.12)+1)
        stride = self.length/steps
        cycle = min(steps-1,int(travel/stride))
        swing = travel/stride-cycle
        man.phase = pi*(cycle+swing)
        man.pose = "walk"
        man.boots = []
        for i in range(2):
            # One boot stays planted in ship coordinates while the other passes it.
            side = 2*i-1
            d = cycle*stride
            lift = 0
            if i == cycle%2:
                a = max(0,d-stride*.5)
                b = min(self.length,d+stride*1.5)
                d = a+(b-a)*swing*swing*(3-2*swing)
                lift = .36*sin(pi*swing)**2
            else:
                d = min(self.length,d+stride*.5)
            direction = sample(d+.35)-sample(d-.35)
            across = direction.normalize().rotate_z(90) if direction.length_squared() else V(0,1,0)
            man.boots.append(sample(d)+across*(.23*side)+V(0,0,.15+lift))
        return man
