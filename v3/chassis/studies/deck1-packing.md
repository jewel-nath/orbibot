# Deck 1 packing, and where the CG actually lands

Computed layout study. Reproduce with
`python chassis/studies/deck1-packing.py` (standard library only; it imports
no CAD and reuses the deck outline from
[battery packing](battery-packing.md) rather than restating it).

## The CG leads the drive axle by 143.3 mm

This study reads the CG from `params.CG_X_MM`, its X from the mast's axis,
rather than typing a copy, and the support's edges from the drive tyres'
contacts, `params.DRIVE_CONTACTS`, and the caster pivots, `params.CASTERS`,
less the casters' trail over every heading. On v3 the drive axle stands at
X −180, behind the mast, and the two casters are in front
([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)),
so the CG, at X −36.7, leads the axle by 143.3 mm.

That lead is the rear margin, 143.30 mm, and a backward tip of 30.05°.
Forward CG adds to the rear margin and takes from the front, and the front
is at 211.70 mm against the rear's 143.30, so the rear binds until the CG
reaches the balance point below.

## The layout

| Item | X | Y | Z | kg | To skirt |
|---|---|---|---|---:|---:|
| Battery pack, 8S | −218…−78 | ±66.25 | 136…205 | 2.82 | 78.8 mm |
| Column base plug | ±60 | ±60 | 136…146 | 0.64 | 172.0 mm |
| Mast shroud | ±34 | ±34 | 146…250 | 0.08 | 212.0 mm |
| Mini PC, SER5 Pro, on its tray | 106…230 | −166.5…−56.5 | 157…200 | 0.455 | 55.3 mm |
| Control shelf, above the PC | 106…230 | −166.5…−56.5 | 204…240 | 0.77 | 55.3 mm |
| Power block, on its tray | 105…228 | 95…200 | 160…230 | 0.90 | 23.4 mm |
| Driver ZLAC8015D, across in front of the column | 67…98 | ±75 | 136…246 | 0.40 | 157.0 mm |
| LiDAR pedestal | 189…280 | ±51 | 136…250 | 0.11 | 71.9 mm |

**Zero clashes across 12 bodies** — the eight above plus the two ToF sensors
and two cliff sensors in the model, each held as a fixed obstacle, with a
yawed ToF's box and a cliff body turned to its block's aim each reduced to
its axis-aligned bound. No item on the deck
overhangs it or stands above the skirt: the tallest items, the mast shroud and the
LiDAR pedestal, stop at the Z 250 skirt line, and the LiDAR scan plane is
at 296.

Each skirt panel turns a 14 mm flange inboard at its foot, Z 136…139, so
anything sitting on the deck meets the flange before it meets the wall.
Items starting above Z 139 only meet the wall, and since the PC and the
power block stand on trays over the front casters' stem nuts
([hold-downs](hold-downs.md)), they, like the control shelf, are among them.
The power block is the tightest, at 23.4 mm. Inside a wheel well the figure
is the gap to the deck's edge rather than to the skirt; the pack, the only
item over the wells, keeps 78.8 mm from them.

⚠️ **The driver's terminals are the tallest thing under deck 2.** The
driver stands on its back across the robot, between the column base plug's
flange and the mini PC and the power block, each end facing its own motor
([ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)).
[The vendor STEP](../parts/vendor/README.md) shows four terminals
standing 13.30 mm off its top face, so the part needs 110.30 mm of the 114
from the deck's top to deck 2's underside, where the body alone would
suggest 97. It clears deck 2 by 3.70 mm, before any cable bend radius. `params.DRV_*` owns the
envelope, and `build-layout-v3.py` carries the terminals as a separate
zero-mass body so the reservation is real geometry without moving the
driver itself.

🔴 **The power block is a reserved footprint, not a set of selected parts.**
No BMS, balancer, contactor, fuses, precharge or DC-DC converter has been
given mass or space beyond the 0.90 kg assumed here. It owns the BMS and
balancer; the battery pack figure does not also carry them.

The control shelf's 0.77 kg is itemised, with only the first line recorded:

