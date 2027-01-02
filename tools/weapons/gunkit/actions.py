"""Ready-made animation clips. Every gun calls the ones that fit and adds its own reload."""


def common(g, raise_len=0.55, lower_len=0.32, weight=1.0, inspect_len=4.6):
    """raise, lower, idle, empty and inspect; weight > 1 makes the gun lazier."""
    w = weight
    c = g.clip("raise", raise_len)
    c.body(0.0, (0.03, -0.07, -0.30), (-34, 24, 10)).body(raise_len * 0.52, (0.004, 0.004, 0.010 * w), (3.2 * w, -3, -1.0))
    c.body(raise_len * 0.78, (0, 0, -0.003 * w), (-0.9 * w, 0.8, 0)).body(raise_len)
    c.cue(0.02, "raise")
    c = g.clip("lower", lower_len)
    c.body(0.0).body(lower_len, (0.03, -0.05, -0.30), (-30, 20, 8))
    c = g.clip("idle", 1.0, loop=True)
    c.body(0.0).body(1.0)
    c = g.clip("empty", 0.24)
    c.squeeze(0.0, 0.0).squeeze(0.05, 1.0).squeeze(0.16, 0.0)
    if "Trigger" in g.parts:
        c.part("Trigger", 0.0).part("Trigger", 0.05, rot=(-13, 0, 0), ease="in").part("Trigger", 0.18)
    c.kick(0.05, (0, 0, -0.0012), (0.25, 0, 0), 12, 20).cue(0.045, "empty")
    L = inspect_len
    c = g.clip("inspect", L)
    c.body(0.0).body(L * 0.16, (-0.07, 0.03, 0.045), (14, -30, 52)).body(L * 0.40, (-0.075, 0.03, 0.050), (17, -36, 57))
    c.body(L * 0.58, (-0.06, 0.02, 0.060), (16, 46, -20)).body(L * 0.80, (-0.062, 0.02, 0.062), (18, 52, -24)).body(L)


def fire(g, length=0.22, parts=None, back=0.0, back_t=0.045, home_t=0.13, rot=(0, 0, 0)):
    """Trigger pull; parts (slide, bolt) run back and return for self-loading guns."""
    c = g.clip("fire", length)
    c.squeeze(0.0, 1.0).squeeze(0.10, 1.0).squeeze(0.20, 0.0)
    if "Trigger" in g.parts:
        c.part("Trigger", 0.0, rot=(-13, 0, 0)).part("Trigger", 0.10, rot=(-13, 0, 0)).part("Trigger", 0.19)
    if parts:
        c.part(parts, 0.0).part(parts, back_t, (0, -back, 0), rot, "out").part(parts, home_t, ease="slam")
        c.kick(home_t, (0, 0.0015, 0), (-0.35, 0, 0), 11, 18)
        c.cue(back_t, "eject")
    return c


def bolt_cycle(g, c, t0=0.0, lift=-78.0, travel=0.088, bolt="Bolt", follow=("Shroud",), speed=1.0, hold="knob", pause=0.0, eject=True):
    """Lift, pull, push, turn down. Returns (time when the bolt is open, time when it is locked again)."""
    k = 1.0 / speed
    t = [t0 + x * k for x in (0.15, 0.245, 0.375)]
    t += [t0 + (x + pause) * k for x in (0.43, 0.565, 0.655)]
    c.hand("R", t0, "grip").hand("R", t[0], hold, arc=(0.022, -0.012, 0.004))
    c.part(bolt, t0).part(bolt, t[0]).part(bolt, t[1], rot=(0, lift, 0), ease="io")
    c.part(bolt, t[2], (0, -travel, 0), (0, lift, 0), "slam").part(bolt, t[3], (0, -travel, 0), (0, lift, 0))
    c.part(bolt, t[4], (0, 0, 0), (0, lift, 0), "slam").part(bolt, t[5], ease="io")
    for f in follow:
        c.part(f, t[1]).part(f, t[2], (0, -travel, 0), ease="slam").part(f, t[3], (0, -travel, 0)).part(f, t[4], ease="slam")
    if "TopRound" in g.parts:
        c.show("TopRound", t0, False)
    c.cue(t[1] - 0.05 * k, "action")
    if eject:
        c.cue(t[2], "eject")
    c.kick(t[2], (0, -0.004, 0), (0.9, 0.5, 0), 8, 12).kick(t[4], (0, 0.004, 0), (-0.8, 0, 0), 8, 12)
    return t[3], t[5]


def bolt_action(g, length=1.0, **kw):
    """The 'action' clip of a turn-bolt rifle."""
    c = g.clip("action", length)
    opened, shut = bolt_cycle(g, c, **kw)
    c.hand("R", min(shut + 0.20, length - 0.02), "grip", arc=(0.018, 0, 0.004))
    c.body(0.0).body(0.20, (0.002, 0.004, -0.004), (1.0, 4.0, 0.8)).body(opened, (-0.004, -0.010, -0.006), (2.8, 7.0, 1.6))
    c.body(shut - 0.02, (0.000, 0.004, -0.007), (0.2, 4.5, 0.6)).body(shut + 0.12, (0, 0, 0.001), (-0.3, -0.8, 0)).body(length)
    return c


def swap_magazine(c, grab, out, low, back, near, seat, free, away, hold="mag", rest="forend", part="Mag", rock=(0, 0, 0), slip=(0, 0, -0.012), arc=(-0.030, -0.010, -0.030),
                  via=((-0.085, 0.010, -0.062), (-8, 24, -14))):
    """The left hand takes the magazine out, drops it below the picture and brings the next one.

    Times: grab (hand arrives), out (magazine is free), low (out of sight), back (the new one starts), near (at the well), seat (snaps in),
    free (hand is back at rest). away = (position, rotation) of the magazine out of sight; rock / slip = tilt and offset just outside the well;
    via = where the full one is shown to the player, left of the gun.
    """
    c.hand("L", 0.0, rest).hand("L", grab, hold, arc=arc).hand("L", seat + 0.02, hold).hand("L", free, rest, arc=(arc[0], 0.0, arc[2] * 0.8))
    c.part(part, 0.0).part(part, grab + 0.03).part(part, out, slip, rock, "io").part(part, low, *away, ease="in").part(part, back, *away)
    c.part(part, back + (near - back) * 0.55, *via, ease="out")
    c.part(part, near, tuple(1.35 * v for v in slip), rock, "io").part(part, near + (seat - near) * 0.45, tuple(0.9 * v for v in slip), rock).part(part, seat, ease="slam")
    c.cue(seat - 0.02, "insert").kick(grab + 0.04, (0, 0.001, -0.002), (-0.6, 0.5, 0), 10, 14).kick(seat, (0, 0, 0.004), (1.1, -0.5, 0), 9, 12)
    return c
