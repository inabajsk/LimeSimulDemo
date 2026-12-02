#!/usr/bin/env python3
"""Plot a trajectory log written by traj.py on the 2-D map.

Usage:  python3 trajplot.py traj.json [OUT.png] [--goal X Y]
Draws two panels:
  left : from the start until the can is lifted   ("approach")
  right: from lifting the can until it is put down ("carry")
Blue dashed = first Nav2 plan for each goal (planned path),
light blue  = replans while driving, red = Gazebo ground truth (actual path).
"""
import json
import math
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import yaml
from PIL import Image

MAP_YAML = '/project/resource/map/sim_house_map.yaml'


def load_map(path=MAP_YAML):
    info = yaml.safe_load(open(path))
    img = np.array(Image.open(path.rsplit('/', 1)[0] + '/' + info['image']))
    res = info['resolution']
    ox, oy = info['origin'][:2]
    h, w = img.shape[:2]
    return img, [ox, ox + w * res, oy, oy + h * res]


def near(a, b, r=0.05):
    return math.hypot(a[0] - b[0], a[1] - b[1]) < r


def split(d):
    truth = d['truth']
    lifted = [i for i, r in enumerate(truth) if len(r) >= 7 and r[6] > 0.06]
    if not lifted:
        return truth, [], d['plans'], []
    i0, i1 = lifted[0], lifted[-1]
    t_lift = truth[i0][0]
    plans = [p for p in d['plans'] if len(p['pts']) >= 2]
    appr_p = [p for p in plans if p['t'] <= t_lift]
    carry_p = [p for p in plans if t_lift < p['t'] <= truth[i1][0]]
    return truth[:i0 + 1], truth[i0:i1 + 1], appr_p, carry_p


def first_per_goal(plans):
    out = []
    for p in plans:
        if not out or not near(p['pts'][-1], out[-1]['pts'][-1]):
            out.append(p)
    return out


def length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def panel(ax, img, ext, actual, plans, title):
    ax.imshow(img, cmap='gray', extent=ext, origin='upper', alpha=0.6)
    for p in plans:
        xs, ys = zip(*p['pts'])
        ax.plot(xs, ys, color='#a5c3f5', lw=1)
    for k, p in enumerate(first_per_goal(plans)):
        xs, ys = zip(*p['pts'])
        ax.plot(xs, ys, '--', color='#1e5ae6', lw=2.5, label='planned (Nav2 /plan)' if k == 0 else None)
        ax.annotate(str(k + 1), p['pts'][-1], color='#1e5ae6', fontsize=11, weight='bold')
    if actual:
        ax.plot([r[1] for r in actual], [r[2] for r in actual], color='#dc2828', lw=2.5, label='actual (Gazebo truth)')
        ax.plot(actual[0][1], actual[0][2], 'o', color='green')
        ax.plot(actual[-1][1], actual[-1][2], 'o', color='orange')
        xs = [r[1] for r in actual] + [q[0] for p in plans for q in p['pts']]
        ys = [r[2] for r in actual] + [q[1] for p in plans for q in p['pts']]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        half = max(max(xs) - min(xs), max(ys) - min(ys), 3.0) / 2 + 0.7
        ax.set_xlim(cx - half, cx + half)
        ax.set_ylim(cy - half, cy + half)
        title += f'\nactual {length([r[1:3] for r in actual]):.2f} m'
    ax.set_title(title)
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_aspect('equal')
    ax.grid(alpha=0.3)
    ax.legend(loc='lower right', fontsize=8)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    d = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else sys.argv[1].replace('.json', '.png')
    img, ext = load_map()
    appr, carry, appr_p, carry_p = split(d)
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    panel(axes[0], img, ext, appr, appr_p, 'approach (start -> can lifted)')
    panel(axes[1], img, ext, carry, carry_p, 'carry (can lifted -> put down)')
    fig.tight_layout()
    fig.savefig(out, dpi=110, bbox_inches='tight')
    print('saved', out)


if __name__ == '__main__':
    main()
