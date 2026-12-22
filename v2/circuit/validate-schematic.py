#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the MCU schematic's net labels against pin-map.md.

`pin-map.md` is the stated source of truth for both the schematic and the
firmware. This asserts the first half of that: every signal named in the pin
map appears as a net label on the MCU sheet, and the sheet carries no signal
label the pin map does not name.

v1's `hardware-doc.md` records a schematic that showed M2 on PA9/PA10 while
the working firmware used PB0/PB1, found only by reading the code. That drift
is what this makes impossible.

Usage:
    python circuit/validate-schematic.py
"""

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMATIC = os.path.join(HERE, "mcu.kicad_sch")
PIN_MAP = os.path.join(HERE, "pin-map.md")

# Labels that are power rails rather than pin-map signals.
POWER_NETS = {"+3V3_MCU", "+3V3_SENS", "GND", "VM", "+5V"}

# Nets the MCU sheet legitimately creates that are not MCU-pin signals: they
# either live entirely on this sheet or sit on the far side of a component
# from the pin. Listed by name rather than pattern-matched, so a net that
# appears without being thought about still fails the check.
LOCAL_NETS = {
    "NRST",         # reset pin is not a GPIO; pull-up, cap and button
    "BOOT0",        # boot select; pull-down and button
    "VCAP_1",       # internal regulator cap, 4.7uF for a single-VCAP package
    "OSC_IN",       # 25 MHz crystal, PH0
    "OSC_OUT",      # 25 MHz crystal, PH1
    "LED_A",        # between the series resistor and the heartbeat LED anode
    "VBUS",         # USB-C bus rail: sensed by nothing, clamped by the ESD array
    "USB_CC1",      # 5.1k to GND, how a USB-C device announces itself
    "USB_CC2",
    "USB_DP_CONN",  # connector side of the ESD array; USB_DP is the MCU side
    "USB_DM_CONN",
    "SPARE_PA15",   # the three unallocated pins, broken out to a header
    "SPARE_PC14",
    "SPARE_PC15",
}


def schematic_labels(path):
    text = io.open(path, encoding="utf-8").read()
    # Local, global and hierarchical labels all name a net.
    return set(re.findall(
        r'\((?:label|global_label|hierarchical_label)\s+"([^"]+)"', text))


def pin_map_signals(path):
    """{net: pin} from the Port tables — rows like: | PA0 | `ENC3_A` | ..."""
    text = io.open(path, encoding="utf-8").read()
    rows = re.findall(r"^\|\s*(P[A-D]\d+)\s*\|\s*`([^`]+)`", text, re.M)
    return {net: pin for pin, net in rows}


def main():
    for path in (SCHEMATIC, PIN_MAP):
        if not os.path.exists(path):
            print("FAIL  missing %s" % path)
            return 1

    labels = schematic_labels(SCHEMATIC)
    expected = pin_map_signals(PIN_MAP)

    missing = sorted(set(expected) - labels)
    extra = sorted(labels - set(expected) - POWER_NETS - LOCAL_NETS)

    print("pin-map signals     : %d" % len(expected))
    print("labels on MCU sheet : %d" % len(labels))
    print("power rails allowed : %d" % len(POWER_NETS))
    print("local nets allowed  : %d\n" % len(LOCAL_NETS))

    for net in missing:
        print("FAIL  %s (%s) is in the pin map but not on the sheet"
              % (net, expected[net]))
    for net in extra:
        print("FAIL  %s is on the sheet but is not a pin-map signal, "
              "a power rail, or a declared local net" % net)

    if missing or extra:
        print("\n%d mismatch(es)." % (len(missing) + len(extra)))
        return 1

    print("Schematic and pin map agree on all %d signals." % len(expected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
