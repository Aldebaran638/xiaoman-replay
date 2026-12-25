"""HP bar tick model: estimate max HP and current HP from tick marks + red fill.

In-game HP bars draw a dark notch every 1000 max HP across the filled part of
the bar. Tick spacing s (px, 1600x720 canonical scale) satisfies
    s = BAR_W * 1000 / max_hp
so the leftmost visible tick is tick #1 and spacing alone gives max HP. A small
MLP learned on panel-verified frames corrects pixel quantisation and measures
residual fill bias. Bars with no visible tick (current HP < 1000) cannot give a
max HP and are reported as low HP only.
"""
from pathlib import Path
import numpy as np

B_LEFT = 0.83       # first tick origin in the 128px crop (calibrated)
BAR_W = 121.45      # full bar width in the 128px crop
W, H = 128, 20
MAX_TICKS = 12
_MIN_S, _MAX_S = 7.5, 42.0
_FEAT_DIM = 6 + MAX_TICKS

try:
    with np.load(Path(__file__).with_name('barhp.npz')) as _m:
        _mean, _scale = _m['mean'], _m['scale']
        _coefs = [_m['coefs%d' % i] for i in range(3)]
        _intercepts = [_m['intercepts%d' % i] for i in range(3)]
except FileNotFoundError:
    _mean = _scale = None
    _coefs, _intercepts = [], []


def measure_crop(C):
    """Return red-fill extent and tick centres from a 128x20 RGB crop."""
    r, g, b = C.astype(np.int16).transpose(2, 0, 1)
    red = (r > 135) & (r - g > 55) & (r - b > 45)
    rc = red.sum(1)
    if rc.max() < 10:
        return None
    rows = np.where(rc > rc.max() * 0.35)[0]
    if len(rows) < 4:
        return None
    top, bot = int(rows.min()), int(rows.max())
    cols = red[top:bot + 1].sum(0)
    xs = np.where(cols >= (bot - top + 1) * 0.45)[0]
    if not len(xs):
        return None
    fl, fr = int(xs.min()), int(xs.max())
    lum = (r + g + b).astype(np.float32)
    prof = lum[top:min(top + 4, bot + 1)].min(0)
    base = np.percentile(prof[fl:fr + 1], 75)
    dark = prof < base * 0.55
    ticks = []
    x = fl + 2
    while x < fr:
        if dark[x]:
            a = x
            while x + 1 <= fr and dark[x + 1]:
                x += 1
            if 1 <= x - a + 1 <= 5:
                w = np.clip(base - prof[a:x + 1], 0, None)
                ticks.append(round(float((np.arange(a, x + 1) * w).sum() / max(w.sum(), 1)), 2))
        x += 1
    return dict(top=top, bot=bot, fill_l=fl, fill_r=fr, ticks=ticks, profile=prof, base=float(base))


def fit_ticks(ticks, fill_r):
    """Fit the largest consecutive tick prefix t_i = B + i*s. Returns (s, n) or None."""
    tk = sorted(t for t in ticks if B_LEFT + 6.5 <= t <= fill_r - 2.5)
    if not tk:
        return None
    best = None
    for t in tk:
        for k in range(1, 21):
            s = (t - B_LEFT) / k
            if not (_MIN_S <= s <= _MAX_S):
                continue
            m = 0
            err = 0.0
            for t2 in tk:
                idx = round((t2 - B_LEFT) / s)
                if idx == m + 1 and abs((t2 - B_LEFT) - idx * s) <= 1.8:
                    m += 1
                    err += (t2 - (B_LEFT + idx * s)) ** 2
                elif idx <= m:
                    continue
                else:
                    break
            if m == 0:
                continue
            rms = (err / m) ** .5
            sc = (m, -rms)
            if best is None or sc > best[0]:
                best = (sc, s, m)
    if not best:
        return None
    _, s, m = best
    num = den = 0.0
    for j in range(m):
        num += (j + 1) * (tk[j] - B_LEFT)
        den += (j + 1) ** 2
    if den:
        s = num / den
    return s, m


def features(m, p):
    fill_len = m['fill_r'] - m['fill_l'] + 1
    fit = fit_ticks(m['ticks'], m['fill_r'])
    s = fit[0] if fit else 0.0
    n = fit[1] if fit else 0
    geo = [p, fill_len / BAR_W, fill_len / W, n / 10.0, np.log(s) / np.log(_MAX_S) if s else 0.0, 1.0 if fit else 0.0]
    slots = [0.0] * MAX_TICKS
    tk = sorted(t for t in m['ticks'] if B_LEFT + 6.5 <= t <= m['fill_r'] - 2.5)
    for i, t in enumerate(tk[:MAX_TICKS]):
        slots[i] = (t - B_LEFT) / BAR_W
    return np.array(geo + slots, dtype=np.float32), s, n


def _forward(x):
    z = (x - _mean) / _scale
    for i, (w, b) in enumerate(zip(_coefs, _intercepts)):
        z = z @ w + b
        if i < len(_coefs) - 1:
            z = np.maximum(z, 0)
    return z


def estimate_from_measure(m, p):
    """Return dict with estimated mx / hp given measure_crop output and bar p."""
    if not m:
        return dict(ok=False, mx=None, hp=None, n=0, s=None, p=p, conf=0.0)
    feat, s, n = features(m, p)
    if not s or n == 0:
        return dict(ok=False, low=True, mx=None, hp=None, n=0, s=None, p=p, conf=0.0)
    mx0 = 1000.0 * BAR_W / s
    y = _forward(feat[None, :])[0]
    mx = mx0 * float(np.exp(np.clip(y[0], -0.3, 0.3)))
    mx = float(np.clip(mx, 500.0, 60000.0))
    hp = max(0.0, min(1.0, p)) * mx * float(np.exp(np.clip(y[1], -0.25, 0.25)))
    hp = min(hp, mx)
    conf = 0.55 if n == 1 else 0.75 if n == 2 else 0.9
    return dict(ok=True, low=False, mx=int(round(mx)), hp=int(round(hp)), n=n, s=round(float(s), 2), p=p, conf=conf)


def estimate_crop(C, p):
    return estimate_from_measure(measure_crop(C), p)


def crop_for(im, bx, by):
    """Crop the 128x20 canonical bar window from any landscape frame (1200x540 base)."""
    sx, sy = im.width / 1200.0, im.height / 540.0
    box = (int(round((bx - 36) * sx)), int(round((by - 6) * sy)),
           int(round((bx + 60) * sx)), int(round((by + 9) * sy)))
    cr = im.crop(box)
    if cr.size != (W, H):
        cr = cr.resize((W, H))
    return np.asarray(cr.convert('RGB'), dtype=np.uint8)


def estimate(im, bx, by, p):
    """Estimate max/current HP for a bar at (bx,by) in 1200x540 coordinates."""
    try:
        return estimate_crop(crop_for(im, bx, by), p)
    except Exception:
        return dict(ok=False, mx=None, hp=None, n=0, s=None, p=p, conf=0.0)
