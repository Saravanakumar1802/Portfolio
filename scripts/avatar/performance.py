"""Directs the character: one continuous take from motion-captured clips.

  python performance.py <clips dir> <avatar.npz> <motion.npz>

intro  walk in through the door, stop, turn, wave, talk, sit, swivel, roll in
work   seated at the desk (the site moves the hands onto real keys)
hair, think   short breaks from typing
break  swivel round to the visitor, wave, swivel back

Feet that should stand still are locked to the floor with inverse kinematics,
and seated feet shuffle along when the chair turns. The chair's own path is
exported too, so person and furniture never drift apart.
"""
import sys

import numpy as np

from motion import Clip, Skeleton, heading, join, load, nlerp, qinv, qmul, qrot, smooth, two_bone, yaw

CLIPS, AVATAR, OUT = sys.argv[1:4]
FPS = 30
sk = Skeleton(AVATAR)
get = lambda name: load(CLIPS, name, sk)  # noqa: E731
rad, deg = np.radians, np.degrees

PARKED = np.array([0.82, -0.08])  # chair on the floor plan (x, z), facing +z
WORK = np.array([0.8, -0.62])
SEAT_BACK = 0.045  # hips sit this far behind the chair's axis
SEAT_LIFT = 0.012
CAMERA = np.array([-0.6, 4.2])  # where he looks while greeting
DESK_CAMERA = np.array([-1.75, 2.15])
LEGS = [('L_Thigh', 'L_Calf', 'L_Foot', 'L_Toe0'), ('R_Thigh', 'R_Calf', 'R_Foot', 'R_Toe0')]
events = {}


def towards(a, b):
    return np.arctan2(b[0] - a[0], b[1] - a[1])


def warp(clip, extra):
    """Add `extra` radians of turn, spread along the clip's own turning."""
    h = np.unwrap(heading(clip.q[:, 0]))
    t = (h - h[0]) / (h[-1] - h[0])
    r = yaw(np.clip(t, 0, 1) * extra)
    q = clip.q.copy()
    q[:, 0] = qmul(r, q[:, 0])
    # The path bends by the same amount as the body.
    step = np.diff(clip.p, axis=0, prepend=clip.p[:1])
    return Clip(q, clip.p[:1] + np.cumsum(qrot(r, step), 0))


def chain(*clips):
    """Clips end and start in the same pose, so they simply follow on."""
    out = clips[0]
    for c in clips[1:]:
        c = c.place(*out.spot)
        out = Clip(np.concatenate([out.q, c.q[1:]]), np.concatenate([out.p, c.p[1:]]))
    return out


def lock_feet(clip, upto=None):
    """Hold planted feet still. Contacts are found on the ball of the foot."""
    q, p = clip.q, clip.p
    Q, X = sk.fk(q, p)
    n = len(q)
    worst = 0
    for thigh, calf, foot, toe in LEGS:
        ball = X[:, sk[toe]]
        speed = np.linalg.norm(np.gradient(ball[:, [0, 2]], axis=0), axis=1) * FPS
        planted = (ball[:, 1] < 0.024) & (speed < 0.32)
        if upto:
            planted[upto:] = False
        shift = np.zeros((n, 3))
        known = np.zeros(n, bool)
        i = 0
        while i < n:
            if not planted[i]:
                i += 1
                continue
            j = i
            while j < n and planted[j]:
                j += 1
            if j - i >= 4:
                spot = np.median(ball[i:j], axis=0)
                shift[i:j] = (spot - ball[i:j]) * [1, 0, 1]
                known[i:j] = True
            i = j
        idx = np.where(known)[0]
        if not len(idx):
            continue
        for c in (0, 2):  # ease between contacts
            shift[:, c] = np.interp(np.arange(n), idx, shift[idx, c])
        k = np.hanning(7)
        k /= k.sum()
        for c in (0, 2):
            shift[:, c] = np.convolve(np.pad(shift[:, c], 3, 'edge'), k, 'valid')
        worst = max(worst, np.linalg.norm(shift, axis=1).max())
        R = Q[:, sk[foot]].copy()
        mid = two_bone(sk, Q, X, q, sk[thigh], sk[calf], sk[foot], X[:, sk[foot]] + shift)
        q[:, sk[foot]] = qmul(qinv(mid), R)
    return worst


