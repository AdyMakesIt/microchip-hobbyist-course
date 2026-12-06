#!/usr/bin/env python3
"""Circuit definitions for Month 3: schematic chains + breadboard holes."""
from mhc_draw import Circuit, Board
from ._helpers import _picks, _unit

# ---------------------------------------------------------------------------------
# MONTH 3 - analogue in, analogue out (PIC18F47K42 + MCP3008 + MCP4822, SPI by hand)
# ---------------------------------------------------------------------------------
MONTH_03_BUILDS = {1: "Build 1 - Read a knob (ADC bar graph)", 2: "Build 2 - Add the DAC", 3: "Build 3 - Loop the DAC back into the ADC"}

def month_03():
    c = Circuit("Month 3")
    _picks(c, vdd=False)          # board is powered by the MB102: no PICkit VDD lead
    n1 = {1: "MCLR", 11: "VDD", 12: "VSS", 15: "RC0 (SCK)", 16: "RC1 (MOSI)", 17: "RC2 (MISO)", 18: "RC3 (CS ADC)",
          19: "RD0", 20: "RD1", 21: "RD2", 22: "RD3", 23: "RC4 (CS DAC)", 27: "RD4", 28: "RD5", 29: "RD6", 30: "RD7",
          31: "VSS", 32: "VDD", 33: "RB0 (heartbeat)", 39: "RB6/PGC", 40: "RB7/PGD"}
    c.ic("U1", "PIC18F47K42-I/P", 40, "wide", n1, at=(330, 40),
         sides={p: "L" for p in (1, 11, 12, 15, 16, 17, 18, 23, 31, 32, 39, 40)} | {p: "R" for p in (19, 20, 21, 22, 27, 28, 29, 30, 33)})
    n2 = {1: "CH0", 2: "CH1", 7: "CH6", 8: "CH7", 9: "DGND", 10: "CS", 11: "DIN", 12: "DOUT", 13: "CLK", 14: "AGND", 15: "VREF", 16: "VDD"}
    c.ic("U2", "MCP3008-I/P", 16, "skinny", n2, at=(330, 700),
         sides={p: "L" for p in (9, 10, 11, 12, 13, 14, 15, 16)} | {p: "R" for p in (1, 2, 7, 8)})
    n3 = {1: "VDD", 2: "CS", 3: "SCK", 4: "SDI", 5: "LDAC", 6: "VOUTB", 7: "VSS", 8: "VOUTA"}
    c.ic("U3", "MCP4822-E/P", 8, "skinny", n3, at=(330, 1180),
         sides={p: "L" for p in (1, 2, 3, 4, 5, 7)} | {p: "R" for p in (6, 8)})
    # ---- build 1: knob -> ADC -> 8-LED bar graph
    for p in (11, 32): c.chain(("U1", p), ["+5V"], 1)
    for p in (12, 31): c.chain(("U1", p), ["GND"], 1)
    c.chain(("U1", 1), ["NET:MCLR"], 1); c.chain(("NET", "MCLR"), ["R:R1:10k", "+5V"], 1)
    c.decoupleIC(("U1", 11), ("U1", 12), "C:C1:100nF", 1); c.decoupleIC(("U1", 32), ("U1", 31), "C:C2:100nF", 1)
    c.chain(("U1", 40), ["NET:PGD"], 1); c.chain(("U1", 39), ["NET:PGC"], 1)
    c.chain(("J1", 1), ["NET:MCLR"], 1); c.chain(("J1", 3), ["GND"], 1)
    c.chain(("J1", 4), ["NET:PGD"], 1); c.chain(("J1", 5), ["NET:PGC"], 1)
    c.chain(("U1", 33), ["R:R2:680R", "LED:D1:red", "GND"], 1)
    for i, p in enumerate((19, 20, 21, 22, 27, 28, 29, 30)):
        c.chain(("U1", p), [f"R:R{3+i}:680R", f"LED:D{2+i}:red", "GND"], 1)
    c.chain(("U1", 15), ["NET:SCK"], 1); c.chain(("U1", 16), ["NET:MOSI"], 1)
    c.chain(("U1", 17), ["NET:MISO"], 1); c.chain(("U1", 18), ["NET:CS_ADC"], 1)
    for p in (15, 16): c.chain(("U2", p), ["+5V"], 1)
    for p in (9, 14): c.chain(("U2", p), ["GND"], 1)
    c.decoupleIC(("U2", 16), ("U2", 14), "C:C3:100nF", 1)
    c.chain(("U2", 13), ["NET:SCK"], 1); c.chain(("U2", 11), ["NET:MOSI"], 1)
    c.chain(("U2", 12), ["NET:MISO"], 1); c.chain(("U2", 10), ["NET:CS_ADC"], 1)
    c.chain(("U2", 7), ["+5V"], 1); c.chain(("U2", 8), ["GND"], 1)          # CH6 to 5 V, CH7 to GND: known values for the self-test
    c.chain(("NET", "+5V"), ["POT:RV1:10k", "GND"], 1); c.chain(("NET", "AIN0"), ["WIPER:RV1"], 1)
    c.chain(("U2", 1), ["NET:AIN0"], 1)
    # ---- build 2: the DAC
    c.chain(("U1", 23), ["NET:CS_DAC"], 2)
    c.chain(("U3", 1), ["+5V"], 2); c.chain(("U3", 7), ["GND"], 2); c.chain(("U3", 5), ["GND"], 2)
    c.decouple(("U3", 1), "C:C4:100nF", 2)
    c.chain(("U3", 2), ["NET:CS_DAC"], 2); c.chain(("U3", 3), ["NET:SCK"], 2); c.chain(("U3", 4), ["NET:MOSI"], 2)
    c.chain(("U3", 6), ["R:R11:1k", "LED:D10:red", "GND"], 2)
    c.chain(("U3", 8), ["NET:DACA"], 2)
    # ---- build 3: loop DAC A into ADC channel 1
    c.chain(("U2", 2), ["NET:DACA"], 3)

    b = Board(c)
    b.mb102(build=1, col=1, voltage="5 V")      # board supply, plugged on at columns 1-3
    b.ic("U1", 8, 1); b.ic("U2", 30, 1); b.ic("U3", 40, 2)
    b.wire("18j", "BP18", 1, "+5V"); b.wire("19j", "BN19", 1, "GND"); b.two("C1", "18i", "19i", 1)
    b.wire("16a", "TP16", 1, "+5V"); b.wire("17a", "TN17", 1, "GND"); b.two("C2", "16b", "17b", 1)
    b.two("R1", "8i", "BP8", 1); b.lead("J1", 1, "8j", 1, "MCLR")
    b.lead("J1", 3, "TN10", 1, "VSS"); b.lead("J1", 4, "8c", 1, "PGD"); b.lead("J1", 5, "9c", 1, "PGC")
    b.wire("15b", "52a", 1, "RB0", via=["15a"], lane=[0, -9])
    b.two("R2", "52d", "52g", 1); b.two("D1", "52h", "BN52", 1)
    # RD0/RD1 leave U1's bottom row and climb to the top of the dice block, so they
    # run under the chip, up the U1/U2 gap, then along the top band.
    b.wire("26i", "44a", 1, "RD0", via=["28i", "28a"], lane=[27, 12, -18])
    b.wire("27i", "45a", 1, "RD1", via=["28i", "28a"], lane=[37, 24, -27])
    b.two("R3", "44d", "44g", 1); b.two("D2", "44h", "BN44", 1)
    b.two("R4", "45d", "45g", 1); b.two("D3", "45h", "BN45", 1)
    for i, ph in enumerate(("27b", "26b", "21b", "20b", "19b", "18b")):
        _unit(b, ph, 46 + i, f"R{5+i}", f"D{4+i}", 1, f"RD{2+i}")
    # SPI wires (build 1: to the ADC).  U1's bottom row and U2's top row are on
    # opposite sides of the two chips, so each wire goes round U1's right end and
    # over/under U2: see the lane table in working/wire-clearance/LAYER-B-LOG.md.
    b.wire("22i", "33c", 1, "SCK", via=["28i", "28d"], lane=[-9, -6, 9, 0])
    b.wire("23i", "35c", 1, "MOSI", via=["38i", "38d"], lane=[-12, 6, -9, 0])
    b.wire("34b", "24i", 1, "MISO", via=["34a", "29a", "29i"], lane=[0, -9, 6, 9])
    b.wire("36b", "25i", 1, "CS", via=["36c", "38j", "25j"], lane=[0, -9, 12, 29, 0])
    b.wire("30b", "TP30", 1, "+5V"); b.wire("31b", "TP31", 1, "+5V"); b.wire("32b", "TN32", 1, "GND"); b.wire("37b", "TN37", 1, "GND")
    b.two("C3", "30c", "32c", 1)
    b.wire("36g", "BP36", 1, "+5V"); b.wire("37g", "BN37", 1, "GND")
    b.pot("RV1", "55c", "56c", "57c", 1); b.wire("55a", "TP55", 1, "+5V"); b.wire("57a", "TN57", 1, "GND"); b.wire("56b", "30h", 1, "AIN0", via=["56g", "30g"], lane=[9, 9, 0])
    # build 2: the DAC
    b.wire("40h", "BP40", 2, "+5V", via=["41h", "BP41"], lane=[-9, 6, -8]); b.two("C4", "40i", "BN40", 2); b.wire("41b", "TN41", 2, "GND"); b.wire("43b", "TN43", 2, "GND")
    b.wire("41h", "25c", 2, "CS DAC", via=["28h", "28c"], lane=[9, -6, 9]); b.wire("42i", "33d", 2, "SCK", via=["38i", "38d"], lane=[9, 12, 9]); b.wire("43g", "35d", 2, "MOSI", via=["44g", "44a", "35a"], lane=[-9, -9, 27, 0])
    _unit(b, "42b", 54, "R11", "D10", 2, "VOUTB")
    # build 3: loopback
    b.wire("40b", "31h", 3, "DAC A", via=["30g"], lane=[0, -9, 0, 0])
    return c, b
