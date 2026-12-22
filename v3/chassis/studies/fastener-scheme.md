# Every joint in the model, what holds it, and what its fasteners weigh

`python chassis/studies/fastener-scheme.py`

`build-layout-v3.py` records every joint the model makes and writes the
records into `print-geometry.json`: the parts each one passes, its
fastener's size, count and kind, how deep it threads, the assembly step and
the study that checks it. This study reads them. It types no joint of its
own, so the count is the model's. The build also writes what holds each
part, so a part that no joint holds is listed here as open.

## The model's joints: 27, with 161 fasteners, 25 of them checked by a study

Each record names the study that checks it, and 25 of the 27 are checked
now. The deck bolts and the lid bolts name v3's base and skirt FEAs,
`fea-base-v3` and `fea-skirt-v3`, the chassis plan's step v3.9, which are not
written yet; v2's FEAs never saw the T-spine's cross-bar or v3's lid. A
frozen layout's script, or one not written, is named but not counted.

| joint | what it joins | n | size | kind | g | checked by |
|---|---|---:|---|---|---:|---|
| MastBolt | the base plug, deck 1 and the spine, to nuts | 4 | M6 | nut | 63 | [mast-foot-fixing](mast-foot-fixing.md) |
| DeckBolt | deck 1, the spine and a tie bracket, to nuts | 4 | M6 | nut | 59 | `fea-base-v3`, pending |
| StemBolt | deck 1 and the T-spine's stem, to nuts | 4 | M6 | nut | 54 | [spine-loads](spine-loads.md) |
| RearGuardScrew | each rear guard up under deck 1, countersunk from the deck's top into heat-set inserts | 8 | M3 | tapped | 6 | [shell-fixing](shell-fixing.md) |
| SkirtBolt | each skirt panel's foot into deck 1's thread | 22 | M4 | tapped | 66 | [skirt-fixing](skirt-fixing.md) |
| LidBolt | each lid plate to the skirt's seat, to held nuts | 33 | M4 | captive | 168 | `fea-skirt-v3`, pending |
| LidarBolt | the LiDAR's adapter through `BaseLid_F` into the pedestal, to held nuts | 4 | M4 | captive | 20 | [lidar-mount](lidar-mount.md) |
| PedestalBolt | the LiDAR's pedestal into deck 1's thread | 2 | M4 | tapped | 6 | [lidar-mount](lidar-mount.md) |
| LidarScrew | the LiDAR up into its own legs | 4 | M2.5 | tapped | the LiDAR's own | [lidar-mount](lidar-mount.md) |
| TieBolt | each tie bracket's leg to its dropout, to nuts | 4 | M6 | nut | 50 | [caster-dropout-fixing](caster-dropout-fixing.md) |
| PlugCrossBolt | the column onto the base plug's spigot | 16 | M6 | tapped | 102 | [mast-foot-fixing](mast-foot-fixing.md) |
| ForkCrossBolt | the column onto the top plug's spigot | 8 | M4 | tapped | 13 | [yoke-fork](yoke-fork.md) |
| D435Bolt | the D435's bracket through the cover into the top plug | 2 | M4 | tapped | 4 | [d435-bracket](d435-bracket.md) |
| D435Pivot | the camera's tongue on its pivots, which lock it | 2 | M4 | tapped | 5 | [d435-bracket](d435-bracket.md) |
| D435Screw | the camera on its tongue, by its tripod thread | 1 | 1/4-20 | tapped | 8 | [d435-bracket](d435-bracket.md) |
| CoverScrew | each mast-cover segment through the channel into a rivnut | 6 | M3 | tapped | 10 | [shell-fixing](shell-fixing.md) |
| ForkBolt | the fork's plate into the top plug's flange | 4 | M4 | tapped | 14 | [yoke-fork](yoke-fork.md) |
| Axle | each motor's shaft in its dropout's slot | 2 | M16 | axle | the motor's own | [caster-dropout-fixing](caster-dropout-fixing.md) |
| CasterStem | each front caster up through deck 1 | 2 | M12 | stem | the caster's own | [caster-dropout-fixing](caster-dropout-fixing.md) |
| DriverFootBolt | the driver's upright into deck 1's thread | 2 | M4 | tapped | 6 | [hold-downs](hold-downs.md) |
| DriverBolt | the driver's flange into its upright | 3 | M4 | tapped | 7 | [hold-downs](hold-downs.md) |
| PackBolt | the pack's bars through their posts into deck 1 | 4 | M4 | tapped | 38 | [hold-downs](hold-downs.md) |
| PowerTrayBolt | the power block's tray into deck 1, countersunk | 4 | M4 | tapped | 13 | [hold-downs](hold-downs.md) |
| ShelfBolt | the shelf plate and the PC's tray into deck 1 | 4 | M4 | tapped | 36 | [hold-downs](hold-downs.md) |
| CliffBolt | each front cliff sensor's block up through 6061 sleeves into deck 1's thread | 4 | M4 | tapped | 14 | [hold-downs](hold-downs.md) |
| ShroudBolt | the mast shroud's feet into the base plug's flange | 4 | M4 | tapped | 12 | [deck2-fixing](deck2-fixing.md) |
| Deck2Screw | deck 2 down into inserts in the shroud's top | 4 | M3 | tapped | 4 | [deck2-fixing](deck2-fixing.md) |