def slide(clip, a, b):
    """Worst speed of a planted foot, m/s: the usual test for skating."""
    _, X = sk.fk(clip.q[a:b], clip.p[a:b])
    out = 0
    for leg in LEGS:
        t = X[:, sk[leg[3]]]
        v = np.linalg.norm(np.diff(t[:, [0, 2]], axis=0), axis=1) * FPS
        low = (t[1:, 1] < 0.02) & (t[:-1, 1] < 0.02)
        if low.any():
            out = max(out, np.percentile(v[low], 90))
    return out


def seated(base, chair, turn):
    """Sit `base` on a moving chair and shuffle the feet along the floor."""
    n = len(chair)
    q, p = base.q[:n].copy(), base.p[:n].copy()
    q[:, 0] = qmul(yaw(turn), q[:, 0])
    p = qrot(yaw(turn), (p - base.p[0] * [1, 0, 1]) - [0, 0, SEAT_BACK]) + np.c_[chair[:, 0], np.full(n, SEAT_LIFT), chair[:, 1]]
    Q, X = sk.fk(q, p)
    home = {}
    for s, leg in enumerate(LEGS):
        foot = sk[leg[2]]
        local = qrot(qinv(yaw(turn)), X[:, foot] - np.c_[chair[:, 0], np.zeros(n), chair[:, 1]])
        home[s] = np.median(local, axis=0)
    wish = lambda s, f: qrot(yaw(turn[f]), home[s]) + [chair[f, 0], 0, chair[f, 1]]  # noqa: E731
    spot, face, air = [wish(0, 0), wish(1, 0)], [turn[0], turn[0]], [None, None]
    path, facing = np.zeros((2, n, 3)), np.zeros((2, n))
    last = 1
    STEP, LEAD = 9, 5
    for f in range(n):
        order = (0, 1) if last == 1 else (1, 0)
        for s in order:
            if air[s] is None and air[1 - s] is None:
                ahead = min(n - 1, f + STEP + LEAD)
                far = np.linalg.norm(wish(s, ahead) - spot[s]), abs(turn[ahead] - face[s])
                if far[0] > 0.085 or far[1] > rad(16):
                    air[s] = (f, spot[s].copy(), face[s], wish(s, ahead), turn[ahead])
                    last = s
        for s in (0, 1):
            if air[s]:
                f0, a, ya, b, yb = air[s]
                t = (f - f0) / STEP
                w = smooth(t)
                lift = np.sin(np.pi * np.clip(t, 0, 1)) * (0.02 + 0.16 * np.linalg.norm(b - a))
                path[s, f], facing[s, f] = a + (b - a) * w + [0, min(lift, 0.06), 0], ya + (yb - ya) * w
                if t >= 1:
                    spot[s], face[s], air[s] = b, yb, None
            else:
                path[s, f], facing[s, f] = spot[s], face[s]
    for s, (thigh, calf, foot, toe) in enumerate(LEGS):
        R = Q[:, sk[foot]]
        flat = qmul(yaw(facing[s] - turn), R)
        # Knees keep pointing between where the feet and the seat point.
        pole = qrot(yaw((facing[s] - turn) * 0.5), X[:, sk[calf]] - X[:, sk[thigh]])
        mid = two_bone(sk, Q, X, q, sk[thigh], sk[calf], sk[foot], path[s], pole)
        q[:, sk[foot]] = qmul(qinv(mid), flat)
    return Clip(q, p)


def ease(t, over=0.0):
    """0 to 1 with a little overshoot that settles."""
    t = np.clip(t, 0, 1)
    return smooth(t) + over * np.sin(np.pi * np.clip((t - 0.55) / 0.45, 0, 1)) * (1 - t) * 2


