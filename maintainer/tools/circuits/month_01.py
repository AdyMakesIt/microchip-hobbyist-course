#!/usr/bin/env python3
"""Circuit definitions for Month 1: schematic chains + breadboard holes."""
from mhc_draw import Circuit, Board
from ._helpers import _picks

# ---------------------------------------------------------------------------------
# MONTH 1, AVR TRACK - ATmega328P electronic dice (programmed through an ISP programmer)
# ---------------------------------------------------------------------------------
MONTH_01_AVR_BUILDS = {1: "AVR Build 1 - Blink an LED", 2: "AVR Build 2 - Add the button", 3: "AVR Build 3 - The dice (seven LEDs)"}

def month_01_avr():
    c = Circuit("Month 1 AVR")
    # Standard 6-pin AVR ISP header - the same numbering the setup page prints:
    # 1 MISO, 2 VCC, 3 SCK, 4 MOSI, 5 RESET, 6 GND.  Pin 2 is deliberately NOT
    # connected (the breadboard supply powers the chip), so it gets an NC chain:
    # the schematic prints "2 VCC" with the not-connected X, and the header does
    # not look like a 5-pin plug.
    c.ic("J1", "ISP programmer", 6, "skinny",
         {1: "MISO", 2: "VCC", 3: "SCK", 4: "MOSI", 5: "RESET", 6: "GND"}, at=(20, 60),
         sides={p: "R" for p in range(1, 7)}, connector=True)
    names = {1: "RESET", 2: "PD0", 3: "PD1", 4: "PD2", 5: "PD3", 6: "PD4", 7: "VCC", 8: "GND", 11: "PD5", 12: "PD6",
             17: "MOSI (PB3)", 18: "MISO (PB4)", 19: "SCK (PB5)", 20: "AVCC", 22: "GND", 23: "PC0"}
    c.ic("U1", "ATmega328P-PU", 28, "skinny", names, at=(330, 40),
         sides={p: "L" for p in (1, 7, 8, 17, 18, 19, 20, 22, 23)} | {p: "R" for p in (2, 3, 4, 5, 6, 11, 12)})
    for p in (7, 20): c.chain(("U1", p), ["+5V"], 1)
    for p in (8, 22): c.chain(("U1", p), ["GND"], 1)
    c.decoupleIC(("U1", 7), ("U1", 8), "C:C1:100nF", 1)
    c.decoupleIC(("U1", 20), ("U1", 22), "C:C2:100nF", 1)          # AVCC decoupling (added after bench feedback)
    c.chain(("U1", 1), ["NET:RESET"], 1)
    c.chain(("NET", "RESET"), ["R:R1:10k", "+5V"], 1)
    c.chain(("J1", 5), ["NET:RESET"], 1)
    for jp, up, nm in ((1, 18, "MISO"), (3, 19, "SCK"), (4, 17, "MOSI")):
        c.chain(("J1", jp), [f"NET:{nm}"], 1); c.chain(("U1", up), [f"NET:{nm}"], 1)
    c.chain(("J1", 6), ["GND"], 1)
    c.chain(("J1", 2), ["NC"], 1)      # VCC: the board powers the chip

    # Build 1 blinks D4 (the heartbeat LED, drawn green); Build 3 adds the rest
    # of the dice LEDs, all drawn red (the default project colour).
    c.chain(("U1", 2), ["LED:D1:red", "R:R2:680R", "GND"], 3)
    c.chain(("U1", 3), ["LED:D2:red", "R:R3:680R", "GND"], 3)
    c.chain(("U1", 4), ["LED:D3:red", "R:R4:680R",  "GND"], 3)
    c.chain(("U1", 5), ["LED:D4:green", "R:R5:680R",  "GND"], 1)
    c.chain(("U1", 6), ["LED:D5:red", "R:R6:680R",  "GND"], 3)
    c.chain(("U1", 11), ["LED:D6:red", "R:R7:680R", "GND"], 3)
    c.chain(("U1", 12), ["LED:D7:red", "R:R8:680R", "GND"], 3)
    
    # Switch: Build 2 adds the button, which connects PD0 to GND when pressed.
    c.chain(("U1", 23), ["SW:SW1:ROLL", "GND"], 2)

    b = Board(c)
    # IC at column 8 (MB102 occupies cols 1-7, hangs off left end)
    b.ic("U1", 8, 1)
    # MB102 power supply at left end of rails (column 1) - powers all builds, hangs off left end
    b.mb102(build=1, col=1, voltage="5 V")
    # power pins - chip power from rails (no rail bridging needed; breadboard has continuous rails)
    b.wire("14h", "BP14", 1, "+5V"); b.wire("15h", "BN15", 1, "GND"); b.two("C1", "14g", "15g", 1)
    b.wire("16c", "TP16", 1, "+5V"); b.wire("14c", "TN14", 1, "GND"); b.two("C2", "16d", "14d", 1)
    b.two("R1", "8i", "BP8", 1)
    b.lead("J1", 5, "8h", 1, "RESET"); b.lead("J1", 1, "18c", 1, "MISO"); b.lead("J1", 3, "17c", 1, "SCK")
    b.lead("J1", 4, "19c", 1, "MOSI"); b.lead("J1", 6, "TN35", 1, "GND")

    # D1 (Build 3, PD0): top-left (cols 26-27, top row e)
    b.wire("9j", "26d", 3, "PD0", via=["25j", "25d"], lane=[-13, -9, -5])
    b.two("D1", "26e", "27e", 3)
    b.two("R2", "27d", "TN27", 3)

    # D2 (Build 3, PD1): mid-left (col 28, vertical across the gap)
    b.wire("10j", "28h", 3, "PD1")
    b.two("D2", "28f", "28e", 3)
    b.two("R3", "28d", "TN28", 3)

    # D3 (Build 3, PD2): bottom-left (cols 26-27, bottom row f)
    b.wire("11j", "26g", 3, "PD2", via=["25j", "25g"], lane=[-9, 11, -5])
    b.two("D3", "26f", "27f", 3)
    b.two("R4", "27g", "BN27", 3)

    # D4 (Build 1 centre blink LED, PD3): centre (col 29, vertical across the gap)
    b.wire("12j", "29j", 1, "PD3")
    b.two("R5", "29d", "TN29", 1)
    b.two("D4", "29f", "29e", 1)

    # D5 (Build 3, PD4): top-right (cols 31-32, top row e)
    b.wire("13j", "31d", 3, "PD4", via=["25j", "25d"], lane=[-9, 5, -13])
    b.two("D5", "31e", "32e", 3)
    b.two("R6", "32d", "TN32", 3)

    # D6 (Build 3, PD5): mid-right (col 30, vertical across the gap)
    b.wire("18j", "30j", 3, "PD5")
    b.two("D6", "30f", "30e", 3)
    b.two("R7", "30d", "TN30", 3)

    # D7 (Build 3, PD6): bottom-right (cols 31-32, bottom row f)
    b.wire("19j", "31g", 3, "PD6")
    b.two("D7", "31f", "32f", 3)
    b.two("R8", "32g", "BN32", 3)
    
    b.switch("SW1", 22, 2, flip=True); b.wire("22d", "13c", 2, "PC0"); b.wire("24g", "BN24", 2, "GND")
    return c, b

