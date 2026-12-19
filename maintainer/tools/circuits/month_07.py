#!/usr/bin/env python3
"""
Month 7 - Hardware SPI and I2C on AVR (ATmega328P, MCP23008 over TWI, MCP23S17 over SPI).

Three builds:
  1. TWI hello  - the MCP23008 (8-bit I2C expander) blinks one LED.
  2. SPI hello  - the MCP23S17 (16-bit SPI expander) blinks one LED.
  3. Both buses - all 16 LEDs make a bar graph that fills and empties.

Standalone: needs only mhc_draw (Circuit, Board).
"""
from mhc_draw import Circuit, Board

MONTH_07_BUILDS = {
    1: "Build 1 - TWI hello (the MCP23008)",
    2: "Build 2 - SPI hello (the MCP23S17)",
    3: "Build 3 - Both buses: 16 LEDs",
}


def _unit(b, src_hole, uc, r, d, build, label, **wire_kw):
    """One LED unit: chip wire into the top strip, resistor across the channel, LED to the bottom GND rail."""
    b.wire(src_hole, f"{uc}a", build, label, **wire_kw)
    b.two(r, f"{uc}d", f"{uc}g", build)
    b.two(d, f"{uc}h", f"BN{uc}", build)


def month_07():
    c = Circuit("Month 7")
    # ---- the programmer and the three chips ------------------------------------------------
    # Standard 6-pin AVR ISP header: 1 MISO, 2 VCC, 3 SCK, 4 MOSI, 5 RESET, 6 GND.
    # Pin 2 is not connected (the board powers the chip) - see the NC chain below.
    c.ic("J1", "ISP programmer", 6, "skinny",
         {1: "MISO", 2: "VCC", 3: "SCK", 4: "MOSI", 5: "RESET", 6: "GND"}, at=(20, 60),
         sides={p: "R" for p in range(1, 7)}, connector=True)
    n1 = {1: "RESET", 7: "VCC", 8: "GND", 16: "PB2 (CS)", 17: "PB3 (MOSI)", 18: "PB4 (MISO)",
          19: "PB5 (SCK)", 20: "AVCC", 22: "GND", 27: "PC4 (SDA)", 28: "PC5 (SCL)"}
    c.ic("U1", "ATmega328P-PU", 28, "skinny", n1, at=(330, 40),
         sides={p: "L" for p in (1, 7, 8, 20, 22)} | {p: "R" for p in (16, 17, 18, 19, 27, 28)})
    n2 = {1: "SCL", 2: "SDA", 3: "A2", 4: "A1", 5: "A0", 6: "RESET", 9: "VSS", 18: "VDD",
          10: "GP0", 11: "GP1", 12: "GP2", 13: "GP3", 14: "GP4", 15: "GP5", 16: "GP6", 17: "GP7"}
    c.ic("U2", "MCP23008-E/SP", 18, "skinny", n2, at=(330, 760),
         sides={p: "L" for p in (1, 2, 3, 4, 5, 6, 9, 18)} | {p: "R" for p in range(10, 18)})
    n3 = {9: "VDD", 10: "VSS", 11: "CS", 12: "SCK", 13: "SI", 14: "SO",
          15: "A0", 16: "A1", 17: "A2", 18: "RESET", 21: "GPA0", 22: "GPA1", 23: "GPA2",
          24: "GPA3", 25: "GPA4", 26: "GPA5", 27: "GPA6", 28: "GPA7"}
    c.ic("U3", "MCP23S17-E/SP", 28, "skinny", n3, at=(330, 1320),
         sides={p: "L" for p in (9, 10, 11, 12, 13, 14, 15, 16, 17, 18)} | {p: "R" for p in range(21, 29)})

    # ---- build 1: the ATmega328P board, the I2C bus and the MCP23008 ------------------------
    for p in (7, 20):
        c.chain(("U1", p), ["+5V"], 1)
    for p in (8, 22):
        c.chain(("U1", p), ["GND"], 1)
    c.decoupleIC(("U1", 7), ("U1", 8), "C:C1:100nF", 1)
    c.decoupleIC(("U1", 20), ("U1", 22), "C:C2:100nF", 1)
    c.chain(("U1", 1), ["NET:RESET"], 1)
    c.chain(("NET", "RESET"), ["R:R1:10k", "+5V"], 1)
    for jp, nm in ((1, "MISO"), (3, "SCK"), (4, "MOSI")):
        c.chain(("J1", jp), [f"NET:{nm}"], 1)
        c.chain(("U1", {1: 18, 3: 19, 4: 17}[jp]), [f"NET:{nm}"], 1)
    c.chain(("J1", 5), ["NET:RESET"], 1)
    c.chain(("J1", 6), ["GND"], 1)
    c.chain(("J1", 2), ["NC"], 1)               # VCC: the board powers the chip
    # TWI: two wires and two pull-up resistors
    c.chain(("U1", 27), ["NET:SDA"], 1)
    c.chain(("U1", 28), ["NET:SCL"], 1)
    c.chain(("NET", "SDA"), ["R:R2:4k7", "+5V"], 1)
    c.chain(("NET", "SCL"), ["R:R3:4k7", "+5V"], 1)
    # the MCP23008 at address 0x20 (A2, A1, A0 all to GND)
    c.chain(("U2", 18), ["+5V"], 1)
    c.chain(("U2", 9), ["GND"], 1)
    c.decoupleIC(("U2", 18), ("U2", 9), "C:C3:100nF", 1)
    for p in (3, 4, 5):
        c.chain(("U2", p), ["GND"], 1)
    c.chain(("U2", 6), ["NET:I2C_RESET"], 1)
    c.chain(("NET", "I2C_RESET"), ["R:R4:10k", "+5V"], 1)
    c.chain(("U2", 1), ["NET:SCL"], 1)
    c.chain(("U2", 2), ["NET:SDA"], 1)
    # GP0 drives D1 (the build-1 blink/heartbeat, drawn green) in build 1;
    # GP1..GP7 join in build 3, all drawn red (project colour).
    c.chain(("U2", 10), ["R:R6:680R", "LED:D1:green", "GND"], 1)
    for i, p in enumerate(range(11, 18)):
        c.chain(("U2", p), [f"R:R{7+i}:680R", f"LED:D{2+i}:red", "GND"], 3)

    # ---- build 2: the SPI bus and the MCP23S17 ----------------------------------------------
    c.chain(("U1", 16), ["NET:CS"], 2)
    c.chain(("U1", 19), ["NET:SCK"], 2)
    c.chain(("U1", 17), ["NET:MOSI"], 2)
    c.chain(("U1", 18), ["NET:MISO"], 2)
    c.chain(("U3", 9), ["+5V"], 2)
    c.chain(("U3", 10), ["GND"], 2)
    c.decoupleIC(("U3", 9), ("U3", 10), "C:C4:100nF", 2)
    for p in (15, 16, 17):
        c.chain(("U3", p), ["GND"], 2)
    c.chain(("U3", 18), ["NET:SPI_RESET"], 2)
    c.chain(("NET", "SPI_RESET"), ["R:R5:10k", "+5V"], 2)
    c.chain(("U3", 11), ["NET:CS"], 2)
    c.chain(("U3", 12), ["NET:SCK"], 2)
    c.chain(("U3", 13), ["NET:MOSI"], 2)
    c.chain(("U3", 14), ["NET:MISO"], 2)
    # GPA0 drives D9 in build 2; GPA1..GPA7 join in build 3, all drawn red.
    c.chain(("U3", 21), ["R:R14:680R", "LED:D9:red", "GND"], 2)
    for i, p in enumerate(range(22, 29)):
        c.chain(("U3", p), [f"R:R{15+i}:680R", f"LED:D{10+i}:red", "GND"], 3)

    # ---- the board --------------------------------------------------------------------------
    b = Board(c)
    b.ic("U1", 8, 1)          # 28-pin ATmega328P, columns 8-21
    b.ic("U2", 22, 1)         # 18-pin MCP23008, columns 22-30
    b.ic("U3", 39, 2)         # 28-pin MCP23S17, columns 39-52
    b.mb102(build=1, col=1, voltage="5 V")

    # U1 power and decoupling (same holes as Month 1's AVR track)
    b.wire("14h", "BP14", 1, "+5V")          # pin 7 VCC
    b.wire("15h", "BN15", 1, "GND")          # pin 8 GND
    b.two("C1", "14g", "15g", 1)
    b.wire("16c", "TP16", 1, "+5V")          # pin 20 AVCC
    b.wire("14c", "TN14", 1, "GND")          # pin 22 GND
    b.two("C2", "16d", "14d", 1)
    # reset and the ISP leads
    b.two("R1", "8i", "BP8", 1)
    b.lead("J1", 5, "8h", 1, "RESET")
    b.lead("J1", 1, "18c", 1, "MISO")
    b.lead("J1", 3, "17c", 1, "SCK")
    b.lead("J1", 4, "19c", 1, "MOSI")
    b.lead("J1", 6, "TN10", 1, "GND")          # right of the MB102, which covers columns 1-7
    # TWI pull-ups stand on the chip's own SDA/SCL strips (column 9 = pin 27 PC4,
    # column 8 = pin 28 PC5), right of the MB102, so no part sits on the module PCB.
    # A strip joins rows a-e, so the resistor leg and the chip pin need no jumper.
    b.two("R2", "9a", "TP9", 1)
    b.two("R3", "8a", "TP8", 1)
    # the I2C bus runs to the MCP23008 (pin 2 SDA = 23f, pin 1 SCL = 22f).  U1 and U2
    # sit shoulder to shoulder, so the bus leaves over the top of the chips and comes
    # back down on the right: SCL drops through the 6 px slot between the two packages,
    # SDA goes round U2's right-hand end.  Neither wire touches the MB102 PCB.
    b.wire("8e", "22f", 1, "SCL", lane=0,
           via=[("8e", 6, -62), ("21e", 9, -62), ("21e", 9, 96), ("22e", 6, 96), ("22e", 6, 54)])
    b.wire("9e", "23f", 1, "SDA", lane=0,
           via=[("9e", 12, -48), ("31e", -9, -48), ("31e", -9, 100), ("23e", 6, 100),
                ("23e", 6, 54)])
    # MCP23008 power, address and reset.  C3 sits in column 22, so +5V goes round it
    # on the left and enters the rail at column 21.
    b.wire("22d", "TP21", 1, "+5V", via=["21d"], lane=[-6, -6])          # pin 18 VDD
    b.wire("30i", "BN30", 1, "GND")          # pin 9 VSS
    b.two("C3", "22c", "TN22", 1)
    b.wire("24i", "BN24", 1, "GND")          # pin 3 A2
    b.wire("25i", "BN25", 1, "GND")          # pin 4 A1
    b.wire("26i", "BN26", 1, "GND")          # pin 5 A0
    b.two("R4", "27i", "BP27", 1)            # pin 6 RESET pull-up
    # eight LED units on GP0..GP7, columns 31-38
    for i, ph in enumerate(("30e", "29e", "28e", "27e", "26e", "25e", "24e", "23e")):
        _unit(b, ph, 31 + i, f"R{6+i}", f"D{1+i}", 1 if i == 0 else 3, f"GP{i}")

    # ---- build 2: the SPI bus to the MCP23S17 ------------------------------------------------
    # The bus leaves U1 above the chips, drops between the LED resistors (columns 31-34)
    # and runs under the memories to U3's bottom pins, so no wire crosses a body.
    b.wire("20e", "49f", 2, "CS", via=["31f", "46g", "49f"], lane=[-6, 9, 24, 0, 14, 0])  # U1 pin 16 (PB2) to U3 pin 11
    b.wire("17e", "50f", 2, "SCK", via=["32f", "50f"], lane=[-30, 9, 42])   # U1 pin 19 (PB5) to U3 pin 12
    b.wire("19e", "51f", 2, "MOSI", via=["33f", "51f"], lane=[-12, 9, 48])  # U1 pin 17 (PB3) to U3 pin 13
    b.wire("18e", "52f", 2, "MISO", via=["34f", "52f"], lane=[-24, 9, 60])  # U1 pin 18 (PB4) to U3 pin 14
    b.wire("47i", "BP47", 2, "+5V")          # pin 9 VDD
    b.wire("48i", "BN48", 2, "GND")          # pin 10 VSS
    b.two("C4", "47g", "48g", 2)
    b.wire("52e", "TN52", 2, "GND")          # pin 15 A0
    b.wire("51e", "TN51", 2, "GND")          # pin 16 A1
    b.wire("50e", "TN50", 2, "GND")          # pin 17 A2
    b.two("R5", "49d", "TP49", 2)            # pin 18 RESET pull-up
    # eight LED units on GPA0..GPA7, columns 53-60.  GPA1..GPA7 must cross R5's column,
    # so each takes its own lane above the resistors and drops onto row a.
    _gpa = {0: dict(via=["46b", "53b"], lane=[0, -36, 0]),   # above R5's body
            1: dict(via=["45b", "54b"], lane=[0, 6, 0]),
            2: dict(via=["44b", "55b"], lane=[0, 12, 0]),
            3: dict(via=["43b", "56b"], lane=[0, 24, 0]),
            4: dict(via=["42b", "57b"], lane=[0, 30, 0]),
            5: dict(via=["41b", "58b"], lane=[0, 42, 6]),
            6: dict(via=["40b", "59b"], lane=[0, 48, 6]),
            7: dict(via=["39b", "60b"], lane=[0, -42, 0])}
    for i, ph in enumerate(("46e", "45e", "44e", "43e", "42e", "41e", "40e", "39e")):
        _unit(b, ph, 53 + i, f"R{14+i}", f"D{9+i}", 2 if i == 0 else 3, f"GPA{i}", **_gpa.get(i, {}))
    return c, b


if __name__ == "__main__":
    c, b = month_07()
    for n in (1, 2, 3):
        problems = b.verify(n)
        print(f"Month 7 build {n}: {'OK - breadboard matches schematic' if not problems else 'PROBLEMS'}")
        for p in problems:
            print("   -", p)
