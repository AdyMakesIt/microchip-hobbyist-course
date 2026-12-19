#!/usr/bin/env python3
"""
mhc_draw.py - draws the course's circuits from ONE description and checks them.

A circuit is described once, as 'chains' (a pin, then the parts in series, then where
it ends: GND, +5V or a named net).  From that single description this file produces:

  1. the schematic (SVG)
  2. the breadboard layout (SVG)  -- from a list of hole-by-hole placements
  3. a CHECK that the breadboard placement connects exactly the same things as the
     schematic (no missing link, no accidental short). If the check fails, no
     picture is written, so a wrong diagram cannot reach the course.
  4. the wiring / placement tables (Markdown) used in the build pages.

Only the Python standard library is needed.  Run via make_all.py.
"""
import re, html, math, collections

FONT = "DejaVu Sans, Verdana, Arial, sans-serif"
MONO = "DejaVu Sans Mono, Consolas, monospace"

# Per-LED body colours (fill, stroke), keyed by the colour token in the chain
# element ("LED:D1:red").  The docs no longer prescribe a physical LED colour;
# on the breadboard every project LED is drawn red (the default when no colour
# token is given) so they all look the same, and only the heartbeat / blink LED
# is green so the reader can tell it apart at a glance.  A small palette of the
# five common LED colours is supported for the rare builds that need a specific
# one (e.g. the programmer's status LEDs).
LED_COLOURS = {
    "red":    ("#e53935", "#8e1c13"),
    "green":  ("#43a047", "#1f6e23"),
    "blue":   ("#1e88e5", "#0d47a1"),
    "yellow": ("#fdd835", "#b8860b"),
    "white":  ("#ffffff", "#616161"),
}

# ----------------------------------------------------------------------------
# 1. Circuit description
# ----------------------------------------------------------------------------
class IC:
    def __init__(self, ref, part, npins, width, pins, notes="", connector=False, named_only=False):
        self.connector, self.named_only = connector, named_only
        self.ref, self.part, self.npins, self.width = ref, part, npins, width   # width: 'skinny'|'wide'
        self.pins = pins        # {pin_number: "NAME"}   (names for the pins we use)
        self.notes = notes
        self.at = (0, 0)        # schematic position
        self.sides = {}         # pin -> 'L'|'R' on the schematic

class Chain:
    def __init__(self, start, elems, build, side=None, until=99, branch=False, across=None):
        self.start, self.elems, self.build, self.side, self.until = start, elems, build, side, until
        self.branch = branch      # False | 'gnd' (one pin to GND) | 'ic' (bridges two pins)
        self.across = across      # second pin for branch == 'ic'

