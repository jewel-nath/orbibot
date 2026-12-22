# OrbiBot V2: a smaller robot with its own controller board

**A design. It was never built.** I drew V2 in August and September 2026, after V1's motor board
failed: a smaller mecanum robot with a controller board of its own. Work stopped on 10 September 2026,
when the goal changed to a telepresence robot, [V3](../v3/README.md). The robot that was built is
[V1](../README.md).

| | |
|---|---|
| <img src="media/v2-cad.webp" width="400" alt="V2 in CAD: two decks on four mecanum wheels, with a LiDAR and a mini PC on top"> | <img src="media/v2-board.webp" width="400" alt="V2's controller board in KiCad, its parts placed"> |
| The layout, in FreeCAD | The controller board, in KiCad |

| | |
|---|---|
| Size and mass | 280 × 260 mm plates; about 5.6 kg, estimated |
| Drive | Four 100 mm mecanum wheels, V1's |
| Controller board | 120 × 90 mm: an STM32F446 with four DRV8874 motor drivers, 176 parts |
| Computer | A Beelink SER5 Pro mini PC |
| Sensors | RPLIDAR A1, RealSense D435, and two VL53L5CX distance sensors for what the others miss close up |
| Battery | Four 32140 LiFePO4 cells |

## Where it stopped

- **Done:** the layout in CAD; the schematic, with no errors in KiCad's check; all 176 parts placed
  on the board, and its ground planes poured.
- **Not done:** the board's routing, with 304 connections still to draw. Nothing was ordered or made.

## What is here

| Path | What it holds |
|---|---|
| [decisions.md](decisions.md) | Every decision, with its reason |
| [components.md](components.md) | The parts, each marked known or still open |
| [chassis/](chassis/components.md) | The layout as [one STEP file](chassis/orbibot-v2-layout.step), its parts, and [what bolts to what](chassis/assembly.md) |
| [circuit/](circuit/board-design.md) | The KiCad project, `orbibot-controller.kicad_pro`, with its design notes, pin map and layout rules |

**Left out:** the CAD models other makers drew. In the STEP file the mini PC, the LiDAR and the distance
sensors are plain boxes their size, and the wheels plain cylinders. The documents still name the files.

## What it taught

- **The parts were measured in hand,** so the sizes in [components.md](components.md) can be reused.
- **A stop needs its own path.** Both of V2's stops ran through the one microcontroller, so a frozen
  program could have disabled both ([decisions.md](decisions.md)).
- **The safety rules came before the firmware:** 14 of them, in
  [firmware-safety.md](circuit/firmware-safety.md).

The layout and the board began from the open
[LGDXRobot2](https://github.com/yukaitung/lgdxrobot2-design) design by Kai Tung Yu, under the MIT License ([its text](../LICENSES/lgdxrobot2-design.txt)).