| | kg |
|---|---:|
| Beelink SER5 Pro (recorded, components.md) | 0.455 |
| USB3 powered hub | 0.20 |
| ESP32-S3 + carrier | 0.05 |
| IMU module | 0.01 |
| USB-CAN adapter | 0.06 |
| Brackets and mounting plate | 0.20 |
| Internal cabling | 0.25 |
| **Total** | **1.225** |

The mini PC row above carries the PC alone (0.455 kg); the rest of that
total sits on the shelf above it rather than inventing new deck area. The
brackets and plate are drawn now: the PC's tray, spacers and frame and the
shelf plate, which the mass budget carries as drawn in place of that line.

## Result

| | Mass | CG Z | CG X | Worst margin | Tip |
|---|---:|---:|---:|---:|---:|
| Today | 28.65 kg | 247.7 | −36.7 | 143.30 mm | 30.05° |

Rear / front / side margins: 143.30 / 211.70 / 190.00 mm. The rear is the
binding one, and its worst heading is a straight backward tip over the drive
axle.

## The balance point, and why it is not adopted

Rear and front margins move in opposite directions with CG X, so they meet
at X −2.5, where both are 177.5 mm, inside the half-track's 190. The support
is not a rectangle, though: there the worst heading is no longer straight
back, and the worst margin over every heading is 160.95 mm and 33.01°,
against this layout's 30.05°.

It is not adopted. Moving the CG further from the drive axle also moves
load off the drive tyres, and the drive wheels are the only contacts that
can produce force. On v3 their share is set by the layout: two drive tyres
and two casters, mirrored, so it follows from where the CG stands between
the axle and the casters' contacts. Pull force on real carpet is on the
physical-test list.

At X −36.7 the CG is nearer the drive axle than the balance point, which
keeps more load on the tyres, and it lands there by packaging rather than by
chasing a tip angle.

⚠️ How much load sits on the drive tyres decides how hard the robot can
push. With the drive axle as the support's rear edge, pushing harder moves
load off the casters onto the drive tyres, so their grip grows with the
demand and they hold to the tip; the acceleration cap, not traction, keeps
a hard start from tipping the robot. See
[caster stability](caster-stability.md).

## Where the pack stands

[ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)
keeps the pack at its station on deck 1's tapped rows; this section moves
nothing and says what the deck allows. It slides the pack as the model draws
it ([hold-downs](hold-downs.md)): the cells, and the tray round them, 147 mm
long, its lips 3.5 mm past each end of the cells. Real cells' terminals and
busbars add **e** at each end, **ASSUMED** at 5–8 mm from
[battery packing](battery-packing.md), and the tray grows with them; at
e = 0 it is the bare cells the tray is drawn round. A station counts where the
tray and the cells stay on deck 1, inside the foot flange and clear of the
wells, and clash with no other item, their Y and Z kept. The cells, the tray,
its bars, pads, posts and screws move together, 2.844 kg in the model, so the
CG moves 9.93 mm per 100 mm the pack moves, and each millimetre of lead takes
10.1 mm of travel.

At 28.65 kg the CG must lead the drive axle by the most of the leads
[caster stability](caster-stability.md) computes: ADR-0031's nose rule,
m g d ≥ 2 × I_peak × Kt × 1.1
([ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)),
in each named pose at its worse caster trail, and the acceleration cap's rule
from the [chassis plan](../design-plan.md).

| | |
|---|---|
| the CG's lead over the drive axle, X −180 | 143.3 mm, at CG X −36.7 |
| the nose rule on the level | 128.2 mm |
| the nose rule with the casters on the 20 mm protector's top | 137.5 mm |
| the nose rule with the tyres on the protector's top | 120.9 mm |
| the nose rule with a tyre and the opposite caster on its top, crossing it obliquely | 137.1 mm |
| the nose rule facing up the 1:12 ramp | **142.1 mm, the binding one: 1.2 mm to spare** |
| the 2.71 m/s² acceleration cap | 141.5 mm |

Where the cells' rear face can stand:

