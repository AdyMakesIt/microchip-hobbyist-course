#!/usr/init/env python3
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
    n1 = {1: "MCLR", 11: "VDD", 12: "VSS", 19: "RD0 (LED)", 25: "RC6 (TX1)", 26: "RC7 (RX1)", 31: "VSS", 32: "VDD", 39: "RB6/PGC", 40: "RB7/PGD"}
    c.ic("U1", "PIC18F47K42-I/P", 40, "wide", n1, at=(330, 40),
         sides={1: "L", 11: "L", 12: "L", 25: "L", 26: "L", 31: "L", 32: "L", 39: "L", 40: "L", 19: "R"})

    # U2: PIC16F1455 (14-pin PDIP bridge)
    n2 = {1: "VDD", 2: "RA5", 3: "RA4", 4: "MCLR", 5: "RC5 (TX)", 6: "RC4 (RX)", 7: "RC3",
          8: "VSS", 9: "RC2", 10: "ICSPDAT", 11: "ICSPCLK", 12: "D-", 13: "D+", 14: "VUSB3V3"}
    c.ic("U2", "PIC16F1455-I/P", 14, "skinny", n2, at=(330, 600),
         sides={p: "L" for p in range(1, 8)} | {p: "R" for p in range(8, 15)})

    # U3: PIC16F1454 (14-pin PDIP native USB)
    n3 = {1: "VDD", 2: "RA5", 3: "RA4", 4: "MCLR", 5: "RC5", 6: "RC4", 7: "RC3",
          8: "VSS", 9: "RC2", 10: "ICSPDAT", 11: "ICSPCLK", 12: "D-", 13: "D+", 14: "VUSB3V3"}
    c.ic("U3", "PIC16F1454-I/P", 14, "skinny", n3, at=(330, 1100),
         sides={p: "L" for p in range(1, 8)} | {p: "R" for p in range(8, 15)})

    # J2: USB breakout adapter (connector IC)
    c.ic("J2", "USB breakout", 4, "skinny", {1: "VBUS", 2: "GND", 3: "D+", 4: "D-"},
         at=(20, 600), sides={p: "R" for p in range(1, 5)}, connector=True)

    # Build 1 & 2: PIC18F47K42 + PIC16F1455 bridge
    for p in (11, 32): c.chain(("U1", p), ["+5V"], 1)
    for p in (12, 31): c.chain(("U1", p), ["GND"], 1)
    c.chain(("U1", 1), ["NET:MCLR"], 1); c.chain(("NET", "MCLR"), ["R:R1:10k", "+5V"], 1)
    c.decoupleIC(("U1", 11), ("U1", 12), "C:C1:100nF", 1)
    c.decoupleIC(("U1", 32), ("U1", 31), "C:C2:100nF", 1)
    
    # ICSP on U2 for builds 1 & 2 (bridge configuration), moved to U1 in build 3
    c.chain(("U2", 4), ["NET:U2_MCLR"], 1); c.chain(("NET", "U2_MCLR"), ["R:R3:10k", "+5V"], 1)
    c.chain(("J1", 1), ["NET:U2_MCLR"], 1, until=2)
    c.chain(("J1", 3), ["GND"], 1)
    c.chain(("J1", 4), ["NET:U2_PGD"], 1, until=2); c.chain(("U2", 10), ["NET:U2_PGD"], 1, until=2)
    c.chain(("J1", 5), ["NET:U2_PGC"], 1, until=2); c.chain(("U2", 11), ["NET:U2_PGC"], 1, until=2)

    c.chain(("U1", 40), ["NET:PGD"], 3); c.chain(("U1", 39), ["NET:PGC"], 3)
    c.chain(("J1", 1), ["NET:MCLR"], 3); c.chain(("NET", "MCLR"), ["R:R1:10k", "+5V"], 3)
    c.chain(("J1", 4), ["NET:PGD"], 3); c.chain(("J1", 5), ["NET:PGC"], 3)

    c.chain(("U1", 19), ["R:R2:680R", "LED:D1:green", "GND"], 1)

    # Bridge power & USB
    c.chain(("U2", 1), ["+5V"], 1)
    c.chain(("U2", 8), ["GND"], 1)
    c.decoupleIC(("U2", 1), ("U2", 8), "C:C3:100nF", 1)
    c.chain(("U2", 14), ["C:C4:1uF", "GND"], 1)
    c.chain(("U2", 13), ["NET:USB_D+"], 1); c.chain(("J2", 3), ["NET:USB_D+"], 1)
    c.chain(("U2", 12), ["NET:USB_D-"], 1); c.chain(("J2", 4), ["NET:USB_D-"], 1)
    c.chain(("J2", 1), ["+5V"], 1); c.chain(("J2", 2), ["GND"], 1)

    # UART bridge connections
    c.chain(("U2", 5), ["NET:UART_TX"], 1); c.chain(("U1", 26), ["NET:UART_TX"], 1)  # U2 TX -> U1 RX1
    c.chain(("U2", 6), ["NET:UART_RX"], 1); c.chain(("U1", 25), ["NET:UART_RX"], 1)  # U2 RX <- U1 TX1

    # Build 3: Native USB on PIC16F1454
    c.chain(("U3", 1), ["+5V"], 3)
    c.chain(("U3", 8), ["GND"], 3)
    c.decoupleIC(("U3", 1), ("U3", 8), "C:C5:100nF", 3)
    c.chain(("U3", 14), ["C:C6:1uF", "GND"], 3)
    c.chain(("U3", 13), ["NET:USB_D+"], 3); c.chain(("J2", 3), ["NET:USB_D+"], 3)
    c.chain(("U3", 12), ["NET:USB_D-"], 3); c.chain(("J2", 4), ["NET:USB_D-"], 3)
    c.chain(("U3", 5), ["R:R4:680R", "LED:D2:red", "GND"], 3)
    c.chain(("U3", 4), ["NET:U3_MCLR"], 3); c.chain(("NET", "U3_MCLR"), ["R:R5:10k", "+5V"], 3)
    c.chain(("J1", 1), ["NET:U3_MCLR"], 3, until=3)
    c.chain(("U3", 10), ["NET:U3_PGD"], 3, until=3); c.chain(("J1", 4), ["NET:U3_PGD"], 3, until=3)
    c.chain(("U3", 11), ["NET:U3_PGC"], 3, until=3); c.chain(("J1", 5), ["NET:U3_PGC"], 3, until=3)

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
    b.two("R1", "8i", "BP8", 3) # U1 MCLR pull-up in build 3
    
    # ICSP lead connections for U2 (builds 1-2) and U1/U3 (build 3)
    b.lead("J1", 1, "30j", 1, "MCLR", until=2) # U2 pin 4 is 30j
    b.lead("J1", 3, "TN10", 1, "VSS")
    b.lead("J1", 4, "30c", 1, "PGD", until=2)  # U2 pin 10 is 30c
    b.lead("J1", 5, "31c", 1, "PGC", until=2)  # U2 pin 11 is 31c
    b.two("R3", "30i", "BP30", 1)             # U2 MCLR pull-up

    # Build 3 ICSP leads to U1
    b.lead("J1", 1, "8j", 3, "MCLR")
    b.lead("J1", 4, "8c", 3, "PGD")
    b.lead("J1", 5, "9c", 3, "PGC")
    b.two("R1", "8i", "BP8", 1)

    return c, b


if __name__ == "__main__":
    c, b = month_08()
    for n in (1, 2, 3):
        pr = b.verify(n)
        print(f"Month 8 build {n}: {'OK' if not pr else 'PROBLEMS'}")
        for x in pr: print("   -", x)
