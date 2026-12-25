# Догоняющий трассировщик: волна (A*) по сетке 0,05 мм на двух слоях для нескольких
# недоведённых цепей. python3 mroute.py in.kicad_pcb out.kicad_pcb NET:REF:PAD[:w] ...
# Источник — контакт REF.PAD, цель — любая медь той же цепи, не связанная с ним.
import sys, math, heapq
import numpy as np
import pcbnew
from PIL import Image, ImageDraw

mm, FM = pcbnew.ToMM, pcbnew.FromMM
RES = 0.05
CLR, EDGE, VIA_D, VIA_DR, EPS = 0.2, 0.4, 0.6, 0.3, 0.01
VIA_COST = 60            # переход на другой слой ~3 мм пути
TURN = 0.3               # штраф за поворот, чтобы не было пилы
LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu]

src_file, out_file = sys.argv[1:3]
jobs = []
for a in sys.argv[3:]:
    p = a.split(':')
    jobs.append((p[0], p[1], p[2], float(p[3]) if len(p) > 3 else 0.2))
b = pcbnew.LoadBoard(src_file)

# сетка на всю плату
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = math.floor(mm(bb.GetX())) - 1.0, math.floor(mm(bb.GetY())) - 1.0   # кратно шагу сетки
NX, NY = int((mm(bb.GetWidth()) + 2) / RES) + 1, int((mm(bb.GetHeight()) + 2) / RES) + 1
print('grid', NX, NY)
def px(v): return ((mm(v.x) - X0) / RES, (mm(v.y) - Y0) / RES)

# ---- геометрия: каждый предмет меди = набор отрезков с радиусом (дорожки, отверстия)
# или многоугольников (контакты); маски считаются по точному расстоянию до центров клеток
def pt(v): return (mm(v.x), mm(v.y))
SH = {}     # id -> (net, {layer: [('s', ax, ay, bx, by, r) | ('p', [(x, y)...])]})
def shapes_of(it):
    k = it.m_Uuid.AsString()
    if k in SH:
        return SH[k]
    out = {}
    for li, L in enumerate(LAYERS):
        if not it.IsOnLayer(L):
            continue
        if it.GetClass() == 'PCB_VIA':
            x, y = pt(it.GetPosition()); out[li] = [('s', x, y, x, y, mm(it.GetWidth()) / 2)]
        elif it.GetClass() == 'PCB_TRACK':
            (ax, ay), (bx, by) = pt(it.GetStart()), pt(it.GetEnd())
            out[li] = [('s', ax, ay, bx, by, mm(it.GetWidth()) / 2)]
        else:
            ps = pcbnew.SHAPE_POLY_SET()
            it.TransformShapeToPolygon(ps, L, 0, FM(0.002))
            polys = []
            for i in range(ps.OutlineCount()):
                o = ps.Outline(i)
                polys.append(('p', [pt(o.CPoint(j)) for j in range(o.PointCount())]))
            out[li] = polys
    SH[k] = (it.GetNetname(), out)
    return SH[k]

def win(x0, y0, x1, y1):
    i0, i1 = max(0, int((x0 - X0) / RES) - 1), min(NX, int((x1 - X0) / RES) + 2)
    j0, j1 = max(0, int((y0 - Y0) / RES) - 1), min(NY, int((y1 - Y0) / RES) + 2)
    if i0 >= i1 or j0 >= j1:
        return None
    xs = X0 + np.arange(i0, i1) * RES; ys = Y0 + np.arange(j0, j1) * RES
    return (j0, j1, i0, i1), xs[None, :], ys[:, None]

def mark_seg(m, ax, ay, bx, by, r):
    w = win(min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)
    if w is None:
        return
    (j0, j1, i0, i1), X, Y = w
    dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / l2, 0, 1) if l2 > 0 else 0.0
    d2 = (X - ax - t * dx) ** 2 + (Y - ay - t * dy) ** 2
    m[j0:j1, i0:i1] |= d2 < r * r