# ------------------------------------------------------------------- intro
seat = np.array([PARKED[0], PARKED[1] - SEAT_BACK])
sit = get('sit_down_chair_left')
# Where he must stand so the sit-down lands on the chair, facing +x.
trial = sit.place(0, 0, np.pi / 2)
stand = seat - [trial.p[-1, 0], trial.p[-1, 2]]
door = np.array([-3.35, 0.0])
walk, stop = get('walk_neutral_01').time(34), get('walk_stop')
# He was captured stopping from a brisker walk: slow those steps to match.
rate = 1 - 0.2 * (1 - smooth((np.arange(len(stop) * 2) - 24) / 16))
at = np.concatenate([[0], np.cumsum(rate)])
at = at[at <= len(stop) - 1]
i = np.minimum(at.astype(int), len(stop) - 2)
stop = Clip(nlerp(stop.q[i], stop.q[i + 1], at - i), stop.p[i] + (stop.p[i + 1] - stop.p[i]) * (at - i)[:, None])
route = towards(door, stand)


def stance(clip):
    """Where both feet are relative to the hips: identifies the step phase."""
    _, X = sk.fk(clip.q, clip.p)
    f = np.concatenate([X[:, sk[n]] - clip.p for n in ('L_Toe0', 'R_Toe0', 'L_Foot', 'R_Foot')], 1)
    return np.concatenate([f, np.gradient(f, axis=0) * 6], 1)


# Walk cycles, then the stopping steps, both measured back from the mark.
phase = int(np.argmin(np.linalg.norm(stance(walk) - stance(stop)[1], axis=1))) - 1
gait = Clip(np.concatenate([walk.q[phase:-1], walk.q[:phase]]), np.concatenate([walk.p[phase:-1], walk.p[:phase] + (walk.p[-1] - walk.p[0]) * [0, 0, 1]]))
stride = walk.p[-1, 2] - walk.p[0, 2]
need = np.linalg.norm(stand - door)
cycles = 4
OVER = 10  # the stopping steps fade in over the same phase of the next stride
steps = Clip(np.concatenate([gait.q] * (cycles + 1)), np.concatenate([gait.p + [0, 0, stride * k] for k in range(cycles + 1)])).cut(0, len(gait) * cycles + OVER)
steps.p -= steps.p[0] * [1, 0, 1]
steps.q[:, 0] = qmul(yaw(np.full(len(steps), -np.mean(heading(walk.q[:, 0])))), steps.q[:, 0])
stop.p -= stop.p[0] * [1, 0, 1]
stop.p += [0, 0, steps.p[-OVER, 2]]
march = join(steps, stop, OVER)
march.p[:, 0] -= march.p[-1, 0]
march.p[:, 2] -= march.p[-1, 2]
first = int(np.argmax(march.p[:, 2] > -need))
march = march.cut(first)
r = yaw(route)
march = Clip(march.q, qrot(r, march.p) + [stand[0], 0, stand[1]])
march.q[:, 0] = qmul(np.broadcast_to(r, march.q[:, 0].shape), march.q[:, 0])

to_visitor = towards(stand, CAMERA)
turn1 = get('turn_right_90').time(54)
turn1 = warp(turn1, (to_visitor - route) + np.pi / 2)
wave = get('wave_01')
talk_all = get('gestic_talk_relaxed_01')
idle0 = get('idle_neutral_01')
talk = join(talk_all.cut(0, 96), idle0.cut(0, 26), 20)
turn2 = get('turn_left_120').time(46)
turn2 = warp(turn2, (np.pi / 2 - to_visitor) - rad(120))
take = chain(march, turn1, wave, talk, turn2, sit)
marks = np.cumsum([0, len(march) - 1, len(turn1) - 1, len(wave) - 1, len(talk) - 1, len(turn2) - 1, len(sit) - 1])
# The few centimetres of error end up in the long walk, where nobody sees them.
miss = np.array([seat[0] - take.p[-1, 0], seat[1] - take.p[-1, 2]])
w = smooth(np.arange(len(take)) / marks[1])[:, None]
take.p[:, [0, 2]] += miss * w
worst = lock_feet(take, marks[5] + 40)
hips = take.p[:, 1]
down = marks[5] + int(np.argmax(hips[marks[5] :] < hips[-1] + 0.03))
print(f'intro: {len(march)} walk frames from x {take.p[0, 0]:.2f}, closing error {np.linalg.norm(miss) * 100:.1f} cm, foot fix up to {worst * 100:.1f} cm, planted-foot slide {slide(take, 0, marks[5]):.3f} m/s')