# ---------------------------------------------------------------------------------
# MONTH 1 - PIC Track PIC16F18857 electronic dice
# ---------------------------------------------------------------------------------
MONTH_01_PIC_BUILDS = {1: "PIC Build 1 - Blink an LED", 2: "PIC Build 2 - Add the button", 3: "PIC Build 3 - The dice (seven LEDs)"}

def month_01_pic():
    c = Circuit("Month 1 PIC")
    _picks(c, vdd=False)          # board is powered by the MB102: no PICkit VDD lead
    c.ic("U1", "PIC16F18857-I/SP", 28, "skinny",
         {1: "MCLR", 2: "RA0", 8: "VSS", 11: "RC0", 12: "RC1", 13: "RC2", 14: "RC3", 15: "RC4", 16: "RC5",
          17: "RC6", 19: "VSS", 20: "VDD", 27: "RB6/PGC", 28: "RB7/PGD"}, at=(330, 40),
         sides={1: "L", 2: "L", 8: "L", 19: "L", 20: "L", 27: "L", 28: "L",
                11: "R", 12: "R", 13: "R", 14: "R", 15: "R", 16: "R", 17: "R"})
    # --- build 1
    c.chain(("U1", 20), ["+5V"], 1)
    c.chain(("U1", 8), ["GND"], 1)
    c.chain(("U1", 19), ["GND"], 1)
    c.chain(("U1", 1), ["NET:MCLR"], 1)
    c.chain(("NET", "MCLR"), ["R:R1:10k", "+5V"], 1)
    c.decoupleIC(("U1", 20), ("U1", 19), "C:C1:100nF", 1)
    c.chain(("U1", 28), ["NET:PGD"], 1)
    c.chain(("U1", 27), ["NET:PGC"], 1)
    c.chain(("J1", 1), ["NET:MCLR"], 1)
    c.chain(("J1", 3), ["GND"], 1)
    c.chain(("J1", 4), ["NET:PGD"], 1)
    c.chain(("J1", 5), ["NET:PGC"], 1)
    c.chain(("U1", 11), ["LED:D1:red", "R:R2:680R",  "GND"], 3)
    c.chain(("U1", 12), ["LED:D2:red", "R:R3:680R", "GND"], 3)
    c.chain(("U1", 13), ["LED:D3:red", "R:R4:680R",  "GND"], 3)
    c.chain(("U1", 14), ["LED:D4:green", "R:R5:680R", "GND"], 1)
    c.chain(("U1", 15), ["LED:D5:red", "R:R6:680R",  "GND"], 3)
    c.chain(("U1", 16), ["LED:D6:red", "R:R7:680R", "GND"], 3)
    c.chain(("U1", 17), ["LED:D7:red", "R:R8:680R", "GND"], 3)
    # --- build 2
    c.chain(("U1", 2), ["SW:SW1:ROLL", "GND"], 2)

    b = Board(c)
    # Same breadboard layout as the AVR track: chip at column 8, MB102 at column 1, the seven LED
    # units and the button in the same holes.  Only the far end of each signal wire differs, because
    # the PIC's LED pins (11-17) sit in different holes from the AVR's (2-6, 11, 12).
    b.ic("U1", 8, 1)
    # MB102 power supply at left end of rails (column 1) - powers all builds, hangs off left end
    b.mb102(build=1, col=1, voltage="5 V")
    # power pins - chip power from rails (no rail bridging needed; breadboard has continuous rails)
    b.wire("16c", "TP16", 1, "+5V")          # pin 20 VDD
    b.wire("17c", "TN17", 1, "GND")          # pin 19 VSS
    b.wire("15h", "BN15", 1, "GND")          # pin 8 VSS
    b.two("C1", "16d", "17d", 1)             # decoupling across VDD/VSS, just above the chip
    # reset + programmer (same holes the AVR track uses for reset and the programmer GND lead)
    b.two("R1", "8i", "BP8", 1)              # MCLR pull-up
    b.lead("J1", 1, "8h", 1, "MCLR")
    b.lead("J1", 3, "TN35", 1, "VSS")
    b.lead("J1", 4, "8c", 1, "PGD")
    b.lead("J1", 5, "9c", 1, "PGC")
    # Build 1 blinks D4 (RC3) in the centre unit (col 29), the same LED the AVR track blinks.
    # The PIC board mirrors the AVR dice layout hole-for-hole: every unit is LED first, so the chip
    # wire feeds the LED anode and the resistor runs from the LED cathode to the rail.  The PIC's LED
    # names follow its own circuit (D4 is the build-1 blink, on RC3), and every pip keeps the position
    # the pip map gives it: D1 top-left, D4 centre.  Only the wire back to the chip differs, because
    # the PIC pins 11-17 sit in different holes from the AVR pins 2-6/11/12.
    # D1 / RC0 (pin 11): top-left (cols 26-27, top row e) - build 3
    b.wire("18j", "26d", 3, "RC0", via=["25j", "25d"], lane=[-13, -9, -5])
    b.two("D1", "26e", "27e", 3)
    b.two("R2", "27d", "TN27", 3)
    # D2 / RC1 (pin 12): mid-left (col 28, vertical across gap)
    b.wire("19j", "28h", 3, "RC1")
    b.two("D2", "28f", "28e", 3)
    b.two("R3", "28d", "TN28", 3)
    # D3 / RC2 (pin 13): bottom-left (cols 26-27, bottom row f)
    b.wire("20j", "26g", 3, "RC2", via=["25j", "25g"], lane=[-9, 11, -5])
    b.two("D3", "26f", "27f", 3)
    b.two("R4", "27g", "BN27", 3)
    # D4 / RC3 (pin 14): centre (col 29, vertical across gap) - the build-1 blink LED
    b.wire("21j", "29j", 1, "RC3")
    b.two("R5", "29d", "TN29", 1)
    b.two("D4", "29f", "29e", 1)
    # D5 / RC4 (pin 15): top-right (cols 31-32, top row e)
    b.wire("21c", "31d", 3, "RC4", via=["25j", "25d", "31c"], lane=[-9, 5, 5, 5, 5, -13])
    b.two("D5", "31e", "32e", 3)
    b.two("R6", "32d", "TN32", 3)
    # D6 / RC5 (pin 16): mid-right (col 30, vertical across gap)
    b.wire("20c", "30j", 3, "RC5", via=["25c", "25j"], lane=[-13, 11, 5])
    b.two("D6", "30f", "30e", 3)
    b.two("R7", "30d", "TN30", 3)
    # D7 / RC6 (pin 17): bottom-right (cols 31-32, bottom row f)
    b.wire("19c", "31g", 3, "RC6", via=["25c", "25a", "34a", "34g", "31g"], lane=[-13, -9, -24, 9, 9])
    b.two("D7", "31f", "32f", 3)
    b.two("R8", "32g", "BN32", 3)
    # button: same column as the AVR (legs in 22e, 24e, 22f, 24f); RA0 is a bottom-half pin, so the
    # signal comes from 24f and the GND leg from 22e
    b.switch("SW1", 22, 2, flip=False)
    b.wire("22d", "TN22", 2, "GND")
    b.wire("24g", "9g", 2, "RA0")
    return c, b

