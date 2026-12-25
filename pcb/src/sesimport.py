import re, pcbnew
def parse(s):
    toks = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)
    stack = [[]]
    for t in toks:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]
def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            yield c
def import_ses(board, path):
    tree = parse(open(path).read())
    routes = next(find(tree, 'routes'))
    res = next(find(routes, 'resolution'))
    scale = {'um': 1000}[res[1]] / int(res[2])        # нм на единицу
    def pt(x, y): return pcbnew.VECTOR2I(int(float(x) * scale), int(-float(y) * scale))
    layers = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
    vias = {}
    for ps in find(next(find(routes, 'library_out')), 'padstack'):
        pass
    n_t = n_v = 0
    for netnode in find(next(find(routes, 'network_out')), 'net'):
        net = board.FindNet(netnode[1])
        for w in find(netnode, 'wire'):
            p = next(find(w, 'path'))
            layer, width = layers[p[1]], int(float(p[2]) * scale)
            coords = [c for c in p[3:] if not isinstance(c, list)]
            pts = [pt(coords[i], coords[i + 1]) for i in range(0, len(coords), 2)]
            for a, b in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(a); t.SetEnd(b); t.SetWidth(width); t.SetLayer(layer); t.SetNet(net)
                board.Add(t); n_t += 1
        for v in find(netnode, 'via'):
            m = re.search(r'_(\d+):(\d+)_um', v[1])
            d, dr = int(m.group(1)) * 1000, int(m.group(2)) * 1000
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pt(v[2], v[3])); via.SetWidth(d); via.SetDrill(dr)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(net)
            board.Add(via); n_v += 1
    return n_t, n_v
