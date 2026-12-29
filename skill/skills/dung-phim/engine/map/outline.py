#!/usr/bin/env python3
"""Exact outlines for a map video. Every way ends in the same file: a ring of [lng, lat] corners + a check picture.
  outline.py osm "Phường Sài Gòn, Hồ Chí Minh" [--pick 1] -o zone.json     ward, project, park, building: real boundary from OpenStreetMap
  outline.py vn2000 corners.txt --kt 105.75 -o lot.json                    corner table of the land certificate (X = north, Y = east)
  outline.py gps corners.txt -o lot.json                                   corners measured on site / Google Maps ("lat, lng" per line)
  outline.py photo pairs.json -o lot.json                                  outline drawn on a photo/plan, tied down by >= 4 landmarks
  outline.py nudge lot.json --east 2.5 --north -1 -o lot2.json             shift in metres when the satellite picture itself is off
Always prints area, sides and writes <out>.png (outline over the satellite picture): LOOK at it, and compare the area with the certificate."""
import sys, json, math, io, os, urllib.request, urllib.parse, concurrent.futures as cf
import numpy as np
UA = {"User-Agent": "map-outline/1.0"}
A, F = 6378137.0, 1 / 298.257223563; E2 = F * (2 - F)

def tm_inverse(N, E, lon0, k0, fe=500000.0):
    """Transverse Mercator -> lat, lon (radians), WGS84 ellipsoid (VN-2000 uses the same one)."""
    e1 = (1 - math.sqrt(1 - E2)) / (1 + math.sqrt(1 - E2)); ep = E2 / (1 - E2)
    mu = N / k0 / (A * (1 - E2 / 4 - 3 * E2**2 / 64 - 5 * E2**3 / 256))
    p = mu + (3*e1/2 - 27*e1**3/32) * math.sin(2*mu) + (21*e1**2/16 - 55*e1**4/32) * math.sin(4*mu) + (151*e1**3/96) * math.sin(6*mu) + (1097*e1**4/512) * math.sin(8*mu)
    s, c, t = math.sin(p), math.cos(p), math.tan(p); C = ep*c*c; T = t*t; n = A / math.sqrt(1 - E2*s*s); r = A*(1 - E2) / (1 - E2*s*s)**1.5; D = (E - fe) / (n*k0)
    lat = p - (n*t/r) * (D**2/2 - (5 + 3*T + 10*C - 4*C*C - 9*ep) * D**4/24 + (61 + 90*T + 298*C + 45*T*T - 252*ep - 3*C*C) * D**6/720)
    lon = math.radians(lon0) + (D - (1 + 2*T + C) * D**3/6 + (5 - 2*C + 28*T - 3*C*C + 8*ep + 24*T*T) * D**5/120) / c
    return lat, lon

def vn2000_to_wgs(X, Y, kt, k0=0.9999):
    """X = northing, Y = easting, kt = central meridian of the province's 3-degree zone. 7 parameters: EPSG 6960."""
    lat, lon = tm_inverse(X, Y, kt, k0)
    n = A / math.sqrt(1 - E2 * math.sin(lat)**2); P = np.array([n*math.cos(lat)*math.cos(lon), n*math.cos(lat)*math.sin(lon), n*(1 - E2)*math.sin(lat)])
    s = math.pi / 180 / 3600; rx, ry, rz = -0.00928836*s, 0.01975479*s, -0.00427372*s   # position-vector signs, as in PROJ towgs84
    R = np.array([[1, -rz, ry], [rz, 1, -rx], [-ry, rx, 1]])
    x, y, z = np.array([-191.90441429, -39.30318279, -111.45032835]) + (1 + 0.252906278e-6) * R @ P
    lo = math.atan2(y, x); p = math.hypot(x, y); la = math.atan2(z, p * (1 - E2))
    for _ in range(6): n = A / math.sqrt(1 - E2 * math.sin(la)**2); la = math.atan2(z + E2 * n * math.sin(la), p)
    return [math.degrees(lo), math.degrees(la)]