class Circuit:
    """elems are strings:  'R:R2:680R'  'LED:D1:red'  'C:C1:100nF'  'SW:SW1:MODE'
       'PIEZO:BZ1'  and a terminal:  'GND' | '+5V' | 'NET:SCL' | 'NC' """
    def __init__(self, title):
        self.title = title
        self.supply_label = "+5 V"      # text shown for the +5V net (set "+3.3 V" for a 3.3 V month)
        self.ics = {}
        self.chains = []
        self.parts = {}         # ref -> (kind, value)

    def ic(self, ref, part, npins, width, pins, at=(0, 0), sides=None, notes="", connector=False, named_only=False):
        i = IC(ref, part, npins, width, pins, notes, connector, named_only); i.at = at; i.sides = sides or {}
        self.ics[ref] = i
        return i

    def chain(self, start, elems, build, side=None, until=99):
        """start = (ic_ref, pin) or ('NET', name)."""
        self.chains.append(Chain(start, elems, build, side, until))
        for e in elems:
            k = e.split(":")
            if k[0] in ("R", "LED", "C", "SW", "PIEZO", "XTAL", "POT"):
                self.parts[k[1]] = (k[0], k[2] if len(k) > 2 else "")

    def decouple(self, pin, cap, build, until=99):
        """A supply decoupling capacitor from an IC pin to GND.

        Use this instead of chain(('NET', '+5V'), [cap, 'GND']) for supply
        capacitors. The schematic then draws the capacitor at the pin it belongs
        to, with +5V above and GND below, instead of listing it separately in the
        'parts hanging on a net' panel where the reader cannot see which pins it
        is across.
        """
        self.chains.append(Chain(pin, [cap, "GND"], build, until=until, branch="gnd"))
        k = cap.split(":")
        self.parts[k[1]] = (k[0], k[2] if len(k) > 2 else "")

    def decoupleIC(self, pin_a, pin_b, cap, build, until=99):
        """A supply decoupling capacitor that bridges two pins of the same IC.

        Use this when the capacitor sits across a supply pin and its ground pin
        (for example VCC pin 7 and GND pin 8). The schematic draws the capacitor
        between the two pins, with +5V at the supply pin and GND at the ground
        pin, so the reader sees the exact pair it is across. Both pins keep their
        own +5V / GND chains for the netlist; the renderer hides those plain
        flags because the branch draws the symbols itself.
        """
        if pin_a[0] != pin_b[0]:
            raise ValueError("decoupleIC: both pins must belong to the same IC")
        if tuple(pin_a) == tuple(pin_b):
            raise ValueError("decoupleIC: the two pins must be different")
        self.chains.append(Chain(pin_a, [cap, f"PIN:{pin_b[0]}:{pin_b[1]}"],
                                 build, until=until, branch="ic", across=tuple(pin_b)))
        k = cap.split(":")
        self.parts[k[1]] = (k[0], k[2] if len(k) > 2 else "")

    # ---- netlist --------------------------------------------------------
    def netlist(self, upto):
        """-> {netname: set((ref, pin))}.  Only chains with build <= upto."""
        parent = {}
        def f(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        def u(a, b): parent[f(a)] = f(b)
        for ci, ch in enumerate(self.chains):
            if ch.build > upto or ch.until < upto: continue
            cur = ("pin",) + tuple(ch.start) if ch.start[0] != "NET" else ("net", ch.start[1])
            f(cur)
            n = 0
            for e in ch.elems:
                k = e.split(":")
                if k[0] == "WIPER":
                    u(cur, ("pin", k[1], "W")); continue
                if k[0] in ("R", "C", "PIEZO", "SW", "LED", "XTAL", "POT"):
                    p1, p2 = (("A", "K") if k[0] == "LED" else ("1", "2"))
                    nxt = ("int", ci, n); n += 1
                    u(cur, ("pin", k[1], p1)); u(nxt, ("pin", k[1], p2)); cur = nxt
                elif k[0] == "GND": u(cur, ("net", "GND"))
                elif k[0] == "+5V": u(cur, ("net", "+5V"))
                elif k[0] == "NET": u(cur, ("net", k[1]))
                elif k[0] == "PIN": u(cur, ("pin", k[1], int(k[2]) if k[2].isdigit() else k[2]))
        groups = collections.defaultdict(set)
        for x in list(parent):
            groups[f(x)].add(x)
        nets = {}
        for g in groups.values():
            pins = {(x[1], x[2]) for x in g if x[0] == "pin"}
            names = [x[1] for x in g if x[0] == "net"]
            if len(pins) + len(names) < 2 and not names: continue
            name = names[0] if names else "/".join(sorted(f"{a}.{b}" for a, b in pins))
            if names and len(names) > 1: name = sorted(names, key=lambda s: (s not in ("GND", "+5V"), s))[0]
            nets.setdefault(name, set()).update(pins)
        return nets

    def all_pins(self, upto):
        """every (ref,pin) that exists in the circuit up to this build."""
        pins = set()
        for ch in self.chains:
            if ch.build > upto or ch.until < upto: continue
            if ch.start[0] != "NET": pins.add(tuple(ch.start))
            for e in ch.elems:
                k = e.split(":")
                if k[0] in ("R", "C", "PIEZO", "SW", "XTAL", "POT"): pins |= {(k[1], "1"), (k[1], "2")}
                if k[0] == "WIPER": pins.add((k[1], "W"))
                if k[0] == "LED": pins |= {(k[1], "A"), (k[1], "K")}
                if k[0] == "PIN": pins.add((k[1], int(k[2]) if k[2].isdigit() else k[2]))
        return pins


# ----------------------------------------------------------------------------
# 2. Breadboard model + verification
# ----------------------------------------------------------------------------
ROWS_TOP, ROWS_BOT = "abcde", "fghij"
RAILS = {"TP": "+5V", "TN": "GND", "BN": "GND", "BP": "+5V"}
RAIL_SPLIT = 63      # columns <= 31 are the 'left' rail segment; many boards have a break here

def parse_hole(s):
    m = re.match(r"^(TP|TN|BN|BP)(\d+)$", s)
    if m: return (int(m.group(2)), m.group(1))
    m = re.match(r"^(\d+)([a-j])$", s)
    if m: return (int(m.group(1)), m.group(2))
    raise ValueError("bad hole " + s)

def hole_node(h):
    col, row = h
    if row in RAILS: return ("rail", row, 0 if col <= RAIL_SPLIT else 1)
    return ("strip", col, "T" if row in ROWS_TOP else "B")

class Board:
    """Placements.  Every item has a 'build' number: the build in which you add it."""
    def __init__(self, circuit):
        self.c = circuit
        self.items = []     # dicts
        self._led_colours = {}

    def led_colour(self, ref):
        """The (fill, stroke) pair for an LED, from its chain colour token."""
        if ref in self._led_colours:
            return self._led_colours[ref]
        for ch in self.c.chains:
            for e in ch.elems:
                p = e.split(":")
                if p[0] == "LED" and p[1] == ref:
                    self._led_colours[ref] = LED_COLOURS.get(p[2] if len(p) > 2 else "red", LED_COLOURS["red"])
                    return self._led_colours[ref]
        self._led_colours[ref] = LED_COLOURS["red"]
        return self._led_colours[ref]

    def ic(self, ref, col, build, rows=None):
        ic = self.c.ics[ref]
        rows = rows or (("e", "f") if ic.width == "skinny" else ("d", "h"))
        self.items.append(dict(kind="ic", ref=ref, col=col, rows=rows, build=build))

    def two(self, ref, a, b, build, **kw):
        """a resistor, capacitor, LED (a=anode,b=cathode) or piezo between two holes."""
        kind = self.c.parts[ref][0]
        self.items.append(dict(kind=kind, ref=ref, a=parse_hole(a), b=parse_hole(b), build=build, **kw))

    def wire(self, a, b, build, label="", until=99, **kw):
        """A jumper. `via=["25j", "25d"]` routes it through those holes instead of
        drawing the default Bezier; `lane=[...]` sets the offset of each run (see
        BBDraw.wire_route)."""
        self.items.append(dict(kind="wire", a=parse_hole(a), b=parse_hole(b), build=build, label=label, until=until, **kw))

    def pot(self, ref, a, w, b, build):
        """Potentiometer: a and b are the outer legs (the track ends), w the middle leg (wiper)."""
        self.items.append(dict(kind="POT", ref=ref, a=parse_hole(a), w=parse_hole(w), b=parse_hole(b), build=build))

    def switch(self, ref, col, build, flip=False):
        """Tact switch straddling the centre gap: legs at (col,e) (col+2,e) (col,f) (col+2,f).
        flip=False: pin 2 (GND) at (col,e), pin 1 (signal) at (col+2,f).
        flip=True:  pin 1 (signal) at (col,e), pin 2 (GND) at (col+2,f)."""
        self.items.append(dict(kind="SW", ref=ref, col=col, build=build, flip=flip))

    def lead(self, conn, pin, hole, build, label, until=99):
        """A lead from a hole to pin <pin> of an off-board connector (programmer, USB-serial adapter...)."""
        self.items.append(dict(kind="lead", conn=conn, pin=str(pin), a=parse_hole(hole), build=build, label=label, until=until))

    def mb102(self, build=1, col=1, voltage="5 V", top_voltage=None, bottom_voltage=None, until=99):
        """MB102 breadboard power supply plugged onto the left end of the power rails.

        The real board has two sets of pins, 0.4 in (4 columns) apart, so it can
        reach the rails on breadboards of either length. Both sets are the same
        two rails, so the second set is a visual/mechanical detail: electrically
        it is a no-op (the rails are single nodes).
        Set `voltage` for both rails, or override `top_voltage` / `bottom_voltage` ('5 V', '3.3 V', or 'OFF').
        """
        v_top = top_voltage or voltage
        v_bot = bottom_voltage or voltage
        self.items.append(
            dict(
                kind="mb102",
                col=col,
                col2=col + 4,
                voltage=voltage,
                top_voltage=v_top,
                bottom_voltage=v_bot,
                build=build,
                until=until,
            )
        )

    def battery_pack(self, build=1, pos_hole=None, neg_hole=None, label="3×AA battery pack", voltage=None, until=99):
        """Battery pack with red (+) and black (-) leads into the power rails."""
        p_hole = "BP1" if pos_hole is None else pos_hole
        n_hole = "BN1" if neg_hole is None else neg_hole
        self.items.append(
            dict(
                kind="battery",
                a=parse_hole(p_hole),
                b=parse_hole(n_hole),
                label=label,
                voltage=voltage,
                build=build,
                until=until,
            )
        )
        
    # ---- IC geometry ------------------------------------------------------
    def ic_pin_hole(self, ref, pin):
        for it in self.items:
            if it["kind"] == "ic" and it["ref"] == ref:
                ic = self.c.ics[ref]; half = ic.npins // 2
                top, bot = it["rows"]
                if pin <= half: return (it["col"] + pin - 1, bot)
                return (it["col"] + (ic.npins - pin), top)
        raise KeyError(ref)

    # ---- connectivity -----------------------------------------------------
    def classes(self, upto):
        parent = {}
        def f(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        def u(a, b): parent[f(a)] = f(b)
        used_holes = collections.defaultdict(list)
        for it in self.items:
            if it["build"] > upto or it.get("until", 99) < upto: continue
            k = it["kind"]
            if k == "ic":
                ic = self.c.ics[it["ref"]]
                for p in range(1, ic.npins + 1):
                    h = self.ic_pin_hole(it["ref"], p)
                    u(("pin", it["ref"], p), hole_node(h)); used_holes[hole_node(h)].append((it["ref"], p))
            elif k in ("R", "C", "PIEZO", "XTAL"):
                u(("pin", it["ref"], "1"), hole_node(it["a"])); u(("pin", it["ref"], "2"), hole_node(it["b"]))
            elif k == "LED":
                u(("pin", it["ref"], "A"), hole_node(it["a"])); u(("pin", it["ref"], "K"), hole_node(it["b"]))
            elif k == "POT":
                u(("pin", it["ref"], "1"), hole_node(it["a"])); u(("pin", it["ref"], "W"), hole_node(it["w"]))
                u(("pin", it["ref"], "2"), hole_node(it["b"]))
            elif k == "wire":
                u(hole_node(it["a"]), hole_node(it["b"]))
            elif k == "lead":
                u(("pin", it["conn"], int(it["pin"])), hole_node(it["a"]))
            elif k == "SW":
                col = it["col"]
                if it.get("flip"):
                    # schematic pin 1 = the signal side (top left leg), pin 2 = the GND side (bottom right leg)
                    u(("pin", it["ref"], "1"), hole_node((col, "e")))
                    u(("pin", it["ref"], "2"), hole_node((col + 2, "f")))
                else:
                    # schematic pin 1 = the signal side (bottom-right leg), pin 2 = the GND side (top-left leg)
                    u(("pin", it["ref"], "2"), hole_node((col, "e")))
                    u(("pin", it["ref"], "1"), hole_node((col + 2, "f")))
            elif k == "mb102":
                col = it["col"]
                col2 = it.get("col2", col + 4)
                rail_pairs = [
                    ("TP", "TN", it.get("top_voltage", it.get("voltage", "5 V"))),
                    ("BP", "BN", it.get("bottom_voltage", it.get("voltage", "5 V"))),
                ]
                # both pin sets land on the same rails
                for c in (col, col2):
                    for r_plus, r_gnd, v_str in rail_pairs:
                        u(("net", "GND"), hole_node((c, r_gnd)))
                        if v_str == "3.3 V":
                            u(("net", "+3.3V"), hole_node((c, r_plus)))
                        elif v_str != "OFF":
                            u(("net", "+5V"), hole_node((c, r_plus)))
            elif k == "battery":
                u(("net", "+5V"), hole_node(it["a"]))
                u(("net", "GND"), hole_node(it["b"]))        # the supply feeds the LEFT end of the top rails
        u(("net", "+5V"), ("rail", "TP", 0)); u(("net", "GND"), ("rail", "TN", 0))
        groups = collections.defaultdict(set)
        for x in list(parent): groups[f(x)].add(x)
        return groups, f

    def reserved_strips(self, upto):
        """Strips a switch makes unusable: must stay empty.

        A tact switch at column N has legs at (N, e) and (N+2, f), so the unused legs
        claim the bottom strip of N and the top strip of N+2, and its plastic body sits
        directly over the whole of column N+1 (both its halves).
        """
        res = set()
        for it in self.items:
            if it["kind"] == "SW" and it["build"] <= upto <= it.get("until", 99):
                res.add(("strip", it["col"], "B")); res.add(("strip", it["col"] + 2, "T"))
                res.add(("strip", it["col"] + 1, "T")); res.add(("strip", it["col"] + 1, "B"))
        return res

    def verify(self, upto):
        """Return a list of problems (empty list = breadboard matches schematic)."""
        problems = []
        nets = self.c.netlist(upto)
        groups, f = self.classes(upto)
        # which pins exist physically up to this build
        placed_ics = {it["ref"] for it in self.items if it["kind"] == "ic" and it["build"] <= upto} | {r for r, i in self.c.ics.items() if i.connector}
        want_pins = {p for p in self.c.all_pins(upto)}
        # expected: each net's pins share one class (named nets also join the supply nets)
        pin_class = {}
        for g in groups.values():
            fg = f(next(iter(g)))
            for x in g:
                if x[0] == "pin": pin_class[(x[1], x[2])] = fg
        net_class = {}
        for name, pins in nets.items():
            pins = {p for p in pins if p[0] in placed_ics or p[0] not in self.c.ics}
            cls = set()
            for p in pins:
                p2 = (p[0], int(p[1]) if p[0] in self.c.ics else p[1])
                if p2 not in pin_class:
                    problems.append(f"{p[0]} pin {p[1]} (net {name}) is not placed on the breadboard"); continue
                cls.add(pin_class[p2])
            if name in ("GND", "+5V"): cls.add(f(("net", name)))
            if len(cls) > 1:
                problems.append(f"net {name}: its pins are NOT all connected on the breadboard")
            for c_ in cls: net_class.setdefault(c_, set()).add(name)
        # no two different nets in one class; no stray pins in a class
        for c_, names in net_class.items():
            if len(names) > 1: problems.append(f"SHORT: nets {sorted(names)} are connected together on the breadboard")
        # any class that holds pins but belongs to no net -> stray connection
        for g in groups.values():
            pins = [x for x in g if x[0] == "pin"]
            gc = f(next(iter(g)))
            if len(pins) > 1 and gc not in net_class:
                problems.append("stray connection between " + ", ".join(f"{a[1]}.{a[2]}" for a in pins[:6]))
        # reserved switch strips must be empty
        for r in self.reserved_strips(upto):
            for g in groups.values():
                if r in g and len([x for x in g if x[0] == "pin" and x[1] not in ("SW1", "SW2", "SW3", "SW4")]) > 0:
                    problems.append(f"something is plugged into a strip reserved by a switch ({r[1]}{r[2]})")
        return problems

    # ---- tables -------------------------------------------------------------
    def place_text(self, it):
        def hs(h):
            col, row = h
            if row in RAILS:
                return f"**{ {'TP':'top red (+) rail','TN':'top blue (−) rail','BN':'bottom blue (−) rail','BP':'bottom red (+) rail'}[row] }**, near column {col}"
            return f"**{col}{row}**"
        return hs(it)


# ----------------------------------------------------------------------------
# 3. SVG helpers
# ----------------------------------------------------------------------------
def esc(s): return html.escape(str(s), quote=True)

NET_COLORS = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b", "#e377c2", "#17becf", "#bcbd22", "#7f7f7f"]
def wire_color(label):
    if label in ("+5V", "5V"): return "#d62728"
    if label == "GND": return "#222222"
    h = sum(ord(c) for c in label) if label else 0
    pal = ["#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b", "#e377c2", "#17becf", "#bcbd22"]
    return pal[h % len(pal)]


# ---------------- breadboard drawing ----------------
P = 18.0                 # pixels per 0.1 inch
# Rail rows are numbered from the outside in: the negative row is the outer one on
# BOTH rails (that is the order on the real board), so both rails read the same way
# top to bottom: blue line, -, +, red line.
ROWY = {"TN": 0, "TP": 1, "a": 3.0, "b": 4.0, "c": 5.0, "d": 6.0, "e": 7.0,
        "f": 10.0, "g": 11.0, "h": 12.0, "i": 13.0, "j": 14.0, "BN": 16.0, "BP": 17.0}

class BBDraw:
    def __init__(self, board, upto, title, cmin=None, cmax=None):
        self.b, self.upto, self.title = board, upto, title
        has_mb102 = any(it["kind"] == "mb102" for it in board.items)
        self.X0 = 265.0 if has_mb102 else 205.0
        self.Y0 = 70.0
        cols = []
        for it in board.items:
            if it["build"] > upto:
                continue
            if it["kind"] == "ic":
                ic = board.c.ics[it["ref"]]
                cols += [it["col"], it["col"] + ic.npins // 2 - 1]
            elif it["kind"] == "SW":
                cols += [it["col"], it["col"] + 2]
            elif it["kind"] == "mb102":
                cols += [it["col"], it.get("col2", it["col"] + 4)]
            else:
                for k in ("a", "b", "w"):
                    if k in it:
                        cols.append(it[k][0])
        # always show the same crop for every build of a month so pictures line up
        allcols = []
        for it in board.items:
            if it["kind"] == "ic":
                ic = board.c.ics[it["ref"]]; allcols += [it["col"], it["col"] + ic.npins // 2 - 1]
            elif it["kind"] == "SW": allcols += [it["col"], it["col"] + 2]
            elif it["kind"] == "mb102": allcols += [it["col"], it.get("col2", it["col"] + 4)]
            else:
                for k in ("a", "b", "w"):
                    if k in it: allcols.append(it[k][0])
        self.cmin = cmin if cmin is not None else max(1, min(allcols) - 3)
        self.cmax = cmax if cmax is not None else min(63, max(allcols) + 3)
    
    def mb102_rect(self, it):
        """The module's PCB outline: (left, top, right, bottom) in SVG units."""
        x1, _ = self.xy((it["col"], "TP"))
        x2 = self.xy((it.get("col2", it["col"] + 4), "TP"))[0]
        y_top = self.Y0 + min(ROWY["TP"], ROWY["TN"]) * P
        y_bot = self.Y0 + max(ROWY["BP"], ROWY["BN"]) * P
        return (x1 - 78, y_top - 10, x2 + 44, y_bot + 10)

    def draw_mb102(self, it, new):
        """The MB102 as it looks plugged into a breadboard: black PCB with chamfered
        left corners, + and - rail pads at both pin columns, the two 5V/OFF/3.3V
        jumpers centred between the pin columns and an equal distance from the top
        and bottom edges, a USB type-A socket at the top left and the DC barrel jack
        at the bottom left (both facing left, cables come in from the left), the
        green power LED at the left centre with the electrolytic capacitor just right
        of it, the white ON/OFF switch between the LED and the DC jack with the small
        8-pin IC beside it, the two AMS1117 regulators (tall bodies, single tab left,
        three legs right) with three small resistors stacked beside them, the one
        further resistor between the USB and the LED, the 3.3V/GND/5V tap header
        below the regulators, and the MB102 name.

        Drawn BELOW the wires and parts (see render's order): the module is the
        background board here, so a wire that has to cross it stays visible.
        """
        col = it["col"]
        col2 = it.get("col2", col + 4)
        v_top = it.get("top_voltage", it.get("voltage", "5 V"))
        v_bot = it.get("bottom_voltage", it.get("voltage", "5 V"))
        x1, ytp = self.xy((col, "TP"))
        x2 = self.xy((col2, "TP"))[0]
        _, ytn = self.xy((col, "TN"))
        _, ybn = self.xy((col, "BN"))
        _, ybp = self.xy((col, "BP"))
        L, T, R, B = self.mb102_rect(it)
        ch = 24
        cy = (T + B) / 2
        jcx = (x1 + x2) / 2
        s = []
        if new:
            s.append(f'<rect x="{L-6}" y="{T-6}" width="{R-L+12}" height="{B-T+12}" rx="8" fill="#ffe34d" opacity=".6"/>')
        # black PCB with the two big chamfers on the left edge (as in the photo)
        s.append(
            f'<path d="M {L+ch} {T} L {R} {T} L {R} {B} L {L+ch} {B} '
            f'L {L} {B-ch} L {L} {T+ch} Z" fill="#1e2229" stroke="#000" stroke-width="1.5"/>'
        )

        # USB type-A socket at the TOP LEFT, its mating opening on the left edge so
        # the cable comes in from the left.  Its top edge lines up with the lower set
        # of the top rail pins.
        uy = max(ytp, ytn)
        s.append(f'<rect x="{L+2}" y="{uy}" width="60" height="42" rx="3" fill="#c9ced4" stroke="#7f838a"/>')
        s.append(f'<rect x="{L+18}" y="{uy+4}" width="41" height="34" rx="2" fill="#eceef1" stroke="#b6b9be"/>')
        s.append(f'<rect x="{L+2}" y="{uy+5}" width="13" height="32" fill="#33373c" stroke="#6d7076"/>')
        s.append(f'<rect x="{L+4}" y="{uy+15}" width="9" height="12" fill="#9ba0a7"/>')
        s.append(f'<rect x="{L+2}" y="{uy+9}" width="7" height="3" fill="#e3e6ea"/>')
        s.append(f'<rect x="{L+2}" y="{uy+30}" width="7" height="3" fill="#e3e6ea"/>')
        s.append(f'<text x="{L+38}" y="{uy+26}" font-size="6.5" fill="#3a3f46" text-anchor="middle">USB-A</text>')

        # DC barrel jack at the BOTTOM LEFT, round bore facing out of the left edge,
        # 2 mm centre pin (positive on this model)
        jy = B - 54
        s.append(f'<rect x="{L+18}" y="{jy+4}" width="40" height="36" rx="3" fill="#23262b" stroke="#000"/>')
        s.append(f'<rect x="{L+24}" y="{jy+11}" width="28" height="22" rx="2" fill="#141619" stroke="#3c4046"/>')
        s.append(f'<circle cx="{L+14}" cy="{jy+22}" r="13" fill="#41454b" stroke="#8d9199" stroke-width="1.2"/>')
        s.append(f'<circle cx="{L+14}" cy="{jy+22}" r="8.5" fill="#0c0e10" stroke="#5b5f66"/>')
        s.append(f'<circle cx="{L+14}" cy="{jy+22}" r="2.4" fill="#d8b25a" stroke="#8a6d24"/>')
        s.append(f'<text x="{L+38}" y="{jy-4}" font-size="6" fill="#9aa0a8" text-anchor="middle">DC-in</text>')

        # rail pads: two sets of + and - pins, at columns col and col+4
        def pad(px, py, sym, side):
            s.append(f'<circle cx="{px}" cy="{py}" r="5.6" fill="#2b2b2b" stroke="#d9b779" stroke-width="2.4"/>')
            s.append(f'<circle cx="{px}" cy="{py}" r="1.9" fill="#111"/>')
            tx = px - 11 if side < 0 else px + 11
            s.append(f'<text x="{tx}" y="{py+3}" font-size="8" font-weight="bold" fill="#ffe34d" text-anchor="middle">{sym}</text>')

        for c, side in ((x1, -1), (x2, 1)):
            pad(c, ytp, "+", side); pad(c, ytn, "−", side)
            pad(c, ybp, "+", side); pad(c, ybn, "−", side)
        # pin-set numbers sit in the free band between the rail block and the holes
        y_top_num = self.Y0 + max(ROWY["TP"], ROWY["TN"]) * P + 16
        y_bot_num = self.Y0 + min(ROWY["BP"], ROWY["BN"]) * P - 16
        s.append(f'<text x="{x1}" y="{y_top_num}" font-size="7.5" fill="#ffe34d" text-anchor="middle">1</text>')
        s.append(f'<text x="{x2}" y="{y_top_num}" font-size="7.5" fill="#ffe34d" text-anchor="middle">5</text>')
        s.append(f'<text x="{x1}" y="{y_bot_num}" font-size="7.5" fill="#ffe34d" text-anchor="middle">1</text>')
        s.append(f'<text x="{x2}" y="{y_bot_num}" font-size="7.5" fill="#ffe34d" text-anchor="middle">5</text>')

        # the two 5V / OFF / 3.3V selector jumpers, one per rail, centred exactly
        # halfway between the two pin columns
        def jumper(y0, v):
            s.append(f'<rect x="{jcx-12}" y="{y0}" width="24" height="74" rx="3" fill="#e8b90c" stroke="#a8860a"/>')
            pos = {"5 V": 0, "OFF": 1, "3.3 V": 2}.get(v, 0)
            for i in range(3):
                py = y0 + 12 + i * 24
                s.append(f'<rect x="{jcx-6}" y="{py-6}" width="12" height="12" rx="1" fill="#f1c40f" stroke="#8a6d00"/>')
            py = y0 + 12 + pos * 24
            s.append(f'<rect x="{jcx-10}" y="{py-9}" width="20" height="18" rx="2" fill="#c98a00" stroke="#5a3d00"/>')
            s.append(f'<line x1="{jcx-8}" y1="{py}" x2="{jcx+8}" y2="{py}" stroke="#f7e7a0" stroke-width="1.5"/>')
            s.append(f'<text transform="translate({jcx+18},{y0+2}) rotate(90)" font-size="7.5" fill="#ffe34d">5V OFF 3.3</text>')

        jumper(T + 4, v_top)
        jumper(B - 78, v_bot)

        # the two AMS1117 regulators on the RIGHT side: one dead centre, the other
        # in line above it.  Rotated 180 degrees so the body is tall (14 wide, 38
        # high) with the single tab on the LEFT and the three legs on the RIGHT.
        for by in (cy - 19, cy - 63):
            s.append(f'<rect x="{R-70}" y="{by}" width="14" height="38" rx="2" fill="#2b2b2b" stroke="#000"/>')
            s.append(f'<rect x="{R-68}" y="{by+2}" width="10" height="34" fill="#2f333a" stroke="#666"/>')
            s.append(f'<text transform="translate({R-63},{by+19}) rotate(90)" font-size="5" fill="#9aa0a8" text-anchor="middle">1117</text>')
            for k in range(3):
                s.append(f'<rect x="{R-56}" y="{by+8+k*9}" width="7" height="4" fill="#c9ced4" stroke="#777"/>')
            s.append(f'<rect x="{R-79}" y="{by+14}" width="9" height="10" fill="#c9ced4" stroke="#777"/>')

        # three small resistors just right of the regulators, stacked one above the
        # other: the lowest starts at the bottom body edge and they climb upwards,
        # each about half the regulator body length
        for i in range(3):
            ry = cy - i * 25
            s.append(f'<rect x="{R-36}" y="{ry}" width="7" height="19" rx="1" fill="#b98b52" stroke="#7a5a2e"/>')
            s.append(f'<rect x="{R-36}" y="{ry}" width="7" height="2.5" fill="#d8dde3"/>')
            s.append(f'<rect x="{R-36}" y="{ry+16.5}" width="7" height="2.5" fill="#d8dde3"/>')
            s.append(f'<rect x="{R-36}" y="{ry+5}" width="7" height="2" fill="#5c3f1c"/>')
            s.append(f'<rect x="{R-36}" y="{ry+12}" width="7" height="2" fill="#2f7d3a"/>')
            s.append(f'<rect x="{R-36}" y="{ry+14}" width="7" height="2" fill="#7a5a2e"/>')

        # 3.3V / GND / 5V auxiliary header (2 rows of 4 pins), on the RIGHT edge
        # BELOW the regulators
        ax, ay = R - 58, cy + 33
        s.append(f'<rect x="{ax}" y="{ay}" width="54" height="28" rx="2" fill="#e8b90c" stroke="#a8860a"/>')
        for r in range(2):
            for c in range(4):
                s.append(f'<rect x="{ax+4+c*12}" y="{ay+7+r*13}" width="8" height="8" fill="#f1c40f" stroke="#8a6d00"/>')
        s.append(f'<text x="{ax+10}" y="{ay-3}" font-size="6.5" fill="#ffe34d" text-anchor="middle">3.3V</text>')
        s.append(f'<text x="{ax+34}" y="{ay-3}" font-size="6.5" fill="#ffe34d" text-anchor="middle">5V</text>')
        s.append(f'<text x="{ax+22}" y="{ay+37}" font-size="6.5" fill="#ffe34d" text-anchor="middle">GND</text>')

        # one more resistor of the same size, running left to right between the USB
        # socket and the green LED
        r6y = ((uy + 42) + (cy - 7)) / 2 - 9.5
        s.append(f'<rect x="{L+22}" y="{r6y}" width="19" height="7" rx="1" fill="#b98b52" stroke="#7a5a2e"/>')
        s.append(f'<rect x="{L+22}" y="{r6y}" width="2.5" height="7" fill="#d8dde3"/>')
        s.append(f'<rect x="{L+38.5}" y="{r6y}" width="2.5" height="7" fill="#d8dde3"/>')
        s.append(f'<rect x="{L+27}" y="{r6y}" width="2" height="7" fill="#5c3f1c"/>')
        s.append(f'<rect x="{L+34}" y="{r6y}" width="2" height="7" fill="#2f7d3a"/>')
        s.append(f'<rect x="{L+36}" y="{r6y}" width="2" height="7" fill="#7a5a2e"/>')

        # green power LED at the vertical centre of the left edge, and the one
        # electrolytic capacitor just to its right
        s.append(f'<circle cx="{L+15}" cy="{cy}" r="7" fill="#2ecc71" stroke="#145a32"/>')
        s.append(f'<circle cx="{L+13}" cy="{cy-2}" r="2" fill="#a8f0c0"/>')
        s.append(f'<circle cx="{L+49}" cy="{cy}" r="12.5" fill="#2a2e34" stroke="#000"/>')
        s.append(f'<circle cx="{L+49}" cy="{cy}" r="10" fill="none" stroke="#8f959d" stroke-width="1.2"/>')
        s.append(f'<path d="M {L+39} {cy} A 10 10 0 0 1 {L+59} {cy}" fill="#3b4048" stroke="#8f959d" stroke-width="1.2"/>')
        s.append(f'<rect x="{L+37}" y="{cy+3}" width="3" height="9" fill="#d8dde3"/>')

        # the white ON/OFF switch on the left edge, between the LED and the DC jack,
        # with the small 8-pin IC beside it
        sy = cy + 33
        s.append(f'<rect x="{L+4}" y="{sy}" width="26" height="36" rx="3" fill="#f2f2f2" stroke="#555"/>')
        s.append(f'<rect x="{L+9}" y="{sy+6}" width="16" height="24" rx="2" fill="#dfe3e8" stroke="#9aa0a8"/>')
        s.append(f'<rect x="{L+11}" y="{sy+14}" width="12" height="8" rx="1" fill="#33373c"/>')
        s.append(f'<text x="{L+17}" y="{sy+48}" font-size="5.5" fill="#9aa0a8" text-anchor="middle">ON/OFF</text>')
        s.append(f'<rect x="{L+37}" y="{sy}" width="12" height="36" rx="1.5" fill="#23262b" stroke="#000"/>')
        s.append(f'<circle cx="{L+43}" cy="{sy+5}" r="2.2" fill="#4b5159" stroke="#6d7076"/>')
        for k in range(4):
            s.append(f'<rect x="{L+32}" y="{sy+4+k*8}" width="5" height="3" fill="#c9ced4" stroke="#777"/>')
            s.append(f'<rect x="{L+49}" y="{sy+4+k*8}" width="5" height="3" fill="#c9ced4" stroke="#777"/>')

        # name only (the voltage is already on the two selectors), rotated in the
        # free column just right of the electrolytic and made larger
        tx, ty = x2 - 53, cy - 21
        s.append(
            f'<g transform="translate({tx},{ty}) rotate(90)">'
            f'<text x="0" y="0" font-size="14" font-weight="bold" fill="#fff">MB102</text>'
            f'</g>'
        )
        return "\n".join(s)

    def draw_battery(self, it, new):
        xp, yp = self.xy(it["a"])
        xn, yn = self.xy(it["b"])

        board_bottom = self.Y0 + 17 * P + 22.0
        bx, bw = 18.0, 124.0
        bh = 52.0
        by = board_bottom - bh - 14.0  # leaves 14 px below holder for the label within board_bottom
        xe = bx + bw

        base_label = it.get("label", "Battery pack")
        volt = it.get("voltage")
        shown_text = f"{base_label} ({volt})" if volt else base_label

        s = []
        if new:
            s.append(
                f'<rect x="{bx-5}" y="{by-5}" width="{bw+10}" height="{bh+22}" '
                f'rx="8" fill="#ffe34d" opacity=".6"/>'
            )
        # Battery holder body
        s.append(
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" '
            f'fill="#2b2b2b" stroke="#000" stroke-width="1.5"/>'
        )
        # Three cylindrical cells inside
        cell_gap = 4.0
        cell_h = (bh - 12.0 - cell_gap * 2) / 3.0
        for i in range(3):
            cy = by + 6.0 + i * (cell_h + cell_gap)
            s.append(
                f'<rect x="{bx+8}" y="{cy}" width="{bw-22}" height="{cell_h}" rx="3" '
                f'fill="#4a90d9" stroke="#1c3f66"/>'
            )
            s.append(
                f'<rect x="{bx+bw-14}" y="{cy+cell_h*0.25}" width="5" height="{cell_h*0.5}" '
                f'fill="#d0d7de"/>'
            )
        # Label + optional voltage below the pack, staying within board_bottom
        s.append(
            f'<text x="{bx+bw/2}" y="{by+bh+11}" font-size="9" font-weight="bold" '
            f'fill="#222" text-anchor="middle">{esc(shown_text)}</text>'
        )

        # Red (+) and black (-) leads curving up to pos_hole and neg_hole
        y_out_n = by + bh * 0.30
        y_out_p = by + bh * 0.70
        dp = f"M {xe:.1f} {y_out_p:.1f} C {xe+65:.1f} {y_out_p:.1f}, {xp-65:.1f} {yp+24:.1f}, {xp:.1f} {yp:.1f}"
        dn = f"M {xe:.1f} {y_out_n:.1f} C {xe+65:.1f} {y_out_n:.1f}, {xn-65:.1f} {yn+24:.1f}, {xn:.1f} {yn:.1f}"
        if new:
            s.append(f'<path d="{dp}" fill="none" stroke="#ffe34d" stroke-width="7" opacity=".7"/>')
            s.append(f'<path d="{dn}" fill="none" stroke="#ffe34d" stroke-width="7" opacity=".7"/>')
        s.append(f'<path d="{dp}" fill="none" stroke="#d62728" stroke-width="2.6" stroke-linecap="round"/>')
        s.append(f'<path d="{dn}" fill="none" stroke="#222222" stroke-width="2.6" stroke-linecap="round"/>')
        s.append(f'<circle cx="{xp}" cy="{yp}" r="3" fill="#d62728"/>')
        s.append(f'<circle cx="{xn}" cy="{yn}" r="3" fill="#222222"/>')
        return "\n".join(s)
        
    def xy(self, h):
        col, row = h
        return (self.X0 + (col - self.cmin) * P, self.Y0 + ROWY[row] * P)

    def render(self):
        b, upto = self.b, self.upto
        self.labels = []
        self._labelbox = []
        self.panels = self.lead_panels()
        self._leadcor = {}
        bx0 = self.X0 - 38; bx1 = self.X0 + (self.cmax - self.cmin) * P + 38
        by0 = self.Y0 - 22; by1 = self.Y0 + 17 * P + 22
        W = bx1 + 40
        if self.panels:
            W = max(W, max(x + w for x, _, w, _ in self.panels.values()) + 24)
        H = self.Y0 + 19 * P + 44
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" font-family="{FONT}">']
        o.append(f'<rect width="100%" height="100%" fill="#ffffff"/>')
        o.append(f'<text x="14" y="26" font-size="17" font-weight="bold" fill="#111">{esc(self.title)}</text>')
        o.append(f'<text x="14" y="46" font-size="11.5" fill="#444">Yellow glow = parts to add in THIS build.</text>')
        o.append(f'<rect x="{bx0}" y="{by0}" width="{bx1-bx0}" height="{by1-by0}" rx="6" fill="#f4efe6" stroke="#b9b09f" stroke-width="1.5"/>')
        # centre channel
        cy0 = self.Y0 + 7 * P + 5; cy1 = self.Y0 + 10 * P - 5
        o.append(f'<rect x="{bx0}" y="{cy0}" width="{bx1-bx0}" height="{cy1-cy0}" fill="#d9d2c2"/>')
        # rail colour stripes: each rail reads, from the outside in, coloured line,
        # negative row, positive row, coloured line - so the blue line sits above the
        # negative row and the red line below the positive row, never between the two
        # hole rows.  Both rails use the same order (see ROWY).
        for neg, pos in (("TN", "TP"), ("BN", "BP")):
            yn = self.Y0 + ROWY[neg] * P
            yp = self.Y0 + ROWY[pos] * P
            o.append(f'<line x1="{bx0+6}" y1="{yn-8.5}" x2="{bx1-6}" y2="{yn-8.5}" stroke="#1f5fbf" stroke-width="1.3" opacity=".7"/>')
            o.append(f'<line x1="{bx0+6}" y1="{yp+8.5}" x2="{bx1-6}" y2="{yp+8.5}" stroke="#d62728" stroke-width="1.3" opacity=".7"/>')
            o.append(f'<text x="{bx0+14}" y="{yn+4}" font-size="11" font-weight="bold" fill="#1f5fbf">−</text>')
            o.append(f'<text x="{bx0+14}" y="{yp+4}" font-size="11" font-weight="bold" fill="#d62728">+</text>')
        # holes
        for col in range(self.cmin, self.cmax + 1):
            for row in ROWS_TOP + ROWS_BOT:
                x, y = self.xy((col, row))
                o.append(f'<rect x="{x-2.2:.1f}" y="{y-2.2:.1f}" width="4.4" height="4.4" fill="#5b5547"/>')
            for r in RAILS:
                if col % 6 == 0: continue
                x, y = self.xy((col, r))
                o.append(f'<rect x="{x-2.2:.1f}" y="{y-2.2:.1f}" width="4.4" height="4.4" fill="#5b5547"/>')
        # row letters & column numbers
        for row in ROWS_TOP + ROWS_BOT:
            y = self.xy((self.cmin, row))[1]
            o.append(f'<text x="{bx0+24}" y="{y+3.5}" font-size="9.5" fill="#7a725f" text-anchor="middle">{row}</text>')
        # repeat the row letters on the right edge: the MB102 covers the left ones
        for row in ROWS_TOP + ROWS_BOT:
            y = self.xy((self.cmax, row))[1]
            o.append(f'<text x="{bx1-24}" y="{y+3.5}" font-size="9.5" fill="#7a725f" text-anchor="middle">{row}</text>')
        for col in range(self.cmin, self.cmax + 1):
            if col % 5 == 0 or col == self.cmin:
                x = self.xy((col, "a"))[0]
                o.append(f'<text x="{x}" y="{self.Y0+2.05*P}" font-size="9" fill="#7a725f" text-anchor="middle">{col}</text>')
                o.append(f'<text x="{x}" y="{self.Y0+15.15*P}" font-size="9" fill="#7a725f" text-anchor="middle">{col}</text>')
        # programmer panels sit UNDER the leads (so a lead visibly starts at its pin)
        # and the leads sit ABOVE the parts, so a cable can never be hidden again
        # items (draw order: module PCB, IC body, wires, small parts, leads)
        order = {"mb102": -0.5, "ic": 0, "wire": 1, "R": 2, "C": 2, "LED": 2, "PIEZO": 2, "XTAL": 2, "POT": 2, "SW": 2, "lead": 2.5, "battery": 3}
        wi = 0
        for it in sorted([i for i in b.items if i["build"] <= upto <= i.get("until", 99)], key=lambda i: order[i["kind"]]):
            new = it["build"] == upto
            k = it["kind"]
            if k == "ic": o.append(self.draw_ic(it, new))
            elif k in ("R", "C", "LED", "PIEZO", "XTAL"): o.append(self.draw_part(it, new))
            elif k == "POT": o.append(self.draw_pot(it, new))
            elif k == "SW": o.append(self.draw_switch(it, new))
            elif k == "wire": o.append(self.draw_wire(it, new, wi)); wi += 1
            elif k == "lead": o.append(self.draw_lead(it, new))
            elif k == "mb102": o.append(self.draw_mb102(it, new))
            elif k == "battery": o.append(self.draw_battery(it, new))
        # the programmer panels go last: the leads are clipped by them, so each
        # cable reads as leaving the header rather than scribbling over its pads
        for ref, box in self.panels.items():
            o.append(self.draw_panel(ref, box))
        o.extend(self.labels)
        o.append("</svg>")
        return "\n".join(o)

    # -- items
    def draw_ic(self, it, new):
        ic = self.b.c.ics[it["ref"]]; half = ic.npins // 2
        top, bot = it["rows"]
        x0, yt = self.xy((it["col"], top)); x1, yb = self.xy((it["col"] + half - 1, bot))
        s = []
        if new: s.append(f'<rect x="{x0-10}" y="{yt-6}" width="{x1-x0+20}" height="{yb-yt+12}" rx="6" fill="#ffe34d" opacity=".6"/>')
        s.append(f'<rect x="{x0-6}" y="{yt+4}" width="{x1-x0+12}" height="{yb-yt-8}" rx="3" fill="#2b2b2b" stroke="#000"/>')
        s.append(f'<path d="M {x0-6} {(yt+yb)/2-6} a 6 6 0 0 1 0 12" fill="#f4efe6" stroke="#000"/>')
        wide_body = (x1 - x0) > 210
        if wide_body:
            s.append(f'<text x="{(x0+x1)/2}" y="{(yt+yb)/2-3}" font-size="12" font-weight="bold" fill="#fff" text-anchor="middle">{esc(ic.ref)}  {esc(ic.part)}</text>')
            s.append(f'<text x="{(x0+x1)/2}" y="{(yt+yb)/2+12}" font-size="10" fill="#ddd" text-anchor="middle">notch ◖ at the LEFT; pin 1 is bottom-left</text>')
        else:   # narrow chip: shorter text so it stays inside the body
            short = ic.part.split("-")[0]
            s.append(f'<text x="{(x0+x1)/2}" y="{(yt+yb)/2-1}" font-size="9.5" font-weight="bold" fill="#fff" text-anchor="middle">{esc(ic.ref)} {esc(short)}</text>')
            s.append(f'<text x="{(x0+x1)/2}" y="{(yt+yb)/2+11}" font-size="8" fill="#ddd" text-anchor="middle">pin 1 bottom-left</text>')
        for p in range(1, ic.npins + 1):
            h = self.b.ic_pin_hole(ic.ref, p); x, y = self.xy(h)
            s.append(f'<rect x="{x-3.4}" y="{y-3.4}" width="6.8" height="6.8" fill="#cfcfcf" stroke="#555" stroke-width=".6"/>')
            ty = y + (13 if y < (yt + yb) / 2 else -7)
            col = "#ffe34d" if p in ic.pins else "#9a9a9a"
            s.append(f'<text x="{x}" y="{ty}" font-size="8.5" fill="{col}" text-anchor="middle">{p}</text>')
        return "\n".join(s)

    def draw_part(self, it, new):
        (xa, ya), (xb, yb) = self.xy(it["a"]), self.xy(it["b"])
        mx, my = (xa + xb) / 2, (ya + yb) / 2
        L = math.hypot(xb - xa, yb - ya) or 1
        ang = math.degrees(math.atan2(yb - ya, xb - xa))
        ref, k = it["ref"], it["kind"]

        s = []
        if new:
            s.append(f'<line x1="{xa}" y1="{ya}" x2="{xb}" y2="{yb}" stroke="#ffe34d" stroke-width="22" stroke-linecap="round" opacity=".6"/>')
        s.append(f'<line x1="{xa}" y1="{ya}" x2="{xb}" y2="{yb}" stroke="#9aa0a6" stroke-width="2"/>')

        if k == "R":
            bl = min(L - 6, 34)
            s.append(
                f'<g transform="translate({mx},{my}) rotate({ang})">'
                f'<rect x="{-bl/2}" y="-5.5" width="{bl}" height="11" rx="4" fill="#d9b779" stroke="#6b5a2d"/>'
                f'<text x="0" y="3" font-size="8.5" font-weight="bold" fill="#3b2a00" text-anchor="middle">{esc(ref)}</text>'
                f'</g>'
            )

        elif k == "LED":
            led_fill, led_stroke = self.b.led_colour(ref)
            s.append(f'<circle cx="{mx}" cy="{my}" r="8.6" fill="{led_fill}" stroke="{led_stroke}"/>')
            s.append(f'<text x="{mx}" y="{my+3}" font-size="8.5" font-weight="bold" fill="#fff" text-anchor="middle">{esc(ref)}</text>')
            s.append(f'<text x="{xa+6}" y="{ya-4}" font-size="11" font-weight="bold" fill="#c00" stroke="#fff" stroke-width="2.4" paint-order="stroke">+</text>')

        elif k == "XTAL":
            s.append(
                f'<g transform="translate({mx},{my}) rotate({ang})">'
                f'<line x1="-10" y1="-11" x2="-10" y2="11" stroke="#555" stroke-width="2"/>'
                f'<line x1="10" y1="-11" x2="10" y2="11" stroke="#555" stroke-width="2"/>'
                f'<rect x="-14" y="-6" width="28" height="12" rx="6" fill="#c9ced4" stroke="#555"/>'
                f'<text x="0" y="3" font-size="7.5" font-weight="bold" fill="#222" text-anchor="middle">{esc(ref)}</text>'
                f'</g>'
            )

        elif k == "C":
            s.append(f'<ellipse cx="{mx}" cy="{my}" rx="9.5" ry="8.5" fill="#f2c94c" stroke="#8a6d00"/>')
            s.append(f'<text x="{mx}" y="{my+3}" font-size="8" font-weight="bold" fill="#3b2a00" text-anchor="middle">{esc(ref)}</text>')

        else:  # piezo
            s.append(f'<circle cx="{mx}" cy="{my}" r="9" fill="#d4af37" stroke="#7a6310"/>')
            s.append(f'<text x="{mx}" y="{my+3}" font-size="8" font-weight="bold" fill="#4a3b00" text-anchor="middle">{esc(ref)}</text>')

        for (x, y) in ((xa, ya), (xb, yb)):
            s.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#555"/>')
        return "\n".join(s)

    def draw_pot(self, it, new):
        (xa, ya), (xw, yw), (xb, yb) = self.xy(it["a"]), self.xy(it["w"]), self.xy(it["b"])
        s = []
        if new: s.append(f'<rect x="{xa-13}" y="{ya-6}" width="{xb-xa+26}" height="{(yb-ya)+ (46 if ya < self.Y0 + 8*P else -46)}" rx="8" fill="#ffe34d" opacity=".6"/>' if False else f'<rect x="{xa-14}" y="{ya-48}" width="{xb-xa+28}" height="60" rx="8" fill="#ffe34d" opacity=".6"/>')
        s.append(f'<rect x="{xa-10}" y="{ya-42}" width="{xb-xa+20}" height="48" rx="6" fill="#2d6cdf" stroke="#12347a" stroke-width="1.5"/>')
        s.append(f'<circle cx="{xw}" cy="{ya-20}" r="14" fill="#cfd6e4" stroke="#12347a"/><line x1="{xw}" y1="{ya-20}" x2="{xw+8}" y2="{ya-28}" stroke="#12347a" stroke-width="2.5"/>')
        s.append(f'<text x="{xw}" y="{ya-45}" font-size="9" fill="#12347a" text-anchor="middle">{esc(it["ref"])} pot</text>')
        for (x, y, lab) in ((xa, ya, "end"), (xw, yw, "wiper"), (xb, yb, "end")):
            s.append(f'<circle cx="{x}" cy="{y}" r="2.8" fill="#555"/>')
        return "\n".join(s)

    def draw_switch(self, it, new):
        col = it["col"]
        x0, y0 = self.xy((col, "e")); x1, y1 = self.xy((col + 2, "f"))
        s = []
        if new: s.append(f'<rect x="{x0-12}" y="{y0-12}" width="{x1-x0+24}" height="{y1-y0+24}" rx="6" fill="#ffe34d" opacity=".6"/>')
        s.append(f'<rect x="{x0-6}" y="{y0-5}" width="{x1-x0+12}" height="{y1-y0+10}" rx="3" fill="#6d6d72" stroke="#222"/>')
        s.append(f'<circle cx="{(x0+x1)/2}" cy="{(y0+y1)/2}" r="9" fill="#2a2a2e" stroke="#000"/>')
        s.append(f'<text x="{(x0+x1)/2}" y="{(y0+y1)/2+3.5}" font-size="8" fill="#fff" text-anchor="middle">{esc(it["ref"])}</text>')
        for (x, y, used) in ((x0, y0, 1), (x1, y1, 1), (x1, y0, 0), (x0, y1, 0)):
            s.append(f'<rect x="{x-3.4}" y="{y-3.4}" width="6.8" height="6.8" fill="{"#cfcfcf" if used else "#9a9a9a"}" stroke="#333" stroke-width=".6"/>')
            if not used: s.append(f'<text x="{x}" y="{y+3}" font-size="7" fill="#c00" text-anchor="middle">×</text>')
        return "\n".join(s)

    def wire_ctrl(self, it, idx):
        """Control points of one wire: (start, c1, c2, end) in SVG units.

        Shared by the drawing and by clearance(), so the picture and the check
        can never drift apart. A vertical wire is drawn straight down its own
        column: the old sideways bow pushed it into the neighbouring part.
        """
        xa, ya = self.xy(it["a"])
        xb, yb = self.xy(it["b"])
        mid_y = self.Y0 + 8.5 * P
        L = math.hypot(xb - xa, yb - ya)
        arch = min(46, 10 + 0.18 * L) + (idx % 4) * 3
        up = ((ya + yb) / 2) < mid_y
        sgn = -1 if up else 1
        if abs(xa - xb) < 1:   # vertical: straight down the column
            c1 = (xa, ya + (yb - ya) * .3)
            c2 = (xb, ya + (yb - ya) * .7)
        else:
            c1 = (xa + (xb - xa) * .2, ya + sgn * arch)
            c2 = (xa + (xb - xa) * .8, yb + sgn * arch)
        return (xa, ya), c1, c2, (xb, yb)

    def wire_points(self, it, idx, n=60):
        """The curve as sampled points, for the clearance check."""
        route = self.wire_route(it)
        if route:
            return self._rounded_points(route)
        p0, c1, c2, p3 = self.wire_ctrl(it, idx)
        pts = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            pts.append((u*u*u*p0[0] + 3*u*u*t*c1[0] + 3*u*t*t*c2[0] + t*t*t*p3[0],
                        u*u*u*p0[1] + 3*u*u*t*c1[1] + 3*u*t*t*c2[1] + t*t*t*p3[1]))
        return pts

    # ---- Layer B: routed wires (via waypoints) -------------------------------
    LANE = 6.0   # px a lane runs beside the hole row/column it follows

    def _bodies(self):
        if hasattr(self, "_bodycache"):
            return self._bodycache
        out = []
        for it in self.b.items:
            if it["build"] <= self.upto <= it.get("until", 99):
                s = self._shape(it)
                if s:
                    out.append(s[2])
        self._bodycache = out
        return out

    @staticmethod
    def _dist_to(pt, g):
        x, y = pt
        if g[0] == "rect":
            _, x0, y0, x1, y1 = g
            return math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))
        if g[0] == "circle":
            _, cx, cy, r = g
            return math.hypot(x - cx, y - cy) - r
        if g[0] == "capsule":
            _, cx, cy, half, r, ang = g
            ca, sa = math.cos(-ang), math.sin(-ang)
            dx, dy = x - cx, y - cy
            lx, ly = dx * ca - dy * sa, dx * sa + dy * ca
            lx = max(-half, min(half, lx))
            return math.hypot(lx, ly) - r
        return 1e9

    def _lane_score(self, p, q, bodies):
        n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 8))
        best = 1e9
        for i in range(n + 1):
            t = i / n
            pt = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            for g in bodies:
                best = min(best, self._dist_to(pt, g))
        return best

    def _via_point(self, v):
        """A `via` entry as a board point: "23b", or ("23b", dx, dy) for a lane point."""
        if isinstance(v, (tuple, list)):
            hole, dx, dy = v
            x, y = self.xy(parse_hole(hole))
            return (x + dx, y + dy)
        return self.xy(parse_hole(v))

    # ---- flat default routes (wires that have no explicit `via`) -------------
    @staticmethod
    def _seg_dist(p, q, pt):
        """Distance from pt to the segment p-q."""
        px, py = pt; ax, ay = p; bx, by = q
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        if L2 < 1e-9:
            return math.hypot(px - ax, py - ay)
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    def _hole_rows(self):
        """Holes binned by rounded y and by rounded x, so a run only tests the
        holes it could actually touch (the next row/column is 13 px away)."""
        if not hasattr(self, "_hbin"):
            rows, cols = {}, {}
            for col in range(self.cmin, self.cmax + 1):
                for row in "abcdefghij":
                    x, y = self.xy((col, row))
                    rows.setdefault(round(y), []).append((x, y))
                    cols.setdefault(round(x), []).append((x, y))
            for row in ("TN", "TP", "BN", "BP"):
                for col in range(self.cmin, self.cmax + 1):
                    x, y = self.xy((col, row))
                    rows.setdefault(round(y), []).append((x, y))
                    cols.setdefault(round(x), []).append((x, y))
            self._hbin = (rows, cols)
        return self._hbin

    def _holes_near(self, segs):
        """Holes within 8 px of any run, deduplicated."""
        rows, cols = self._hole_rows()
        out, seen = [], set()
        for (x0, y0), (x1, y1) in segs:
            if abs(y1 - y0) < .5:            # horizontal
                bins = [v for k, v in rows.items() if abs(k - y0) < 9]
            else:                            # vertical
                bins = [v for k, v in cols.items() if abs(k - x0) < 9]
            for lst in bins:
                for p in lst:
                    if p not in seen:
                        seen.add(p)
                        out.append(p)
        return out

    @staticmethod
    def _shape_bbox(g):
        """Bounding box of a body shape, for the cheap "is it anywhere near?" test."""
        if g[0] == "rect":
            return (g[1], g[2], g[3], g[4])
        if g[0] == "circle":
            _, cx, cy, r = g
            return (cx - r, cy - r, cx + r, cy + r)
        if g[0] == "capsule":
            _, cx, cy, half, r, ang = g
            reach = half + r
            return (cx - reach, cy - reach, cx + reach, cy + reach)
        return (-1e9, -1e9, 1e9, 1e9)

    @staticmethod
    def _dedupe(pts):
        out = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - out[-1][0]) > .05 or abs(p[1] - out[-1][1]) > .05:
                out.append(p)
        return out

    def _route_score(self, pts, it):
        """How good an orthogonal route is: clear of holes, clear of parts, short."""
        pts = self._dedupe(pts)
        if len(pts) < 2:
            return -1e9
        segs = list(zip(pts, pts[1:]))
        ends = [self.xy(it["a"]), self.xy(it["b"])]
        score = 0.0
        bb = (min(p[0] for p in pts) - 6, min(p[1] for p in pts) - 6,
              max(p[0] for p in pts) + 6, max(p[1] for p in pts) + 6)

        def near(a, b):
            return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

        # keep parallel wires apart, or five jumpers in one band read as one thick line
        for u in getattr(self, "_used", ()):
            ub = (min(u[0][0], u[1][0]), min(u[0][1], u[1][1]),
                  max(u[0][0], u[1][0]), max(u[0][1], u[1][1]))
            if not near(bb, ub):
                continue
            best = 1e9
            for p, q in segs:
                n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 7))
                for i in range(n + 1):
                    t = i / n
                    d = self._seg_dist(u[0], u[1], (p[0] + (q[0] - p[0]) * t,
                                                    p[1] + (q[1] - p[1]) * t))
                    if d < best:
                        best = d
            if best < 2.0:
                score -= 400.0
            elif best < 6.0:
                score -= (6.0 - best) * 30.0
        # a run must never sit on another net's hole (it would read as a connection)
        for hx, hy in self._holes_near(segs):
            if min(math.hypot(hx - ex, hy - ey) for ex, ey in ends) < 1.0:
                continue
            d = min(self._seg_dist(p, q, (hx, hy)) for p, q in segs)
            if d < 4.0:
                score -= 5000.0          # hard: never sit on another net's hole
            elif d < 7.0:
                score -= (7.0 - d) * 8.0
        # clearance from part bodies (the same shapes clearance() uses)
        for g in self._bodies():
            if not near(bb, self._shape_bbox(g)):
                continue
            best = 1e9
            for p, q in segs:
                n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 6))
                for i in range(n + 1):
                    t = i / n
                    d = self._dist_to((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), g)
                    if d < best:
                        best = d
            if best < 2.0:
                score -= 5000.0          # hard: never draw over a part
            elif best < 5.0:
                score -= (5.0 - best) * 20.0
            score += min(best, 12.0)
        score -= 0.02 * sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in segs)
        return score

    def _clear_line(self, it, pts):
        """True if a straight run touches no foreign hole and no part body."""
        segs = list(zip(pts, pts[1:]))
        ends = [self.xy(it["a"]), self.xy(it["b"])]
        for hx, hy in self._holes_near(segs):
            if min(math.hypot(hx - ex, hy - ey) for ex, ey in ends) < 1.0:
                continue
            if min(self._seg_dist(p, q, (hx, hy)) for p, q in segs) < 4.0:
                return False
        for g in self._bodies():
            best = 1e9
            for p, q in segs:
                n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 6))
                for i in range(n + 1):
                    t = i / n
                    d = self._dist_to((p[0] + (q[0] - p[0]) * t,
                                       p[1] + (q[1] - p[1]) * t), g)
                    if d < best:
                        best = d
            if best < 2.0:
                return False
        return True

    def _build_routes(self):
        """Route every wire once, in board order, so each can see the ones before it.

        Explicit `via` routes are taken as-is; the rest get `_compute_default`,
        scored against the runs already placed.  The result is cached, because
        wire_route() is asked for the same wire several times per render.
        """
        if hasattr(self, "_allroutes"):
            return self._allroutes
        self._allroutes, self._used = {}, []
        for it in self.b.items:
            if it["kind"] != "wire":
                continue
            if not (it["build"] <= self.upto <= it.get("until", 99)):
                continue
            r = self._via_route(it) if it.get("via") else self._compute_default(it)
            self._allroutes[id(it)] = r
            if r:
                for p, q in zip(r, r[1:]):
                    self._used.append((p, q))
        return self._allroutes

    def _compute_default(self, it):
        """A flat, orthogonal route for a wire that has no `via`.

        Straight when that is honest (a short hop, or a run with no other net's
        hole on it); otherwise a Z: a short jog off the hole row, a run in the
        lane beside that row, a run in the lane beside the target column and a
        short jog into the hole.  Lanes are 5/9/13 px off the hole grid, the same
        grid the hand-routed Layer B wires use, so every run sits between hole
        rows/columns instead of on them.
        """
        xa, ya = self.xy(it["a"]); xb, yb = self.xy(it["b"])
        if abs(xa - xb) < .5 or abs(ya - yb) < .5:
            line = [(xa, ya), (xb, yb)]
            if self._clear_line(it, line):
                return line
        # Horizontal lanes: the 5/9/13 px lanes either side of every hole row that
        # is near enough to matter, nearest first.  A bus of eight jumpers does not
        # fit one 18 px band, so this spans the bands above and below both ends.
        rows = sorted({round(self.Y0 + r * P) for r in ROWY.values()})
        yl = []
        for ry in rows:
            if ry < min(ya, yb) - 2.6 * P or ry > max(ya, yb) + 2.6 * P:
                continue
            for o in (9, -9, 5, -5, 13, -13):
                yl.append(ry + o)
        yl.sort(key=lambda y: min(abs(y - ya), abs(y - yb)))
        yl = yl[:16]
        gridx = (9, -9, 5, -5, 13, -13)
        best = None
        for order in ("hv", "vh"):
            for y in yl:
                for ox in gridx:
                    if order == "hv":
                        pts = [(xa, ya), (xa, y), (xb + ox, y), (xb + ox, yb), (xb, yb)]
                    else:
                        pts = [(xa, ya), (xa + ox, ya), (xa + ox, y), (xb, y), (xb, yb)]
                    pts = self._dedupe(pts)
                    sc = self._route_score(pts, it)
                    if best is None or sc > best[0]:
                        best = (sc, pts)
        return best[1]

    def wire_route(self, it):
        """The wire's drawn path: its explicit `via` route, or a flat default."""
        if it.get("via"):
            return self._via_route(it)
        return self._build_routes()[id(it)]

    def _via_route(self, it):
        """Orthogonal path through the wire's `via` holes: [(x, y), ...] or None.

        `via=["25j", "25d"]` means "run along row j, turn at column 25, run along
        row d": each leg is drawn as a straight run beside its hole row/column,
        `lane` px off. Corners are rounded when drawn, so a route reads like a
        jumper laid by hand.

        `lane` may be:
          None                      pick the side (+/-LANE) with most clearance
          a number                  same offset on every run
          (horizontal, vertical)    one offset per direction, all runs
          [o1, o2, ...]             one offset per run, in order (len == runs)
        The per-run form is what the Month-1 routes use, because a long run and
        its short final approach usually want different offsets.

        A `via` entry is normally a hole name.  It may also be ("23b", dx, dy),
        the point dx/dy pixels from that hole, which lets a route turn in the
        lane beside a hole row instead of passing through another net's hole.
        """
        via = it.get("via") or []
        if not via:
            return None
        raw = [self.xy(it["a"])] + [self._via_point(v) for v in via] + [self.xy(it["b"])]
        # drop repeats, and turn a diagonal leg into one horizontal + one vertical run
        pts = [raw[0]]
        for p in raw[1:]:
            q = pts[-1]
            if abs(p[0] - q[0]) < .5 and abs(p[1] - q[1]) < .5:
                continue
            if abs(p[0] - q[0]) > .5 and abs(p[1] - q[1]) > .5:
                pts.append((p[0], q[1]))
            pts.append(p)
        if len(pts) < 3:
            return None
        lane = it.get("lane")
        segs = list(zip(pts, pts[1:]))
        if lane is None:
            offs = [None] * len(segs)
        elif isinstance(lane, (tuple, list)) and len(lane) == len(segs):
            offs = list(lane)          # one offset per run, in order
        elif isinstance(lane, (tuple, list)):
            oh, ov = lane             # (horizontal, vertical) for every run
            offs = [oh if abs(b[1] - a[1]) < .5 else ov for a, b in segs]
        else:
            offs = [lane] * len(segs)
        bodies = self._bodies()
        lines = []
        for (a, b), off in zip(segs, offs):
            horiz = abs(b[1] - a[1]) < .5
            if off is None:
                best = None
                for cand in (self.LANE, -self.LANE):
                    c = a[1] + cand if horiz else a[0] + cand
                    p, q = ((a[0], c), (b[0], c)) if horiz else ((c, a[1]), (c, b[1]))
                    sc = self._lane_score(p, q, bodies)
                    if best is None or sc > best[0] + .01:
                        best = (sc, ("h", c) if horiz else ("v", c))
                lines.append(best[1])
            else:
                lines.append(("h", a[1] + off) if horiz else ("v", a[0] + off))
        out = [pts[0]]
        k0, c0 = lines[0]
        out.append((pts[0][0], c0) if k0 == "h" else (c0, pts[0][1]))
        for (k1, c1), (k2, c2) in zip(lines, lines[1:]):
            if k1 == "h" and k2 == "v":
                out.append((c2, c1))
            elif k1 == "v" and k2 == "h":
                out.append((c1, c2))
        kn, cn = lines[-1]
        out.append((pts[-1][0], cn) if kn == "h" else (cn, pts[-1][1]))
        out.append(pts[-1])
        clean = [out[0]]
        for p in out[1:]:
            if abs(p[0] - clean[-1][0]) > .01 or abs(p[1] - clean[-1][1]) > .01:
                clean.append(p)
        return clean

    @staticmethod
    def _rounded_points(pts, r=7.0, step=4.0):
        """The routed path as dense points (corners rounded), for clearance()."""
        out = [pts[0]]
        prev = pts[0]
        for i in range(1, len(pts) - 1):
            p, c, n = pts[i - 1], pts[i], pts[i + 1]
            d1 = math.hypot(c[0] - p[0], c[1] - p[1]) or 1
            d2 = math.hypot(n[0] - c[0], n[1] - c[1]) or 1
            rr = min(r, d1 / 2, d2 / 2)
            a = (c[0] + (p[0] - c[0]) * rr / d1, c[1] + (p[1] - c[1]) * rr / d1)
            b = (c[0] + (n[0] - c[0]) * rr / d2, c[1] + (n[1] - c[1]) * rr / d2)
            k = max(1, int(math.hypot(a[0] - prev[0], a[1] - prev[1]) / step))
            for j in range(1, k + 1):
                t = j / k
                out.append((prev[0] + (a[0] - prev[0]) * t, prev[1] + (a[1] - prev[1]) * t))
            for j in range(1, 5):
                t = j / 4
                u = 1 - t
                out.append((u * u * a[0] + 2 * u * t * c[0] + t * t * b[0],
                            u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]))
            prev = b
        k = max(1, int(math.hypot(pts[-1][0] - prev[0], pts[-1][1] - prev[1]) / step))
        for j in range(1, k + 1):
            t = j / k
            out.append((prev[0] + (pts[-1][0] - prev[0]) * t,
                        prev[1] + (pts[-1][1] - prev[1]) * t))
        return out

    @staticmethod
    def _rounded_d(pts, r=7.0):
        """SVG path for the routed wire: straight runs with rounded corners."""
        d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
        for i in range(1, len(pts) - 1):
            p, c, n = pts[i - 1], pts[i], pts[i + 1]
            d1 = math.hypot(c[0] - p[0], c[1] - p[1]) or 1
            d2 = math.hypot(n[0] - c[0], n[1] - c[1]) or 1
            rr = min(r, d1 / 2, d2 / 2)
            ax, ay = c[0] + (p[0] - c[0]) * rr / d1, c[1] + (p[1] - c[1]) * rr / d1
            bx, by = c[0] + (n[0] - c[0]) * rr / d2, c[1] + (n[1] - c[1]) * rr / d2
            d += f" L {ax:.1f} {ay:.1f} Q {c[0]:.1f} {c[1]:.1f} {bx:.1f} {by:.1f}"
        d += f" L {pts[-1][0]:.1f} {pts[-1][1]:.1f}"
        return d

    # ---- clearance: a wire must not be drawn over a part ---------------------
    def _shape(self, it):
        """The drawn body of one part, as a simple shape (same constants as draw_*)."""
        k = it["kind"]
        if k == "ic":
            ic = self.b.c.ics[it["ref"]]; half = ic.npins // 2
            x0, yt = self.xy((it["col"], it["rows"][0]))
            x1, yb = self.xy((it["col"] + half - 1, it["rows"][1]))
            return it["ref"], "IC", ("rect", x0 - 6, yt + 4, x1 + 6, yb - 4)
        if k in ("R", "C", "LED", "PIEZO", "XTAL"):
            xa, ya = self.xy(it["a"]); xb, yb = self.xy(it["b"])
            mx, my = (xa + xb) / 2, (ya + yb) / 2
            L = math.hypot(xb - xa, yb - ya) or 1
            if k == "R":
                bl = min(L - 6, 34)
                return it["ref"], "resistor", ("capsule", mx, my, bl / 2, 5.5,
                                               math.atan2(yb - ya, xb - xa))
            if k == "LED":
                return it["ref"], "LED", ("circle", mx, my, 8.6)
            if k == "C":
                return it["ref"], "capacitor", ("circle", mx, my, 9.5)
            if k == "PIEZO":
                return it["ref"], "piezo", ("circle", mx, my, 9)
            return it["ref"], "crystal", ("circle", mx, my, 14)
        if k == "SW":
            x0, y0 = self.xy((it["col"], "e")); x1, y1 = self.xy((it["col"] + 2, "f"))
            return it["ref"], "switch", ("rect", x0 - 6, y0 - 5, x1 + 6, y1 + 5)
        if k == "mb102":
            # The module is drawn UNDER the wires and parts (render's order), so a
            # wire over it is visible: it is background, not a body a wire hides.
            # Its own pads sit on the rail holes, where a wire may legally end.
            return None
        return None

    @staticmethod
    def _hit(pt, g):
        x, y = pt
        if g[0] == "rect":
            _, x0, y0, x1, y1 = g
            return x0 <= x <= x1 and y0 <= y <= y1
        if g[0] == "circle":
            _, cx, cy, r = g
            return math.hypot(x - cx, y - cy) <= r
        if g[0] == "capsule":
            _, cx, cy, half, r, ang = g
            ca, sa = math.cos(-ang), math.sin(-ang)
            dx, dy = x - cx, y - cy
            lx, ly = dx * ca - dy * sa, dx * sa + dy * ca
            lx = max(-half, min(half, lx))
            return math.hypot(lx, ly) <= r
        return False

    def clearance(self, upto):
        """Wires drawn over a part body: [(label, a, b, ref, kind), ...].

        A wire is allowed to start or end at a part leg, so the first and last
        few samples are ignored. Every other sample that lands in a body means
        the reader loses sight of that part (or, for an IC, that the wire is
        drawn through the package).
        """
        bodies = [s for s in (self._shape(it) for it in self.b.items
                              if it["build"] <= upto <= it.get("until", 99)) if s]
        wires = [it for it in self.b.items
                 if it["kind"] == "wire" and it["build"] <= upto <= it.get("until", 99)]
        bad = []
        for idx, w in enumerate(wires):
            pts = self.wire_points(w, idx)
            inner = pts[3:-3]
            for ref, kind, g in bodies:
                if self._hit(pts[0], g) or self._hit(pts[-1], g):
                    continue
                n = sum(1 for p in inner if self._hit(p, g))
                if n:
                    bad.append((w.get("label", ""), w["a"], w["b"], ref, kind))
        return bad

    def draw_wire(self, it, new, idx):
        col = wire_color(it.get("label", ""))
        route = self.wire_route(it)
        s = []
        if route:
            d = self._rounded_d(route)
            xa, ya = route[0]
            xb, yb = route[-1]
        else:
            (xa, ya), (xb, yb) = self.xy(it["a"]), self.xy(it["b"])
            p0, (cx1, cy1), (cx2, cy2), p3 = self.wire_ctrl(it, idx)
            xa, ya = p0; xb, yb = p3
            d = f"M {xa:.1f} {ya:.1f} C {cx1:.1f} {cy1:.1f}, {cx2:.1f} {cy2:.1f}, {xb:.1f} {yb:.1f}"
        if new: s.append(f'<path d="{d}" fill="none" stroke="#ffe34d" stroke-width="8" stroke-linecap="round" opacity=".7"/>')
        s.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>')
        s.append(f'<circle cx="{xa}" cy="{ya}" r="3" fill="{col}" stroke="#fff" stroke-width=".8"/><circle cx="{xb}" cy="{yb}" r="3" fill="{col}" stroke="#fff" stroke-width=".8"/>')
        lab = it.get("label", "")
        if lab and lab not in ("+5V", "GND"):
            if route:
                # put the label on a horizontal run, but slide it along every run
                # until the text box is clear of the labels already placed - a bus
                # of parallel jumpers has far more room than one spot per wire
                runs = sorted(((abs(route[i + 1][0] - route[i][0]), i)
                               for i in range(len(route) - 1)
                               if abs(route[i + 1][1] - route[i][1]) < .5), reverse=True)
                tw = 5.3 * len(lab)
                ups = (-6, 12) if idx % 2 == 0 else (12, -6)
                spot = None
                for _, i in runs:
                    x0, x1 = sorted((route[i][0], route[i + 1][0]))
                    ty = route[i][1]
                    for dy in ups:
                        for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.12, 0.88):
                            tx = x0 + (x1 - x0) * t
                            yo = ty + dy
                            box = (tx - tw / 2 - 1.5, yo - 10, tx + tw / 2 + 1.5, yo + 4)
                            if not any(box[0] < b[2] and b[0] < box[2] and
                                       box[1] < b[3] and b[1] < box[3] for b in self._labelbox):
                                spot = (tx, yo, box)
                                break
                        if spot:
                            break
                    if spot:
                        break
                if spot is None and runs:
                    i = runs[0][1]
                    spot = ((route[i][0] + route[i + 1][0]) / 2, route[i][1] - 6,
                            (route[i][0] - tw / 2, route[i][1] - 16,
                             route[i][0] + tw / 2, route[i][1] - 2))
                if spot is None:
                    # a pure vertical run: label it along the wire, at its top end
                    tx, ty = min(route, key=lambda p: p[1])
                    tw = 5.0 * len(lab)
                    self._labelbox.append((tx - 16, ty - 8 - tw, tx - 2, ty - 4))
                    self.labels.append(f'<text transform="translate({tx:.1f},{ty-8:.1f}) rotate(-90)" font-size="8.5" font-weight="bold" fill="{col}" stroke="#fff" stroke-width="2.6" paint-order="stroke">{esc(lab)}</text>')
                else:
                    tx, yo, box = spot
                    self._labelbox.append(box)
                    self.labels.append(f'<text x="{tx:.1f}" y="{yo:.1f}" font-size="9.5" font-weight="bold" fill="{col}" text-anchor="middle" stroke="#fff" stroke-width="2.6" paint-order="stroke">{esc(lab)}</text>')
            else:
                ends = sorted([(ya, xa, it["a"]), (yb, xb, it["b"])])
                ty0, tx0, hole = ends[0]
                if hole[1] in ROWS_TOP:
                    self.labels.append(f'<text transform="translate({tx0:.1f},{ty0-8:.1f}) rotate(-90)" font-size="8.5" font-weight="bold" fill="{col}" stroke="#fff" stroke-width="2.6" paint-order="stroke">{esc(lab)}</text>')
                else:
                    tx, ty = (cx1 + cx2) / 2, (cy1 + cy2) / 2 * 0.75 + (ya + yb) / 2 * 0.25
                    self.labels.append(f'<text x="{tx:.1f}" y="{ty-3:.1f}" font-size="9.5" font-weight="bold" fill="{col}" text-anchor="middle" stroke="#fff" stroke-width="2.6" paint-order="stroke">{esc(lab)}</text>')
        return "\n".join(s)

    LEAD_COLS = ("#7a3fb0", "#0077b6", "#2a9d8f", "#d97706", "#c026d3", "#475569")

    def _connector_style(self, ref):
        """Determine the header style for a connector based on its part name."""
        ic = self.b.c.ics[ref]
        part = ic.part.lower()
        if "pickit" in part or "icsp" in part:
            # PICkit 3: 1x6 vertical header, pin 1 (MCLR) at top
            return "pickit3"
        elif "usbasp" in part or "isp" in part:
            # USBasp / Arduino ICSP: 2x3 header, pin 1 top-left
            return "icsp2x3"
        elif "usb-serial" in part or "serial" in part:
            # USB-serial adapter: 1x4 vertical
            return "usbserial"
        # default: 2x3 for 6 pins, 1xN otherwise
        n = len(ic.pins)
        return "icsp2x3" if n == 6 else "pickit3"

    def _header_geometry(self, box, style):
        """Return (pins, cols, rows, pin_coords) for a header style.
        pin_coords[p] = (x, y) for pin number p (1-indexed).
        """
        x, y, w, h = box
        pin_r = 4.5
        pin_gap = 18.0
        if style == "pickit3":
            # 1 column, 6 rows; the programmer panels sit RIGHT of the board, so
            # the header hugs the panel's left edge and the cables leave towards
            # the board
            cols, rows = 1, 6
            hx = x + 8
            hy = y + 8
            coords = {}
            for p in range(1, 7):
                coords[p] = (hx + 9, hy + 9 + (p - 1) * pin_gap)
            header_rect = (hx, hy, 18, rows * pin_gap + 6)
        elif style == "icsp2x3":
            # 2 columns, 3 rows - Arduino ICSP pinout
            # Pin 1: MISO (top-left), Pin 2: VCC (top-right)
            # Pin 3: SCK (middle-left), Pin 4: MOSI (middle-right)
            # Pin 5: RESET (bottom-left), Pin 6: GND (bottom-right)
            # 24 px pitch (not 18) so the two labels of a row can sit on separate
            # text lines without touching - see draw_panel's legend.
            pin_gap = 24.0
            cols, rows = 2, 3
            hx = x + 8
            hy = y + 8
            coords = {}
            for p in range(1, 7):
                # Arduino UNO ICSP: 1 top-left, 2 top-right, 3 mid-left,
                # 4 mid-right, 5 bottom-left, 6 bottom-right
                col = (p - 1) % 2
                row = (p - 1) // 2
                coords[p] = (hx + 9 + col * pin_gap, hy + 9 + row * pin_gap)
            header_rect = (hx, hy, cols * pin_gap + 4, rows * pin_gap + 6)
        else:  # usbserial or default
            # 1 column, 4 rows
            cols, rows = 1, 4
            hx = x + 8
            hy = y + 8
            coords = {}
            for p in range(1, 5):
                coords[p] = (hx + 9, hy + 9 + (p - 1) * pin_gap)
            header_rect = (hx, hy, 18, rows * pin_gap + 6)
        pins = max(coords.keys())
        return pins, cols, rows, coords, header_rect

    def board_right(self):
        """x of the breadboard's right edge (the same rect render() draws)."""
        return self.X0 + (self.cmax - self.cmin) * P + 38

    def _active_leads(self):
        return [it for it in self.b.items
                if it["kind"] == "lead" and it["build"] <= self.upto <= it.get("until", 99)]

    def lead_panels(self):
        """One panel per programmer with active leads. Returns {ref: (x, y, w, h)}.

        The panels sit to the RIGHT of the board: the programmer is an off-board
        thing, and on the left the MB102 hid every cable.  A loom of vertical
        cable lanes runs between the board edge and the panel.
        """
        refs = []
        for it in self._active_leads():
            if it["conn"] not in refs:
                refs.append(it["conn"])
        # panel height depends on header style
        panel_h = {}
        for r in refs:
            style = self._connector_style(r)
            pins, _, rows, _, hdr = self._header_geometry((0, 0, 0, 0), style)
            panel_h[r] = hdr[3] + 24  # header height + margins for legend
        gap = 12.0
        total = sum(panel_h.values()) + max(0, len(refs) - 1) * gap
        y = self.Y0 + 8.5 * P - total / 2
        px = self.board_right() + 12 + 8 * len(self._active_leads()) + 16
        out = {}
        for r in refs:
            out[r] = (px, y, 150.0, panel_h[r])
            y += panel_h[r] + gap
        return out

    def draw_panel(self, ref, box):
        ic = self.b.c.ics[ref]
        style = self._connector_style(ref)
        pins, cols, rows, pin_coords, hdr = self._header_geometry(box, style)
        hx, hy, hw, hh = hdr
        s = []
        # NO device box - just the header and legend
        # Header background (black PCB with keying notch)
        s.append(f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="3" fill="#1a1a1a" stroke="#000" stroke-width="1.2"/>')
        # Keying notch (pin 1 indicator) - triangle at top-left
        if style == "icsp2x3":
            s.append(f'<path d="M {hx+2} {hy+2} l 6 0 l -3 5 z" fill="#ffe34d"/>')
        else:
            s.append(f'<path d="M {hx+2} {hy+2} l 6 0 l -3 5 z" fill="#ffe34d"/>')
        # Which pins does this build actually lead?  A header pin with no lead is a
        # real physical pin, so it is still drawn - greyed, numbered and crossed -
        # otherwise the panel looks like a shorter plug (the schematic uses the same
        # "not connected" rule).
        short = {}
        for it in self.b.items:
            if (it["kind"] == "lead" and it["conn"] == ref
                    and it["build"] <= self.upto <= it.get("until", 99)):
                p = int(it["pin"])
                short[p] = it.get("label") or ic.pins.get(int(it["pin"]), "")
        # Pin pads and numbers.  They are collected separately and drawn AFTER the
        # leader ticks (see the join at the end), so a tick that has to cross another
        # pad's position is interrupted by that pad instead of looking welded to it.
        nc = []
        pads = []
        for p in range(1, pins + 1):
            px, py = pin_coords[p]
            colr = self.LEAD_COLS[(p - 1) % len(self.LEAD_COLS)]
            if p in short:
                pads.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{4.2}" fill="{colr}" stroke="#fff" stroke-width="0.6"/>')
                pads.append(f'<text x="{px:.1f}" y="{py+2.5:.1f}" font-size="6.5" font-weight="bold" fill="#fff" text-anchor="middle">{p}</text>')
            elif p in ic.pins:
                # a named pin that is deliberately not connected (VCC/VDD): keep the
                # pad and its number so the numbering stays complete, but grey it and
                # add the X so nobody wires it
                pads.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{4.2}" fill="#f2f2f2" stroke="#9a9a9a" stroke-width="0.8"/>')
                pads.append(f'<text x="{px:.1f}" y="{py+2.5:.1f}" font-size="6.5" font-weight="bold" fill="#666" text-anchor="middle">{p}</text>')
                pads.append(f'<text x="{px+6.2:.1f}" y="{py+3.4:.1f}" font-size="8.5" font-weight="bold" fill="#666">×</text>')
                nc.append(p)
            else:
                pads.append(f'<text x="{px:.1f}" y="{py+3:.1f}" font-size="8" font-weight="bold" fill="#666" text-anchor="middle">×</text>')
                nc.append(p)
        ticks, labs = [], []
        if cols == 2:
            # A 2x3 header has two pads on every row, so a leader tick from the
            # left pad would run straight through the right pad: the MISO tick
            # looked welded to the VCC pin.  Print a numbered key instead - one
            # line per PHYSICAL pin, in pin order and in the pad's own colour - so
            # every name is tied to its number and an unused pin says so in words
            # as well as with the X.
            lx0 = hx + hw + 12
            step = min(12.0, (hh - 16) / max(1, pins - 1))
            for p in range(1, pins + 1):
                y = hy + 10 + (p - 1) * step
                colr = self.LEAD_COLS[(p - 1) % len(self.LEAD_COLS)]
                name = ic.pins.get(p, "")
                if p in short:
                    labs.append(f'<circle cx="{lx0:.1f}" cy="{y-2.3:.1f}" r="2.6" fill="{colr}"/>')
                    labs.append(f'<text x="{lx0+7:.1f}" y="{y:.1f}" font-size="7" font-weight="600" '
                                f'fill="{colr}">{p} {esc(name)}</text>')
                else:
                    labs.append(f'<circle cx="{lx0:.1f}" cy="{y-2.3:.1f}" r="2.6" fill="none" '
                                f'stroke="#9a9a9a" stroke-width="0.9"/>')
                    labs.append(f'<text x="{lx0+7:.1f}" y="{y:.1f}" font-size="7" font-weight="600" '
                                f'fill="#666">{p} {esc(name or "not connected")} ×</text>')
        else:
            # Legend: one label per leaded pin, printed beside ITS OWN pad and
            # joined to it by a short leader tick.
            for p in range(1, pins + 1):
                if p not in short:
                    continue
                px, py = pin_coords[p]
                label = short[p]
                colr = self.LEAD_COLS[(p - 1) % len(self.LEAD_COLS)]
                hwe = hdr[2]
                lx, ly = hx + hwe + 9.0, py + 2.5
                tick = f'M {lx-2:.1f} {py:.1f} L {px+4.6:.1f} {py:.1f}'
                ticks.append(f'<path d="{tick}" fill="none" stroke="{colr}" stroke-width="1" opacity=".6"/>')
                labs.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="7" fill="{colr}" text-anchor="start" '
                            f'font-weight="600">{esc(label)}</text>')
        if nc:
            labs.append(f'<text x="{hx+2:.1f}" y="{hy+hh+11:.1f}" font-size="7" fill="#666">× = not connected</text>')
        return "\n".join(s + ticks + pads + labs)

    def lead_path(self, it):
        """The cable from the header pin to its hole.

        The programmer sits to the RIGHT of the board.  Each cable drops into its
        own vertical lane in the gutter between the board's edge and the panel,
        runs to a clear corridor that passes ABOVE or BELOW every part standing
        between the board's right edge and the target column, runs along that
        corridor, then turns beside the target column and steps into the hole at a
        right angle.  Nothing is drawn through an LED block or across a chip.
        """
        xa, ya = self.xy(it["a"])
        pin = int(it["pin"])
        style = self._connector_style(it["conn"])
        _, _, _, pin_coords, _ = self._header_geometry(self.panels[it["conn"]], style)
        px, py = pin_coords[pin]
        k = self._active_leads().index(it)
        loom = self.board_right() + 12 + 7 * k
        # Corridors: the blank strips of board that carry no holes and no parts -
        # above the top rail, between the top rail and row a, below row j, and
        # below the bottom rail.  A cable's long run lives in one of those, so it
        # can never be drawn through an LED block or across a chip body, and its
        # only contact with the working area is the short approach to its hole.
        yn = self.Y0 + ROWY["TN"] * P
        yp = self.Y0 + ROWY["TP"] * P
        yj = self.Y0 + ROWY["j"] * P
        by0 = self.Y0 - 22
        by1 = self.Y0 + 17 * P + 22
        bp = self.Y0 + ROWY["BP"] * P
        top_lanes = [by0 + 8, by0 + 13, yp + 8, yp + 14, yp + 20, yp + 26]
        bot_lanes = [yj + 8, yj + 14, yj + 20, yj + 26, bp + 14, bp + 19]
        top = ya < self.Y0 + 8.5 * P
        lanes = top_lanes if top else bot_lanes
        # pick the lane whose long run crosses the fewest part bodies for this wire,
        # and never give two cables the same line
        if not hasattr(self, "_leadcor"):
            self._leadcor = {}
        if id(it) in self._leadcor:
            cor = self._leadcor[id(it)]
        else:
            xr = self.board_right()
            x0 = min(xa, xr) - 2
            bodies = [self._shape_bbox(g) for g in self._bodies()]
            taken = list(self._leadcor.values())

            def cost(c):
                hits = sum(1 for b in bodies
                           if b[2] >= x0 and b[0] <= xr + 2 and b[1] - 2 <= c <= b[3] + 2)
                clash = sum(1 for v in taken if abs(v - c) < 4.0)
                return (hits + 1.5 * clash, abs(c - ya))
            cor = min(lanes, key=cost)
            self._leadcor[id(it)] = cor
        side = 9.0 if xa + 9.0 < self.board_right() - 6 else -9.0
        return [(px, py), (loom, py), (loom, cor), (xa + side, cor),
                (xa + side, ya), (xa, ya)]

    def draw_lead(self, it, new):
        pts = self.lead_path(it)
        xa, ya = pts[-1]
        pin = int(it["pin"])
        colr = self.LEAD_COLS[(pin - 1) % len(self.LEAD_COLS)]
        d = self._rounded_d(pts, r=6.0)
        s = []
        if new:
            s.append(f'<path d="{d}" fill="none" stroke="#ffe34d" stroke-width="8" stroke-linecap="round" opacity=".55"/>')
        s.append(f'<path d="{d}" fill="none" stroke="{colr}" stroke-width="2.4" stroke-dasharray="7 3.5" stroke-linecap="round"/>')
        # the plug end and its name are drawn last, so they stay readable
        self.labels.append(f'<circle cx="{xa}" cy="{ya}" r="3.4" fill="{colr}" stroke="#fff" stroke-width=".8"/>')
        lab = it.get("label", "")
        if lab:
            self.labels.append(
                f'<text transform="translate({xa-5:.1f},{ya+3:.1f}) rotate(-90)" font-size="7.2" font-weight="bold" '
                f'fill="{colr}" stroke="#fff" stroke-width="2.2" paint-order="stroke">{esc(lab)}</text>'
            )
        return "\n".join(s)

