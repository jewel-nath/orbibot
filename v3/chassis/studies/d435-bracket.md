# The D435's bracket

```
python chassis/studies/d435-bracket.py
```

How the depth camera is held, and how far it pitches (the
[chassis plan](../design-plan.md)'s step 3.6):

- **The camera** stands on a 6061 tongue, screwed to it from below by its own
  1/4-20 tripod thread.
- **The tongue** pitches between the bracket's two cheeks on two M4 pivot
  screws, 6 mm under the camera's bottom. The same screws lock it at the
  angle set when they are tightened.
- **The bracket's base** stands on the top mast cover segment's front face.
  Two countersunk M4 bolt it through 6061 sleeves in the cover into the top
  plug's spigot, at Z 1030.5 and 1052.5, between the plug's cross bolts.

The camera's bottom stays 6 mm off the pivot at every angle, so nothing of
the bracket's inside that radius behind the pivot ever meets it. The layout
build pitches the camera and its tongue through the whole range and finds
they meet nothing ([build layout](../build/build-layout-v3.md)).
**Computed, not tested.**

## What each setting sees

The depth view is **58°** tall, Intel's nominal figure, which the
[validation plan](../../docs/validation-plan.md) uses. Level, the camera's
centre is at Z 1050 and its front face at X 55.0. The base's front edge is
X 300.

| pitch down | floor seen from, past the base's front | the view's top, 1 m / 2 m ahead | the robot in view |
|---:|---:|---:|---|
| 0° | 1649 mm | Z 1604 / 2159 | no |
| 10° | 1050 mm | Z 1391 / 1735 | no |
| 20° | 666 mm | Z 1201 / 1359 | no |
| 30° | 385 mm | Z 1020 / 1003 | no |
| 40° | 159 mm | Z 839 / 644 | no |
| 45° | 58 mm | Z 744 / 457 | yes, past the range |

The robot's own front enters the view's lower edge at **43.6°** down, the
bumper band's reserved room first. The range is **0 to 40°**, so no setting
in it looks at the robot.

The trade inside the range is the usual one: down for the floor near the
robot, up for things at head height. The head's top is Z 1305. The view
reaches it 1 m ahead only from 0 to 10° down. At 40° the floor is in view
from 159 mm past the base's front; level, only from 1649 mm. Which setting to
run is chosen at commissioning, and each one moves the camera's calibration.

## The lock

Each pivot screw is tapped **6.1 mm** into the tongue's 6061 and clamps the
cheek to it at **3565 N**. The tongue slips at the screw's washer on the cheek
and at the cheek on the tongue, at μ 0.20, which is ASSUMED:

| | |
|---|---:|
| the two screws hold | **10.41 N·m** |
| the camera's own weight | 0.012 N·m at most, **854×** |
| a push on its front face, 19.5 mm ahead of the pivot | **534 N** |

The angle is set by hand and held while the screws are tightened. Nothing
indexes it, so the camera is recalibrated after.

## The base

Each countersunk bolt has **4.8 mm** of thread in the spigot, no deeper than
the plug's cross bolts, and clamps at 3565 N. A push down on the camera's
front would pry the base off about its lower edge only at **4671 N**, **9×**
the push that slips the pivot.

## What this does not settle

- The depth field and the camera's 72 g are Intel's published figures, not
  filed. The tripod thread's 5.5 mm depth is ASSUMED. Measure both on the
  owned camera.
- Reliable detection also depends on the stream, the target and the light.
  This is geometry only, and it sets no speed.
- Which setting to run is commissioning's choice.
- The friction is ASSUMED, and nothing here is tested.