def mark_poly(m, pts, r):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    w = win(min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)
    if w is None:
        return
    (j0, j1, i0, i1), X, Y = w
    im = Image.new('1', (i1 - i0, j1 - j0), 0)
    ImageDraw.Draw(im).polygon([((x - X0) / RES - i0, (y - Y0) / RES - j0) for x, y in pts], fill=1)
    m[j0:j1, i0:i1] |= np.array(im, dtype=bool)
    if r > 0:
        for k in range(len(pts)):
            (ax, ay), (bx, by) = pts[k], pts[(k + 1) % len(pts)]
            mark_seg(m, ax, ay, bx, by, r)

def shrink_poly(pts, r):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for x, y in pts:
        ps.Append(FM(x), FM(y))
    ps.Inflate(-FM(r), 16)
    return [[pt(ps.Outline(i).CPoint(j)) for j in range(ps.Outline(i).PointCount())] for i in range(ps.OutlineCount())]

def draw(m, shp, infl, erode=0.0):
    for s_ in shp:
        if s_[0] == 's':
            r = s_[5] + infl - erode
            if r > 0:
                mark_seg(m, *s_[1:5], r)
            elif erode and r > -1e-9:
                mark_seg(m, *s_[1:5], RES * 0.5)      # дорожка той же ширины: только осевая линия
        elif erode:
            for q in shrink_poly(s_[1], erode):
                if len(q) >= 3:
                    mark_poly(m, q, 0)
        else:
            mark_poly(m, s_[1], infl)

def copper_items():
    for f in b.GetFootprints():
        for p in f.Pads():
            yield p
    for t in b.GetTracks():
        yield t

def neighbours_mask(netname, layer, infl):
    li = LAYERS.index(layer)
    m = np.zeros((NY, NX), bool)
    for it in copper_items():
        net, sh = shapes_of(it)
        if net != netname and li in sh:
            draw(m, sh[li], infl)
    return m

def same_mask(netname, layer, erode=0.0):
    li = LAYERS.index(layer)
    m = np.zeros((NY, NX), bool)
    for it in copper_items():
        net, sh = shapes_of(it)
        if net == netname and li in sh:
            draw(m, sh[li], 0, erode)
    return m

# граница платы и прорези
outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline)
im = Image.new('1', (NX, NY), 0); d = ImageDraw.Draw(im)
EDGE_SEGS = []
for i in range(outline.OutlineCount()):
    o = outline.Outline(i)
    q = [pt(o.CPoint(j)) for j in range(o.PointCount())]
    d.polygon([((x - X0) / RES, (y - Y0) / RES) for x, y in q], fill=1); EDGE_SEGS.append(q)
    for h in range(outline.HoleCount(i)):
        hh = outline.Hole(i, h)
        q = [pt(hh.CPoint(j)) for j in range(hh.PointCount())]
        d.polygon([((x - X0) / RES, (y - Y0) / RES) for x, y in q], fill=0); EDGE_SEGS.append(q)
inside = np.array(im, dtype=bool)
_EB = {}
def edge_band(r):
    if r not in _EB:
        m = ~inside
        for q in EDGE_SEGS:
            for k in range(len(q)):
                (ax, ay), (bx, by) = q[k], q[(k + 1) % len(q)]
                mark_seg(m, ax, ay, bx, by, r)
        _EB[r] = m
    return _EB[r]
keep_t, keep_v = [], []
for z in b.Zones():
    if z.GetIsRuleArea():
        o = z.Outline().Outline(0)
        q = [pt(o.CPoint(j)) for j in range(o.PointCount())]
        Ls = [li for li, L in enumerate(LAYERS) if z.IsOnLayer(L)]
        if z.GetDoNotAllowTracks():
            keep_t.append((Ls, q))
        if z.GetDoNotAllowVias():
            keep_v.append((Ls, q))
def zone_mask(zs, layer, infl):
    li = LAYERS.index(layer)
    m = np.zeros((NY, NX), bool)
    for Ls, q in zs:
        if li in Ls:
            mark_poly(m, q, infl)
    return m