# Swivel to the desk by way of the visitor's side, rolling in as he turns.
hold, spin, settle = 8, 58, 26
n = hold + spin + settle
t = np.arange(n)
turn = -np.pi * ease((t - hold) / spin, 0.018) + rad(4) * np.sin(np.pi * np.clip(t / 16, 0, 1))
roll = ease((t - hold - 12) / (spin - 6), 0.012)[:, None]
chair_tail = PARKED + (WORK - PARKED) * roll
table = get('sit_table_idle_neutral_01')
chair_idle = get('sit_chair_idle_neutral_01')
mix = smooth((t - hold - 22) / 40)
base = Clip(nlerp(chair_idle.q[:n], table.q[:n], mix), chair_idle.p[:n] + (table.p[:n] - chair_idle.p[:n]) * mix[:, None])
tail = seated(base, chair_tail, turn)
# The seat lift eases in as his weight lands.
lift = smooth((np.arange(len(take)) - down + 14) / 14) * SEAT_LIFT
take.p[:, 1] += lift
intro = Clip(np.concatenate([take.q, tail.q[1:]]), np.concatenate([take.p, tail.p[1:]]))
gap = np.linalg.norm(tail.p[0] - take.p[-1])
chair = np.concatenate([np.tile(PARKED, (len(take), 1)), chair_tail[1:]])
chair_yaw = np.concatenate([np.zeros(len(take)), turn[1:]])
# The chair gives a little when he drops into it.
f = np.arange(len(chair)) - down
kick = np.where(f > 0, -0.022 * (1 - np.exp(-f / 4)) * np.exp(-np.maximum(f - 20, 0) / 30), 0) * (np.arange(len(chair)) < len(take) + 40)
chair[:, 1] += kick
intro.p[:, 2] += kick
events.update(greet=marks[1], wave=marks[2], talk=marks[3], hush=marks[4] - 14, leave=marks[4], sit=down, swivel=len(take) + hold - 6, work=len(intro) - 1)
print(f'seat joint gap {gap * 1000:.1f} mm; intro lasts {len(intro) / FPS:.1f} s', {k: round(v / FPS, 2) for k, v in events.items()})

# -------------------------------------------------------------------- work
turned = lambda m: np.full(m, -np.pi)  # noqa: E731
still = lambda m: np.tile(WORK, (m, 1))  # noqa: E731
pose = lambda c, i: c.q[i]  # noqa: E731


def loop_end(clip, lo, hi):
    e = [np.abs((clip.q[0] * clip.q[i]).sum(-1)).min() for i in range(lo, min(hi, len(clip)))]
    return lo + int(np.argmax(e))


end = loop_end(table, 330, 480)
loop = table.cut(0, end + 1)
fade = smooth((np.arange(end + 1) - (end - 24)) / 24)
loop = Clip(nlerp(loop.q, np.broadcast_to(loop.q[0], loop.q.shape), fade), loop.p + (loop.p[0] - loop.p) * fade[:, None])
work = seated(loop, still(len(loop)), turned(len(loop)))
hair_src = get('sit_table_idle_touch_hair')
hair = seated(hair_src, still(len(hair_src)), turned(len(hair_src)))
think_src = get('sit_table_gestic_thoughtful')
stop_at = loop_end(think_src, 190, 330)
think_src = think_src.cut(0, stop_at + 1)
fade = smooth((np.arange(stop_at + 1) - (stop_at - 26)) / 26)
think_src = Clip(nlerp(think_src.q, np.broadcast_to(table.q[0], think_src.q.shape), fade), think_src.p + (table.p[0] - think_src.p) * fade[:, None])
think = seated(think_src, still(len(think_src)), turned(len(think_src)))

