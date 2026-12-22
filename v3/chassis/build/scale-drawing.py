"""Emit a true-scale orthographic outline of the robot.

An image generator cannot hold scale: the 04B concepts are appearance studies
and their proportions are approximate by construction. This is the opposite -
plain geometry at one honest scale factor, so a ratio like the 173 mm drive
wheel against the 100 mm caster can be read off the page rather than believed.

IT READS THE MODEL. Every figure about the robot comes from params.py, so
the drawing and the model cannot disagree: the outline with its front and
rear corner radii, the drive wheels on the axle's station, params.AXLE_X,
and the wells deck 1 is cut back to round them, the casters, the column, the
head and the sensors. A drawing whose whole purpose is that a ratio can be
READ rather than believed cannot show a robot the model does not have.

No CAD import, no build. Writes chassis/out/scale-drawing.svg.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

S = 0.33                 # px per mm, the single scale factor for every view
OX, FX, GROUND = 70.0, 300.0, 480.0
PX, PY = 470.0, 60.0     # plan view origin

# The page's own geometry is above. EVERYTHING below is the model's, and the
# only arithmetic done on it here is the two figures params.py stores as a
# span rather than a station.
CORNER_RF, CORNER_RR, SKIRT_T = P.CORNER_RF, P.CORNER_RR, P.SKIRT_T
BASE_XR, BASE_XF, BASE_Y = P.BASE_XR, P.BASE_XF, P.BASE_Y
DECK_Z0, DECK_Z1, SKIRT_Z1 = P.DECK_Z, P.SKIRT_Z0, P.SKIRT_Z1
SKIRT_H = SKIRT_Z1 - DECK_Z1     # the skirt alone, an internal figure
BODY_H = SKIRT_Z1 - DECK_Z0      # deck edge + skirt: all that is visible from outside
WELL_X, WELL_Y = P.WELL_X, P.WELL_Y
TYRE_D, TYRE_W, TRACK = P.TYRE_D, P.TYRE_W, P.TRACK
AXLE_X, AXLE_Z = P.AXLE_X, TYRE_D / 2
CAST_D, CAST_W, TRAIL = P.CASTER_D, P.CASTER_W, P.CASTER_TRAIL
CAST_BOSS_R, CAST_SWING = P.CASTER_BOSS_R, P.CASTER_SWING
CASTER_PAIRS = P.CASTER_PAIRS
COL_SIDE, COL_Z0 = P.COL_SIDE, P.COL_Z0
COL_Z1 = P.HEAD_Z - P.COL_TOP_GAP
HEAD_L, HEAD_W, HEAD_H, HEAD_Z = P.HEAD_L, P.HEAD_W, P.HEAD_H, P.HEAD_Z
# the A1M8 from its pod's rear end to its head's front, from the side
LIDAR_XR, LIDAR_XF = P.LIDAR_X + P.LIDAR_POD_X, P.LIDAR_X + P.LIDAR_HEAD_R
LIDAR_Z0, LIDAR_Z1 = P.LIDAR_Z0, P.LIDAR_Z1
D435_L, D435_H, D435_Z = P.D435_L, P.D435_H, P.DEPTH_CAM_Z
BUMP_X0, BUMP_X1, BUMP_Z0 = P.BUMP_X0, P.BUMP_X1, P.BUMP_Z0


def sx(x):
    return OX + (x - BASE_XR) * S


def fx(y):
    return FX + (y + BASE_Y) * S


def sz(z):
    return GROUND - z * S


def rect(x0, x1, z0, z1, cls, proj=sx):
    """One rectangle, corners sorted.

    A view can be mirrored: the front view draws the right-hand side with
    sy = -1, which hands x1 below x0. SVG treats a negative width as an ERROR
    and draws nothing, so the right caster and the right tyre were simply
    absent from this page - on a drawing whose whole purpose is that a ratio
    can be read off it. Found 2026-09-18.
    """
    a, b = sorted((proj(x0), proj(x1)))
    c, d = sorted((sz(z0), sz(z1)))
    return ('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" class="%s"/>'
            % (a, c, b - a, d - c, cls))


def circle(x, z, r, cls, proj=sx):
    return ('<circle cx="%.2f" cy="%.2f" r="%.2f" class="%s"/>'
            % (proj(x), sz(z), r * S, cls))


def px(x):
    return PX + (x - BASE_XR) * S


def py(y):
    return PY + (BASE_Y - y) * S


def plan_rect(x0, x1, y0, y1, cls, clip=None):
    """The plan view's rectangle, corners sorted for the same reason, and
    clipped to the path `clip` names, if any."""
    a, b = sorted((px(x0), px(x1)))
    c, d = sorted((py(y0), py(y1)))
    return ('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" class="%s"%s/>'
            % (a, c, b - a, d - c, cls,
               ' clip-path="url(#%s)"' % clip if clip else ""))


def outline_path():
    """The base outline in plan as SVG path data: each corner's quarter arc,
    counter-clockwise from the front left, and the flat face from the one
    before. An SVG rect takes one corner radius, and the front and rear
    corners differ."""
    d = []
    for k, (cx, cy, r) in enumerate(P.corners()):
        a0, a1 = math.radians(90 * k), math.radians(90 * (k + 1))
        d.append("%s%.2f,%.2f A%.2f,%.2f 0 0 0 %.2f,%.2f"
                 % ("L" if k else "M", px(cx + r * math.cos(a0)),
                    py(cy + r * math.sin(a0)), r * S, r * S,
                    px(cx + r * math.cos(a1)), py(cy + r * math.sin(a1))))
    return " ".join(d) + " Z"


def plan_outline(cls):
    """The base outline in plan."""
    return '<path d="%s" class="%s"/>' % (outline_path(), cls)


def main():
    p = []
    # ------------------------------------------------------------ side view
    p.append(rect(BASE_XR, BASE_XF, DECK_Z1, SKIRT_Z1, "skirt"))
    p.append(rect(BASE_XR, BASE_XF, DECK_Z0, DECK_Z1, "deck"))
    p.append(rect(BUMP_X0, BUMP_X1, BUMP_Z0, DECK_Z0, "part"))
    p.append(rect(LIDAR_XR, LIDAR_XF, LIDAR_Z0, LIDAR_Z1,
                  "part"))
    p.append(rect(-COL_SIDE / 2, COL_SIDE / 2, COL_Z0, COL_Z1, "part"))
    p.append(rect(P.D435_X0, P.D435_X0 + D435_L, D435_Z - D435_H / 2,
                  D435_Z + D435_H / 2, "part"))
    p.append(rect(-HEAD_L / 2, HEAD_L / 2, HEAD_Z - HEAD_H / 2,
                  HEAD_Z + HEAD_H / 2, "part"))
    # Casters trail behind their pivots while the robot drives forward.
    for _name, cx, _cy in CASTER_PAIRS:
        p.append(circle(cx - TRAIL, CAST_D / 2, CAST_D / 2, "caster"))
    p.append(circle(AXLE_X, AXLE_Z, TYRE_D / 2, "tyre"))

    # ----------------------------------------------------------- front view
    p.append(rect(-BASE_Y, BASE_Y, DECK_Z1, SKIRT_Z1, "skirt", fx))
    p.append(rect(-BASE_Y, BASE_Y, DECK_Z0, DECK_Z1, "deck", fx))
    for sy in (1, -1):
        for _name, _cx, cy in CASTER_PAIRS:
            p.append(rect(sy * (cy - CAST_W / 2), sy * (cy + CAST_W / 2),
                          0.0, CAST_D, "caster", fx))
        p.append(rect(sy * (TRACK / 2 - TYRE_W / 2),
                      sy * (TRACK / 2 + TYRE_W / 2), 0.0, TYRE_D, "tyre", fx))
    p.append(rect(-COL_SIDE / 2, COL_SIDE / 2, COL_Z0, COL_Z1, "part", fx))
    p.append(rect(-HEAD_W / 2, HEAD_W / 2, HEAD_Z - HEAD_H / 2,
                  HEAD_Z + HEAD_H / 2, "part", fx))

    # ------------------------------------------------------------ plan view
    # The one view that shows where the casters mount: each stem's boss inside
    # the rounded deck outline, and the circle its wheel sweeps as it swivels.
    # Each well is open to the side, so it is clipped to the outline, whose
    # rear corners it reaches into.
    p.append('<clipPath id="deck"><path d="%s"/></clipPath>' % outline_path())
    p.append(plan_outline("deck"))
    for sy in (1, -1):
        p.append(plan_rect(AXLE_X - WELL_X, AXLE_X + WELL_X, sy * WELL_Y,
                           sy * BASE_Y, "well", "deck"))
        p.append(plan_rect(AXLE_X - TYRE_D / 2, AXLE_X + TYRE_D / 2,
                           sy * (TRACK / 2 - TYRE_W / 2),
                           sy * (TRACK / 2 + TYRE_W / 2), "tyre"))
        for _name, cx, cy in CASTER_PAIRS:
            p.append('<circle cx="%.2f" cy="%.2f" r="%.2f" class="swing"/>'
                     % (px(cx), py(sy * cy), CAST_SWING * S))
            p.append('<circle cx="%.2f" cy="%.2f" r="%.2f" class="plate"/>'
                     % (px(cx), py(sy * cy), CAST_BOSS_R * S))
            p.append('<circle cx="%.2f" cy="%.2f" r="3" class="pivot"/>'
                     % (px(cx), py(sy * cy)))
    p.append(plan_rect(-COL_SIDE / 2, COL_SIDE / 2, -COL_SIDE / 2,
                       COL_SIDE / 2, "part"))

    body = "\n".join(p)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="680" height="530"
 viewBox="0 0 680 530" font-family="sans-serif">
<style>
.skirt{{fill:#B8C0A8;stroke:#5A6152;stroke-width:0.6}}
.deck{{fill:#EFE9DC;stroke:#5A6152;stroke-width:0.6}}
.part{{fill:#EFE9DC;stroke:#5A6152;stroke-width:0.6}}
.tyre{{fill:#3A3A3A;stroke:#1E1E1E;stroke-width:0.6}}
.caster{{fill:#9A9A9A;stroke:#4A4A4A;stroke-width:0.6}}
.well{{fill:#FFFFFF;stroke:#5A6152;stroke-width:0.5;stroke-dasharray:3 2}}
.plate{{fill:none;stroke:#C1553A;stroke-width:1}}
.swing{{fill:none;stroke:#9A9A9A;stroke-width:0.5;stroke-dasharray:2 2}}
.pivot{{fill:#C1553A}}
.g{{stroke:#5A6152;stroke-width:0.8}}
.t{{font-size:11px;fill:#3A3A3A}}
.th{{font-size:12px;fill:#1E1E1E}}
</style>
{body}
<line x1="{OX - 10:.1f}" y1="{GROUND:.1f}" x2="{sx(BASE_XF) + 12:.1f}"
 y2="{GROUND:.1f}" class="g"/>
<line x1="{FX - 10:.1f}" y1="{GROUND:.1f}" x2="{fx(BASE_Y) + 12:.1f}"
 y2="{GROUND:.1f}" class="g"/>
<text class="th" x="{OX:.1f}" y="{GROUND + 18:.1f}">side, X forward &#8594;</text>
<text class="th" x="{FX:.1f}" y="{GROUND + 18:.1f}">front</text>
<text class="th" x="{PX:.0f}" y="{PY - 10:.0f}">plan</text>
<text class="t" x="{PX:.0f}" y="250">red = &#216;{2 * CAST_BOSS_R:.0f} caster stem boss</text>
<text class="t" x="{PX:.0f}" y="268">dashed = wheel swing, r {CAST_SWING:.0f}</text>
<text class="t" x="490" y="300">true scale, {S} px per mm</text>
<text class="t" x="490" y="318">drive &#216;{TYRE_D:.0f} / caster &#216;{CAST_D:.0f}</text>
<text class="th" x="490" y="336">wheels {TYRE_D / CAST_D:.2f} : 1</text>
<text class="t" x="490" y="358">body block Z{DECK_Z0:.0f}&#8211;{SKIRT_Z1:.0f} = {BODY_H:.0f} tall,</text>
<text class="t" x="490" y="376">all a side view can see of it</text>
<text class="th" x="490" y="398">wheel width / body {TYRE_D / BODY_H:.2f} : 1</text>
<text class="t" x="490" y="418">the wheel&#8217;s top {100 * (TYRE_D - DECK_Z0) / TYRE_D:.0f}% is hidden, so</text>
<text class="th" x="490" y="436">its visible height reads {DECK_Z0 / BODY_H:.2f} : 1</text>
<text class="t" x="490" y="458">casters trail {TRAIL:.0f} mm, {CAST_W:.0f} wide</text>
<line x1="490" y1="480" x2="{490 + 100 * S:.1f}" y2="480" class="g"/>
<line x1="490" y1="476" x2="490" y2="484" class="g"/>
<line x1="{490 + 100 * S:.1f}" y1="476" x2="{490 + 100 * S:.1f}" y2="484"
 class="g"/>
<text class="t" x="{490 + 100 * S + 6:.1f}" y="484">100 mm</text>
</svg>
'''
    out = os.path.join(paths.OUT, "scale-drawing.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote %s" % out)
    print("  drive wheel %.0f mm, caster %.0f mm, ratio %.2f : 1"
          % (TYRE_D, CAST_D, TYRE_D / CAST_D))
    print("  at %.2f px/mm that is %.1f px against %.1f px"
          % (S, TYRE_D * S, CAST_D * S))
    print("  body block Z%.0f-%.0f is %.0f mm, all a side view sees"
          % (DECK_Z0, SKIRT_Z1, BODY_H))
    print("  measure the wheel by its WIDTH: its top %.0f%% is behind the body"
          % (100 * (TYRE_D - DECK_Z0) / TYRE_D))
    print("    wheel width / body block  %.2f : 1" % (TYRE_D / BODY_H))
    print("    visible wheel height      %.2f : 1" % (DECK_Z0 / BODY_H))
    print("  robot height %.0f mm, base %.0f x %.0f"
          % (HEAD_Z + HEAD_H / 2, BASE_XF - BASE_XR, 2 * BASE_Y))


if __name__ == "__main__":
    main()