def components(net, layer_masks, vias_xy):
    # связность меди цепи: соседние клетки слоя + переходы через отверстия
    lab = [np.zeros((NY, NX), np.int32) for _ in LAYERS]
    n = 0
    for L in range(2):
        ys, xs = np.nonzero(layer_masks[L])
        for y, x in zip(ys, xs):
            if lab[L][y, x]:
                continue
            n += 1
            st = [(L, y, x)]; lab[L][y, x] = n
            while st:
                l, cy, cx = st.pop()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny_, nx_ = cy + dy, cx + dx
                        if 0 <= ny_ < NY and 0 <= nx_ < NX and layer_masks[l][ny_, nx_] and not lab[l][ny_, nx_]:
                            lab[l][ny_, nx_] = n; st.append((l, ny_, nx_))
                if (cy, cx) in vias_xy:
                    o = 1 - l
                    if layer_masks[o][cy, cx] and not lab[o][cy, cx]:
                        lab[o][cy, cx] = n; st.append((o, cy, cx))
    return lab

def through_cells(net):
    # клетки, где медь цепи проходит насквозь (переходные отверстия и отверстия контактов)
    s = set()
    for it in copper_items():
        if it.GetNetname() != net:
            continue
        if it.GetClass() == 'PCB_VIA' or (it.GetClass() == 'PAD' and it.GetDrillSize().x > 0):
            r = max(1, int(0.2 / RES))
            cx, cy = px(it.GetPosition())
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    s.add((int(round(cy)) + dy, int(round(cx)) + dx))
    return s

DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]

def route(net, ref, padn, w):
    fp = b.FindFootprintByReference(ref)
    pad = [p for p in fp.Pads() if p.GetNumber() == padn][0]
    assert pad.GetNetname() == net, (pad.GetNetname(), net)
    free_t = [~(neighbours_mask(net, L, CLR + w / 2 + EPS) | edge_band(EDGE + w / 2 + EPS) | zone_mask(keep_t, L, w / 2 + EPS)) for L in LAYERS]
    free_v = ~(neighbours_mask(net, LAYERS[0], CLR + VIA_D / 2 + EPS) | neighbours_mask(net, LAYERS[1], CLR + VIA_D / 2 + EPS)
               | edge_band(EDGE + VIA_D / 2 + EPS) | zone_mask(keep_v, LAYERS[0], VIA_D / 2 + EPS) | zone_mask(keep_v, LAYERS[1], VIA_D / 2 + EPS))
    same = [same_mask(net, L) for L in LAYERS]
    thr = through_cells(net)
    lab = components(net, same, thr)
    cx, cy = px(pad.GetPosition()); cx, cy = int(round(cx)), int(round(cy))
    Ls = [i for i, L in enumerate(LAYERS) if pad.IsOnLayer(L)]
    comp = lab[Ls[0]][cy, cx]
    assert comp, 'центр контакта вне сетки меди'
    target = [(lab[L] > 0) & (lab[L] != comp) for L in range(2)]
    source = [(lab[L] == comp) for L in range(2)]
    if not (target[0].any() or target[1].any()):
        print(net, 'уже соединена'); return []
    # своя медь проходима там, где дорожка целиком лежит в ней или и так свободно
    inner = [same_mask(net, L, w / 2) for L in LAYERS]
    for L in range(2):
        source[L] &= free_t[L] | inner[L]
        target[L] &= free_t[L] | inner[L]
        free_t[L] |= target[L] | source[L]
    if not (source[0].any() or source[1].any()):
        print(net, 'контакт зажат: нет точки выхода'); return None
    ty, tx = np.nonzero(target[0] | target[1])
    tbox = (tx.min(), tx.max(), ty.min(), ty.max())
    def h(x, y):
        dx = max(tbox[0] - x, 0, x - tbox[1]); dy = max(tbox[2] - y, 0, y - tbox[3])
        return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)
    INF = 1e18
    N = NX * NY
    g = np.full(2 * N, INF)
    par = np.full(2 * N, -1, np.int64)
    pdir = np.full(2 * N, -1, np.int8)
    openl = []
    for L in range(2):
        ys, xs = np.nonzero(source[L])
        for y, x in zip(ys, xs):
            i = L * N + y * NX + x
            g[i] = 0; heapq.heappush(openl, (h(x, y), 0.0, i))
    ft = [f.ravel() for f in free_t]; fv = free_v.ravel(); tg = [t.ravel() for t in target]
    found = None; it_n = 0
    while openl:
        f_, gc, i = heapq.heappop(openl)
        if gc > g[i]:
            continue
        L, r = divmod(i, N); y, x = divmod(r, NX)
        if tg[L][r]:
            found = i; break
        it_n += 1
        pd = pdir[i]
        for k, (dx, dy) in enumerate(DIRS):
            nx_, ny_ = x + dx, y + dy
            if not (0 <= nx_ < NX and 0 <= ny_ < NY):
                continue
            nr = ny_ * NX + nx_
            if not ft[L][nr]:
                continue
            if dx and dy and not (ft[L][y * NX + nx_] and ft[L][ny_ * NX + x]):
                continue
            c = gc + (1.4142 if dx and dy else 1.0) + (TURN if pd >= 0 and pd != k else 0)
            j = L * N + nr
            if c < g[j]:
                g[j] = c; par[j] = i; pdir[j] = k
                heapq.heappush(openl, (c + h(nx_, ny_), c, j))
        if fv[r]:
            o = 1 - L; j = o * N + r
            if ft[o][r]:
                c = gc + VIA_COST
                if c < g[j]:
                    g[j] = c; par[j] = i; pdir[j] = -1
                    heapq.heappush(openl, (c + h(x, y), c, j))
    if found is None:
        print(net, 'НЕ НАЙДЕН путь, раскрыто', it_n); return None
    path = []
    i = found
    while i >= 0:
        L, r = divmod(i, N); y, x = divmod(r, NX)
        path.append((L, x, y)); i = par[i]
    path.reverse()
    print(net, 'путь', len(path), 'клеток, раскрыто', it_n)
    return path, w