def local(ring):
    c = np.mean(np.array(ring), 0); kx = math.radians(1) * A * math.cos(math.radians(c[1])) / math.sqrt(1 - E2*math.sin(math.radians(c[1]))**2); ky = math.radians(1) * A*(1 - E2) / (1 - E2*math.sin(math.radians(c[1]))**2)**1.5
    return (np.array(ring) - c) * [kx, ky], c, (kx, ky)
def area(ring):
    p, _, _ = local(ring); x, y = p.T; return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2

def osm(q, pick):
    u = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(dict(format="jsonv2", polygon_geojson=1, limit=8, countrycodes="vn", q=q))
    res = [r for r in json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30)) if r["geojson"]["type"] in ("Polygon", "MultiPolygon")]
    if not res: sys.exit("OpenStreetMap không có ranh cho tên này. Thử tên khác, hoặc dùng vn2000 / gps / photo.")
    for i, r in enumerate(res): print(f"  {'→' if i+1 == pick else ' '} {i+1}. {r['type']:<14} {r['display_name'][:100]}")
    g = res[pick-1]["geojson"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    return max((p[0] for p in polys), key=area)[:-1], f"OpenStreetMap {res[pick-1]['osm_type']} {res[pick-1]['osm_id']}"

def nums(path, k=2):
    import re; out = []
    for l in open(path):
        l = l.split("#")[0]; v = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", l.replace(",", " ") if l.count(",") <= 1 and "." in l else l)]
        if len(v) >= k: out.append(v[-k:])
    return out

def corners(path):
    """Corner table as typed from the certificate: '1 2325000.00 595000.00', '1  2325000,00  595000,00' or '2.325.000,00 595.000,00'; X/Y order is recognised."""
    import re; out = []
    for l in open(path):
        v = []
        for w in re.split(r"[\s;|]+", l.split("#")[0].strip()):
            w = w.strip(",");
            if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", w): w = w.replace(".", "")
            w = w.replace(",", ".")
            if re.fullmatch(r"\d+(\.\d+)?", w): v.append(float(w))
        X = [a for a in v if 9e5 < a < 2.7e6]; Y = [a for a in v if 2e5 < a < 8e5]
        if len(X) == 1 and len(Y) == 1: out.append([X[0], Y[0]])
        elif l.split("#")[0].strip(): print("BỎ QUA dòng không đọc được:", l.strip())
    if len(out) < 3: sys.exit("Không đủ 3 góc hợp lệ. X (Bắc) khoảng 900.000-2.700.000, Y (Đông) khoảng 200.000-800.000.")
    return out

def photo(path):
    """pairs.json: {"control":[{"px":[x,y],"at":[lng,lat]}, ... >= 4], "outline":[[x,y], ...]}. Reports the fit error in metres."""
    d = json.load(open(path)); C = d["control"]
    if len(C) < 4: sys.exit("Cần ít nhất 4 điểm mốc nhìn thấy được cả trên ảnh và trên bản đồ.")
    P, c, (kx, ky) = local([k["at"] for k in C]); px = np.array([k["px"] for k in C], float); m = px.mean(0); sc = px.std() or 1; q = (px - m) / sc
    M = []
    for (x, y), (X, Y) in zip(q, P): M += [[x, y, 1, 0, 0, 0, -X*x, -X*y, -X], [0, 0, 0, x, y, 1, -Y*x, -Y*y, -Y]]
    H = np.linalg.svd(np.array(M))[2][-1].reshape(3, 3)
    f = lambda a: (lambda v: v[:2] / v[2])(H @ np.append((np.array(a, float) - m) / sc, 1))
    err = [float(np.hypot(*(f(k["px"]) - p))) for k, p in zip(C, P)]
    print("sai số tại mốc (m):", [round(e, 1) for e in err], "| với đúng 4 mốc sai số luôn bằng 0: thêm mốc thứ 5-6 để kiểm chứng" if len(C) == 4 else "")
    return [[float(v) for v in f(a) / [kx, ky] + c] for a in d["outline"]], "ảnh + mốc"

def preview(ring, out, size=1000):
    """Satellite tiles + outline, no extra libraries (ffmpeg decodes and encodes). Corner 1 is red, the rest yellow."""
    import subprocess
    r = np.array(ring); w = lambda p, z: np.array([(p[0] + 180) / 360, .5 - math.log((1 + math.sin(math.radians(p[1]))) / (1 - math.sin(math.radians(p[1])))) / (4*math.pi)]) * 256 * 2**z
    z = 19
    while z > 3 and max(np.ptp([w(p, z) for p in r], axis=0)) > size * .62: z -= 1
    W = np.array([w(p, z) for p in r]); o = np.round((W.min(0) + W.max(0)) / 2 - size / 2).astype(int); t0, t1 = o // 256, (o + size) // 256
    big = np.zeros(((t1[1]-t0[1]+1)*256, (t1[0]-t0[0]+1)*256, 3), np.uint8)
    def get(xy):
        try:
            b = urllib.request.urlopen(urllib.request.Request(f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{xy[1]}/{xy[0]}", headers=UA), timeout=20).read()
            return xy, np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=b, capture_output=True).stdout, np.uint8).reshape(256, 256, 3)
        except Exception: return xy, None
    miss = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for (x, y), t in ex.map(get, [(x, y) for x in range(t0[0], t1[0]+1) for y in range(t0[1], t1[1]+1)]):
            if t is None: miss += 1
            else: big[(y-t0[1])*256:(y-t0[1]+1)*256, (x-t0[0])*256:(x-t0[0]+1)*256] = t
    q = o - t0*256; im = big[q[1]:q[1]+size, q[0]:q[0]+size].copy(); P = W - o
    def dot(x, y, k, c): x, y = int(x), int(y); im[max(0, y-k):y+k+1, max(0, x-k):x+k+1] = c
    for a, b in zip(P, np.roll(P, -1, 0)):
        for u in np.linspace(0, 1, int(np.hypot(*(b-a))) + 2): dot(*(a + (b-a)*u), 1, (0, 255, 230))
    if len(P) <= 40:
        for i, p in enumerate(P): dot(*p, 5, (255, 40, 40) if i == 0 else (255, 220, 0))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size}x{size}", "-i", "-", "-frames:v", "1", out], input=im.tobytes(), check=True)
    if miss: print("CẢNH BÁO: thiếu", miss, "ô ảnh vệ tinh")
    return z