# ----------------------------------------------------------------------------
# 4. Schematic drawing
# ----------------------------------------------------------------------------
ROWP = 46     # vertical pitch of pins on the schematic


def chain_len(ch):
    """Rough drawn width of a horizontal chain, in SVG units (for clearance)."""
    L = 0
    for e in ch.elems:
        k = e.split(":")
        if k[0] in ("R", "C", "LED", "SW", "PIEZO", "XTAL", "POT"):
            L += 14 + 54 + 12          # lead, symbol box, trail
        elif k[0] == "WIPER":
            L += 14 + 20 + 5.5 * len(k[1])
        elif k[0] == "GND":
            L += 52                    # lead, bars and the GND word
        elif k[0] == "+5V":
            L += 34
        elif k[0] == "NET":
            L += 14 + 12 + 7.2 * len(k[1])
        elif k[0] == "PIN":
            L += 14 + 12 + 55
        elif k[0] == "NC":
            L += 14 + 10               # stub and the X marker
    return L

class SchDraw:
    def __init__(self, circuit, upto, title, size=None):
        self.c, self.upto, self.title, self.size = circuit, upto, title, size

    def render(self):
        c, upto = self.c, self.upto
        o = []
        maxx = maxy = 0
        # --- ICs
        boxes = {}
        for ref, ic in c.ics.items():
            pins = sorted(p for p in {ch.start[1] for ch in c.chains if ch.start[0] == ref})
            left = [p for p in pins if ic.sides.get(p, "L") == "L"]
            right = [p for p in pins if ic.sides.get(p, "L") == "R"]
            n = max(len(left), len(right), 1)
            w = max(150, int(8.4 * len(ref + '  ' + ic.part)) + 24); h = n * ROWP + 34
            x, y = ic.at
            boxes[ref] = (x, y, w, h, left, right)
            maxx = max(maxx, x + w + 300); maxy = max(maxy, y + h + 40)
        for ref, (x, y, w, h, left, right) in boxes.items():
            ic = c.ics[ref]
            if ic.connector and not any(ch.start[0] == ref and ch.build <= self.upto <= ch.until for ch in c.chains):
                continue      # a connector that is not plugged in during this build is not drawn
            o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f6f8fb" stroke="#1d3557" stroke-width="2"/>')
            o.append(f'<text x="{x+w/2}" y="{y+17}" font-size="13" font-weight="bold" fill="#1d3557" text-anchor="middle">{esc(ref)}  {esc(ic.part)}</text>')
            # capacitors that bridge two pins of this chip, drawn after the pins
            bridges = [ch for ch in c.chains if ch.branch == "ic" and ch.start[0] == ref
                       and ch.build <= self.upto <= ch.until]
            covered = set()
            for ch in bridges:
                covered.add(tuple(ch.start)); covered.add(tuple(ch.across))
            piny = {}
            for side, plist in (("L", left), ("R", right)):
                for i, p in enumerate(plist):
                    piny[p] = y + 34 + i * ROWP + 8
            for side, plist in (("L", left), ("R", right)):
                for i, p in enumerate(plist):
                    py = piny[p]
                    nm = ic.pins.get(p, "")
                    pnum = "" if ic.named_only else p
                    chains = [ch for ch in c.chains if ch.start == (ref, p)]
                    shown = [ch for ch in chains if ch.build <= self.upto <= ch.until]
                    branches = [ch for ch in shown if ch.branch == "gnd"]
                    normal = [ch for ch in shown if not ch.branch]
                    # a decoupling branch draws the +5V symbol itself, so hide the plain flag
                    has_supply = any(ch.elems == ["+5V"] for ch in normal)
                    if branches:
                        normal = [ch for ch in normal if ch.elems != ["+5V"]]
                    if (ref, p) in covered:
                        # the across-the-chip capacitor draws both supply symbols itself
                        normal = [ch for ch in normal if ch.elems not in (["+5V"], ["GND"])]
                    fade = "" if shown else ' opacity=".28"'
                    if side == "L":
                        o.append(f'<text x="{x+8}" y="{py+4}" font-size="11" fill="#111"{fade}><tspan font-weight="bold">{pnum}</tspan>  {esc(nm)}</text>')
                    else:
                        o.append(f'<text x="{x+w-8}" y="{py+4}" font-size="11" fill="#111" text-anchor="end"{fade}>{esc(nm)}  <tspan font-weight="bold">{pnum}</tspan></text>')
                    sx = x if side == "L" else x + w
                    d = -1 if side == "L" else 1
                    for ch in normal:
                        o.append(self.draw_chain(sx, py, d, ch))
                    for ch in branches:
                        o.append(self.draw_decouple(sx, py, d, ch, has_supply))
            for ch in bridges:
                a, b = tuple(ch.start), tuple(ch.across)
                side = ic.sides.get(a[1], "L")
                if ic.sides.get(b[1], side) != side:
                    raise ValueError(f"{ref}: decoupleIC pins {a[1]} and {b[1]} must be on the same side of the symbol")
                plist = left if side == "L" else right
                sx = x if side == "L" else x + w
                d = -1 if side == "L" else 1
                # keep the capacitor clear of any chain drawn on the rows it spans
                widest = 0
                for p in plist[min(plist.index(a[1]), plist.index(b[1])):max(plist.index(a[1]), plist.index(b[1])) + 1]:
                    for ch2 in c.chains:
                        if ch2.start != (ref, p) or not (ch2.build <= self.upto <= ch2.until):
                            continue
                        if not ch2.branch:
                            widest = max(widest, chain_len(ch2))
                jx = sx + d * max(50, widest + 16)
                o.append(self.draw_decouple_ic(sx, jx, piny[a[1]], piny[b[1]], d, ch))
        # --- free chains (start from a named net) in a panel below
        free = [ch for ch in c.chains if ch.start[0] == "NET" and ch.build <= upto <= ch.until]
        fx0 = 40; fy0 = maxy + 10
        if free:
            o.append(f'<text x="{fx0}" y="{fy0}" font-size="12" font-weight="bold" fill="#444">Parts hanging on a net (same net name = same wire)</text>')
            for i, ch in enumerate(free):
                col, row = i % 2, i // 2
                x = fx0 + 120 + col * 430; y = fy0 + 44 + row * 66
                o.append(self.draw_chain(x, y, 1, ch, start_label=True))
            maxy = fy0 + 44 + ((len(free) + 1) // 2) * 66 + 10
        W = max(maxx, 760)
        top = 54          # title (y 24) + the green "added in this build" line (y 44)
        H = maxy + top + 20
        has_nc = any(e.split(":")[0] == "NC"
                     for ch in c.chains if ch.build <= self.upto <= ch.until
                     for e in ch.elems)
        legend = (f'<text x="{W-14}" y="24" font-size="11" fill="#444" text-anchor="end">'
                  'X = not connected</text>') if has_nc else ""
        # the same tip the breadboard carries: green = the parts this build adds
        has_new = any(ch.build == self.upto and ch.build <= self.upto <= ch.until
                      for ch in c.chains)
        note = ""
        if has_new:
            note = ('<line x1="14" y1="40" x2="31" y2="40" stroke="#0a7a2f" stroke-width="3"/>'
                    '<text x="38" y="44" font-size="11.5" fill="#444">'
                    'Green = parts added in THIS build.</text>')
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
               '<rect width="100%" height="100%" fill="#fff"/>',
               f'<text x="14" y="24" font-size="17" font-weight="bold" fill="#111">{esc(self.title)}</text>',
               note,
               legend,
               f'<g transform="translate(0,{top})">'] + o + ['</g></svg>']
        return "\n".join(out)

    # a chain drawn horizontally; d = +1 to the right, -1 to the left
    def draw_chain(self, x, y, d, ch, start_label=False):
        new = ch.build == self.upto
        col = "#0a7a2f" if new else "#222"
        s = []
        cur = x
        if start_label:
            nm = ch.start[1]
            s.append(self.flag(cur - 6, y, -1, nm, col))
            s.append(f'<line x1="{cur-6}" y1="{y}" x2="{cur}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
        for e in ch.elems:
            k = e.split(":")
            if k[0] == "WIPER":
                s.append(f'<line x1="{cur}" y1="{y}" x2="{cur+d*14}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
                s.append(f'<text x="{cur+d*18}" y="{y+4}" font-size="10" fill="{col}">wiper of {esc(k[1])}</text>')
                continue
            if k[0] in ("R", "C", "LED", "SW", "PIEZO", "XTAL", "POT"):
                s.append(f'<line x1="{cur}" y1="{y}" x2="{cur+d*14}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
                cur += d * 14
                s.append(self.symbol(k, cur, y, d, col, new))
                cur += d * 54
                s.append(f'<line x1="{cur-d*0}" y1="{y}" x2="{cur+d*12}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
                cur += d * 12
            elif k[0] == "GND":
                s.append(f'<line x1="{cur}" y1="{y}" x2="{cur+d*14}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
                s.append(self.gnd(cur + d * 14, y, col, d))
            elif k[0] == "+5V":
                s.append(f'<line x1="{cur}" y1="{y}" x2="{cur+d*14}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
                s.append(self.vcc(cur + d * 14, y, col))
            elif k[0] == "NET":
                s.append(f'<line x1="{cur}" y1="{y}" x2="{cur+d*14}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
                s.append(self.flag(cur + d * 14, y, d, k[1], col))
            elif k[0] == "NC":
                # a deliberate "no connection": short stub ending in an X (legend at the top)
                s.append(f'<line x1="{cur}" y1="{y}" x2="{cur+d*14}" y2="{y}" stroke="{col}" stroke-width="1.8"/>')
                x = cur + d * 14
                s.append(f'<line x1="{x-5}" y1="{y-5}" x2="{x+5}" y2="{y+5}" stroke="{col}" stroke-width="2"/>')
                s.append(f'<line x1="{x-5}" y1="{y+5}" x2="{x+5}" y2="{y-5}" stroke="{col}" stroke-width="2"/>')
        return "\n".join(s)

    def draw_decouple(self, x, y, d, ch, has_supply):
        """A decoupling capacitor drawn as a vertical branch at its supply pin.

        The pin's horizontal wire runs to a junction. Above the junction is the
        supply symbol (when the pin also had a plain +5V chain, which the caller
        suppressed); below it the capacitor and a GND symbol. That is the usual
        schematic way to show a bypass capacitor and it makes the pin obvious.
        """
        new = ch.build == self.upto
        col = "#0a7a2f" if new else "#222"
        cap = ch.elems[0].split(":")
        ref = cap[1]
        val = cap[2] if len(cap) > 2 else ""
        jx = x + d * 50
        s = [f'<line x1="{x}" y1="{y}" x2="{jx}" y2="{y}" stroke="{col}" stroke-width="1.8"/>']
        if has_supply:
            s.append(f'<line x1="{jx}" y1="{y}" x2="{jx}" y2="{y-10}" stroke="{col}" stroke-width="1.8"/>')
            s.append(self.vcc(jx, y - 10, col))
        s.append(f'<circle cx="{jx}" cy="{y}" r="2.6" fill="{col}"/>')
        # capacitor: two horizontal plates on a vertical lead
        s.append(f'<line x1="{jx}" y1="{y}" x2="{jx}" y2="{y+11}" stroke="{col}" stroke-width="1.8"/>')
        s.append(f'<line x1="{jx-11}" y1="{y+11}" x2="{jx+11}" y2="{y+11}" stroke="{col}" stroke-width="2"/>')
        s.append(f'<line x1="{jx-11}" y1="{y+19}" x2="{jx+11}" y2="{y+19}" stroke="{col}" stroke-width="2"/>')
        s.append(f'<line x1="{jx}" y1="{y+19}" x2="{jx}" y2="{y+28}" stroke="{col}" stroke-width="1.8"/>')
        s.append(self.gnd(jx, y + 28, col, d, label=False))
        # label on the inside, between the capacitor and the IC, where the area is clear
        lx = jx - d * 12
        anchor = "start" if d < 0 else "end"
        s.append(f'<text x="{lx}" y="{y+12}" font-size="9.5" font-weight="bold" fill="{col}" text-anchor="{anchor}">{esc(ref)}</text>')
        s.append(f'<text x="{lx}" y="{y+23}" font-size="9.5" font-weight="600" fill="{col}" text-anchor="{anchor}">{esc(val)}</text>')
        return "\n".join(s)

    def draw_decouple_ic(self, x, jx, ya, yb, d, ch):
        """A capacitor drawn across two pins of one IC (supply pin to ground pin).

        The two pin stubs run out to a vertical wire; the capacitor sits in the
        middle of that wire. The supply symbol points away from the capacitor at
        the supply pin, and the ground symbol away from it at the ground pin, so
        the reader sees "pin 7 - C1 - pin 8" with +5 V and GND attached.
        """
        new = ch.build == self.upto
        col = "#0a7a2f" if new else "#222"
        cap = ch.elems[0].split(":")
        ref = cap[1]
        val = cap[2] if len(cap) > 2 else ""
        a, b = tuple(ch.start), tuple(ch.across)

        def terminal(pin, term):
            return any(not c2.branch and c2.elems == [term]
                       and c2.build <= self.upto <= c2.until
                       for c2 in self.c.chains if c2.start == pin)

        supply = a if terminal(a, "+5V") else b
        ground = b if terminal(b, "GND") else a
        top, bot = min(ya, yb), max(ya, yb)
        mid = (top + bot) / 2
        p1, p2 = mid - 4, mid + 4
        s = []
        # the two pin stubs and the vertical run between them
        s.append(f'<line x1="{x}" y1="{ya}" x2="{jx}" y2="{ya}" stroke="{col}" stroke-width="1.8"/>')
        s.append(f'<line x1="{x}" y1="{yb}" x2="{jx}" y2="{yb}" stroke="{col}" stroke-width="1.8"/>')
        s.append(f'<line x1="{jx}" y1="{top}" x2="{jx}" y2="{p1}" stroke="{col}" stroke-width="1.8"/>')
        s.append(f'<line x1="{jx}" y1="{p2}" x2="{jx}" y2="{bot}" stroke="{col}" stroke-width="1.8"/>')
        s.append(f'<line x1="{jx-11}" y1="{p1}" x2="{jx+11}" y2="{p1}" stroke="{col}" stroke-width="2"/>')
        s.append(f'<line x1="{jx-11}" y1="{p2}" x2="{jx+11}" y2="{p2}" stroke="{col}" stroke-width="2"/>')
        s.append(f'<circle cx="{jx}" cy="{ya}" r="2.6" fill="{col}"/>')
        s.append(f'<circle cx="{jx}" cy="{yb}" r="2.6" fill="{col}"/>')
        # supply and ground symbols point away from the capacitor
        ys = ya if supply == a else yb
        yg = ya if ground == a else yb
        s.append(self.vcc(jx, ys, col, flip=(ys > mid)))
        s.append(self.gnd(jx, yg, col, d, label=False, flip=(yg < mid)))
        # label on the inside, next to the capacitor
        lx = jx - d * 12
        anchor = "end" if d > 0 else "start"
        s.append(f'<text x="{lx}" y="{mid-2}" font-size="9.5" font-weight="bold" fill="{col}" text-anchor="{anchor}">{esc(ref)}</text>')
        s.append(f'<text x="{lx}" y="{mid+11}" font-size="9.5" font-weight="600" fill="{col}" text-anchor="{anchor}">{esc(val)}</text>')
        return "\n".join(s)

    def symbol(self, k, x, y, d, col, new):
        kind, ref = k[0], k[1]; val = k[2] if len(k) > 2 else ""
        cx = x + d * 27
        s = []
        lab = f'<text x="{cx}" y="{y-12}" font-size="10" font-weight="bold" fill="{col}" text-anchor="middle">{esc(ref)}</text>'
        val_tag = lambda vy, txt: f'<text x="{cx}" y="{vy}" font-size="10" font-weight="600" fill="{col}" text-anchor="middle">{esc(txt)}</text>'
        if kind == "R":
            s.append(f'<rect x="{cx-18}" y="{y-6}" width="36" height="12" fill="#fff" stroke="{col}" stroke-width="1.8"/>')
            s.append(lab + val_tag(y + 21, pretty_ohms(val)))
        elif kind == "LED":
            # triangle pointing in the direction of current flow (away from the pin).
            # The body is filled with the LED's own token colour so the reader can
            # tell LEDs apart, but the label is just the designator: the docs no
            # longer prescribe a particular physical LED colour.
            led_fill, led_stroke = LED_COLOURS.get(val, LED_COLOURS["red"])
            tip = cx + d * 8; base = cx - d * 8
            s.append(f'<polygon points="{base},{y-9} {base},{y+9} {tip},{y}" fill="{led_fill}" stroke="{led_stroke}" stroke-width="1.8"/>')
            s.append(f'<line x1="{tip}" y1="{y-9}" x2="{tip}" y2="{y+9}" stroke="{led_stroke}" stroke-width="1.8"/>')
            s.append(f'<path d="M {cx-2} {y-12} l 7 -7 m -3 0 h 3 v 3 M {cx+6} {y-9} l 7 -7 m -3 0 h 3 v 3" fill="none" stroke="{col}" stroke-width="1.1"/>')
            # The designator sits on the line above the symbol (see the ISP build-3
            # page: a colour under the LED overwrote the next chain's designator).
            s.append(lab.replace(f'y="{y-12}"', f'y="{y-23}"'))
        elif kind == "POT":
            s.append(f'<rect x="{cx-18}" y="{y-6}" width="36" height="12" fill="#fff" stroke="{col}" stroke-width="1.8"/>')
            s.append(f'<path d="M {cx} {y-20} L {cx} {y-7} M {cx-4} {y-12} L {cx} {y-7} L {cx+4} {y-12}" fill="none" stroke="{col}" stroke-width="1.6"/>')
            s.append(lab.replace(f'y="{y-12}"', f'y="{y-24}"') + val_tag(y + 21, f"{pretty_ohms(val)} pot"))
        elif kind == "XTAL":
            s.append(f'<line x1="{cx-10}" y1="{y-11}" x2="{cx-10}" y2="{y+11}" stroke="{col}" stroke-width="2"/><line x1="{cx+10}" y1="{y-11}" x2="{cx+10}" y2="{y+11}" stroke="{col}" stroke-width="2"/>')
            s.append(f'<rect x="{cx-5}" y="{y-8}" width="10" height="16" fill="#fff" stroke="{col}" stroke-width="1.8"/>')
            s.append(lab + val_tag(y + 25, val))
        elif kind == "C":
            s.append(f'<line x1="{cx-4}" y1="{y-11}" x2="{cx-4}" y2="{y+11}" stroke="{col}" stroke-width="2"/><line x1="{cx+4}" y1="{y-11}" x2="{cx+4}" y2="{y+11}" stroke="{col}" stroke-width="2"/>')
            s.append(lab + val_tag(y + 25, val))
        elif kind == "SW":
            s.append(f'<circle cx="{cx-14}" cy="{y}" r="3" fill="#fff" stroke="{col}" stroke-width="1.6"/><circle cx="{cx+14}" cy="{y}" r="3" fill="#fff" stroke="{col}" stroke-width="1.6"/>')
            s.append(f'<line x1="{cx-14}" y1="{y-3}" x2="{cx+12}" y2="{y-13}" stroke="{col}" stroke-width="1.8"/>')
            s.append(lab + val_tag(y + 21, f"{val} button"))
        elif kind == "PIEZO":
            s.append(f'<rect x="{cx-16}" y="{y-10}" width="32" height="20" rx="3" fill="#fff6d6" stroke="{col}" stroke-width="1.8"/>')
            s.append(f'<path d="M {cx-10} {y} q 3 -8 5 0 t 5 0 t 5 0" fill="none" stroke="{col}" stroke-width="1.4"/>')
            s.append(lab.replace(f'y="{y-12}"', f'y="{y-15}"') + val_tag(y + 24, val or "piezo"))
        return "\n".join(s)

    def gnd(self, x, y, col, d=1, label=True, flip=False):
        bars = (f'<g stroke="{col}" stroke-width="1.8"><line x1="{x}" y1="{y}" x2="{x}" y2="{y+6}"/><line x1="{x-10}" y1="{y+6}" x2="{x+10}" y2="{y+6}"/><line x1="{x-6}" y1="{y+10}" x2="{x+6}" y2="{y+10}"/><line x1="{x-2.5}" y1="{y+14}" x2="{x+2.5}" y2="{y+14}"/></g>')
        if flip:
            bars = f'<g transform="translate({x},{y}) scale(1,-1) translate({-x},{-y})">{bars}</g>'
        if not label:
            return bars
        ty = y - 18 if flip else y + 13
        txt = f'<text x="{x+14*d}" y="{ty}" font-size="9" fill="{col}" text-anchor="{"start" if d>0 else "end"}">GND</text>'
        return bars + txt

    def vcc(self, x, y, col, flip=False):
        g = (f'<g stroke="{col}" stroke-width="1.8"><line x1="{x}" y1="{y}" x2="{x}" y2="{y-8}"/><line x1="{x-9}" y1="{y-8}" x2="{x+9}" y2="{y-8}"/></g>')
        if flip:
            g = f'<g transform="translate({x},{y}) scale(1,-1) translate({-x},{-y})">{g}</g>'
        ty = y + 19 if flip else y - 12
        return (g + f'<text x="{x}" y="{ty}" font-size="10" font-weight="bold" fill="#b00020" text-anchor="middle">{esc(self.c.supply_label)}</text>')

    def flag(self, x, y, d, name, col):
        w = 12 + 7.2 * len(name)
        if d > 0:
            pts = f"{x},{y} {x+8},{y-8} {x+w},{y-8} {x+w},{y+8} {x+8},{y+8}"; tx = x + 10 + (w - 10) / 2 - 1
        else:
            pts = f"{x},{y} {x-8},{y-8} {x-w},{y-8} {x-w},{y+8} {x-8},{y+8}"; tx = x - 10 - (w - 10) / 2 + 1
        return (f'<polygon points="{pts}" fill="#eef4ff" stroke="{col}" stroke-width="1.6"/>'
                f'<text x="{tx}" y="{y+4}" font-size="11" font-weight="bold" fill="#0b3d91" text-anchor="middle">{esc(name)}</text>')


# ----------------------------------------------------------------------------
# 5. Tables
# ----------------------------------------------------------------------------
def pin_table(circuit, board, build):
    """Markdown 'what connects to what' for the parts added in this build (chains)."""
    rows = []
    for ch in circuit.chains:
        if ch.build != build: continue
        if ch.start[0] == "NET": start = f"net **{ch.start[1]}**"
        else:
            ic = circuit.ics[ch.start[0]]
            start = f"{ic.ref} pin **{ch.start[1]}** ({ic.pins.get(ch.start[1], '')})"
        steps = []
        for i, e in enumerate(ch.elems):
            k = e.split(":")
            if k[0] == "R": steps.append(f"{k[1]} {pretty_ohms(k[2])}")
            elif k[0] == "LED":
                prev = ch.elems[i - 1].split(":")[0] if i else ""
                steps.append(f"{k[1]} LED (long leg towards {'the resistor' if prev == 'R' else 'the chip'})")
            elif k[0] == "C": steps.append(f"{k[1]} {k[2]}")
            elif k[0] == "SW": steps.append(f"{k[1]} button")
            elif k[0] == "PIEZO": steps.append(f"{k[1]} piezo")
            elif k[0] == "GND": steps.append("**GND**")
            elif k[0] == "+5V": steps.append(f"**{circuit.supply_label}**")
            elif k[0] == "POT": steps.append(f"{k[1]} {k[2]} potentiometer (outer legs)")
            elif k[0] == "WIPER": steps.append(f"{k[1]} wiper (middle leg)")
            elif k[0] == "XTAL": steps.append(f"{k[1]} {k[2]} crystal")
            elif k[0] == "NET": steps.append(f"net **{k[1]}**")
            elif k[0] == "NC": steps.append("**not connected**")
            elif k[0] == "PIN":
                pn = int(k[2]) if k[2].isdigit() else k[2]
                ic = circuit.ics[k[1]]
                steps.append(f"{k[1]} pin **{pn}** ({ic.pins.get(pn, '')})")
        rows.append((start, " → ".join(steps)))
    return rows

def pretty_ohms(v):
    if v.endswith("R"): return v[:-1] + " Ω"
    if "k" in v:
        a, _, b = v.partition("k")
        return f"{a}.{b} kΩ" if b else f"{a} kΩ"
    return v