def to_items(net, path, w):
    nc = b.FindNet(net)
    def P(x, y): return pcbnew.VECTOR2I(FM(float(X0 + int(x) * RES)), FM(float(Y0 + int(y) * RES)))
    items = []
    # режем на прямые участки одного слоя
    segs = []
    cur = [path[0]]
    for a, c in zip(path, path[1:]):
        if c[0] != a[0]:
            segs.append(cur); cur = [c]
            v = pcbnew.PCB_VIA(b); v.SetPosition(P(c[1], c[2])); v.SetWidth(FM(VIA_D)); v.SetDrill(FM(VIA_DR))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nc); items.append(v)
        else:
            cur.append(c)
    segs.append(cur)
    for s in segs:
        if len(s) < 2:
            continue
        L = LAYERS[s[0][0]]
        pts = [s[0]]
        for k in range(1, len(s) - 1):
            d1 = (s[k][1] - s[k - 1][1], s[k][2] - s[k - 1][2]); d2 = (s[k + 1][1] - s[k][1], s[k + 1][2] - s[k][2])
            if d1 != d2:
                pts.append(s[k])
        pts.append(s[-1])
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(a[1], a[2])); t.SetEnd(P(c[1], c[2]))
            t.SetWidth(FM(w)); t.SetLayer(L); t.SetNet(nc); items.append(t)
    return items

ok = True
for net, ref, padn, w in jobs:
    r = route(net, ref, padn, w)
    if r is None:
        ok = False; continue
    if not r:
        continue
    items = to_items(net, *r)
    for it in items:
        b.Add(it)
    print(net, 'добавлено', sum(1 for i in items if i.GetClass() == 'PCB_TRACK'), 'дорожек,', sum(1 for i in items if i.GetClass() == 'PCB_VIA'), 'переходов')
pcbnew.SaveBoard(out_file, b)
print('saved', out_file, 'ok' if ok else 'НЕ ВСЁ')