**25 joints are drawn, with 155 fasteners.** The two that are not are a
product's own: the caster's stem, pending the seller's drawing, and the
LiDAR's own screws. The motors' axle nuts are drawn, because their room
matters, and are in the motor's mass. So the model weighs **153**. Each drawn
fastener, head, washer and nut at the length it is drawn, meets no part its
joint does not name ([build layout](../build/build-layout-v3.md)).

Drawing the column's cross bolts settled their lengths:

- **The base plug's are M6 × 12.** They fill 9.8 mm of a thread tapped
  10 mm deep in the 12 mm drill. No stocked length fills 9 exactly, and a
  12 in a 9 mm thread would jam in its runout.
- **The top plug's are M4 × 8 button heads.** They fill 5.8 mm of the 6 mm
  thread, with the tip 1.5 mm short of the 7.3 mm drill. An M4 × 10 would
  bottom in the drill before it clamped.

Drawing the rear guards
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md))
added a joint in ADR-0015's locating class:

- **Eight M3 brass heat-set inserts**, four in each guard's blocks, 5.7 mm
  long, set before the guard slides in under deck 1.
- **Eight M3 × 12 countersunk screws**, flush in deck 1's top, down through
  the deck into them. It is the shortest stocked length that fills one and a
  half diameters of the insert's thread, and it fills all 5.7 mm of it, its
  tip short of the pocket's floor
  ([build layout](../build/build-layout-v3.md)).

Drawing the front cliff blocks
([ADR-0034](../../docs/adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md))
added a joint in ADR-0015's clamped class:

- **Four M4 × 16 socket heads**, two per block, each on an ISO 7093-1
  12 × 1 washer, up from below through 6061 sleeves in the printed block
  into deck 1's own thread, filling all 6.0 mm of it. They hold each block,
  and [hold-downs.md](hold-downs.md) checks the load. The cliff bodies
  under the blocks are not held yet: how each sensor screws to its block
  waits on the sensor (below).

## Every thread in the robot's 6061 holds its screw's preload

A thread must not strip before its screw is preloaded to **70 %** of its
class 8.8 proof. This is `mast-foot-fixing.py`'s expression, imported rather
than retyped, run on every tapped joint in the model at its own size.

