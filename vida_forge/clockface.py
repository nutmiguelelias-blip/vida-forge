"""Relojes analógicos frontales. Localización geométrica y edición con abstención."""
from dataclasses import dataclass, asdict

import numpy as np
from scipy import ndimage as ndi
from skimage.feature import canny
from skimage.transform import hough_circle, hough_circle_peaks
from PIL import Image


@dataclass
class Reading:
    x: float
    y: float
    radius: float
    hour: float
    minute: float
    hour_length: float
    minute_length: float
    score: float

    def errors(self, h=10, m=37):
        hour, minute = angles(h, m)
        return dict(hour_degrees=distance(self.hour, hour),
                    minute_degrees=distance(self.minute, minute))

    def as_dict(self):
        return asdict(self)


def angles(h, m):
    if type(h) is not int or type(m) is not int or not 0 <= h <= 23 or not 0 <= m < 60:
        raise ValueError("Hora fuera de 00:00 a 23:59")
    return (30*(h % 12) + .5*m) % 360, float(6*m)


def distance(a, b):
    return abs((a-b+180) % 360-180)


def dial(image):
    """Busca un borde circular grande, casi centrado y de fondo claro."""
    gray = np.asarray(image.convert("L"), np.float32)/255
    h, w = gray.shape
    if min(h, w) < 128 or max(h, w) > 2*min(h, w):
        return None
    scale = min(1., 200/min(h, w))
    small = ndi.zoom(gray, scale, order=1)
    radii = np.arange(round(.29*min(small.shape)), round(.49*min(small.shape)))
    edges = canny(small, sigma=1.3, low_threshold=.06, high_threshold=.20)
    peaks = hough_circle_peaks(hough_circle(edges, radii), radii, total_num_peaks=5,
                               min_xdistance=5, min_ydistance=5)
    for score, x, y, radius in zip(*peaks):
        cx, cy, r = float(x/scale), float(y/scale), float(radius/scale)
        if score < .22 or abs(cx-w/2) > .14*w or abs(cy-h/2) > .14*h:
            continue
        yy, xx = np.ogrid[:h, :w]
        if np.median(gray[(xx-cx)**2+(yy-cy)**2 < (.55*r)**2]) > .58:
            return cx, cy, r
    return None


def read_clock(image, geometry=None):
    """Devuelve None cuando no se pueden separar dos agujas oscuras."""
    geo = dial(image) if geometry is None else geometry
    if geo is None:
        return None
    cx, cy, r = geo
    gray = np.asarray(image.convert("L"), np.float32)/255
    degrees = np.arange(0, 360, .5)
    radial = np.arange(.09, .73, .005)
    a = np.radians(degrees[:, None])
    x = cx+np.sin(a)*r*radial
    y = cy-np.cos(a)*r*radial
    values = ndi.map_coordinates(gray, [y, x], order=1, mode="nearest")
    contrast = np.median(values, axis=0)-values
    profile = np.clip(contrast/.55, 0., 1.)
    section = (radial >= .13) & (radial < .48)
    score = ndi.gaussian_filter1d(profile[:, section].mean(1), 1.5, mode="wrap")
    peaks = []
    for index in np.argsort(-score):
        if score[index] < .53:
            break
        if any(distance(degrees[index], p[0]) < 16 for p in peaks):
            continue
        rays = profile[(index+np.arange(-2, 3)) % len(degrees)].max(0)
        strong = ndi.uniform_filter1d(rays, size=7) > .4
        stop = np.flatnonzero(~strong & (radial > .21))
        length = radial[stop[0]] if len(stop) else radial[-1]
        if length >= .32:
            peaks.append((float(degrees[index]), float(length), float(score[index])))
        if len(peaks) > 2:
            return None
    if len(peaks) != 2:
        return None
    hour, minute = sorted(peaks, key=lambda p:p[1])
    if minute[1]-hour[1] < .055:
        return None
    return Reading(cx, cy, r, hour[0], minute[0], hour[1], minute[1], min(hour[2], minute[2]))