# ------------------------------------------------------------------- break
round_ = 40
stay = 96
back = 52
n = round_ + stay + back
t = np.arange(n)
out_at = np.array([0.8, -0.5])
face = towards(out_at, DESK_CAMERA)
go, ret = ease(t / round_, 0.03), ease((t - round_ - stay) / back, 0.015)
turn = -np.pi + (face + np.pi) * (go - ret)
move = (ease(t / 30) - ease((t - round_ - stay - 14) / 34))[:, None]
chair_b = WORK + (out_at - WORK) * move
mix = np.clip(smooth(t / 34) - smooth((t - round_ - stay - 8) / 38), 0, 1)
base = Clip(nlerp(table.q[:n], chair_idle.q[:n], mix), table.p[:n] + (chair_idle.p[:n] - table.p[:n]) * mix[:, None])
# The waving arm comes from the standing wave.
arm = [i for i, name in enumerate(sk.names) if name.startswith('Bip01_R_') and not any(k in name for k in ('Thigh', 'Calf', 'Foot', 'Toe'))]
moving = {s: np.abs(np.diff(wave.q[:, sk[s + '_UpperArm']], axis=0)).sum() for s in 'LR'}
side = max(moving, key=moving.get)
if side == 'L':
    arm = [i for i, name in enumerate(sk.names) if name.startswith('Bip01_L_') and not any(k in name for k in ('Thigh', 'Calf', 'Foot', 'Toe'))]
start = round_ - 10
span = min(len(wave), n - start)
for j in arm:
    base.q[start : start + span, j] = wave.q[:span, j]
    edge = 10
    a, b = np.arange(edge), np.arange(start + span - edge, start + span)
    base.q[start + a, j] = nlerp(nlerp(table.q[start + a, j], chair_idle.q[start + a, j], mix[start + a]), wave.q[a, j], smooth((a + 1) / (edge + 1)))
    k = np.arange(edge)
    base.q[b, j] = nlerp(wave.q[span - edge + k, j], nlerp(table.q[b, j], chair_idle.q[b, j], mix[b]), smooth((k + 1) / (edge + 1)))
pause = seated(base, chair_b, turn)

clips = dict(
    intro=(intro, chair, chair_yaw),
    work=(work, still(len(work)), turned(len(work))),
    hair=(hair, still(len(hair)), turned(len(hair))),
    think=(think, still(len(think)), turned(len(think))),
    **{'break': (pause, chair_b, turn)},
)
out = dict(fps=FPS)
for name, (clip, pos, ang) in clips.items():
    q = clip.q.copy()
    for i in range(1, len(q)):
        flip = (q[i] * q[i - 1]).sum(-1) < 0
        q[i, flip] *= -1
    jump = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(-1)), 0, 1))).max(0)
    worst = int(jump.argmax())
    print(f'{name:6s} {len(q):4d} frames {len(q) / FPS:5.1f} s   fastest joint {sk.names[worst][6:]} {jump[worst] * FPS:.0f} deg/s   hip step {np.linalg.norm(np.diff(clip.p, axis=0), axis=1).max() * FPS:.2f} m/s')
    out[f'{name}|q'], out[f'{name}|p'] = q, clip.p
    # chair: x, unwrapped yaw / 10 (kept small for quantisation), z
    out[f'{name}|chair'] = np.c_[pos[:, 0], ang / 10, pos[:, 1]]
out['events'] = np.array([f'{k}={v / FPS:.3f}' for k, v in events.items()])
np.savez(OUT, **out)
