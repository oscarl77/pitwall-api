import math
from collections.abc import Sequence

Point = tuple[int, int]


def _distance_to_segment(p: Point, a: Point, b: Point) -> float:
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _simplify_open(points: Sequence[Point], tolerance: float) -> list[Point]:
    """Ramer-Douglas-Peucker on an open polyline (iterative, so no recursion limit)."""
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        lo, hi = stack.pop()
        far_index, far_distance = -1, 0.0
        for i in range(lo + 1, hi):
            d = _distance_to_segment(points[i], points[lo], points[hi])
            if d > far_distance:
                far_index, far_distance = i, d
        if far_index != -1 and far_distance > tolerance:
            keep[far_index] = True
            stack.append((lo, far_index))
            stack.append((far_index, hi))
    return [p for p, k in zip(points, keep) if k]


def build_outline(samples: Sequence[Point], tolerance_ratio: float = 0.001) -> list[list[int]]:
    """Turn one lap of (x, y) samples into a simplified, JSON-ready closed loop.

    The first point (the start/finish line) is always kept. The tolerance is a fraction of
    the track's largest extent, so it works whatever units a circuit uses.
    """
    points = [p for i, p in enumerate(samples) if i == 0 or p != samples[i - 1]]
    if len(points) < 3:
        return [[x, y] for x, y in points]

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    tolerance = tolerance_ratio * max(max(xs) - min(xs), max(ys) - min(ys))

    # A lap ends where it began, which makes "the line from first to last point" useless as a
    # baseline. Split the loop at the point farthest from the start and simplify each half.
    start = points[0]
    far = max(
        range(len(points)),
        key=lambda i: math.hypot(points[i][0] - start[0], points[i][1] - start[1]),
    )
    simplified = _simplify_open(points[: far + 1], tolerance) + _simplify_open(points[far:], tolerance)[1:]
    return [[x, y] for x, y in simplified]