# The LiDAR's mount

```
python chassis/studies/lidar-mount.py
```

How the A1M8 is held
([ADR-0024](../../docs/adr/0024-lidar-on-an-adapter-through-the-lid.md)),
part by part, from the LiDAR down:

- **The LiDAR** is screwed on the bench, up into its own four M2.5 legs,
  to a 3 mm 6061 adapter plate.
- **The adapter** stands on `BaseLid_F`. Four M4 outside the LiDAR's body
  bolt it down through the plate and the pedestal's top flange, to nuts on
  washers held in blocks under the flange.
- **The pedestal** is a printed tube from deck 1. Its foot is a tab bolted
  into deck 1's thread behind the bumper's slide room, since no hole may go
  in the deck over that room.

The study holds each part of that path to a push across the LiDAR at its
body's mid-height, Z 283.3, as large as the restrained shove: **515 N**. It
also prices what the pedestal takes when the lid moves over deck 1, as it
does under a wall. **Computed, not tested.**

## The push on the LiDAR

| part | what it is asked | what it holds |
|---|---|---|
| the LiDAR's own screws | 129 N of shear each, and a pull of 182 N at worst | the thread in its legs is the seller's, and 3 mm of it is ASSUMED |
| the adapter's bolts, in shear | 129 N each | the sleeve bearing on 3 mm of PETG, 1080 N: **8.4×** |
| the adapter's bolts, pulled | 195 N at worst | the washer under the nut through the flange, 2937 N: **15.1×** |

**The pedestal alone** is the bound in which the lid takes none of the push:

- **The tube.** At its foot the tube reaches 7.5 MPa across the layers,
  **3.3×** against 25 MPa.
- **The foot bolts.** Each holds 2289 N applied once its tab pries.
  - **Pushed forward**, the pedestal tips about its front edge, 79 mm from
    the bolts. They take 480 N each: **4.77×**.
  - **Pushed rearward**, it tips about the tab's rear edge, 12 mm from the
    bolts. They take 3161 N each: **0.72×**. The bolts cannot stand
    further forward, over the slide room.

So the pedestal alone does not hold a push rearward. The lid does, since the
adapter clamps the pedestal's flange to `BaseLid_F`, and the lid carries a
push in its own plane to the skirt.

## When the lid moves over deck 1

The tube is 1558 N/mm across at its flange, with its foot taken as held.
That is the stiff bound, since the tab holds the foot only partly.

| what gives first | the force | the lid's movement |
|---|---:|---:|
| the tube | 2285 N | 1.47 mm |
| the foot, the lid moving forward | 3258 N | 2.09 mm |
| the foot, the lid moving rearward | 495 N | **0.32 mm** |

So the pedestal holds the lid's movement over deck 1, at the LiDAR, up to
**1.47 mm forward** and **0.32 mm rearward**. A wall straight back moves the
lid forward.

The [skirt FEA](../build/fea-skirt-v2.md) does not model the pedestal. It
reports the lid's movement at the adapter's bolts under the wall, and holds
it to this ([fea-skirt-v2.md](../build/fea-skirt-v2.md) gives the figures).

## What this does not settle

- The LiDAR's own strength and its legs' thread: the seller's.
- A wedge. In the [overhang test](../sim/overhang.md) an edge 300 to 550 mm
  up wedges the robot on the LiDAR with the drive pushing on, pressing down
  on it as well as across it, a load outside the one push this study sizes;
  a stall stop in software ends the push, not the hit
  ([ADR-0036](../../docs/adr/0036-stop-the-drive-when-it-pushes-without-moving.md)).
- Where its cable leaves its board, ASSUMED under the pod.
- ⚠️ The pedestal's margin on the lid's movement is thin in the skirt
  FEA's foot model on its bolts, and both models are linear.
- PETG at 45 and 25 MPa is ASSUMED, and nothing here is tested.
