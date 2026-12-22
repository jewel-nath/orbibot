"""The head: display, telepresence camera, microphones and speaker on one tilt
axis, the ONLY joint above the wheels, and the tilt drive's placeholder.

The panel is the owned 7in LCDwiki, and it is small for telepresence. The
thing designed to outlast it is not the aperture but the fork's bolt pattern:
a bigger screen means reprinting one part, not redrawing the robot.
"""
import Part
from FreeCAD import Vector

import params as P
from .shapes import soft_box

# LCDwiki 7in HDMI Display-C, owned. Measured outline from the vendor drawing.
DISP_W, DISP_H, DISP_T = 164.9, 124.3, 15.15
HEAD_WALL = P.HEAD_WALL
# Laid out about the tilt axis: the panel is CENTRED on it, so the drive holds
# a nearly balanced head and the speaker below roughly trims the camera above.
DISP_Z = P.HEAD_Z + 15.0        # above the tilt axis, to clear the speaker
CAM_Z = P.HEAD_Z + 92.0         # telepresence camera, above the display
SPK_Z = P.HEAD_Z - 75.0         # speaker, firing forward under the display
SPK_R = 26.0


def shell():
    """The printed shell, with its display aperture, camera eye, microphone
    ports and speaker grille."""
    hx, hy = P.HEAD_L / 2.0, P.HEAD_W / 2.0
    hz0, hz1 = P.HEAD_Z - P.HEAD_H / 2.0, P.HEAD_Z + P.HEAD_H / 2.0
    head = soft_box(-hx, hx, -hy, hy, hz0, hz1, P.HEAD_EDGE_R).cut(
        soft_box(-hx + HEAD_WALL, hx - HEAD_WALL, -hy + HEAD_WALL,
                 hy - HEAD_WALL, hz0 + HEAD_WALL, hz1 - HEAD_WALL,
                 P.HEAD_EDGE_R - HEAD_WALL))
    # Aperture through the front wall, sized on the panel's ACTIVE area;
    # behind it a pocket sized on its outline, so the bezel hides the border.
    head = head.cut(Part.makeBox(HEAD_WALL + 4, 156.0, 88.0,
                                 Vector(hx - HEAD_WALL - 2, -78.0,
                                        DISP_Z - 44.0)))
    head = head.cut(Part.makeBox(DISP_T + 2, DISP_W + 1.2, DISP_H + 1.2,
                                 Vector(hx - HEAD_WALL - DISP_T - 1,
                                        -(DISP_W + 1.2) / 2,
                                        DISP_Z - (DISP_H + 1.2) / 2)))
    head = head.cut(Part.makeCylinder(11.0, HEAD_WALL + 4,
                                      Vector(hx - HEAD_WALL - 2, 0, CAM_Z),
                                      Vector(1, 0, 0)))
    for y in (-40.0, 40.0):
        head = head.cut(Part.makeCylinder(2.5, HEAD_WALL + 4,
                                          Vector(hx - HEAD_WALL - 2, y, CAM_Z),
                                          Vector(1, 0, 0)))
    for i in range(6):
        head = head.cut(Part.makeBox(HEAD_WALL + 4, 60.0, 4.0,
                                     Vector(hx - HEAD_WALL - 2, -30.0,
                                            SPK_Z - 14.0 + i * 6.0)))
    return head


def parts():
    hx = P.HEAD_L / 2.0
    return [
        ("HeadShell", shell(), 0.38),
        ("Display_7in",
         Part.makeBox(DISP_T, DISP_W, DISP_H,
                      Vector(hx - HEAD_WALL - DISP_T, -DISP_W / 2,
                             DISP_Z - DISP_H / 2)), 0.30),
        ("HeadSpeaker",
         Part.makeCylinder(SPK_R, 26.0, Vector(hx - HEAD_WALL - 26, 0, SPK_Z),
                           Vector(1, 0, 0)), 0.35),
        ("HeadCamera",
         Part.makeBox(22.0, 20.0, 20.0,
                      Vector(hx - HEAD_WALL - 22, -10.0, CAM_Z - 10.0)), 0.15),
        # 30 deep, not 40: the display's own 15mm body reaches back to X 9.9.
        ("TiltServo",
         Part.makeBox(30.0, 44.0, 40.0,
                      Vector(-hx + HEAD_WALL, -22.0, P.HEAD_Z - 20.0)), 0.30),
    ]