if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k)+1] if k in a else d
    if len(a) < 2 or a[0] not in ("osm", "vn2000", "gps", "photo", "nudge"): sys.exit(__doc__)
    if a[0] == "osm": ring, src = osm(a[1], int(opt("--pick", 1)))
    elif a[0] == "vn2000":
        if not opt("--kt"): sys.exit("Thiếu --kt: kinh tuyến trục ghi trên sổ / trích lục (vd 105.75, 108.5).")
        ring, src = [vn2000_to_wgs(x, y, float(opt("--kt"))) for x, y in corners(a[1])], f"VN-2000 KT {opt('--kt')}"
    elif a[0] == "gps": ring, src = [[lng, lat] for lat, lng in nums(a[1])], "GPS"
    elif a[0] == "photo": ring, src = photo(a[1])
    else:
        d = json.load(open(a[1])); _, _, (kx, ky) = local(d["ring"]); ring, src = [[x + float(opt("--east", 0))/kx, y + float(opt("--north", 0))/ky] for x, y in d["ring"]], d["source"] + " (đã dịch)"
    out = opt("-o", "outline.json"); m2 = area(ring); p, c, _ = local(ring); sides = np.hypot(*(np.roll(p, -1, 0) - p).T)
    json.dump({"ring": ring, "source": src, "area_m2": round(m2, 1), "center": [float(v) for v in c]}, open(out, "w"), ensure_ascii=False)
    z = preview(ring, os.path.splitext(out)[0] + ".png")
    print(f"{len(ring)} điểm | diện tích {m2:,.1f} m² ({m2/1e4:,.2f} ha) | nguồn {src} | ảnh kiểm tra {os.path.splitext(out)[0]}.png (zoom {z})")
    if len(ring) <= 12: print("cạnh (m):", [round(float(s), 2) for s in sides])