| terminals and busbars, e an end | the cells' rear face | lead |
|---|---|---|
| none | X −258.5 … −203.5 | 139.3 … 144.7 mm |
| 5 mm | X −253.5 … −208.5 | 139.8 … 144.2 mm |
| 8 mm | X −250.5 … −211.5 | 140.1 … 143.9 mm |

Behind, the tray's lip meets the foot flange; ahead, the column base plug's
flange. Each millimetre of e takes a millimetre off either end. The bare
cells alone, without the lips, would stand from X −262.4, where the rear ToF's
body stops them, to −200.0.

### The terminal post

The pack's main terminal post, with the MRBF fuse
`decisions.PACK_FUSE_AT_POST` puts on it, stands at one end, and the main
lead and the nine balance leads of an 8S pack leave there too; e covers
busbars only. From today's station, X −218, the busbars leave this much room
past each end:

| e | behind | ahead, to the plug's flange |
|---|---:|---:|
| none | 40.5 mm | 14.5 mm |
| 5 mm | 35.5 mm | 9.5 mm |
| 8 mm | 32.5 mm | 6.5 mm |

**So the post goes at the rear end.** It takes **25–40 mm** more there,
**ASSUMED**: a stud, a terminal fuse and a lug at the low end, the main lead
bent away at the high. No post, fuse or lead is selected or filed, so no
document narrows it, and it is taken over the tray's and the cells' whole
height, since where the post stands on the end is not designed.

### The stations

Deck 1 is tapped for the bars' posts in eight rows a side, X −193 to −123
10 mm apart, and the bars stand on them at five stations of the cells' rear
face. Whether each fits at e = 0 / 5 / 8 mm:

| the cells' rear face | lead | against the binding lead | no post | post 25 mm | post 40 mm |
|---|---:|---:|---|---|---|
| X −248 | 140.3 mm | −1.8 mm | yes / yes / yes | no / no / no | no / no / no |
| X −238 | 141.3 mm | −0.8 mm | yes / yes / yes | no / no / no | no / no / no |
| X −228 | 142.3 mm | +0.2 mm | yes / yes / yes | yes / yes / no | no / no / no |
| X −218, today's | 143.3 mm | +1.2 mm | yes / yes / yes | **yes / yes / yes** | yes / no / no |
| X −208 | 144.3 mm | +2.2 mm | yes / no / no | yes / no / no | yes / no / no |

With a 25 mm post, X −218 keeps 15.5, 10.5 and 7.5 mm behind it at
e = 0, 5 and 8. With a 40 mm post it keeps 0.5 mm with bare cells only: at
e = 5 the pack fits only from X −213.5 to −208.5, which holds no row's
station, and at e = 8 nowhere on deck 1.

⚠️ **The rows cannot add lead to a real pack.** The binding lead holds with
the cells' rear face at X −230.2 or forward of it, so today's station, the
one ahead of it and the one behind it meet it. With real busbars of 5–8 mm
the one ahead is outside the room, and the one behind, X −228, keeps 0.2 mm
of lead to spare and takes a 25 mm post only at e = 0 and 5. A real pack
keeps its 1.2 mm at X −218 if its post takes no more than about 25 mm;
every row behind it gives lead away, and every row behind X −228 more than
the rule spares.
ADR-0033 keeps the pack at X −218; its rows move it back, giving lead away,
if the built CG leads by more than the rule needs, and the peak current set
from the weighed CG makes up a shortfall
([caster stability](caster-stability.md)).

## Not settled here

- `drive-check.py` sizes the drive on `params.ROBOT_KG` — the packed robot
  itself, plus the brief's arm allowance — see
  [drive-check.md](drive-check.md).
- Power-block and control-shelf contents as selected parts, with real masses
  and footprints. Six of the seven lines in the itemised table are assumed;
  only the PC is recorded.
- Connector bends, service access and cable routing. What holds each item
  down is [hold-downs.md](hold-downs.md)'s.
- Thermal: the mini PC sits inside the skirt, under the lid, instead of a
  louvred tower. [skirt-thermal.md](skirt-thermal.md) computes that
  compartment with the PC's 65 W inside it; this study does not address
  airflow.

Nothing above is measured or built.