| joint | size | engages | into | strips at | vs the preload |
|---|---|---:|---|---:|---:|
| SkirtBolt | M4 | 6.0 mm | `Deck1` | 6.00 kN | 1.68× |
| PedestalBolt | M4 | 6.0 mm | `Deck1` | 6.00 kN | 1.68× |
| PlugCrossBolt | M6 | 9.8 mm | `ColumnBasePlug` | 14.71 kN | 1.80× |
| ForkCrossBolt | M4 | 5.8 mm | `ColumnTopPlug` | 5.80 kN | 1.63× |
| D435Bolt | M4 | 4.8 mm | `ColumnTopPlug` | 4.80 kN | **1.35×** |
| D435Pivot | M4 | 6.1 mm | `D435Tongue` | 6.10 kN | 1.71× |
| ForkBolt | M4 | 6.0 mm | `ColumnTopPlug` | 6.00 kN | 1.68× |
| DriverFootBolt | M4 | 6.0 mm | `Deck1` | 6.00 kN | 1.68× |
| DriverBolt | M4 | 5.0 mm | `DriverBracket` | 5.00 kN | 1.40× |
| PackBolt | M4 | 6.0 mm | `Deck1` | 6.00 kN | 1.68× |
| PowerTrayBolt | M4 | 6.0 mm | `Deck1` | 6.00 kN | 1.68× |
| ShelfBolt | M4 | 6.0 mm | `Deck1` | 6.00 kN | 1.68× |
| CliffBolt | M4 | 6.0 mm | `Deck1` | 6.00 kN | 1.68× |
| ShroudBolt | M4 | 6.0 mm | `ColumnBasePlug` | 6.00 kN | 1.68× |

The least is the D435 bracket's bolts, at **1.35×**: held to the top plug's
thread depth, a stocked M4 × 16 fills 4.8 mm of it. The mast cover's screws thread into their
rivnuts, whose hold in the column's wall is
[shell-fixing.md](shell-fixing.md)'s; deck 2's screws thread into heat-set
inserts, whose hold in the shroud is [deck2-fixing.md](deck2-fixing.md)'s, and
the rear guards' into heat-set inserts, whose hold in the guard is
shell-fixing.md's.
The LiDAR's screws and the camera's tripod screw thread into the product's
own.

## What a host could give a new joint, at M6

The same rule, run over every host in the robot at M6, for a joint not yet
designed. At M6 the preload is **8.16 kN**.

| host | mm | × D | strips at | vs the preload | what works |
|---|---:|---:|---:|---:|---|
| spine plate | 6.0 | 1.00× | 9.01 kN | 1.10× | tap it, nut + washer |
| dropout plate | 6.0 | 1.00× | 9.01 kN | 1.10× | tap it, nut + washer |
| tie bracket leg | 6.0 | 1.00× | 9.01 kN | 1.10× | tap it, nut + washer |
| base plug flange | 10.0 | 1.67× | 15.01 kN | 1.84× | tap it, nut + washer |
| deck 1 sheet | 6.0 | 1.00× | 9.01 kN | 1.10× | tap it, nut + washer |
| column wall | 2.0 | 0.33× | 3.00 kN | 🔴 0.37× | nut + washer, rivnut |
| skirt panel wall | 4.0 | 0.67× | 0.98 kN | 🔴 0.12× | nut + washer, insert |
| skirt foot flange | 3.0 | 0.50× | 0.73 kN | 🔴 0.09× | nut + washer, insert |
| base lid plate | 3.0 | 0.50× | 0.73 kN | 🔴 0.09× | nut + washer, insert |
| skirt lid seat | 3.0 | 0.50× | 0.73 kN | 🔴 0.09× | nut + washer, insert |
| mast cover wall | 2.5 | 0.42× | 0.61 kN | 🔴 0.07× | nut + washer, insert |
| head shell wall | 2.5 | 0.42× | 0.61 kN | 🔴 0.07× | nut + washer, insert |
| fork column plug | 6.0 | 1.00× | 9.01 kN | 1.10× | tap it, nut + washer |
| plug spigot | 6.0 | 1.00× | 9.01 kN | 1.10× | tap it, nut + washer |
| base plug spigot | 10.0 | 1.67× | 15.01 kN | 1.84× | tap it, nut + washer |
| D435 tongue | 12.0 | 2.00× | 18.01 kN | 2.21× | tap it, nut + washer |
| driver upright web | 5.0 | 0.83× | 7.50 kN | 🔴 0.92× | nut + washer |

