"""Numbers for the 3D tower and the pulled-out apartment (map3d.json -> "building").
ASK FIRST: master plan / typical floor plan / apartment plan / finished renders. Only when the user says there are none use the presets here,
and then the film says so (MapFilm(model="tu-dung")). Every length is in metres."""
import math
KX = lambda lat: 111320 * math.cos(math.radians(lat)); KY = 110574
TPL = {  # fallback layouts, fractions of width/depth: v = 0 corridor, 1 facade
 "1PN": [("bep",0,0,.5,.35),("khach",0,.35,.5,.5),("wc",.5,0,.5,.3),("ngu",.5,.3,.5,.55),("logia",0,.85,1,.15)],
 "2PN": [("wc",0,0,.33,.35),("ngu",0,.35,.33,.65),("bep",.33,0,.34,.4),("khach",.33,.4,.34,.45),("logia",.33,.85,.34,.15),("wc",.67,0,.33,.35),("ngu",.67,.35,.33,.65)],
 "3PN": [("wc",0,0,.27,.4),("ngu",0,.4,.27,.6),("bep",.27,0,.27,.4),("khach",.27,.4,.27,.45),("logia",.27,.85,.27,.15),("wc",.54,0,.2,.32),("kho",.74,0,.26,.32),("sanh",.54,.32,.46,.16),("ngu",.54,.48,.23,.52),("ngu",.77,.48,.23,.52)]}
COL = {"1PN": "#f2a65a", "2PN": "#5fd3c0", "3PN": "#a78bfa"}
def rect(center, w, d, angle):
    """Rectangular footprint: w along `angle` (degrees, 0 = east, counter-clockwise), d across."""
    a = math.radians(angle); c, s = math.cos(a), math.sin(a)
    return [[center[0] + (x*c - y*s)/KX(center[1]), center[1] + (x*s + y*c)/KY] for x, y in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
def grow(ring, k):
    n = len(ring); c = [sum(p[i] for p in ring)/n for i in (0, 1)]; return [[c[i] + (p[i]-c[i])*k for i in (0, 1)] for p in ring]
def frame(ring):
    n = len(ring); o = [sum(p[i] for p in ring)/n for i in (0, 1)]; P = [((p[0]-o[0])*KX(o[1]), (p[1]-o[1])*KY) for p in ring]
    if sum(P[i][0]*P[(i+1)%n][1] - P[(i+1)%n][0]*P[i][1] for i in range(n)) < 0: P.reverse()
    _, a = max((round(math.dist(P[i], P[(i+1)%n]), 3), -i) for i in range(n)); i = -a; q = P[(i+1)%n]; ang = math.atan2(q[1]-P[i][1], q[0]-P[i][0])
    L = [(math.cos(ang)*x + math.sin(ang)*y, -math.sin(ang)*x + math.cos(ang)*y) for x, y in P]
    return o, ang, min(p[0] for p in L), min(p[1] for p in L), max(p[0] for p in L) - min(p[0] for p in L), max(p[1] for p in L) - min(p[1] for p in L)
def flat(kind, x, y, w, d, out, color=None, rooms=None):
    """rooms from the real plan: [(type, u, v, w, d) in metres]; types: khach bep ngu wc logia sanh kho."""
    r = [dict(type=t, r=[u, v, a, b]) for t, u, v, a, b in rooms] if rooms else [dict(type=t, r=[u*w, v*d, a*w, b*d]) for t, u, v, a, b in TPL[kind]]
    return dict(kind=kind, x=x, y=y, w=w, d=d, out=out, color=color or COL.get(kind, "#cfe3a4"), rooms=r)
def auto_plan(ring, mix=("2PN","1PN","1PN","3PN"), corridor=2.0):
    """Fallback floor: one corridor in the middle, flats on both sides, core in the centre of the back row."""
    _, _, _, _, w, d = frame(ring); dd = (d - corridor)/2; k = {"1PN": .8, "2PN": 1.15, "3PN": 1.5}; U = []
    for row, out in ((0, -1), (1, 1)):
        m = list(mix if row == 0 else reversed(mix)); s = sum(k[t] for t in m); x = 0
        for t in m: a = w*k[t]/s; U.append(flat(t, x, 0 if row == 0 else dd + corridor, a, dd, out)); x += a
    return dict(units=U)
def aim(B, i, scale=1.3, gap=3):
    """Camera key fields that keep pulled-out apartment i in the middle of the frame: {'center':..., 'height':...} and its facade bearing."""
    o, ang, x0, y0, _, _ = frame(B["footprint"]); u = B["plan"]["units"][i]; off = u["d"]*.5 + u["d"]*scale*.5 + gap
    x, y = x0 + u["x"] + u["w"]/2, y0 + u["y"] + u["d"]/2 + u["out"]*off; e, n = math.cos(ang)*x - math.sin(ang)*y, math.sin(ang)*x + math.cos(ang)*y
    nx, ny = -math.sin(ang)*u["out"], math.cos(ang)*u["out"]
    return dict(center=[o[0] + e/KX(o[1]), o[1] + n/KY], height=height(B, B["cut"]["floor"])), (math.degrees(math.atan2(nx, ny)) + 360) % 360
def height(B, floor): p = B.get("podium_floors", 0); return min(floor, p)*B.get("podium_height", 4.5) + max(0, floor-p)*B.get("floor_height", 3.3)
