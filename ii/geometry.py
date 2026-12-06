"""Pure deterministic geometry and quantity functions. Models may call these but never alter their results."""
import math

_TO_M = {"mm": 0.001, "cm": 0.01, "m": 1.0, "in": 0.0254, "ft": 0.3048}


def convert(value, from_unit, to_unit):
    if from_unit not in _TO_M or to_unit not in _TO_M:
        raise ValueError("unknown unit")
    return value * _TO_M[from_unit] / _TO_M[to_unit]


def _xy(p):
    return (p.x, p.y) if hasattr(p, "x") else (p[0], p[1])


def polygon_area_m2(points, unit="m"):
    """Shoelace area, converted to square metres."""
    pts = [_xy(p) for p in points]
    if len(pts) < 3:
        raise ValueError("polygon needs at least 3 points")
    s = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return abs(s) / 2 * _TO_M[unit] ** 2


def point_in_polygon(pt, points):
    """Ray casting; points on the boundary count as inside."""
    x, y = _xy(pt)
    pts = [_xy(p) for p in points]
    inside = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        # on segment
        if min(x0, x1) - 1e-9 <= x <= max(x0, x1) + 1e-9 and min(y0, y1) - 1e-9 <= y <= max(y0, y1) + 1e-9:
            if abs((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) < 1e-9:
                return True
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            inside = not inside
    return inside


def bbox_overlap(a, b):
    """a, b = (x0, y0, x1, y1). Touching edges do not overlap."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def bbox_inside_polygon(box, points):
    # shortcut: corner test only, exact for convex rooms; non-convex rooms need an edge-crossing test too
    x0, y0, x1, y1 = box
    return all(point_in_polygon((x, y), points) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))


def planning_capacity(area_m2, m2_per_person):
    if m2_per_person <= 0:
        raise ValueError("m2_per_person must be > 0")
    return int(math.floor(area_m2 / m2_per_person + 1e-9))


def required_area(people, m2_per_person):
    return people * m2_per_person


def quantity_with_waste(net, waste_pct, package_size):
    """Net quantity plus waste, rounded UP to whole packages. Returns (gross, packages, ordered)."""
    if package_size <= 0:
        raise ValueError("package_size must be > 0")
    gross = net * (1 + waste_pct / 100.0)
    packages = int(math.ceil(gross / package_size - 1e-9))
    return gross, packages, packages * package_size
