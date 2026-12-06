#!/usr/bin/env python3
"""
Month 6 - SPI memory (PIC24FJ64GA002, 3.3 V, hardware SPI with pin mapping; 25LC1024 SPI EEPROM, 23LC1024 SPI SRAM).

Standalone: needs only mhc_draw (Circuit, Board).  Provides month6() -> (circuit, board) and MONTH_06_BUILDS.
"""
from mhc_draw import Circuit, Board
from ._helpers import _picks

MONTH_06_BUILDS = {1: "Build 1 - Hello, SPI (the EEPROM)", 2: "Build 2 - The SRAM", 3: "Build 3 - Fast and slow memory"}


def _unit(b, src_hole, uc, r, d, build, label, **wire_kw):
    """An LED unit: wire from a chip pin to (uc,a); resistor across the centre channel; LED to the bottom GND rail."""
    b.wire(src_hole, f"{uc}a", build, label, **wire_kw)
    b.two(r, f"{uc}d", f"{uc}g", build)
    b.two(d, f"{uc}h", f"BN{uc}", build)


def month_06():
    c = Circuit("Month 6"); c.supply_label = "+3.3 V"
    c.ic("J1", "PICkit 3 ICSP", 5, "skinny", {1: "MCLR", 2: "VDD", 3: "VSS", 4: "PGD", 5: "PGC"}, at=(20, 60),
         sides={1: "R", 2: "R", 3: "R", 4: "R", 5: "R"}, connector=True)
    n1 = {1: "MCLR", 2: "RA0 (heartbeat)", 3: "RA1 (button)", 4: "RB0 (PGED1)", 5: "RB1 (PGEC1)", 7: "RB3 (CS SRAM)", 8: "VSS",
          11: "RB4 (CS EEPROM)", 13: "VDD", 14: "RB5 (SCK1)", 15: "RB6 (SDO1)", 16: "RB7 (SDI1)", 17: "RB8", 18: "RB9",
          19: "VSS", 20: "VCAP", 21: "RB10", 22: "RB11", 23: "RB12", 24: "RB13", 25: "RB14", 26: "RB15", 27: "AVSS", 28: "AVDD"}
    c.ic("U1", "PIC24FJ64GA002-I/SP", 28, "skinny", n1, at=(330, 40),
         sides={p: "L" for p in (1, 3, 4, 5, 7, 8, 11, 13, 14, 15, 16, 19, 20, 27, 28)} | {p: "R" for p in (2, 17, 18, 21, 22, 23, 24, 25, 26)})
    n2 = {1: "CS", 2: "SO", 3: "WP", 4: "VSS", 5: "SI", 6: "SCK", 7: "HOLD", 8: "VCC"}
    c.ic("U2", "25LC1024-I/P (EEPROM)", 8, "skinny", n2, at=(330, 860), sides={p: "L" for p in range(1, 9)})
    n3 = {1: "CS", 2: "SO", 3: "SIO2", 4: "VSS", 5: "SI", 6: "SCK", 7: "HOLD", 8: "VCC"}
    c.ic("U3", "23LC1024-I/P (SRAM)", 8, "skinny", n3, at=(330, 1280), sides={p: "L" for p in range(1, 9)})

    _picks(c, vdd=False)          # board is powered by the MB102: no PICkit VDD lead

    # ---- build 1: the board, the eight LEDs and the EEPROM
    for p in (13, 28): c.chain(("U1", p), ["+5V"], 1)
    for p in (8, 19, 27): c.chain(("U1", p), ["GND"], 1)
    c.chain(("U1", 20), ["C:C2:10uF", "GND"], 1)
    c.chain(("NET", "+5V"), ["C:C1:100nF", "GND"], 1)
    c.chain(("U1", 1), ["NET:MCLR"], 1); c.chain(("NET", "MCLR"), ["R:R1:10k", "+5V"], 1)
    c.chain(("U1", 4), ["NET:PGD"], 1); c.chain(("U1", 5), ["NET:PGC"], 1)
    c.chain(("J1", 1), ["NET:MCLR"], 1); c.chain(("J1", 3), ["GND"], 1)
    c.chain(("J1", 4), ["NET:PGD"], 1); c.chain(("J1", 5), ["NET:PGC"], 1)
    c.chain(("U1", 2), ["R:R2:330R", "LED:D1:red", "GND"], 1)
    for i, p in enumerate((17, 18, 21, 22, 23, 24, 25, 26)):
        c.chain(("U1", p), [f"R:R{3+i}:330R", f"LED:D{2+i}:red", "GND"], 1)
    c.chain(("U1", 14), ["NET:SCK"], 1); c.chain(("U1", 15), ["NET:MOSI"], 1); c.chain(("U1", 16), ["NET:MISO"], 1)
    c.chain(("U1", 11), ["NET:CS_EE"], 1)
    c.chain(("U2", 8), ["+5V"], 1); c.chain(("U2", 3), ["+5V"], 1); c.chain(("U2", 7), ["+5V"], 1); c.chain(("U2", 4), ["GND"], 1)
    c.chain(("NET", "+5V"), ["C:C3:100nF", "GND"], 1)
    c.chain(("U2", 1), ["NET:CS_EE"], 1); c.chain(("U2", 2), ["NET:MISO"], 1)
    c.chain(("U2", 5), ["NET:MOSI"], 1); c.chain(("U2", 6), ["NET:SCK"], 1)
    # ---- build 2: the SRAM shares the three data wires
    c.chain(("U1", 7), ["NET:CS_SR"], 2)
    for p in (8, 3, 7): c.chain(("U3", p), ["+5V"], 2)
    c.chain(("U3", 4), ["GND"], 2); c.chain(("NET", "+5V"), ["C:C4:100nF", "GND"], 2)
    c.chain(("U3", 1), ["NET:CS_SR"], 2); c.chain(("U3", 2), ["NET:MISO"], 2)
    c.chain(("U3", 5), ["NET:MOSI"], 2); c.chain(("U3", 6), ["NET:SCK"], 2)
    # ---- build 3: the button
    c.chain(("U1", 3), ["NET:BTN"], 3); c.chain(("NET", "BTN"), ["R:R11:10k", "+5V"], 3); c.chain(("NET", "BTN"), ["SW:SW1:VIEW", "GND"], 3)

    b = Board(c)
    b.ic("U1", 8, 1); b.ic("U2", 24, 1); b.ic("U3", 29, 2)
    # MB102 power supply at left end of rails (column 1) - powers all builds
    b.mb102(build=1, col=1, voltage="3.3 V")
    # No rail bridges: the MB102 feeds all four rails and the rails are continuous.
    # the PIC24 (same as Month 5)
    b.wire("20j", "BP20", 1, "+5V"); b.two("C1", "20i", "BN20", 1); b.wire("15j", "BN15", 1, "GND")
    b.wire("17b", "TN17", 1, "GND"); b.two("C2", "16b", "TN16", 1)
    b.wire("8b", "TP8", 1, "+5V"); b.wire("9b", "TN9", 1, "GND")
    b.two("R1", "8i", "BP8", 1); b.lead("J1", 1, "8j", 1, "MCLR")
    # J1 header (6 pins, pin 2 and 6 are NC when vdd=False)
    b.lead("J1", 3, "TN10", 1, "VSS"); b.lead("J1", 4, "11j", 1, "PGD"); b.lead("J1", 5, "12j", 1, "PGC")
    # RA0 is a long haul from U1 to R2/D1 at the far right.  It drops to row h,
    # runs under U1 and the memories in the gap between U3 and R3, then climbs
    # into 45a from below.  See LAYER-B-LOG.md.
    _unit(b, "9h", 45, "R2", "D1", 1, "RA0", via=["33h", "33a"], lane=[-9, 9, -9])
    # eight LEDs on RB8..RB15 (pins 17, 18, 21..26), to the right of the memories
    # RB12..RB15 pass C2, so they drop into the corridor between rows b and e and
    # each takes its own lane across to its LED column.
    _fan = {4: dict(via=["13c"], lane=[0, -6, 0]),
            5: dict(via=["12c"], lane=[0, 6, 0]),
            6: dict(via=["11c"], lane=[0, 12, 0]),
            7: dict(via=["10c"], lane=[0, 24, 0])}
    for i, ph in enumerate(("19b", "18b", "15b", "14b", "13b", "12b", "11b", "10b")):
        _unit(b, ph, 35 + i, f"R{3+i}", f"D{2+i}", 1, f"RB{8+i}", **_fan.get(i, {}))
    # the EEPROM (c0=24): pin 1 CS, 2 SO, 3 WP, 4 VSS | 8 VCC, 7 HOLD, 6 SCK, 5 SI
    # +5V reaches the top rail one column left of C3.
    b.wire("24b", "TP24", 1, "+5V", via=["23b", "TP23"], lane=[6, -9, 6]); b.wire("25b", "TP25", 1, "+5V"); b.wire("26i", "BP26", 1, "+5V"); b.wire("27i", "BN27", 1, "GND")
    b.two("C3", "24c", "TN24", 1)
    # CS runs straight under U1 instead of sagging into SCK's riser; SCK climbs
    # the U1/U2 gap, crosses high, then drops onto 26b; MOSI and MISO take their
    # own lanes around C3 and U2.
    b.wire("18h", "24h", 1, "CS EEPROM", via=["21h"], lane=[6, 6])
    b.wire("21i", "26b", 1, "SCK", via=["22e", "26e"], lane=[9, 9, -48, 0])
    b.wire("21b", "27b", 1, "MOSI", via=["21d", "27d"], lane=[-9, 12, 0])
    b.wire("20c", "25g", 1, "MISO", via=["23c", "23g"], lane=[9, 6, -9])
    # the SRAM (c0=29): pin 1 CS, 2 SO, 3 SIO2, 4 VSS | 8 VCC, 7 HOLD, 6 SCK, 5 SI
    b.wire("29b", "TP29", 2, "+5V", via=["28b", "TP28"], lane=[6, -9, 6]); b.wire("30b", "TP30", 2, "+5V"); b.wire("31i", "BP31", 2, "+5V"); b.wire("32i", "BN32", 2, "GND")
    b.two("C4", "29c", "TN29", 2)
    b.wire("14h", "29h", 2, "CS SRAM", via=["20h"], lane=[9, 9]); b.wire("26c", "31c", 2, "SCK"); b.wire("27c", "32c", 2, "MOSI"); b.wire("25h", "30g", 2, "MISO")
    # the button
    # switch moved to far right (columns 46/48) clear of the MB102 and the SPI/SRAM area
    b.switch("SW1", 46, 3)
    b.wire("46a", "TN46", 3, "GND")
    # RA1 signal: from switch leg at 48g, run left on row g past all parts to 10h
    b.wire("48g", "10h", 3, "RA1", via=["10g"], lane=[-5, -5])
    b.two("R11", "10i", "BP10", 3)
    return c, b


if __name__ == "__main__":
    c, b = month_06()
    for n in (1, 2, 3):
        pr = b.verify(n)
        print(f"Month 6 build {n}: {'OK - breadboard matches schematic' if not pr else 'PROBLEMS'}")
        for x in pr: print("   -", x)
