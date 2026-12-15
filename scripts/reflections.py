"""Referencia geométrica propia. Rayos en dos planos y dos esferas opacas."""
from pathlib import Path
import argparse
import json

import numpy as np
from PIL import Image

SCENE = [
    ((-.45,.68,-.60), .68, (.86,.025,.018)),
    ((.53,.84,.82), .84, (.019,.19,.78)),
]
LIGHT = np.array([-3.0, 5.0, 3.2])
VIEW = np.array([0., 1.75, 6.3])


def norm(a):
    return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.e-12)


def dot(a,b):
    return np.sum(a*b, axis=-1)


def hit_sphere(origin, direction, center, r):
    dp = origin-center
    b = dot(direction, dp)
    det = b*b-dot(dp, dp)+r*r
    near = -b-np.sqrt(np.maximum(det, 0))
    return np.where((det > 0) & (near > .0001), near, np.inf)


def intersect_plane(origin, direction, axis, pos):
    denom = direction[:,axis]
    distance = (pos-origin[:,axis])/np.where(abs(denom) > 1.e-8, denom, 1.)
    return np.where((distance > .0001) & (abs(denom) > 1.e-8), distance, np.inf)


def shade(origin, d, spheres, remaining=2, path=0):
    ids = np.zeros(len(d), dtype=np.uint8)
    rgb = np.tile([.46, .40, .32], (len(d),1))
    shadow = np.zeros(len(d), dtype=bool)
    # El plano 0 es agua idealizada. El 1 incluye pared y espejo.
    distances = [intersect_plane(origin,d,1,0.), intersect_plane(origin,d,2,-2.25)]
    distances += [hit_sphere(origin,d,c,r) for c,r,_ in spheres]
    distance = np.min(distances, axis=0)
    obj = np.where(np.isfinite(distance), np.argmin(distances,axis=0), -1)
    point = origin+np.where(np.isfinite(distance), distance, 0)[:,None]*d
    light_ray = norm(LIGHT-point)
    for center, radius, _ in spheres:
        t = hit_sphere(point+light_ray*.001,light_ray,center,radius)
        shadow |= t < np.linalg.norm(LIGHT-point, axis=-1)
    for i,(center, radius, color) in enumerate(spheres):
        take = obj == i+2
        n = (point[take]-center)/radius
        diffuse = np.clip(dot(n, light_ray[take]),0,1)
        shine = np.clip(dot(n,norm(light_ray[take]-d[take])),0,1)**80
        rgb[take] = (np.array(color)*(.14+.86*diffuse[:,None])+.55*shine[:,None])
        rgb[take] *= np.where(shadow[take], .35, 1.)[:,None]
        ids[take] = path*2+i+1
    wall = obj == 1
    rgb[wall] = np.array([.74,.65,.51]) * np.where(shadow[wall], .38,.93)[:,None]
    mirror = wall & (np.abs(point[:,0]) < 1.55) & (point[:,1] > .05) & (point[:,1] < 2.45)
    water = obj == 0
    rgb[water] = np.array([.08,.10,.117])*np.where(shadow[water], .33,1)[:,None]
    if remaining:
        for mask, axis, flag in [(water,1,1),(mirror,2,2)]:
            if not np.any(mask):
                continue
            bounced = d[mask].copy()
            bounced[:,axis] *= -1
            reflected, track, _ = shade(point[mask]+.001*bounced,bounced,spheres,
                                        remaining-1, path | flag)
            k = np.full((len(bounced),1),.94)
            if flag == 1:
                # Mezcla ilustrativa, dependiente del ángulo. Sin refracción ni ondas.
                k = .29+.64*(1-np.abs(bounced[:,1:2]))**5
            rgb[mask] = k*reflected+(1-k)*rgb[mask]
            ids[mask] = track
    return rgb, ids, shadow


def render(size=384):
    forward = norm(np.array([0.,.58,0.])-VIEW)
    right = norm(np.cross(forward,[0.,1.,0.]))
    up = norm(np.cross(right,forward))
    v = (np.arange(size)+.5-size/2)/(size*1.55)
    x, y = np.meshgrid(v,v)
    rays = norm(forward+right*x.ravel()[:,None]-up*y.ravel()[:,None])
    pos = np.broadcast_to(VIEW, rays.shape)
    colors, ids, shadow = shade(pos, rays, SCENE)
    red_alone = hit_sphere(pos,rays,SCENE[0][0],SCENE[0][1])
    hidden = int((np.isfinite(red_alone) & (ids==2)).sum())
    stats = dict(red_occluded_by_blue=hidden, shadow_rays=int(shadow.sum()),
                 ray_counts={name:int((ids==i+1).sum()) for i,name in enumerate(
                     ["red","blue","water_red","water_blue","mirror_red","mirror_blue",
                      "double_red","double_blue"])})
    srgb = np.clip(colors.reshape(size,size,3),0,1)**(1/2.2)
    return Image.fromarray(np.rint(255*srgb).astype(np.uint8)), stats


def reflection_offsets(image, split=246):
    """Diagnóstico de la única toma frontal. El horizonte está anotado a mano."""
    x = np.asarray(image.convert("RGB"),np.float32)
    red = (x[...,0] > 1.45*x[...,1]) & (x[...,0] > 1.45*x[...,2]) & (x[...,0] > 45)
    blue = (x[...,2] > 1.45*x[...,0]) & (x[...,2] > 1.15*x[...,1]) & (x[...,2] > 45)
    results = {}
    for color, mask in [("red",red),("blue",blue)]:
        def center(m):
            _, xx = np.nonzero(m)
            return float(xx.mean()) if len(xx) >= 20 else None
        a,b = center(mask[:split]), center(mask[split:])
        results[color] = dict(center_x_above=a, center_x_below=b,
                              gap_px=abs(b-a) if a is not None and b is not None else None)
    return dict(waterline_y=split, thresholded_colors=results)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--photo", type=Path)
    args = p.parse_args()
    img, stats = render()
    if args.photo:
        photo = Image.open(args.photo)
        if photo.size != (384,384):
            raise ValueError("La anotación requiere la toma de 384×384 indicada")
        stats["generated"] = reflection_offsets(photo)
    args.out.mkdir(parents=True, exist_ok=True)
    img.save(args.out/"reflection-reference.png")
    (args.out/"reflections.json").write_text(json.dumps(stats,indent=2)+"\n",encoding="utf8",newline="\n")
    print(stats)