def _segment(dx, dy, degrees, length, halfwidth, tail=.035):
    t = np.deg2rad(degrees)
    axial = dx*np.sin(t) - dy*np.cos(t)
    side = dx*np.cos(t) + dy*np.sin(t)
    gap = np.maximum(np.maximum(-tail-axial, 0), axial-length)
    return np.hypot(gap, side)-halfwidth


def correct_time(image, h=10, m=37):
    """Propone el cambio en el centro. Solo lo admite si ambas medidas lo permiten."""
    target = angles(h, m)
    source = image.convert("RGB")
    reading = read_clock(source)
    meta = dict(accepted=False, target=target, before=None, after=None, reason="unreadable")
    if reading is None:
        return source, meta
    meta.update(before=reading.as_dict(), initial_errors=reading.errors(h, m))
    if max(reading.errors(h, m).values()) <= 2:
        meta["reason"] = "already_correct"
        return source, meta
    if distance(*target) < 18:
        meta["reason"] = "overlapping_target"
        return source, meta
    pixels = np.asarray(source).astype(np.float32)
    y, x = np.indices(pixels.shape[:2], np.float32)
    r = reading.radius
    dx, dy = (x-reading.x)/r, (y-reading.y)/r
    radius = np.hypot(dx, dy)
    # Se conserva exactamente toda la esfera a partir de 62 % del radio.
    interior = radius <= .62
    # Solo se puede retirar una línea que atraviese el eje. Las marcas aisladas se protegen.
    labels, _ = ndi.label((pixels.mean(-1) < 145) & interior, structure=np.ones((3, 3)))
    middle = np.unique(labels[radius < .07])
    peripheral = np.unique(labels[radius >= .48])
    digit = (labels > 0) & ~np.isin(labels, middle) & np.isin(labels, peripheral)
    guard = ndi.binary_dilation(digit, iterations=max(1, round(.008*r)))
    hand = _segment(dx, dy, reading.hour, min(.58, reading.hour_length), .065, .355)
    hand = np.minimum(hand, _segment(dx, dy, reading.minute, .62, .062, .10))
    remove = ((hand < 0) | (radius < .11)) & interior & ~guard
    keep = (~remove & (pixels.mean(-1) > 184)).astype(np.float32)
    sigma = max(2., r*.060)
    denom = ndi.gaussian_filter(keep, sigma)
    background = ndi.gaussian_filter(pixels*keep[..., None], (sigma, sigma, 0))
    fill = background/np.maximum(denom[..., None], .00001)
    if np.any(denom[remove] < .0001):
        meta['reason'] = 'background'
        return source, meta
    corrected = np.where(remove[..., None], fill, pixels)
    ink = np.minimum(_segment(dx, dy, target[0], .417, .021),
                     _segment(dx, dy, target[1], .588, .013, .055))
    ink = np.minimum(ink, radius-.043)
    alpha = np.clip(.5-ink*r, 0., 1.)*interior
    corrected = corrected*(1-alpha[..., None]) + np.array([27, 27, 30])*alpha[..., None]
    pin = np.clip(.5-(radius-.014)*r, 0., 1.)
    corrected = corrected*(1-pin[..., None]) + np.array([157, 155, 152])*pin[..., None]
    proposal = Image.fromarray(np.clip(np.rint(corrected), 0, 255).astype(np.uint8))
    reread = read_clock(proposal)
    unchanged = np.array_equal(pixels[~interior], np.asarray(proposal)[~interior])
    protected = np.array_equal(pixels[guard], np.asarray(proposal)[guard])
    meta.update(outside_unchanged=bool(unchanged), digit_fragments_unchanged=bool(protected),
                protected_dark_pixels=int(digit.sum()),
                changed_pixels=int(np.count_nonzero((pixels != np.asarray(proposal)).any(-1))))
    if reread is None:
        meta["reason"] = "unreadable_proposal"
        return source, meta
    errors = reread.errors(h, m)
    meta.update(after=reread.as_dict(), proposed_errors=errors)
    allowed = all(v <= max(2., reading.errors(h, m)[k]) for k,v in errors.items())
    if unchanged and protected and allowed and max(errors.values()) <= 2:
        meta.update(accepted=True, reason="verified")
        return proposal, meta
    meta["reason"] = "geometry"
    return source, meta
