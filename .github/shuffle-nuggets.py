"""Deals metanuggets.svg anew: which nuggets fly, in what order and size, and on which paths (standard library only)."""
import math, random, re, sys

FILE, FPS, W, H = "metanuggets.svg", 20, 1080, 720
RADIUS = {0: 88, 1: 84, 2: 86, 3: 77}  # how close each shape's centre may get to the border, at size 1
HALO = {0: "h0", 1: "h2", 2: "h4", 3: "h1"}  # wide soft copy of each shape, reveals the title
SIZES = [1.15, 1.15, 1.13, 1.09, 1.03, 0.99, 0.97, 0.97, 0.94]
STEP = 10  # frames between two checks of the distances
CHECKS = range(0, 90 * FPS, STEP)

rng = random.Random(sys.argv[1] if len(sys.argv) > 1 else None)


def bounce(n, reach):
    """Edge to edge and back in n frames."""
    return [reach * (1 - 4 * abs(i / n - 0.5)) for i in range(n)]


def place(nug):
    (xs, ys), (ox, oy) = nug["path"], nug["start"]
    return [(xs[(t + ox) % len(xs)], ys[(t + oy) % len(ys)]) for t in CHECKS]


def clash(a, b):
    """High when two nuggets stay close to each other while flying the same way; the opening counts more."""
    total = 0
    for k in range(1, len(a)):
        dx, dy = a[k][0] - b[k][0], a[k][1] - b[k][1]
        d = math.hypot(dx, dy)
        if d < 255:
            speed = math.hypot(dx - a[k - 1][0] + b[k - 1][0], dy - a[k - 1][1] + b[k - 1][1]) * FPS / STEP
            total += (1 - d / 255) * (0.25 + 3 * math.exp(-((speed / 90) ** 2))) * (3 if k * STEP < 20 * FPS else 1)
    return total


def longest(pos):
    best = 0
    for i in range(len(pos)):
        for j in range(i):
            run = 0
            for p, q in zip(pos[i], pos[j]):
                run = run + 1 if math.dist(p, q) < 170 else 0
                best = max(best, run)
    return best * STEP / FPS


def deal():
    shapes = [0, 1, 2, 3] * 2 + [rng.randrange(4)]
    sizes = SIZES[:]
    rng.shuffle(shapes)
    rng.shuffle(sizes)
    n = len(shapes)
    tx, ty = rng.sample(range(13 * FPS, 19 * FPS), n), rng.sample(range(17 * FPS // 2, 27 * FPS // 2), n)
    turn = rng.sample(range(8 * FPS, 13 * FPS), n)
    nugs = []
    for i, (k, z) in enumerate(zip(shapes, sizes)):
        path = bounce(tx[i], W / 2 - RADIUS[k] * z), bounce(ty[i], H / 2 - RADIUS[k] * z)
        nugs.append({"shape": k, "size": z, "path": path, "start": [rng.randrange(tx[i]), rng.randrange(ty[i])],
                     "turn": turn[i], "way": rng.choice((1, -1)), "angle": rng.randrange(turn[i])})
    pos = [place(g) for g in nugs]
    for step in range(5000):  # move one nugget at a time, keep what spreads them better
        i = rng.randrange(n)
        g, old = nugs[i], nugs[i]["start"]
        size = [len(v) for v in g["path"]]
        g["start"] = [rng.randrange(s) for s in size] if step < 2000 else [(o + rng.randint(-50, 50)) % s for o, s in zip(old, size)]
        new = place(g)
        others = [pos[j] for j in range(n) if j != i]
        if sum(clash(new, o) for o in others) < sum(clash(pos[i], o) for o in others):
            pos[i] = new
        else:
            g["start"] = old
    return nugs, longest(pos)


def move(kind, values, start):
    return (f'<animateTransform attributeName="transform" type="{kind}" additive="sum" dur="{len(values) / FPS:.6f}s" '
            f'begin="{-start / FPS:.6f}s" repeatCount="indefinite" calcMode="discrete" values="{";".join(values)}"/>')


def draw(g, ref):
    n = g["turn"]
    return (f'<g transform="translate({W // 2} {H // 2})">'
            + move("translate", [f"{x:.1f} 0" for x in g["path"][0]], g["start"][0])
            + move("translate", [f"0 {y:.1f}" for y in g["path"][1]], g["start"][1])
            + "<g>" + move("rotate", [f'{g["way"] * 360 * i / n:.1f}' for i in range(n)], g["angle"])
            + f'<use href="#{ref}" transform="scale({g["size"]})"/></g></g>\n')


svg = open(FILE, encoding="utf-8").read()
head, found, _ = svg.partition('<g mask="url(#x)">')
ids = set(re.findall(r'<image id="(\w+)"', head))
if not found or not {"n0", "n1", "n2", "n3", *HALO.values()} <= ids:
    raise SystemExit(f"{FILE} does not look as expected")
nugs, close = min((deal() for _ in range(2)), key=lambda r: r[1])
svg = (head + '<g mask="url(#x)"><g class="k"><g>\n' + "".join(draw(g, HALO[g["shape"]]) for g in nugs)
       + '</g></g></g>\n<g filter="url(#t)">\n' + "".join(draw(g, f'n{g["shape"]}') for g in nugs) + "</g>\n</svg>\n")
open(FILE, "w", encoding="utf-8").write(svg)
print("shapes", [g["shape"] for g in nugs], "- longest close pair", close, "s")
