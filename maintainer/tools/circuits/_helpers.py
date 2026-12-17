from mhc_draw import Circuit, Board

def add_standard_rails(b: Board, build: int = 1, vcc_holes=("TP2", "BP2"), gnd_holes=("TN1", "BN1")) -> None:
    """Connect top and bottom +5V and GND power rails."""
    b.wire(vcc_holes[0], vcc_holes[1], build, "+5V")
    b.wire(gnd_holes[0], gnd_holes[1], build, "GND")

def add_decoupling_cap(
    c: Circuit,
    b: Board,
    cap_name: str,
    vcc_pin_hole: str,
    gnd_pin_hole: str,
    rail_vcc: str,
    rail_gnd: str,
    cap_hole_a: str,
    cap_hole_b: str,
    value: str = "100nF",
    build: int = 1,
) -> None:
    """Add schematic decoupling and breadboard placement for a bypass capacitor."""
    c.chain(("NET", "+5V"), [f"C:{cap_name}:{value}", "GND"], build)
    b.wire(vcc_pin_hole, rail_vcc, build, "+5V")
    b.wire(gnd_pin_hole, rail_gnd, build, "GND")
    b.two(cap_name, cap_hole_a, cap_hole_b, build)

def add_isp_header(
    c: Circuit,
    b: Board,
    ic_ref: str = "U1",
    pins: tuple[int, int, int, int] = (18, 19, 17, 1),
    holes: dict[str, str] | None = None,
    build: int = 1,
) -> None:
    """Wire a standard 6-pin AVR ISP header to the target IC.

    The pin numbers are the usual ones, the same the setup page prints:
    1 MISO, 2 VCC, 3 SCK, 4 MOSI, 5 RESET, 6 GND.  Pin 2 is left not connected
    (the breadboard supply powers the chip), so it carries an NC chain and the
    schematic prints "2 VCC" with the not-connected X instead of a 5-pin plug.
    """
    if holes is None:
        holes = {
            "RESET": "8j",
            "MISO": "18c",
            "SCK": "17c",
            "MOSI": "19c",
            "GND": "TN6",
        }
    miso_pin, sck_pin, mosi_pin, rst_pin = pins

    c.ic("J1", "ISP programmer", 6, "skinny",
         {1: "MISO", 2: "VCC", 3: "SCK", 4: "MOSI", 5: "RESET", 6: "GND"}, at=(20, 60),
         sides={p: "R" for p in range(1, 7)}, connector=True)
    c.chain((ic_ref, rst_pin), ["NET:RESET"], build)
    c.chain(("NET", "RESET"), ["R:R1:10k", "+5V"], build)
    c.chain(("J1", 5), ["NET:RESET"], build)
    for jp, up, nm in ((1, miso_pin, "MISO"), (3, sck_pin, "SCK"), (4, mosi_pin, "MOSI")):
        c.chain(("J1", jp), [f"NET:{nm}"], build)
        c.chain((ic_ref, up), [f"NET:{nm}"], build)
    c.chain(("J1", 6), ["GND"], build)
    c.chain(("J1", 2), ["NC"], build)

    b.two("R1", "8i", "BP8", build)
    b.lead("J1", 5, holes["RESET"], build, "RESET")
    b.lead("J1", 1, holes["MISO"], build, "MISO")
    b.lead("J1", 3, holes["SCK"], build, "SCK")
    b.lead("J1", 4, holes["MOSI"], build, "MOSI")
    b.lead("J1", 6, holes["GND"], build, "GND")

def add_external_power(
    b,
    mode="mb102",
    build=1,
    voltage="5 V",
    top_voltage=None,
    bottom_voltage=None,
    label=None,
    pos_hole=None,
    neg_hole=None,
):
    """Add either an MB102 module or a battery pack to the breadboard."""
    if mode == "mb102":
        b.mb102(build=build, col=1, voltage=voltage, top_voltage=top_voltage, bottom_voltage=bottom_voltage)
    elif mode == "battery":
        kw = dict(
            build=build,
            pos_hole="BP1" if pos_hole is None else pos_hole,
            neg_hole="BN1" if neg_hole is None else neg_hole,
        )
        if label is not None:
            kw["label"] = label
        if voltage is not None:
            kw["voltage"] = voltage
        b.battery_pack(**kw)
                                        
def _unit(b, src_hole, uc, r, d, build, label, **wire_kw):
    """An LED unit: wire from a chip pin to (uc,a); resistor across the centre channel; LED to the bottom GND rail.

    `wire_kw` is passed straight to the chip-to-(uc,a) wire, so a page can give
    that wire waypoints (`via=[...]`) when the straight curve would cut a part.
    """
    b.wire(src_hole, f"{uc}a", build, label, **wire_kw)
    b.two(r, f"{uc}d", f"{uc}g", build)
    b.two(d, f"{uc}h", f"BN{uc}", build)

def _picks(c, conn_at=(20, 60), vdd=True, build=1):
    """Declare the PICkit 3 ICSP header (6 pins).

    Pin 6 of the PICkit 3 is not connected. It is still drawn, with an X and
    "not connected", so the schematic does not look like a 5-pin plug.

    Pin 2 (VDD) is optional. Set vdd=False when the board has its own supply
    (an MB102 or a battery pack): the PICkit's VDD lead is then left off, so the
    programmer and the board supply cannot fight over the rail. The schematic
    shows pin 2 with the same "not connected" X. Set vdd=True when the PICkit
    itself powers the board.
    """
    pins = {1: "MCLR", 2: "VDD", 3: "VSS", 4: "PGD", 5: "PGC", 6: "NC"}
    c.ic("J1", "PICkit 3 ICSP", 6, "skinny", pins, at=conn_at,
         sides={p: "R" for p in pins}, connector=True)
    c.chain(("J1", 6), ["NC"], build)
    c.chain(("J1", 2), ["+5V"] if vdd else ["NC"], build)

def _rail_bridges(b, build, left=True, right=True):
    if left:
        b.wire("TP2", "BP2", build, "+5V"); b.wire("TN1", "BN1", build, "GND")
    if right:
        for r in ("TP", "BP", "TN", "BN"):
            b.wire(f"{r}31", f"{r}32", build, "+5V" if r in ("TP", "BP") else "GND")

