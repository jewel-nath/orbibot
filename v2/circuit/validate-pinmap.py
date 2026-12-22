#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate circuit/pin-map.md against STMicroelectronics' official pin data.

Checks every assignment in the pin map against
https://github.com/STMicroelectronics/STM32_open_pin_data -- ST's own machine-
readable source for pin availability and alternate-function numbers, and the
same data STM32CubeMX is built on. Running this proves the map without
installing CubeMX.

Verifies, for the exact package:
  1. the pin physically exists on LQFP-64
  2. the requested signal is available on that pin
  3. the alternate-function number is the one ST specifies
  4. no pin is assigned twice
  5. no two interrupt inputs share an EXTI line

Usage:
    python circuit/validate-pinmap.py [--data-dir DIR]

The two XML files are downloaded on first run and cached in DIR
(default: a `st-pin-data` folder beside this script).
"""

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

try:
    from urllib.request import urlopen
except ImportError:  # pragma: no cover - Python 2
    from urllib2 import urlopen

MCU = "STM32F446R(C-E)Tx"
GPIO_IP = "GPIO-STM32F446_gpio_v1_0_Modes"
BASE = ("https://raw.githubusercontent.com/STMicroelectronics/"
        "STM32_open_pin_data/master/mcu/")

# (pin, signal, expected AF number or None for plain GPIO/analog/system)
PIN_MAP = [
    # --- Port A ---------------------------------------------------------
    ("PA0",  "TIM5_CH1",      2),   # ENC3_A
    ("PA1",  "TIM5_CH2",      2),   # ENC3_B
    ("PA2",  "USART2_TX",     7),   # DBG_TX
    ("PA3",  "USART2_RX",     7),   # DBG_RX
    ("PA4",  "ADC1_IN4",      None),  # BAT_SENSE
    ("PA5",  "ADC1_IN5",      None),  # IPROPI_M1
    ("PA6",  "TIM3_CH1",      2),   # ENC2_A
    ("PA7",  "TIM3_CH2",      2),   # ENC2_B
    ("PA8",  "TIM1_CH1",      1),   # ENC1_A
    ("PA9",  "TIM1_CH2",      1),   # ENC1_B
    ("PA10", None,            None),  # IMU_INT   (EXTI10)
    ("PA11", "USB_OTG_FS_DM", 10),
    ("PA12", "USB_OTG_FS_DP", 10),
    ("PA13", "SYS_JTMS-SWDIO", None),
    ("PA14", "SYS_JTCK-SWCLK", None),
    # PA15 spare
    # --- Port B ---------------------------------------------------------
    ("PB0",  "ADC1_IN8",      None),  # IPROPI_M2
    ("PB1",  "ADC1_IN9",      None),  # IPROPI_M3
    # PB2 = BOOT1, tied low
    ("PB3",  None,            None),  # MOT_nSLEEP
    ("PB4",  None,            None),  # TOF1_XSHUT
    ("PB5",  None,            None),  # TOF_INT   (EXTI5)
    ("PB6",  "TIM4_CH1",      2),   # ENC4_A
    ("PB7",  "TIM4_CH2",      2),   # ENC4_B
    ("PB8",  "I2C1_SCL",      4),
    ("PB9",  "I2C1_SDA",      4),
    ("PB10", None,            None),  # RELAY_EN
    ("PB12", None,            None),  # IMU_CS_A (BMI088 accel chip select, software NSS)
    ("PB13", "SPI2_SCK",      5),
    ("PB14", "SPI2_MISO",     5),
    ("PB15", "SPI2_MOSI",     5),
    # --- Port C ---------------------------------------------------------
    ("PC0",  None,            None),  # DIR_M1
    ("PC1",  None,            None),  # DIR_M2
    ("PC2",  None,            None),  # DIR_M3
    ("PC3",  None,            None),  # DIR_M4
    ("PC4",  "ADC1_IN14",     None),  # IPROPI_M4
    ("PC5",  None,            None),  # BUZZER
    ("PC6",  "TIM8_CH1",      3),   # PWM_M1
    ("PC7",  "TIM8_CH2",      3),   # PWM_M2
    ("PC8",  "TIM8_CH3",      3),   # PWM_M3
    ("PC9",  "TIM8_CH4",      3),   # PWM_M4
    ("PC10", None,            None),  # TOF2_XSHUT
    ("PC11", None,            None),  # MOT_nFAULT (EXTI11)
    ("PC12", None,            None),  # PWR_KILL
    ("PC13", None,            None),  # LED_HB
    ("PC14", None,            None),  # IMU_CS_G  (BMI088 gyro chip select)
    ("PC15", None,            None),  # ESTOP_SENSE (EXTI15)
    # --- Port D ---------------------------------------------------------
    ("PD2",  None,            None),  # PWR_INT   (EXTI2)
]

# Pins used as external-interrupt inputs, and what each one carries.
#
# EXTI line N is fed by pin N of *one* port: SYSCFG_EXTICR[N] picks which.
# So PA10 and PC10 cannot both interrupt -- the second one written to EXTICR
# silently takes the line and the first never fires again. Nothing in the
# schematic, in ERC, or in ST's pin data catches that, which is why it is
# checked here.
EXTI_PINS = {
    "PA10": "IMU_INT",     # BMI088 gyro data-ready (INT3)
    "PB5":  "TOF_INT",     # both ToF sensors, wired-OR
    "PC11": "MOT_nFAULT",  # all four drivers, wired-OR
    "PC15": "ESTOP_SENSE", # physical e-stop button, NC contact
    "PD2":  "PWR_INT",     # power button, from the LTC2954
}

NS = "{http://dummy.com}"


def fetch(name, data_dir):
    """Download an ST pin-data file once and cache it."""
    path = os.path.join(data_dir, name.split("/")[-1])
    if not os.path.exists(path):
        url = BASE + name
        sys.stderr.write("downloading %s\n" % url)
        data = urlopen(url, timeout=90).read()
        with open(path, "wb") as fh:
            fh.write(data)
    with open(path, "rb") as fh:
        return fh.read().decode("utf-8")


def package_pins(xml_text):
    """{pin: set(signals)} for the pins physically present on this package.

    The MCU file is authoritative for *what a pin offers*, including analog
    signals such as ADC1_IN4 -- those never appear in the GPIO file, because
    analog mode is not an alternate function.
    """
    root = ET.fromstring(xml_text.encode("utf-8"))
    pins = {}
    for pin in root.iter(NS + "Pin"):
        # ST writes PA0 as "PA0-WKUP", PH0 as "PH0-OSC_IN" etc.
        base = re.match(r"(P[A-H]\d+)", pin.get("Name", ""))
        if not base:
            continue
        pins[base.group(1)] = set(
            sig.get("Name") for sig in pin.iter(NS + "Signal"))
    return pins, root


def af_table(xml_text):
    """{pin: {signal: af_number_or_None}} from the GPIO modes file."""
    root = ET.fromstring(xml_text.encode("utf-8"))
    table = {}
    for gpio in root.iter(NS + "GPIO_Pin"):
        base = re.match(r"(P[A-H]\d+)", gpio.get("Name", ""))
        if not base:
            continue
        signals = table.setdefault(base.group(1), {})
        for sig in gpio.iter(NS + "PinSignal"):
            af = None
            for val in sig.iter(NS + "PossibleValue"):
                m = re.match(r"GPIO_AF(\d+)_", (val.text or "").strip())
                if m:
                    af = int(m.group(1))
            signals[sig.get("Name")] = af
    return table


def check_exti(assigned, errors):
    """No two interrupt inputs may sit on the same EXTI line.

    Also catches an EXTI pin that is not in the pin map at all, which would
    mean the two lists have drifted apart.
    """
    lines = {}
    for pin in sorted(EXTI_PINS):
        if pin not in assigned:
            errors.append("%s is listed as an interrupt input but is not in "
                          "the pin map" % pin)
            continue
        lines.setdefault(int(pin[2:]), []).append(pin)

    for line, pins in sorted(lines.items()):
        if len(pins) > 1:
            errors.append(
                "EXTI%d is claimed by %s -- SYSCFG_EXTICR maps a line to one "
                "port only, so only one of them can ever interrupt"
                % (line, " and ".join("%s (%s)" % (p, EXTI_PINS[p])
                                      for p in pins)))
    return lines


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.path.join(here, "st-pin-data"))
    args = ap.parse_args()

    if not os.path.isdir(args.data_dir):
        os.makedirs(args.data_dir)

    mcu_xml = fetch(MCU + ".xml", args.data_dir)
    gpio_xml = fetch("IP/" + GPIO_IP + ".xml", args.data_dir)

    pins, root = package_pins(mcu_xml)
    table = af_table(gpio_xml)
    spare = sorted(set(pins) - set(p for p, _, _ in PIN_MAP)
                   - {"PH0", "PH1", "PB2"})

    io_nb = root.findtext(NS + "IONb")
    print("MCU     : %s" % root.get("RefName"))
    print("Package : %s   I/O: %s" % (root.get("Package"), io_nb))
    print("Checked : %d assignments\n" % len(PIN_MAP))

    errors, warnings = [], []
    seen = {}

    for pin, signal, want_af in PIN_MAP:
        if pin in seen:
            errors.append("%s assigned twice (%s and %s)"
                          % (pin, seen[pin], signal or "GPIO"))
            continue
        seen[pin] = signal or "GPIO"

        if pin not in pins:
            errors.append("%s does not exist on this package" % pin)
            continue

        if signal is None:
            continue  # plain GPIO: available on every port pin

        offered = pins[pin]
        if signal not in offered:
            same_ip = sorted(s for s in offered
                             if s.split("_")[0] == signal.split("_")[0])
            errors.append("%s has no signal %s%s"
                          % (pin, signal,
                             ("; it offers %s" % ", ".join(same_ip)) if same_ip else ""))
            continue

        got_af = table.get(pin, {}).get(signal)
        if want_af is None:
            # analog or system signal -- no alternate function to check
            continue
        if got_af is None:
            errors.append("%s %s has no alternate function; map says AF%d"
                          % (pin, signal, want_af))
        elif got_af != want_af:
            errors.append("%s %s is AF%d, map says AF%d"
                          % (pin, signal, got_af, want_af))

    exti = check_exti(seen, errors)

    for w in warnings:
        print("WARN  %s" % w)
    for e in errors:
        print("FAIL  %s" % e)

    if errors:
        print("\n%d error(s)." % len(errors))
        return 1
    print("\nAll %d assignments valid against ST's official pin data." % len(PIN_MAP))
    print("%d of %s I/O assigned; %d spare (%s)."
          % (len(seen), io_nb, len(spare), ", ".join(spare)))
    print("Reserved: PH0/PH1 (25 MHz HSE, required for USB), PB2 (BOOT1).")
    print("EXTI    : %s -- all distinct."
          % ", ".join("line %d %s" % (n, pins[0])
                      for n, pins in sorted(exti.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
