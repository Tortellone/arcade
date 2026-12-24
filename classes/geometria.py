"""Funzioni geometriche per visuale e collisioni con le piattaforme.

I rettangoli sono tuple (left, bottom, right, top).
"""


def segment_rect_hit(x1, y1, x2, y2, rect):
    """Restituisce la frazione [0, 1] del segmento in cui entra nel rettangolo, o None."""
    left, bottom, right, top = rect
    t_enter, t_exit = 0.0, 1.0
    for start, delta, low, high in ((x1, x2 - x1, left, right), (y1, y2 - y1, bottom, top)):
        if delta == 0:
            if start < low or start > high:
                return None
            continue
        t1, t2 = (low - start) / delta, (high - start) / delta
        if t1 > t2:
            t1, t2 = t2, t1
        t_enter, t_exit = max(t_enter, t1), min(t_exit, t2)
        if t_enter > t_exit:
            return None
    return t_enter


def first_platform_touched(x1, y1, x2, y2, platforms):
    """Prima piattaforma toccata dal segmento e punto (x, y) del contatto, o (None, None)."""
    best = touched = None
    for platform in platforms:
        t = segment_rect_hit(x1, y1, x2, y2, platform.bounds)
        if t is not None and (best is None or t < best):
            best, touched = t, platform
    if touched is None:
        return None, None
    return touched, (x1 + (x2 - x1) * best, y1 + (y2 - y1) * best)


def first_platform_hit(x1, y1, x2, y2, platforms):
    """Primo punto (x, y) in cui il segmento tocca una piattaforma, o None."""
    return first_platform_touched(x1, y1, x2, y2, platforms)[1]


def has_line_of_sight(x1, y1, x2, y2, platforms):
    """True se nessuna piattaforma si trova tra i due punti."""
    return all(segment_rect_hit(x1, y1, x2, y2, p.bounds) is None for p in platforms)