🔴 **Eight of seventeen hosts cannot be tapped at M6**: column wall, skirt
panel wall, skirt foot flange, base lid plate, skirt lid seat, mast cover
wall, head shell wall, driver upright web. It is **not one part's
problem**: every printed wall in the robot and the aluminium column tube are
in the same position. The driver's upright takes M4, as its flange's holes
do ([hold-downs.md](hold-downs.md)). The tie bracket's 6 mm leg could take
a thread, but its tie bolts run to nuts, through spot-faces under their
heads
([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).

### 🔑 An insert does not rescue PETG

| | engagement | strips at | vs the preload | |
|---|---:|---:|---:|---|
| rivnut in 6061 | 9.0 mm | 13.51 kN | **1.66×** | clears it |
| heat-set insert in PETG | 12.7 mm | 3.11 kN | **0.38×** | 🔴 still short |

A full M6 preload would want **33 mm** of engagement in PETG, against the
12.7 mm an insert gives and the **2.5 mm** the wall even is.

🔑 **So a bigger thread is not the answer for PETG.** A smaller bolt buys
exactly a factor of two and the wall is short by more than ten, so **no size
taps a shell wall**. [skirt-fixing.md](skirt-fixing.md)'s M4 works because its
thread is in the aluminium deck, not the PETG: a 6061 sleeve through the foot
flange carries the preload, and the PETG only bears on the washer as the
flange lifts. That is why a small bolt holds the skirt while the shell walls do
not work in any size.

## The fasteners weigh 0.777 kg, and the mass budget carries them

The build weighs every drawn fastener as steel at **7.85 g/cm³**, by its own
solid, where it stands. A shank drawn at its full diameter overstates a
thread a little. A product's own fasteners are in its product's mass.

| | |
|---|---:|
| fasteners in the budget | **153** |
| their mass | **0.777 kg**, 2.7 % of the 28.65 kg robot |
| their CG | Z 230 mm, X −13 mm |
| heaviest | lid bolts 168 g, base plug cross bolts 102 g, skirt bolts 66 g, mast bolts 63 g |
| the robot without them | 27.87 kg, CG Z 248.2 mm, X −37.35 mm |

They take the CG **0.5 mm down** and 0.65 mm forward. Most sit at or under
deck 1, well below the CG; the lid's stand about level with it, and few are
up the column.

## 🔴 Ten parts no joint holds

A part is held by a joint that passes it, by one that carries it (a
product's own pieces, and the pads a hold-down clamps), or by deck 1's
hold-downs. These ten have none yet, so their fixings are open, and so is
what those fixings weigh. The build counts the same ten:

| family | parts | the step that fixes them |
|---|---|---|
| sensors | `ToF_F`, `ToF_B` | Phase 5, the ToF mounts |
| sensors | `Cliff_L`, `Cliff_R` | each: its screws to its block wait on the sensor, as the build records it; no cliff sensor is selected |
| bumper | `Bumper` | Phase 5, the bumper band |
| head | `HeadShell`, `Display_7in`, `HeadSpeaker`, `HeadCamera`, `TiltServo` | Phase 4, the head, tilt and stops |

## What this does not do

- It **selects no grade** beyond the class 8.8 the studies assume, sets no
  torque, and **checks no joint's load**: the study each row names does.
- **The joints are the model's.** A joint the model does not make is not
  here. The open list catches a part with no joint at all, not a part that
  needs a second.
- **PETG at 45 MPa is assumed**, the low end of 45–53, and every PETG figure
  moves with it. The rivnut and insert engagements are typical parts, not
  chosen ones.
- No edge distance, pitch or tool path: [skirt-fixing.md](skirt-fixing.md)
  owns pitch and [mast-foot-fixing.md](mast-foot-fixing.md) owns edge
  distance for the joints they cover, and the build checks every tool's path
  ([build layout](../build/build-layout-v3.md)).
