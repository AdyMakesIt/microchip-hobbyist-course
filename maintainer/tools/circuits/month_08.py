#!/usr/bin/env python3
"""
Month 8 - USB two ways (PIC16F1455 as a USB serial bridge, then PIC16F1454 as a native
USB device).

Three builds:
  1. USB serial echo   - the PIC16F1455 is the USB-serial bridge; the PC sees a COM port
                         and the chip echoes everything you type.
  2. A PC command console - the bridge now talks UART to the PIC18F47K42, which answers
                         commands and drives the LEDs.
  3. A native USB device - the same USB silicon, this time on a PIC16F1454 that speaks
                         USB itself.

The ICSP header moves from chip to chip as each chip is programmed (build 1 the bridge,
build 2 the command chip, build 3 the USB device), so two PICs never share the PICkit
header at the same time.

Standalone: needs only mhc_draw (Circuit, Board).
"""
from mhc_draw import Circuit, Board
from ._helpers import _picks

MONTH_08_BUILDS = {
    1: "Build 1 - USB serial echo (PIC16F1455)",
    2: "Build 2 - A PC command console",
    3: "Build 3 - A native USB device (PIC16F1454)",
}


def month_08():
    c = Circuit("Month 8")
    _picks(c, vdd=False)          # board is powered by the MB102: no PICkit VDD lead

    # ---- the USB end of the bridge: an off-board USB-A breakout -----------------
    # mhc_draw has no USB symbol, so the socket is drawn as a connector, the same
    # way Month 1 ISP draws the USB-serial adapter.  The four wires are the four
    # wires every full-speed USB device needs.
    c.ic("J2", "USB-A breakout", 4, "skinny",
         {1: "VBUS (+5 V)", 2: "GND", 3: "D+ (to pin 13)", 4: "D- (to pin 12)"},
         at=(20, 40), sides={p: "R" for p in range(1, 5)}, connector=True)

    # ---- U2: PIC16F1455, the USB serial bridge (14-pin PDIP) ---------------------
    n2 = {1: "VDD", 2: "RA5", 3: "RA4", 4: "MCLR", 5: "RC5 (TX to U1)", 6: "RC4 (RX from U1)",
          7: "RC3 (LED)", 8: "VSS", 9: "RC2", 10: "ICSPDAT", 11: "ICSPCLK",
          12: "D- (USB)", 13: "D+ (USB)", 14: "VUSB3V3"}
    c.ic("U2", "PIC16F1455-I/P", 14, "skinny", n2, at=(330, 40),
         sides={p: "L" for p in range(1, 15)})

    # ---- U1: PIC18F47K42, the command chip (40-pin PDIP) -------------------------
    n1 = {1: "MCLR", 11: "VDD", 12: "VSS", 19: "RD0 (LED)", 20: "RD1 (LED)",
          25: "RC6 (TX1)", 26: "RC7 (RX1)", 31: "VSS", 32: "VDD", 39: "RB6/PGC", 40: "RB7/PGD"}
    c.ic("U1", "PIC18F47K42-I/P", 40, "wide", n1, at=(330, 400),
         sides={1: "L", 11: "L", 12: "L", 25: "L", 26: "L", 31: "L", 32: "L", 39: "L", 40: "L",
                19: "R", 20: "R"})

    # ---- U3: PIC16F1454, the native USB device (14-pin PDIP) --------------------
    n3 = {1: "VDD", 2: "RA5", 3: "RA4", 4: "MCLR", 5: "RC5", 6: "RC4", 7: "RC3",
          8: "VSS", 9: "RC2 (LED)", 10: "ICSPDAT", 11: "ICSPCLK",
          12: "D- (USB)", 13: "D+ (USB)", 14: "VUSB3V3"}
    c.ic("U3", "PIC16F1454-I/P", 14, "skinny", n3, at=(330, 800),
         sides={p: "L" for p in range(1, 15)})

    # =========================================================================
    # Build 1 - the USB serial bridge (PIC16F1455 alone)
    # =========================================================================
    c.chain(("U2", 1), ["+5V"], 1)
    c.chain(("U2", 8), ["GND"], 1)
    c.decoupleIC(("U2", 1), ("U2", 8), "C:C1:100nF", 1)
    # VUSB3V3 feeds the USB transceiver and needs its own capacitor (datasheet
    # CUSB3V3: 220 nF to 1 uF; 470 nF is what Microchip's own boards use).
    c.decouple(("U2", 14), "C:C2:470nF", 1)
    c.chain(("U2", 14), ["+5V"], 1)

    # the bridge's own reset and its ICSP lines (the PICkit programs the bridge first)
    c.chain(("U2", 4), ["NET:MCLR2"], 1)
    c.chain(("NET", "MCLR2"), ["R:R1:10k", "+5V"], 1)
    c.chain(("J1", 1), ["NET:MCLR2"], 1, until=1)
    c.chain(("J1", 3), ["GND"], 1)
    c.chain(("U2", 10), ["NET:PGD2"], 1, until=1)
    c.chain(("U2", 11), ["NET:PGC2"], 1, until=1)
    c.chain(("J1", 4), ["NET:PGD2"], 1, until=1)
    c.chain(("J1", 5), ["NET:PGC2"], 1, until=1)

    # the USB socket: D+ and D- go straight to the chip (the drivers are on-chip)
    c.chain(("U2", 13), ["NET:DPLUS"], 1, until=2)
    c.chain(("U2", 12), ["NET:DMINUS"], 1, until=2)
    c.chain(("J2", 1), ["+5V"], 1)
    c.chain(("J2", 2), ["GND"], 1)
    c.chain(("J2", 3), ["NET:DPLUS"], 1, until=2)
    c.chain(("J2", 4), ["NET:DMINUS"], 1, until=2)

    # heartbeat: the bridge is alive and enumerated
    c.chain(("U2", 7), ["R:R2:680R", "LED:D1:green", "GND"], 1)

    # =========================================================================
    # Build 2 - the command chip joins the bridge over UART
    # =========================================================================
    for p in (11, 32): c.chain(("U1", p), ["+5V"], 2)
    for p in (12, 31): c.chain(("U1", p), ["GND"], 2)
    c.decoupleIC(("U1", 11), ("U1", 12), "C:C3:100nF", 2)
    c.decoupleIC(("U1", 32), ("U1", 31), "C:C4:100nF", 2)
    c.chain(("U1", 1), ["NET:MCLR1"], 2)
    c.chain(("NET", "MCLR1"), ["R:R3:10k", "+5V"], 2)

    # UART cross-over: bridge TX to the command chip's RX1, and back
    c.chain(("U2", 5), ["NET:UART_TX"], 2)
    c.chain(("U1", 26), ["NET:UART_TX"], 2)
    c.chain(("U2", 6), ["NET:UART_RX"], 2)
    c.chain(("U1", 25), ["NET:UART_RX"], 2)

    # console LEDs on the command chip
    c.chain(("U1", 19), ["R:R4:680R", "LED:D2:green", "GND"], 2)
    c.chain(("U1", 20), ["R:R5:680R", "LED:D3:red", "GND"], 2)

    # the PICkit moves to the command chip
    c.chain(("U1", 40), ["NET:PGD1"], 2)
    c.chain(("U1", 39), ["NET:PGC1"], 2)
    c.chain(("J1", 1), ["NET:MCLR1"], 2, until=2)
    c.chain(("J1", 4), ["NET:PGD1"], 2, until=2)
    c.chain(("J1", 5), ["NET:PGC1"], 2, until=2)

    # =========================================================================
    # Build 3 - native USB on the PIC16F1454
    # =========================================================================
    c.chain(("U3", 1), ["+5V"], 3)
    c.chain(("U3", 8), ["GND"], 3)
    c.decoupleIC(("U3", 1), ("U3", 8), "C:C5:100nF", 3)
    c.decouple(("U3", 14), "C:C6:470nF", 3)
    c.chain(("U3", 14), ["+5V"], 3)
    c.chain(("U3", 4), ["NET:MCLR3"], 3)
    c.chain(("NET", "MCLR3"), ["R:R6:10k", "+5V"], 3)
    c.chain(("U3", 9), ["R:R7:680R", "LED:D4:red", "GND"], 3)

    # the socket is unplugged from the bridge and plugged into the new chip
    # U3 pins 13 (D+) = 49e, 12 (D-) = 50e
    c.chain(("U3", 13), ["NET:DPLUS"], 3)
    c.chain(("U3", 12), ["NET:DMINUS"], 3)
    c.chain(("J2", 3), ["NET:DPLUS"], 3)
    c.chain(("J2", 4), ["NET:DMINUS"], 3)

    # ... and so does the PICkit
    c.chain(("U3", 10), ["NET:PGD3"], 3)
    c.chain(("U3", 11), ["NET:PGC3"], 3)
    c.chain(("J1", 1), ["NET:MCLR3"], 3)
    c.chain(("J1", 4), ["NET:PGD3"], 3)
    c.chain(("J1", 5), ["NET:PGC3"], 3)

    # =========================================================================
    # Breadboard
    # =========================================================================
    b = Board(c)
    b.mb102(build=1, col=1, voltage="5 V")
    # U2 (bridge) placement
    b.ic("U2", 30, 1)
    # Build 1 power and decoupling
    b.wire("30f", "BP30", 1, "+5V")          # pin1 VDD
    b.wire("36e", "BN36", 1, "GND")          # pin8 VSS
    b.two("C1", "30f", "36e", 1)             # decoupling C1
    b.wire("30e", "TP30", 1, "+5V")          # pin14 VUSB3V3
    b.two("C2", "30e", "BN30", 1)            # VUSB3V3 capacitor
    b.two("R1", "33f", "TP33", 1)            # MCLR pull-up, on the reset strip (pin 4 = 33f)
    b.lead("J1", 1, "33j", 1, "MCLR", until=1)   # the PICkit is on the bridge in this build
    b.lead("J1", 3, "TN35", 1, "VSS")
    b.lead("J1", 4, "34e", 1, "PGD", until=1)    # pin 10 ICSPDAT = 34e
    b.lead("J1", 5, "33e", 1, "PGC", until=1)    # pin 11 ICSPCLK = 33e
    # heartbeat LED unit at column 38 (the gap right of the bridge)
    b.wire("36f", "38a", 1, "RC3")           # pin 7 = 36f
    b.two("R2", "38d", "38g", 1)
    b.two("D1", "38h", "BN38", 1)
    # USB-A breakout: VBUS and GND on the rails, D+/D- straight onto the chip's strips
    b.lead("J2", 1, "TP40", 1, "VBUS")
    b.lead("J2", 2, "TN40", 1, "GND")
    b.lead("J2", 3, "31e", 1, "D+", until=2)     # pin 13 = 31e
    b.lead("J2", 4, "32e", 1, "D-", until=2)     # pin 12 = 32e
    # ---- build 2: command chip U1
    b.ic("U1", 8, 2)
    b.wire("18h", "BP18", 2, "+5V")
    b.wire("19h", "BN19", 2, "GND")
    b.wire("16d", "TP16", 2, "+5V")
    b.wire("17d", "TN17", 2, "GND")
    b.two("C3", "18h", "19h", 2)
    b.two("C4", "16d", "17d", 2)
    b.two("R3", "8h", "BP8", 2)
    b.lead("J1", 1, "8j", 2, "MCLR", until=2)
    b.lead("J1", 4, "8d", 2, "PGD", until=2)
    b.lead("J1", 5, "9d", 2, "PGC", until=2)
    # UART crossover: both jumpers leave the bridge's bottom pins, run right to
    # the free corridor past U2 (columns 30-36), rise above the R1 reset pull-up
    # capsule, cross back left above the chips, then drop straight down onto U1's
    # two UART pins from above.  TX and RX use separate horizontal lanes so no run
    # touches either package, a component body, or the other jumper.
    b.wire("34f", "22d", 2, "UART_TX", lane=0,
           via=[("34f", 0, 27), ("38g", -12, 9), ("38b", -12, -27), ("22b", 0, -27)])
    b.wire("35f", "23d", 2, "UART_RX", lane=0,
           via=[("35f", 0, 9), ("37g", -6, -9), ("37b", -6, -9), ("23b", 0, -9)])
    # Console LEDs
    b.wire("26h", "28a", 2, "RD0")
    b.two("R4", "28d", "28g", 2)
    b.two("D2", "28h", "BN28", 2)
    b.wire("27h", "29a", 2, "RD1")
    b.two("R5", "29d", "29g", 2)
    b.two("D3", "29h", "BN29", 2)
    # ---- build 3: native USB device U3
    b.ic("U3", 48, 3)
    b.wire("48f", "BP48", 3, "+5V")
    b.wire("54e", "BN54", 3, "GND")
    b.two("C5", "48f", "54e", 3)
    b.wire("48e", "TP48", 3, "+5V")
    b.two("C6", "48e", "BN48", 3)
    b.two("R6", "51f", "TP51", 3)
    b.wire("53e", "58a", 3, "RC2")
    b.two("R7", "58d", "58g", 3)
    b.two("D4", "58h", "BN58", 3)
    b.lead("J1", 1, "51j", 3, "MCLR", until=3)
    b.lead("J1", 4, "52e", 3, "PGD", until=3)
    b.lead("J1", 5, "51e", 3, "PGC", until=3)
    b.lead("J2", 3, "49e", 3, "D+")
    b.lead("J2", 4, "50e", 3, "D-")
    return c, b


if __name__ == "__main__":
    c, b = month_08()
    for n in (1, 2, 3):
        pr = b.verify(n)
        print(f"Month 8 build {n}: {'OK' if not pr else 'PROBLEMS'}")
        for x in pr:
            print("   -", x)
