"""The shuffle of "Follow your kart": grid, turntables, steps and the path of the viewer's kart. No Blender, no PIL.
Cells are (column, row), row 0 at the bottom. A turntable carries four karts a quarter turn; karts keep facing forward."""
import math

P, N, FPS = 3.9, 40, 30                                                     # pitch in metres, frames in a quarter turn, frames a second
_B = {"A": [(0, 0), (2, 0), (0, 2), (2, 2)], "B": [(1, 0), (1, 2)], "C": [(0, 1), (2, 1)], "D": [(1, 1)]}   # lower left cell of each turntable
BLOCKS = {k: [(((c - 1) * P, (r - 1) * P), 1 if (c // 2 + r // 2) % 2 == 0 else -1) for c, r in v] for k, v in _B.items()}


def cell_xy(c):
    return (c[0] - 1.5) * P, (c[1] - 1.5) * P


def turned(c, key, u):
    """Where the kart of a cell is after the fraction u of a quarter turn (sign of the turntable: +1 counterclockwise)."""
    x, y = cell_xy(c)
    for (bx, by), s in BLOCKS[key]:
        if abs(x - bx) < P * .6 and abs(y - by) < P * .6:
            a = s * u * math.pi / 2; dx, dy = x - bx, y - by; return bx + dx * math.cos(a) - dy * math.sin(a), by + dx * math.sin(a) + dy * math.cos(a)
    return x, y


def after(c, key, d=1):
    x, y = turned(c, key, d); return round(x / P + 1.5), round(y / P + 1.5)


START, FIRST = (1, 1), "A"
# level: (first second, seconds per step, steps). "A" turns forward, "a" backward, "A?" starts and comes back.
LEVELS = [(0.0, 1.25, ["A"]), (3.9, 1.10, ["C", "D", "B"]), (7.6, .76, ["d", "b", "A", "c"]), (11.2, .95, ["D?", "c", "d?", "A"]), (15.6, .85, ["c", "a", "d", "a"]), (19.6, .48, ["B", "a", "b", "a", "c", "a", "c"])]


def steps():
    """[(start, seconds, set, direction, feint, level)]; the first one waits until the camera has pulled back."""
    out = []
    for n, (t, d, L) in enumerate(LEVELS):
        t += 1.75 if n == 0 else 0
        for s in L:
            out.append((t, d * .96, s[0].upper(), 1 if s[0].isupper() else -1, "?" in s, n)); t += d
    return out


def path():
    c = START; out = [c]
    for _, _, k, d, f, _ in steps():
        c = c if f else after(c, k, d); out.append(c)
    return out


END = path()[-1]
if __name__ == "__main__":
    p = path(); print(p, "moves", sum(a != b for a, b in zip(p, p[1:])), "of", len(p) - 1); [print(x) for x in steps()]
