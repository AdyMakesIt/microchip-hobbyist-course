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

    def ic(self, ref, col, build, rows=None):
        ic = self.c.ics[ref]
        rows = rows or (("e", "f") if ic.width == "skinny" else ("d", "h"))
        self.items.append(dict(kind="ic", ref=ref, col=col, rows=rows, build=build))

    def two(self, ref, a, b, build, **kw):
        """a resistor, capacitor, LED (a=anode,b=cathode) or piezo between two holes."""
        kind = self.c.parts[ref][0]
        self.items.append(dict(kind=kind, ref=ref, a=parse_hole(a), b=parse_hole(b), build=build, **kw))

    def wire(self, a, b, build, label="", until=99, **kw):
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
        Set `voltage` for both rails, or override `top_voltage` / `bottom_voltage` ('5 V', '3.3 V', or 'OFF').
        """
        v_top = top_voltage or voltage
        v_bot = bottom_voltage or voltage
        self.items.append(
            dict(
                kind="mb102",
                col=col,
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
                rail_pairs = [
                    ("TP", "TN", it.get("top_voltage", it.get("voltage", "5 V"))),
                    ("BP", "BN", it.get("bottom_voltage", it.get("voltage", "5 V"))),
                ]
                for r_plus, r_gnd, v_str in rail_pairs:
                    u(("net", "GND"), hole_node((col, r_gnd)))
                    if v_str == "3.3 V":
                        u(("net", "+3.3V"), hole_node((col, r_plus)))
                    elif v_str != "OFF":
                        u(("net", "+5V"), hole_node((col, r_plus)))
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
ROWY = {"TP": 0, "TN": 1, "a": 3.0, "b": 4.0, "c": 5.0, "d": 6.0, "e": 7.0,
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
                cols += [it["col"], it["col"] + 2]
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
            elif it["kind"] == "mb102": allcols += [it["col"], it["col"] + 2]
            else:
                for k in ("a", "b", "w"):
                    if k in it: allcols.append(it[k][0])
        self.cmin = cmin if cmin is not None else max(1, min(allcols) - 3)
        self.cmax = cmax if cmax is not None else min(63, max(allcols) + 3)
    
    def draw_mb102(self, it, new):
        col = it["col"]
        v_top = it.get("top_voltage", it.get("voltage", "5 V"))
        v_bot = it.get("bottom_voltage", it.get("voltage", "5 V"))
        x_pin, y_tp = self.xy((col, "TP"))
        _, y_bp = self.xy((col, "BP"))
        x_right = x_pin + 2 * P + 8
        x_left = x_pin - 116
        y_top = y_tp - 10
        y_bot = y_bp + 10
        h = y_bot - y_top
        mid_y = (y_top + y_bot) / 2
        s = []
        if new:
            s.append(
                f'<rect x="{x_left-6}" y="{y_top-6}" width="{x_right-x_left+12}" '
                f'height="{h+12}" rx="8" fill="#ffe34d" opacity=".6"/>'
            )
        # Main black PCB on the left end of the rails
        s.append(
            f'<rect x="{x_left}" y="{y_top}" width="{x_right-x_left}" height="{h}" '
            f'rx="4" fill="#1e2229" stroke="#000" stroke-width="1.5"/>'
        )
        # DC barrel jack (top-left) & USB-A socket (bottom-left)
        s.append(f'<rect x="{x_left-10}" y="{y_top+14}" width="34" height="28" rx="2" fill="#2b2b2b" stroke="#000"/>')
        s.append(f'<text x="{x_left+7}" y="{y_top+31}" font-size="8" fill="#ccc" text-anchor="middle">7–12V</text>')
        s.append(f'<rect x="{x_left-8}" y="{y_bot-44}" width="32" height="30" rx="2" fill="#cfd4dc" stroke="#555"/>')
        s.append(f'<text x="{x_left+8}" y="{y_bot-26}" font-size="8" fill="#222" text-anchor="middle">USB</text>')
        # White power switch & green LED
        s.append(f'<rect x="{x_left+42}" y="{mid_y-12}" width="18" height="24" rx="3" fill="#f2f2f2" stroke="#555"/>')
        s.append(f'<circle cx="{x_left+74}" cy="{mid_y}" r="4.5" fill="#2ecc71" stroke="#145a32"/>')

        # Top and bottom jumper headers (left = 5V, right = 3.3V)
        for ry, v_rail in ((y_top + 18, v_top), (y_bot - 18, v_bot)):
            hx = x_right - 46
            s.append(f'<rect x="{hx}" y="{ry-7}" width="36" height="14" rx="2" fill="#333" stroke="#666"/>')
            if v_rail == "5 V":
                s.append(f'<rect x="{hx+2}" y="{ry-5}" width="16" height="10" rx="1" fill="#f1c40f"/>')
            elif v_rail == "3.3 V":
                s.append(f'<rect x="{hx+18}" y="{ry-5}" width="16" height="10" rx="1" fill="#f1c40f"/>')
            s.append(f'<text x="{hx+18}" y="{ry-10}" font-size="7.5" fill="#ffe34d" text-anchor="middle">{esc(v_rail)}</text>')

        # Title rotated 90 degrees, centered vertically on the right-hand side of the MB102
        tx = x_right - 22
        v_summary = v_top if v_top == v_bot else f"{v_top} / {v_bot}"
        s.append(
            f'<g transform="translate({tx},{mid_y}) rotate(90)">'
            f'<text x="0" y="-4" font-size="11" font-weight="bold" fill="#fff" text-anchor="middle">MB102</text>'
            f'<text x="0" y="9" font-size="8.5" fill="#ffe34d" text-anchor="middle">{esc(v_summary)}</text>'
            f'</g>'
        )

        # Header pins plugging into TP, TN, BN, BP
        for rname in ("TP", "TN", "BN", "BP"):
            px, py = self.xy((col, rname))
            s.append(f'<circle cx="{px}" cy="{py}" r="3.2" fill="#f1c40f" stroke="#000" stroke-width=".8"/>')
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
        W = self.X0 + (self.cmax - self.cmin + 1) * P + 40
        H = self.Y0 + 19 * P + 44
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" font-family="{FONT}">']
        o.append(f'<rect width="100%" height="100%" fill="#ffffff"/>')
        o.append(f'<text x="14" y="26" font-size="17" font-weight="bold" fill="#111">{esc(self.title)}</text>')
        o.append(f'<text x="14" y="46" font-size="11.5" fill="#444">Breadboard layout. Yellow glow = parts to add in THIS build. Hole names such as 13j mean column 13, row j.</text>')
        bx0 = self.X0 - 38; bx1 = self.X0 + (self.cmax - self.cmin) * P + 38
        by0 = self.Y0 - 22; by1 = self.Y0 + 17 * P + 22
        o.append(f'<rect x="{bx0}" y="{by0}" width="{bx1-bx0}" height="{by1-by0}" rx="6" fill="#f4efe6" stroke="#b9b09f" stroke-width="1.5"/>')
        # centre channel
        cy0 = self.Y0 + 7 * P + 5; cy1 = self.Y0 + 10 * P - 5
        o.append(f'<rect x="{bx0}" y="{cy0}" width="{bx1-bx0}" height="{cy1-cy0}" fill="#d9d2c2"/>')
        # rail colour stripes
        for rname, colr in (("TP", "#d62728"), ("TN", "#1f5fbf"), ("BN", "#1f5fbf"), ("BP", "#d62728")):
            y = self.Y0 + ROWY[rname] * P
            o.append(f'<line x1="{bx0+6}" y1="{y-8.5}" x2="{bx1-6}" y2="{y-8.5}" stroke="{colr}" stroke-width="1.3" opacity=".7"/>')
            sym = "+" if rname in ("TP", "BP") else "−"
            o.append(f'<text x="{bx0+14}" y="{y+4}" font-size="11" font-weight="bold" fill="{colr}">{sym}</text>')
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
        # items (draw order: IC body, wires, small parts, off-board leads)
        order = {"ic": 0, "wire": 1, "R": 2, "C": 2, "LED": 2, "PIEZO": 2, "XTAL": 2, "POT": 2, "SW": 2, "lead": 3, "mb102": 3, "battery": 3}
        wi = 0
        self.labels = []
        self.lead_idx = 0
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
            s.append(f'<circle cx="{mx}" cy="{my}" r="8.6" fill="#d32f2f" stroke="#7a1010"/>')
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
        p0, c1, c2, p3 = self.wire_ctrl(it, idx)
        pts = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            pts.append((u*u*u*p0[0] + 3*u*u*t*c1[0] + 3*u*t*t*c2[0] + t*t*t*p3[0],
                        u*u*u*p0[1] + 3*u*u*t*c1[1] + 3*u*t*t*c2[1] + t*t*t*p3[1]))
        return pts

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
            x, ytp = self.xy((it["col"], "TP")); _, ybp = self.xy((it["col"], "BP"))
            return "MB102", "power module", ("rect", x - 122, ytp - 10, x + 2 * P + 8, ybp + 10)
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
        (xa, ya), (xb, yb) = self.xy(it["a"]), self.xy(it["b"])
        col = wire_color(it.get("label", ""))
        p0, (cx1, cy1), (cx2, cy2), p3 = self.wire_ctrl(it, idx)
        xa, ya = p0; xb, yb = p3
        d = f"M {xa:.1f} {ya:.1f} C {cx1:.1f} {cy1:.1f}, {cx2:.1f} {cy2:.1f}, {xb:.1f} {yb:.1f}"
        s = []
        if new: s.append(f'<path d="{d}" fill="none" stroke="#ffe34d" stroke-width="8" stroke-linecap="round" opacity=".7"/>')
        s.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="3.2" stroke-linecap="round"/>')
        s.append(f'<circle cx="{xa}" cy="{ya}" r="3" fill="{col}" stroke="#fff" stroke-width=".8"/><circle cx="{xb}" cy="{yb}" r="3" fill="{col}" stroke="#fff" stroke-width=".8"/>')
        lab = it.get("label", "")
        if lab and lab not in ("+5V", "GND"):
            ends = sorted([(ya, xa, it["a"]), (yb, xb, it["b"])])
            ty0, tx0, hole = ends[0]
            if hole[1] in ROWS_TOP:
                self.labels.append(f'<text transform="translate({tx0:.1f},{ty0-8:.1f}) rotate(-90)" font-size="8.5" font-weight="bold" fill="{col}" stroke="#fff" stroke-width="2.6" paint-order="stroke">{esc(lab)}</text>')
            else:
                tx, ty = (cx1 + cx2) / 2, (cy1 + cy2) / 2 * 0.75 + (ya + yb) / 2 * 0.25
                self.labels.append(f'<text x="{tx:.1f}" y="{ty-3:.1f}" font-size="9.5" font-weight="bold" fill="{col}" text-anchor="middle" stroke="#fff" stroke-width="2.6" paint-order="stroke">{esc(lab)}</text>')
        return "\n".join(s)

    def draw_lead(self, it, new):
        xa, ya = self.xy(it["a"])
        conn = self.b.c.ics[it["conn"]]
        active_leads = [
            x for x in self.b.items
            if x["kind"] == "lead" and x["build"] <= self.upto <= x.get("until", 99)
        ]
        total_leads = max(1, len(active_leads))
        idx = self.lead_idx
        self.lead_idx += 1

        palette = ["#7a3fb0", "#0077b6", "#2a9d8f", "#d97706", "#c026d3", "#475569"]
        stroke_col = palette[idx % len(palette)]

        bx = 10.0
        bw = 128.0
        step_y = 28.0
        mid_board_y = self.Y0 + 8.5 * P
        start_y = mid_board_y - ((total_leads - 1) * step_y) / 2.0
        yy = start_y + idx * step_y
        xe = bx + bw

        # Route smoothly above or below an MB102 if present so leads never cut across its PCB
        ctrl_y1, ctrl_y2 = ya, yy
        for other in self.b.items:
            if other["kind"] == "mb102" and other["build"] <= self.upto <= other.get("until", 99):
                mcol = other["col"]
                _, my_tp = self.xy((mcol, "TP"))
                _, my_bp = self.xy((mcol, "BP"))
                mb_top, mb_bot = my_tp - 14.0, my_bp + 14.0
                dodge_y = mb_top - 12.0 if ya < mid_board_y else mb_bot + 12.0
                ctrl_y1 = dodge_y
                ctrl_y2 = dodge_y
                break

        d = f"M {xa:.1f} {ya:.1f} C {xa-50:.1f} {ctrl_y1:.1f}, {xe+50:.1f} {ctrl_y2:.1f}, {xe:.1f} {yy:.1f}"
        txt = f"{conn.part}: {it['label']}" if conn.named_only else f"{conn.part} pin {it['pin']} {it['label']}"
        s = []
        if new:
            s.append(f'<path d="{d}" fill="none" stroke="#ffe34d" stroke-width="8" stroke-linecap="round" opacity=".7"/>')
        s.append(f'<path d="{d}" fill="none" stroke="{stroke_col}" stroke-width="2.3" stroke-dasharray="6 3" stroke-linecap="round"/>')
        s.append(f'<circle cx="{xa}" cy="{ya}" r="3.2" fill="{stroke_col}" stroke="#fff" stroke-width=".7"/>')
        s.append(
            f'<rect x="{bx}" y="{yy-9.5}" width="{bw}" height="19" rx="3" fill="#f8f5fc" stroke="{stroke_col}" stroke-width="1.2"/>'
            f'<text x="{bx+bw/2}" y="{yy+3.5}" font-size="9" fill="#222" text-anchor="middle">{esc(txt)}</text>'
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
        W = max(maxx, 760); H = maxy + 20
        has_nc = any(e.split(":")[0] == "NC"
                     for ch in c.chains if ch.build <= self.upto <= ch.until
                     for e in ch.elems)
        legend = (f'<text x="{W-14}" y="24" font-size="11" fill="#444" text-anchor="end">'
                  'X = not connected</text>') if has_nc else ""
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H+34}" width="{W}" height="{H+34}" font-family="{FONT}">',
               '<rect width="100%" height="100%" fill="#fff"/>',
               f'<text x="14" y="24" font-size="17" font-weight="bold" fill="#111">{esc(self.title)}</text>',
               legend,
               f'<g transform="translate(0,34)">'] + o + ['</g></svg>']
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
            # triangle pointing in the direction of current flow (away from the pin)
            tip = cx + d * 8; base = cx - d * 8
            s.append(f'<polygon points="{base},{y-9} {base},{y+9} {tip},{y}" fill="#fff" stroke="{col}" stroke-width="1.8"/>')
            s.append(f'<line x1="{tip}" y1="{y-9}" x2="{tip}" y2="{y+9}" stroke="{col}" stroke-width="1.8"/>')
            s.append(f'<path d="M {cx-2} {y-12} l 7 -7 m -3 0 h 3 v 3 M {cx+6} {y-9} l 7 -7 m -3 0 h 3 v 3" fill="none" stroke="{col}" stroke-width="1.1"/>')
            s.append(lab.replace(f'y="{y-12}"', f'y="{y-23}"') + (val_tag(y + 21, val) if val else ""))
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