# ---------------------------------------------------------------------------------
# MONTH 1, ISP (optional) - ATmega328P as an AVR programmer
# ---------------------------------------------------------------------------------
MONTH_01_ISP_BUILDS = {1: "Build B1 - The minimum ATmega328P board", 2: "Build B2 - Turn it into a programmer",
              3: "Build B3 - Program a second chip"}

def month_01_isp():
    c = Circuit("Month 1 ISP")
    c.ic("J2", "USB-serial adapter", 4, "skinny", {1: "GND", 2: "TXD (to chip RXD)", 3: "RXD (from chip TXD)", 4: "DTR"},
         at=(20, 40), sides={p: "R" for p in range(1, 5)}, connector=True)
    # Standard 6-pin AVR ISP header: 1 MISO, 2 VCC, 3 SCK, 4 MOSI, 5 RESET, 6 GND.
    # Pin 2 is not connected (the board powers the chip) - see the NC chain below.
    c.ic("J3", "USBasp ISP", 6, "skinny", {1: "MISO", 2: "VCC", 3: "SCK", 4: "MOSI", 5: "RESET", 6: "GND"},
         at=(20, 330), sides={p: "R" for p in range(1, 7)}, connector=True)
    names = {1: "RESET", 2: "RXD (PD0)", 3: "TXD (PD1)", 7: "VCC", 8: "GND", 9: "XTAL1", 10: "XTAL2", 13: "D7 (PD7)",
             14: "D8 (PB0)", 15: "D9 (PB1)", 16: "D10 (PB2)", 17: "MOSI (PB3)", 18: "MISO (PB4)", 19: "SCK (PB5)",
             20: "AVCC", 21: "AREF", 22: "GND"}
    c.ic("U1", "ATmega328P-PU (programmer)", 28, "skinny", names, at=(470, 40),
         sides={p: "L" for p in (1, 2, 3, 7, 8, 9, 10, 20, 21, 22)} | {p: "R" for p in (13, 14, 15, 16, 17, 18, 19)})
    n2 = {1: "RESET", 7: "VCC", 8: "GND", 9: "XTAL1", 10: "XTAL2", 15: "D9 (PB1)", 17: "MOSI (PB3)", 18: "MISO (PB4)",
          19: "SCK (PB5)", 20: "AVCC", 22: "GND"}
    c.ic("U2", "ATmega328P-PU (target)", 28, "skinny", n2, at=(470, 640),
         sides={p: "L" for p in (1, 7, 8, 9, 10, 20, 22)} | {p: "R" for p in (15, 17, 18, 19)})
    # ---- build 1: the minimum board
    for p in (7, 20): c.chain(("U1", p), ["+5V"], 1)
    for p in (8, 22): c.chain(("U1", p), ["GND"], 1)
    c.decoupleIC(("U1", 20), ("U1", 22), "C:C5:100nF", 1)
    c.decoupleIC(("U1", 7), ("U1", 8), "C:C1:100nF", 1)
    c.chain(("U1", 1), ["NET:RESET"], 1)
    c.chain(("NET", "RESET"), ["R:R1:10k", "+5V"], 1)
    c.chain(("U1", 9), ["NET:XTAL1"], 1); c.chain(("U1", 10), ["NET:XTAL2"], 1)
    c.chain(("NET", "XTAL1"), ["XTAL:Y1:16MHz", "NET:XTAL2"], 1)
    c.chain(("NET", "XTAL1"), ["C:C2:22pF", "GND"], 1)
    c.chain(("NET", "XTAL2"), ["C:C3:22pF", "GND"], 1)
    c.chain(("U1", 15), ["R:R2:680R", "LED:D1:green", "GND"], 1)   # build-1 heartbeat
    c.chain(("J2", 1), ["GND"], 1)
    c.chain(("J2", 2), ["NET:TO_RXD"], 1); c.chain(("U1", 2), ["NET:TO_RXD"], 1)
    c.chain(("J2", 3), ["NET:FROM_TXD"], 1); c.chain(("U1", 3), ["NET:FROM_TXD"], 1)
    c.chain(("J2", 4), ["C:C4:100nF", "NET:RESET"], 1)
    # USBasp leads: only while burning the bootloader in build 1
    for p, nm in ((1, "MISO"), (3, "SCK"), (4, "MOSI")):
        c.chain(("J3", p), [f"NET:{nm}"], 1, until=1)
    c.chain(("J3", 5), ["NET:RESET"], 1, until=1); c.chain(("J3", 6), ["GND"], 1, until=1)
    c.chain(("J3", 2), ["NC"], 1, until=1)      # VCC: the board powers the chip
    c.chain(("U1", 17), ["NET:MOSI"], 1); c.chain(("U1", 18), ["NET:MISO"], 1); c.chain(("U1", 19), ["NET:SCK"], 1)
    # ---- build 2: programmer indicator LEDs
    c.chain(("U1", 14), ["R:R5:680R", "LED:D2:red", "GND"], 2)
    c.chain(("U1", 13), ["R:R6:680R", "LED:D3:green", "GND"], 2)
    # ---- build 3: the target chip
    c.chain(("U1", 16), ["NET:TRESET"], 3)
    for p in (7, 20): c.chain(("U2", p), ["+5V"], 3)
    for p in (8, 22): c.chain(("U2", p), ["GND"], 3)
    c.decoupleIC(("U2", 7), ("U2", 8), "C:C6:100nF", 3)
    c.decoupleIC(("U2", 20), ("U2", 22), "C:C9:100nF", 3)
    c.chain(("U2", 1), ["NET:TRESET"], 3)
    c.chain(("NET", "TRESET"), ["R:R3:10k", "+5V"], 3)
    c.chain(("U2", 9), ["NET:XTAL1B"], 3); c.chain(("U2", 10), ["NET:XTAL2B"], 3)
    c.chain(("NET", "XTAL1B"), ["XTAL:Y2:16MHz", "NET:XTAL2B"], 3)
    c.chain(("NET", "XTAL1B"), ["C:C7:22pF", "GND"], 3)
    c.chain(("NET", "XTAL2B"), ["C:C8:22pF", "GND"], 3)
    c.chain(("U2", 17), ["NET:MOSI"], 3); c.chain(("U2", 18), ["NET:MISO"], 3); c.chain(("U2", 19), ["NET:SCK"], 3)
    c.chain(("U2", 15), ["R:R4:680R", "LED:D4:red", "GND"], 3)

    b = Board(c)
    # IC at column 8 (the MB102 covers columns 1-3 and hangs off the left end)
    b.ic("U1", 8, 1)
    # MB102 on the rails at column 1: TP/BP = +5V, TN/BN = GND (the rails are continuous)
    b.mb102(build=1, col=1, voltage="5 V")
    # power: pin 7 VCC = 14f, pin 8 GND = 15f; C1 sits on the next free holes below the pins
    b.wire("14j", "BP14", 1, "+5V"); b.wire("15j", "BN15", 1, "GND"); b.two("C1", "14g", "15g", 1)
    # AVCC pin 20 = 16e, GND pin 22 = 14e; C5 sits across those two strips, just above the chip
    b.wire("16b", "TP16", 1, "+5V"); b.wire("14b", "TN14", 1, "GND"); b.two("C5", "16d", "14d", 1)
    # reset (pin 1 = 8f); C4 and its DTR lead sit right of the MB102 (columns 26-27),
    # joined to the reset strip by a jumper along the free corridor under the bottom rail
    b.two("R1", "8i", "BP8", 1); b.two("C4", "26h", "27h", 1)
    b.lead("J2", 4, "26j", 1, "DTR")
    b.wire("27i", "8g", 1, "RESET", lane=0,
           via=[("27i", 6, 86), ("8h", 12, 104), ("8h", 12, -18)])
    b.lead("J2", 2, "9h", 1, "TXD")        # pin 2 = 9f
    b.lead("J2", 3, "10h", 1, "RXD")       # pin 3 = 10f
    b.lead("J2", 1, "BN8", 1, "GND")
    # crystal on pins 9/10 = 16f/17f
    b.two("Y1", "16h", "17h", 1); b.two("C2", "16i", "BN16", 1); b.two("C3", "17i", "BN17", 1)
    # USBasp leads (removed after build 1): MISO 18e, SCK 17e, MOSI 19e, RESET 8f
    b.lead("J3", 1, "18c", 1, "MISO", until=1); b.lead("J3", 3, "17c", 1, "SCK", until=1)
    b.lead("J3", 4, "19c", 1, "MOSI", until=1); b.lead("J3", 5, "8j", 1, "RESET", until=1)
    b.lead("J3", 6, "TN10", 1, "GND", until=1)
    # LED units: D9 pin 15 = 21e, D8 pin 14 = 21f, D7 pin 13 = 20f
    b.wire("21b", "22a", 1, "D9"); b.two("R2", "22d", "22g", 1); b.two("D1", "22h", "BN22", 1)
    b.wire("21h", "23a", 2, "D8"); b.two("R5", "23d", "23g", 2); b.two("D2", "23h", "BN23", 2)
    b.wire("20h", "24a", 2, "D7", via=["25h", "25a"], lane=[-10, 9, -10]); b.two("R6", "24d", "24g", 2); b.two("D3", "24h", "BN24", 2)
    # build 3: the target
    b.ic("U2", 30, 3)
    b.two("R3", "30i", "BP30", 3); b.wire("20c", "30g", 3, "D10 reset")   # U1 pin 16 = 20e
    b.wire("36j", "BP36", 3, "+5V"); b.wire("37j", "BN37", 3, "GND"); b.two("C6", "36g", "37g", 3)
    b.wire("38b", "TP38", 3, "+5V"); b.wire("36b", "TN36", 3, "GND"); b.two("C9", "38d", "36d", 3)
    b.two("Y2", "38h", "39h", 3); b.two("C7", "38i", "BN38", 3); b.two("C8", "39i", "BN39", 3)
    b.wire("19b", "41b", 3, "MOSI"); b.wire("18b", "40b", 3, "MISO"); b.wire("17b", "39b", 3, "SCK")
    b.wire("43b", "46a", 3, "D9"); b.two("R4", "46d", "46g", 3); b.two("D4", "46h", "BN46", 3)
    return c, b
