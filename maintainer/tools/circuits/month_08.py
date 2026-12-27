#!/usr/bin/env python3
"""
Month 8 - USB two ways (PIC16F1455 USB CDC bridge, PIC18F47K42, PIC16F1454 native USB).

Three builds:
  1. USB serial echo (PIC16F1455 bridge talking UART to PIC18F47K42)
  2. A PC command console (bridge passing commands)
  3. A native USB device (PIC16F1454)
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
    _picks(c, vdd=False)

    # U1: PIC18F47K42 (40-pin PDIP)
    n1 = {1: "MCLR", 11: "VDD", 12: "VSS", 19: "RD0 (LED)", 31: "VSS", 32: "VDD", 39: "RB6/PGC", 40: "RB7/PGD"}
    c.ic("U1", "PIC18F47K42-I/P", 40, "wide", n1, at=(330, 40),
         sides={1: "L", 11: "L", 12: "L", 31: "L", 32: "L", 39: "L", 40: "L", 19: "R"})

    # U2: PIC16F1455 (14-pin PDIP bridge)
    n2 = {1: "VDD", 2: "RA5", 3: "RA4", 4: "MCLR", 5: "RC5 (TX)", 6: "RC4 (RX)", 7: "RC3",
          8: "VSS", 9: "RC2", 10: "ICSPDAT", 11: "ICSPCLK", 12: "D-", 13: "D+", 14: "VUSB3V3"}
    c.ic("U2", "PIC16F1455-I/P", 14, "skinny", n2, at=(330, 600),
         sides={p: "L" for p in (1, 2, 3, 4, 5, 6, 7)} | {p: "R" for p in range(8, 15)})

    # U3: PIC16F1454 (14-pin PDIP native USB)
    n3 = {1: "VDD", 2: "RA5", 3: "RA4", 4: "MCLR", 5: "RC5", 6: "RC4", 7: "RC3",
          8: "VSS", 9: "RC2", 10: "ICSPDAT", 11: "ICSPCLK", 12: "D-", 13: "D+", 14: "VUSB3V3"}
    c.ic("U3", "PIC16F1454-I/P", 14, "skinny", n3, at=(330, 1100),
         sides={p: "L" for p in range(1, 8)} | {p: "R" for p in range(8, 15)})

    # Build 1 & 2: PIC18F47K42 + PIC16F1455 bridge
    for p in (11, 32): c.chain(("U1", p), ["+5V"], 1)
    for p in (12, 31): c.chain(("U1", p), ["GND"], 1)
    c.chain(("U1", 1), ["NET:MCLR"], 1); c.chain(("NET", "MCLR"), ["R:R1:10k", "+5V"], 1)
    c.decoupleIC(("U1", 11), ("U1", 12), "C:C1:100nF", 1)
    c.decoupleIC(("U1", 32), ("U1", 31), "C:C2:100nF", 1)
    c.chain(("U1", 40), ["NET:PGD"], 1); c.chain(("U1", 39), ["NET:PGC"], 1)
    c.chain(("J1", 1), ["NET:MCLR"], 1); c.chain(("J1", 3), ["GND"], 1)
    c.chain(("J1", 4), ["NET:PGD"], 1); c.chain(("J1", 5), ["NET:PGC"], 1)
    c.chain(("U1", 19), ["R:R2:680R", "LED:D1:green", "GND"], 1)

    # Bridge power & USB
    c.chain(("U2", 1), ["+5V"], 1)
    c.chain(("U2", 8), ["GND"], 1)
    c.decoupleIC(("U2", 1), ("U2", 8), "C:C3:100nF", 1)
    c.chain(("U2", 14), ["C:C4:1uF", "GND"], 1)
    c.chain(("U2", 13), ["USBBRK:D+"], 1)
    c.chain(("U2", 12), ["USBBRK:D-"], 1)
    # UART bridge connections
    c.chain(("U2", 5), ["U1", 25], 1) # TX to RX or similar
    c.chain(("U2", 6), ["U1", 26], 1) # RX to TX

    # Build 3: Native USB on PIC16F1454
    c.chain(("U3", 1), ["+5V"], 3)
    c.chain(("U3", 8), ["GND"], 3)
    c.decoupleIC(("U3", 1), ("U3", 8), "C:C5:100nF", 3)
    c.chain(("U3", 14), ["C:C6:1uF", "GND"], 3)
    c.chain(("U3", 13), ["USBBRK:D+"], 3)
    c.chain(("U3", 12), ["USBBRK:D-"], 3)
    c.chain(("U3", 5), ["R:R3:680R", "LED:D2:red", "GND"], 3)

    b = Board(c)
    b.ic("U1", 8, 1)
    b.ic("U2", 30, 1)
    b.ic("U3", 48, 3)
    b.mb102(build=1, col=1, voltage="5 V")

    # Wire placements
    b.wire("18j", "BP18", 1, "+5V")
    b.wire("19j", "BN19", 1, "GND")
    b.two("C1", "18i", "19i", 1)
    b.wire("16a", "TP16", 1, "+5V")
    b.wire("17a", "TN17", 1, "GND")
    b.two("C2", "16b", "17b", 1)
    b.two("R1", "8i", "BP8", 1)
    b.lead("J1", 1, "8j", 1, "MCLR")
    b.lead("J1", 3, "TN10", 1, "VSS")
    b.lead("J1", 4, "8c", 1, "PGD")
    b.lead("J1", 5, "9c", 1, "PGC")

    return c, b


if __name__ == "__main__":
    c, b = month_08()
    for n in (1, 2, 3):
        pr = b.verify(n)
        print(f"Month 8 build {n}: {'OK' if not pr else 'PROBLEMS'}")
        for x in pr: print("   -", x)
