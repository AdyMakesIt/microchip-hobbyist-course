# Circuit system guide

How the course turns one Python description into a schematic, a breadboard layout,
the tables on the build pages, the KiCad files and the purchasing lists - and how to
change a circuit by hand without breaking the checks.

Written after tracing the code in `maintainer/tools/` (December 2026). Everything below
matches the code as it stands; when the code and this guide disagree, the code wins.

---

## 0. The short version

1. A circuit is described **once**, in `maintainer/tools/circuits/month_NN.py`, in two layers:
   * **schematic**: `c.chain(("U1", pin), ["R:R1:680R", "LED:D1:red", "GND"], build)`
   * **breadboard**: `b.ic(...)`, `b.wire(...)`, `b.two(...)`, `b.lead(...)`, ...
2. `b.verify(build)` rebuilds both netlists and compares them. **Any difference = no picture is written.**
3. `make_all.py` verifies, then draws SVG + PNG for every build of every circuit.
4. `sync_docs.py` writes the placement, connection, BOM and code tables **between markers** in the Markdown pages.
5. `check_all.py` runs all of the above plus logic tests, link checks and stale-text checks.
6. So when you move a part: edit the circuit file, make `verify()` pass first, then regenerate. Never hand-edit a generated table.

The most common reason "the images are not built" is **not** the drawing code - it is that
the circuit module cannot be imported (a Python error) or `verify()` returned a problem.
`make_all.py` deliberately refuses to draw a layout that disagrees with its schematic.

---

## 1. Where everything lives

| Path                                                      | Role                                                                                                                                  | Writes?                                                  |
| --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| `maintainer/tools/circuits/__init__.py`                   | the registry `CIRCUITS`: id, month, folder, prefix, image prefix, builds, function                                                    | no                                                       |
| `maintainer/tools/circuits/month_01.py` ... `month_06.py` | the actual circuits (schematic chains + breadboard items)                                                                             | no                                                       |
| `maintainer/tools/circuits/_helpers.py`                   | shared snippets: rails, decoupling cap, 5-pin ISP header, MB102/battery, LED unit, 6-pin PICkit header (optional VDD)                 | no                                                       |
| `maintainer/tools/mhc_draw.py`                            | the model (`Circuit`, `Board`, `IC`), the checker (`verify`), the SVG renderers (`SchDraw`, `BBDraw`), the table helper (`pin_table`) | no                                                       |
| `maintainer/tools/make_all.py`                            | verify + draw every build                                                                                                             | yes: `<month>/images/*.svg`, `*.png`                     |
| `maintainer/tools/make_extra.py`                          | three teaching diagrams (dice pips, DIP numbering, breadboard strips)                                                                 | yes: images in month 1 and `start-here/images`           |
| `maintainer/tools/make_hardware.py`                       | KiCad BOM + netlist CSVs and hardware READMEs                                                                                         | yes: `<month>/hardware/`                                 |
| `maintainer/tools/make_bench_sheets.py`                   | printable bench sheets assembled from the build pages                                                                                 | yes: `<month>/*-bench.md`                                |
| `maintainer/tools/make_projects.py`                       | copies `code/` into PlatformIO/Arduino projects, checks they match, writes project status                                             | yes: `<month>/projects/`, `maintainer/PROJECT_STATUS.md` |
| `maintainer/tools/make_purchasing.py`                     | course overview, purchasing plan, parts catalogue + CSVs; uses `bom_counts()` from the circuits                                       | yes: `start-here/*.md`, `*.csv`                          |
| `maintainer/tools/sync_readme_months.py`                  | rewrites the months table in the root `README.md` from `course_data.PLAN`                                                             | yes: `README.md`                                         |
| `maintainer/tools/sync_docs.py`                           | fills the marker blocks in the build pages; aligns tables                                                                             | yes: `month-*/**/*.md`                                   |
| `maintainer/tools/format_tables.py`                       | pads Markdown tables so pipes line up in the source; called by `sync_docs`                                                            | yes: every `.md`                                         |
| `maintainer/tools/check_all.py`                           | the master check                                                                                                                      | yes (through the generators)                             |
| `maintainer/tools/circuit_status.py`                      | read-only PASS/FAIL report for every circuit build; the fast loop while moving parts                                                  | no                                                       |
| `maintainer/tools/menu.py`                                | menu wrapper for all of the above                                                                                                     | yes (through them)                                       |
| `maintainer/tools/svg2png.js`                             | SVG -> PNG with Node + `sharp`                                                                                                        | yes                                                      |
| `maintainer/tools/course_data.py`                         | course plan, chips, stock, links (not circuit geometry)                                                                               | no                                                       |

`maintainer/README.md`, `maintainer/AUTHORING_GUIDE.md` and `maintainer/PROJECTS_AND_HARDWARE_GUIDE.md`
all name the circuit code as the `tools/circuits/` package: one module per month, registered in
`tools/circuits/__init__.py`. There is no single `tools/circuits.py` file.

A read-only helper, `circuit_status.py`, ships in the same folder
(`maintainer/tools/circuit_status.py`) and is menu option **12**. It runs the fast verification
loop described in section 7; it writes nothing and needs no Node or bash.

---

## 2. The pipeline at a glance

```text
circuits/month_NN.py
   |  defines c (schematic) and b (breadboard)
   v
Board.verify(build)  <-- compares Circuit.netlist(build) with Board.classes(build)
   |
   +-- problems?  -> make_all.py prints "!!", writes NO image for that build, exits 1
   |
   +-- clean      -> SchDraw / BBDraw -> <folder>/images/<img_prefix>-<build>-{schematic,breadboard}.svg + .png
                                  |
                                  v
                         sync_docs.py fills the page markers
                                  |
                                  v
                         check_all.py = logic tests + make_all + extra + hardware
                                        + projects + purchasing + bench sheets
                                        + README months + page sync + links + stale text
```

Two independent ideas drive everything:

* **One source, many outputs.** The circuit description is the only place geometry is stored.
  If a page, CSV or picture disagrees with it, the page/CSV/picture is wrong.
* **Descriptions are in build order.** Every chain and every board item carries a build number.
  Build 1 shows only items whose `build <= 1`; build 2 adds items with `build == 2`, and so on.
  This is how one growing breadboard is drawn three or four times.

---

## 3. Layer 1 - the schematic description (`Circuit`)

### 3.1 Create it

```python
from mhc_draw import Circuit, Board

c = Circuit("Month 1 Part B")     # title only used for humans
c.supply_label = "+3.3 V"         # optional: changes the printed supply text (see 4.4)
```

### 3.2 Declare the parts (`c.ic`)

```python
c.ic("U1", "ATmega328P-PU", 28, "skinny", {1: "RESET", 7: "VCC", ...}, at=(470, 40),
     sides={1: "L", 7: "L", 2: "R", 3: "R"}, connector=False, named_only=False)
```

| Argument          | Meaning                                                                                                                             |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `ref`             | reference designator, must be unique (`U1`, `J2`)                                                                                   |
| `part`            | text printed on the drawing and used in BOM/netlists                                                                                |
| `npins`           | total pin count; drives the DIP footprint and the breadboard geometry                                                               |
| `width`           | `"skinny"` = 300 mil (rows e/f), `"wide"` = 600 mil (rows d/h)                                                                      |
| `pins`            | `{pin_number: "NAME"}`; **only these pins get a name and a yellow number on the drawing**                                           |
| `at=(x, y)`       | position **of the schematic symbol** in SVG units (does not affect checks)                                                          |
| `sides`           | `{pin: "L"|"R"}` which side of the schematic box the pin is drawn on                                                                |
| `connector=True`  | an off-board plug (PICkit, USB-serial, ISP header). It is **not placed on the breadboard**; its connections come from `b.lead(...)` |
| `named_only=True` | hide pin numbers on the schematic (used for USB-serial adapters where the plug's pin numbers are meaningless to the reader)         |

Pins that exist on the package but are not in `pins` still exist on the breadboard and
still count for shorts; they just have no name and are not highlighted.

**Connectors with unused pins.** A connector pin that is deliberately unused still gets a chain,
ending in `NC`:

```python
c.chain(("J1", 6), ["NC"], build=1)
```

The schematic draws a short stub with an X and adds "X = not connected" at the top right; the
connection table prints `not connected`. The pin is in `all_pins` but joins no net, so the checker
does not expect a breadboard lead for it.

The shared PICkit 3 header does this for pin 6, which is not connected on the real plug, and for
pin 2 (VDD) when the board has its own supply:

```python
from ._helpers import _picks

_picks(c, vdd=False)     # 6-pin header; pins 6 and 2 are marked not connected
```

`vdd=True` (the default) joins the PICkit's VDD pin to `+5V` instead, for a board that the
programmer powers. Use `vdd=False` whenever an MB102 or a battery pack feeds the same rails, so
two supplies cannot drive them against each other. The breadboard follows the schematic: with
`vdd=False` there is no VDD lead in the build table.

### 3.3 Describe connections (`c.chain`)

A chain is always: **one start**, then **a series of elements**, then **one terminal**.

```python
c.chain(("U1", 15), ["R:R2:680R", "LED:D1:red", "GND"], build=1)
c.chain(("NET", "SCL"), ["R:R3:4k7", "+5V"], build=2)
c.chain(("J2", 2), ["NET:TO_RXD"], build=1)     # a connector pin joins a named net
```

Start forms:

* `("U1", 15)` - a pin of a part declared with `c.ic`.
* `("NET", "SCL")` - a named net. Two chains with the same `NET:` name are the same wire.
  Chains that start on a net are drawn in a separate panel under the schematic.

Element grammar (`mhc_draw.Circuit.chain`, `Circuit.netlist`):

| Element         | Meaning                                                                                                  | Auto-registered part |
| --------------- | -------------------------------------------------------------------------------------------------------- | -------------------- |
| `R:R1:680R`     | resistor, value in text form                                                                             | yes                  |
| `C:C1:100nF`    | capacitor                                                                                                | yes                  |
| `LED:D1:red`    | LED; pin `A` = anode (long leg), `K` = cathode                                                           | yes                  |
| `SW:SW1:ROLL`   | push button, value is the button's job/name                                                              | yes                  |
| `PIEZO:BZ1`     | piezo disc (`PIEZO:BZ1` or `PIEZO:BZ1:passive`)                                                          | yes                  |
| `XTAL:Y1:16MHz` | crystal                                                                                                  | yes                  |
| `POT:RV1:10k`   | potentiometer: pins `1`, `W` (wiper), `2`                                                                | yes                  |
| `WIPER:RV1`     | join the wiper into this chain (use with a `POT` declared elsewhere)                                     | no                   |
| `GND`           | terminal: the ground net                                                                                 | -                    |
| `+5V`           | terminal: the supply net. **The token stays `+5V` even in 3.3 V months**; only the printed label changes | -                    |
| `NET:NAME`      | terminal: join the named net `NAME`                                                                      | -                    |
| `PIN:U1:8`      | terminal: join a pin of another part (used by `decoupleIC`)                                              | -                    |

Parts are registered automatically: you never add a part to a BOM list by hand. The moment
`c.chain` sees `R:R2:680R`, `c.parts["R2"] = ("R", "680R")` exists, and `b.two("R2", ...)`
can find its kind. **A board item whose ref is not in `c.parts` raises `KeyError`.**

**Decoupling capacitors.** A supply capacitor belongs at the pins it decouples. When the capacitor
sits across a supply pin and its ground pin (the usual case), name both pins:

```python
c.decoupleIC(("U1", 7), ("U1", 8), "C:C1:100nF", build=1)
```

The schematic draws the capacitor between pin 7 and pin 8, with `+5V` at the supply pin and `GND`
at the ground pin, so the reader sees the exact pair it is across. The pins must be on the same
side of the symbol; when the ground pin is above the supply pin the symbols are turned to face
away from the capacitor, so the pair always reads correctly.

When the capacitor goes from a pin to the supply rail rather than to a named second pin, use the
one-pin form:

```python
c.decouple(("U3", 1), "C:C4:100nF", build=2)
```

Both replace `c.chain(("NET", "+5V"), ["C:C1:100nF", "GND"], build=1)`. Electrically they are the
same, because each pin already has its own `+5V` / `GND` chain, but the drawing is clear about
where the capacitor is. Net-started capacitor chains are still right for parts that really belong
to a net, such as crystal load capacitors; those appear in the panel under the schematic next to
the crystal.

Keep the plain `+5V` and `GND` chains on those pins: they are what put the pins on the supply and
ground nets. When a `decouple` or `decoupleIC` chain is present the renderer hides those plain
flags on the covered pins and draws the symbols as part of the capacitor branch.

### 3.4 Builds and `until`

`build` is the build in which the chain is added. `until` (optional, default 99) is the last
build in which it still exists:

```python
# USBasp leads are only used while burning the bootloader in build 1
c.chain(("J3", 5), ["NET:RESET"], 1, until=1)
```

Both `Circuit.netlist(upto)` and `Board.classes(upto)` include an item when
`item.build <= upto <= item.until`. If you use `until` on a chain, use the same `until`
on the matching `b.lead(...)`, otherwise the schematic and the board disagree at build 2+.

### 3.5 How the netlist is built

`Circuit.netlist(upto)` is a union-find over "pins" and "nets":

1. Start from the chain's start pin (or named net).
2. Walk the elements left to right. Each two-terminal part creates a private internal node
   between its two pins, so `R2` does not short its own ends.
3. `GND`, `+5V` and `NET:name` merge the current node into that named net.
4. Any group with at least two members becomes a net.

Net names in messages:

* `+5V`, `GND`, and your own names (`RESET`, `SCL`, `TRESET`, ...) keep their names.
* Unnamed nets are named from their pins, sorted, e.g. `R2.1/U1.15` means "the junction of
  R2 pin 1 and U1 pin 15". Seeing such a name in an error is normal, not a bug.

Two chains that end in the same `NET:` name are joined **only** by that name - there is no
implicit connection by proximity in the schematic.

---

## 4. Layer 2 - the breadboard description (`Board`)

```python
b = Board(c)
b.ic("U1", 8, 1)                       # place U1 with pin 1 in column 8, from build 1
b.wire("14j", "BP14", 1, "+5V")        # jumper wire
b.two("C1", "14i", "15i", 1)           # capacitor C1 between two holes
b.lead("J2", 4, "3j", 1, "DTR")        # Dupont lead from off-board connector pin 4 to hole 3j
```

### 4.1 Coordinates

A hole is written as `<column><row>`:

* rows `a b c d e` are the top half, `f g h i j` the bottom half;
* every column is one strip of 5 holes on each side. **Holes in one strip are connected**:
  `a`-`e` are one node, `f`-`j` are another node. The centre channel separates the halves.
* power rails are named `TP` (top red, +), `TN` (top blue, -), `BP` (bottom red, +),
  `BN` (bottom blue, -) plus a column: `TP16`, `BN27`.

Internally `hole_node()` reduces a hole to `("strip", column, "T"|"B")` or
`("rail", rail_name, segment)`. This is why a wire that ends at `14j` also connects to a
chip pin at `14f` - same strip - and why `14j` does **not** connect to `14e`.

Rails are modelled as continuous up to column 63 (`RAIL_SPLIT = 63`). Bridging wires such as
`TP31`-`TP32` are therefore electrically redundant *in the model*; they are still drawn and
still make sense on a real breadboard whose rails are split in the middle.

### 4.2 Board item API

| Call                                                                                       | Item                      | Fields that matter                                                                 |
| ------------------------------------------------------------------------------------------ | ------------------------- | ---------------------------------------------------------------------------------- |
| `b.ic(ref, col, build, rows=None)`                                                         | an IC                     | `col` = column of **pin 1**; `rows` default `("e","f")` skinny / `("d","h")` wide  |
| `b.two(ref, a, b, build, **kw)`                                                            | R, C, LED, crystal, piezo | `a`, `b` holes; kind and value come from `c.parts[ref]`                            |
| `b.wire(a, b, build, label="", until=99)`                                                  | jumper wire               | two holes; `label` colours the drawing and names the purpose                       |
| `b.lead(conn, pin, hole, build, label, until=99)`                                          | Dupont lead               | connector ref + its pin + the breadboard hole                                      |
| `b.switch(ref, col, build, flip=False)`                                                    | 4-leg tact switch         | legs at `(col,e)`, `(col+2,e)`, `(col,f)`, `(col+2,f)`; only one diagonal is wired |
| `b.pot(ref, a, w, b, build)`                                                               | potentiometer             | outer legs `a`, `b`; wiper `w`                                                     |
| `b.mb102(build, col=1, voltage="5 V", top_voltage=None, bottom_voltage=None, until=99)`    | breadboard power module   | plugs into the 4 rails at `col`                                                    |
| `b.battery_pack(build, pos_hole="BP1", neg_hole="BN1", label=..., voltage=None, until=99)` | battery pack              | red lead to `pos_hole`, black to `neg_hole`                                        |

Notes that save time:

* `b.two` looks up the kind in `c.parts`, so the part must already be in a chain.
* `b.switch` leaves `(col+2, e)` and `(col, f)` unconnected on purpose. The checker reserves
  those strips and reports if anything else is plugged into them.
* `b.lead` is only half the job: the **schematic** needs a chain from that connector pin to
  the net, and the **board** needs the lead to a hole that is on that same net.
* `connector=True` parts never get a `b.ic(...)` placement. The checker treats all their pins
  as existing from build 1.

### 4.3 IC geometry - the rule that matters when you move a chip

`Board.ic_pin_hole(ref, pin)` is the only place pin positions are calculated:

```python
half = ic.npins // 2
top, bot = placement rows                # skinny: e/f   wide: d/h
pin <= half  ->  (col + pin - 1,           bot)
pin >  half  ->  (col + (npins - pin),     top)
```

Read it as: **pins 1..half run left to right along the bottom row; the remaining pins run
right to left along the top row.** For a 28-pin DIP at column 8:

```text
row e :  28 27 26 25 24 23 22 21 20 19 18 17 16 15
         col  8  9 10 11 12 13 14 15 16 17 18 19 20 21
row f :   1  2  3  4  5  6  7  8  9 10 11 12 13 14
```

So at column 8: pin 1 = `8f`, pin 7 = `14f`, pin 8 = `15f`, pin 15 = `21e`,
pin 20 = `16e`, pin 22 = `14e`. At column 5 the same pins are `5f`, `11f`, `12f`,
`18e`, `13e`, `11e`.

Two consequences:

* **Moving an IC by +3 columns moves each used pin by +3 columns**, but the row stays the
  same, and the direction along the top row is reversed (top pins count *down* to the right).
* **Pin numbers and hole numbers are different things.** A chain says `("U1", 15)` (chip pin 15);
  a board wire says `"21e"` (breadboard hole). When the chip moves, the chain does not change,
  but every hole that was chosen to touch that pin must be recomputed.

`ic_pin_hole` searches `self.items` and uses the **first** placement of that ref. Place each
IC once, with the build in which it first appears; do not add a second `b.ic` for a later build.

### 4.4 How power is modelled

`Board.classes()` always joins:

* net `+5V` to the **top red rail** segment, and
* net `GND` to the **top blue rail** segment.

That is why most circuits pass without any supply item: the top rails are supply rails by
definition of the model. The bottom rails are **not** powered automatically. They get power
from an `mb102`/`battery`, or from explicit bridging wires such as:

```python
b.wire("TP2", "BP2", 1, "+5V")
b.wire("TN1", "BN1", 1, "GND")
```

`b.mb102(..., voltage="3.3 V")` ties the rails to an internal `+3.3V` net; since circuits use
the `+5V` token for "the supply", a 3.3 V month keeps `+5V` in the chains and only changes the
printed label with `c.supply_label = "+3.3 V"`. Do not rename the token.

If you remove the `mb102` line, also make sure the bottom rails are still tied to the top ones,
or every part connected to `BP`/`BN` becomes "not connected".

### 4.5 Switch strips

A tact switch straddles the centre channel. `b.switch(ref, col)` connects only the diagonal:

* `flip=False` (default): schematic pin 2 -> `(col, e)`, pin 1 -> `(col+2, f)`
* `flip=True`: schematic pin 1 -> `(col, e)`, pin 2 -> `(col+2, f)`

The other two legs are drawn with an `x` and `verify()` reports anything else placed in those
strips. Keep `(col+2, e)` and `(col, f)` free of wires and parts.

---

## 5. Layer 3 - the checker (`Board.verify`)

### 5.1 What it does, in order

```python
problems = b.verify(build)     # [] means the layout matches the schematic
```

1. Build the expected nets with `c.netlist(build)`.
2. Build the physical connections with `b.classes(build)`:
   * every placed IC pin is joined to its hole's strip;
   * every part is joined to the strips of its two holes (LED `A`/`K`, pot `1`/`W`/`2`);
   * every wire joins its two strips/rails;
   * every lead joins the connector pin to its strip;
   * switches join only their two used diagonal strips;
   * `mb102`/`battery` join rails to the supply nets.
3. For each expected net, collect the physical class of every pin on it.
   * a pin that is not placed at all -> `"U1 pin 15 (net R2.1/U1.15) is not placed on the breadboard"`
   * pins spread over more than one class -> `"net X: its pins are NOT all connected on the breadboard"`
4. If one physical class contains pins from two different nets -> `"SHORT: nets [...] are connected together"`
5. If a class contains two or more pins but belongs to no expected net -> `"stray connection between ..."`
6. If any part or IC pin sits in a reserved switch strip -> `"something is plugged into a reserved switch-leg strip"`
   (the check looks at pins, not at bare wires; it also knows the names SW1-SW4 only)

### 5.2 A worked mental model

Suppose the schematic says `U1 pin 15 -> R2 -> D1 -> GND`.

The board passes if there is *some* physical path from the strip containing U1.15, through R2's
two strips, through D1's anode strip, to a GND rail - and **no other net touches any of those
strips**.

The checker does not care about wire length, colour, or whether the part physically fits.
It cares about which strips are joined.

### 5.3 Message catalogue

| Message                                                 | Plain English                                                         | Usual fix                                                                       |
| ------------------------------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| `net X: its pins are NOT all connected`                 | at least one pin of the net is on a different strip                   | one hole in that net still points at the chip's previous position; recompute it |
| `U1 pin N (net X) is not placed on the breadboard`      | the net refers to a pin of an IC that has no `b.ic` yet at this build | place the IC in this build or earlier, or correct the chain's build             |
| `SHORT: nets [A, B] are connected together`             | a wire/part/IC pin accidentally joins two nets through a shared strip | two items share a column and row-half; move one                                 |
| `stray connection between U1.16, R3.1`                  | two pins are joined but the schematic does not join them              | a wire is attached to the wrong strip, or a part sits across a pin              |
| `something is plugged into a reserved switch-leg strip` | a part or IC pin is in the switch's unused strip                      | move it; keep `(col+2,e)` and `(col,f)` empty                                   |
| `board has no item ...`/`KeyError`                      | a board item ref is not declared in a chain                           | add the part to `c.chain` first                                                 |
| `bad hole 14k`                                          | invalid hole syntax                                                   | rows are only `a`-`j`; rails are `TP/TN/BN/BP`                                  |

### 5.4 What the checker does *not* check

* Current, voltage, power dissipation, logic levels.
* Whether a resistor's legs physically reach both holes (a 10-column span is accepted).
* Whether two parts occupy the same physical space, except through shared strips.
* Whether the drawing looks nice.
* Whether the real board has a rail break - the model treats rails as continuous.

So a passing `verify()` is a **topology** guarantee, not an electrical or mechanical one.
The bench sheets exist because of that gap.

---

## 6. Layer 4 - generators and publishing

### 6.1 `make_all.py`

```python
for entry in CIRCUITS:
    c, b = entry["fn"]()
    for n, name in entry["builds"].items():
        problems = b.verify(n)
        if problems:
            print("!! ...")
            continue              # no image for this build
        sch = SchDraw(c, n, "...").render()
        bb  = BBDraw(b, n, "...").render()
        # write <img_prefix>-<n>-schematic.svg/.png and ...-breadboard.svg/.png
```

* Image names come from `entry["img_prefix"]`, for example `month-01-isp-build-2-breadboard.svg`.
* Files go to `<entry["folder"]>/images/`.
* The breadboard drawing prints **reference designators only** (`R5`, `C1`, `Y1`). Values stay on the
  schematic and in the build tables, so the board stays readable at the size the pages show it.
* `--no-png` skips the Node/`sharp` step (SVG only, much faster).
* The breadboard crop uses the columns of **all** items in the circuit, not just the current
  build, so every build of a month has the same framing. Moving a part can therefore widen the
  picture for every build.
* Row letters `a`-`j` are printed on **both** edges of the board. With an MB102 fitted, the
  module covers the left-hand copy, so the right-hand one is the readable one.
* Schematic IC positions come only from `c.ic(..., at=(x, y))`. Moving a chip on the breadboard
  does not move it on the schematic; adjust `at=` if the drawing becomes untidy.

To draw one circuit only without touching `CIRCUITS`, use a snippet like this (writes only where
you tell it to):

```python
import sys
sys.path.insert(0, r"<repo>/maintainer/tools")
from mhc_draw import SchDraw, BBDraw
from circuits.month_01 import month_01_isp

c, b = month_01_isp()
print(b.verify(1) or "build 1 passes")
open("working/preview-schematic.svg", "w", encoding="utf-8").write(
    SchDraw(c, 1, "preview").render())
open("working/preview-breadboard.svg", "w", encoding="utf-8").write(
    BBDraw(b, 1, "preview").render())
```

### 6.2 `sync_docs.py` and the page markers

Pages own their prose; the tool owns the blocks between these marker pairs:

| Marker                                               | Filled with                                                 | Key syntax                  |
| ---------------------------------------------------- | ----------------------------------------------------------- | --------------------------- |
| `<!-- placement:N -->` ... `<!-- /placement -->`     | hole-by-hole table of items whose `build == N`              | `N` or `circuit:N`          |
| `<!-- connections:N -->` ... `<!-- /connections -->` | "starts at / goes through" table from the chains of build N | `N` or `circuit:N`          |
| `<!-- bom -->` ... `<!-- /bom -->`                   | parts counted from the circuit(s), maximum across builds    | `circuit+circuit` or empty  |
| `<!-- code:path -->` ... `<!-- /code -->`            | the file, fenced, with the right language                   | path under the month folder |

* The **default circuit** for a folder is the `prefix` of the first registry entry for that
  folder, except `month-01-electronic-dice`, where the first entry is the AVR track.
  Month 1 pages use explicit keys (`avr:2`, `pic:3`).
* `circuit` is matched against the registry's `prefix`, `img_prefix`, `id`, and aliases such as
  `pic`/`avr` (see `resolve_key`).
* `code:` paths are resolved against the page's own stem: `code/<page-stem>/<tail>` first, then
  a unique folder whose name ends with the given one. If the path cannot be resolved, the sync
  fails with `Code file not found`.
* After replacing markers, `format_tables.format_tree()` pads every table in every `.md`.
* **Never edit between markers.** The next sync overwrites it. Change the circuit or the code.

`bom_counts()` counts `c.parts` (all declared parts, regardless of build) plus the number of
wire and lead items in the whole board, and `bom_md()` takes the **maximum** across the circuits
of a folder, because the builds reuse parts. Adding an unused part to a chain therefore changes
the BOM.

### 6.3 The other generators

* **`make_extra.py`** draws the three fixed teaching diagrams. The dice pip map lands in the
  month-1 folder; the other two in `start-here/images/`. These do not read the circuits, except
  to pick the month-1 folder.
* **`make_hardware.py`** uses the **final build** (`max(builds)`) to write
  `<folder>/hardware/exports/<prefix>-bom.csv` and `<prefix>-netlist.csv`, plus the hardware
  READMEs. If you add or rename a part, these CSVs change; they are committed.
* **`make_projects.py`** copies `code/<build>/main.c` into `projects/platformio/...`, copies the
  Part B `.ino` into `projects/arduino/...`, writes `projects/README.md` and
  `maintainer/PROJECT_STATUS.md`, then checks that every exported copy is byte-identical.
  With `--check` it only checks.
* **`make_purchasing.py`** reads `course_data.py` and the circuits. It maps month numbers to
  folders through `CIRCUITS`, and converts BOM values into lab-stock codes. A new resistor value
  or capacitor value therefore needs an entry in its `RES`/`CAP`/`XT` maps, or generation fails.
* **`make_bench_sheets.py`** parses each page's `## N. Check before you power it` and
  `## N. Pass check` sections. Keep the numbered heading form; otherwise the sheet silently
  loses checks.
* **`sync_readme_months.py`** rewrites the table between `<!-- months -->` and `<!-- /months -->`
  in the root README from `course_data.PLAN`. Month titles link to `month-NN-*` folders found by
  prefix.
* **`make_month_zips.py`** packages the month folders into `dist/` (release step, not part of
  `check_all`).

### 6.4 `check_all.py`

Order of operations:

1. import `circuits` (a syntax error stops everything here)
2. require `node` on PATH
3. logic tests: for every registry `id` that has `maintainer/sim/<id>/run_tests.sh`, run it
   through bash (on Windows: `C:\msys64\usr\bin\bash.exe`), and fail on `FAILED`/`FAIL:`
4. `make_all.py` - verify + draw
5. `make_extra.py`
6. `make_hardware.py`
7. `make_projects.py --check` (drift check before regenerating)
8. `make_projects.py`
9. `make_purchasing.py`
10. `make_bench_sheets.py`
11. `sync_readme_months.py`
12. `sync_docs.py`
13. link/anchor check over every `.md`
14. stale-text check over every `.md` (and file names): rejects task markers, unfinished-text
    markers, version stamps, and a short list of banned words (the exact list is the `for pat`
    loop near the end of `check_all.py`)

Each step prints `PASS` or `FAIL` and the tail of its output. The final line is
`ALL CHECKS PASSED` or `SOME CHECKS FAILED`; the exit code is 1 on any failure.

**Folders the scans skip.** `working/` (the maintainer's scratch copies), `dist/`, `node_modules/`,
`.git/`, `__pycache__/`, `.pio/` and `.vscode/` are never read by the link, stale-text or file-name
checks, and are never re-formatted or zipped. The list is `IGNORED_DIRS` in `format_tables.py`,
which `check_all.py`, `sync_docs.py`, `make_purchasing.py`, `sync_readme_months.py` and
`make_month_zips.py` all import or repeat, so a half-finished copy under `working/` cannot make a
check fail. The two maintainer notes at the repository root (`MEMORY.md`, `AGENTS.md`) are skipped
in the same way: they are maintainer scratch, not learner pages, and `.gitignore` keeps them out of
the repository.

Important consequences:

* A failed `verify()` makes step 4 fail, so `check_all` reports failure even though steps 5-14
  may still run and rewrite pages, bench sheets and purchasing docs. **Fix the circuit first**;
  otherwise you commit generated churn based on a layout you are about to change.
* Steps 8-12 write real files. `check_all` is not a read-only audit. Run it when you are ready
  to keep the generated output (or run it on a copy of the tree).
* Step 13 fails if a page references an image that was never created. A new build therefore needs
  page + marker + successful drawing together.
* Step 14 will trip on scaffolding. `menu.py`'s new-month template contains a task marker,
  so it must be replaced before `check_all` can pass.

### 6.5 `menu.py`

`python maintainer/tools/menu.py` (or `menu.cmd` / `menu.sh`) offers the same tools by number,
including "full verification", "regenerate diagrams", "sync documentation" and "scaffold a new
circuit module". Flags after the number are passed through, e.g. `menu.py 1 --pull`.
`menu.py 1` also prompts to pull project changes before checking.

Option **12** runs `circuit_status.py`, the read-only fast loop: it reports PASS/FAIL for every
build and writes nothing. Its flags pass through too, e.g. `menu.py 12 --id month_01_isp --verbose`.

### 6.6 Source vs generated

| Source (edit this)                                 | Generated (do not hand-edit)                                                                                |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `circuits/month_NN.py`                             | `<month>/images/*.svg`, `*.png`                                                                             |
| `circuits/__init__.py`                             | `<month>/hardware/exports/*.csv`, hardware READMEs                                                          |
| `code/<build>/main.c`, `.ino`                      | `<month>/projects/**`                                                                                       |
| build page prose                                   | between `<!-- placement/connections/bom/code -->` markers                                                   |
| `course_data.py`                                   | `start-here/course-overview.md`, `purchasing-plan.md`, `parts-catalogue.md`, CSVs, root README months table |
| `maintainer/VERIFICATION_LOG.md` assumptions table | `<month>/*-bench.md`                                                                                        |
| -                                                  | `maintainer/PROJECT_STATUS.md`                                                                              |

---

## 7. Manual procedure: change an existing circuit

### 7.1 Before you start

1. Work on a **copy**, under `working/`, keeping the repository structure. The maintainer rules
   for this repository require that; diffs are applied by hand.
2. Confirm the baseline is healthy *before* your change:

   ```powershell
   python maintainer\tools\circuit_status.py --id month_01_isp
   ```

   A red baseline means you cannot tell your breakage from the existing breakage.
3. Note the current pin-to-hole map of any IC you are about to move:

   ```powershell
   python maintainer\tools\circuit_status.py --id month_01_isp --pins U1
   ```

### 7.2 Decide the new layout on paper first

For each IC you move, write a small worksheet:

| chip pin | old hole | delta | new hole | what touches it  |
| -------: | -------- | ----: | -------- | ---------------- |
|        1 | 5f       |    +3 | 8f       | R1, C4, J3 RESET |
|        7 | 11f      |    +3 | 14f      | C1, +5V wire     |
|       15 | 18e      |    +3 | 21e      | D9 wire, R2      |
|      ... |          |       |          |                  |

Rules for the worksheet:

* **Only holes that must touch the moved pin move.** Rail holes, LED columns and parts in
  other columns stay where they are.
* Choose the row on the correct side of the centre channel: use `a`-`e` for a pin on the top
  row (`e`), and `f`-`j` for a pin on the bottom row (`f`). Any row in the same strip works
  electrically; the drawing and the physical build look better if you pick a sensible one.
* Keep one item per strip per net. If two different nets would land in the same strip, choose a
  different row/column for one of the branches.
* Leave room for the chip body: the IC occupies columns `col` .. `col + npins/2 - 1`.
  Anything else in those columns must be on a row that is not the chip's row (`e`/`f` or
  `d`/`h`).

### 7.3 Edit in three passes

**Pass A - the schematic.** Usually unchanged when you only move a part. Change it only if you
also change which chip pin does what, add/remove a part, or change a build.

**Pass B - the IC placement and every wire/lead that touches it.**

1. Change `b.ic("U1", old_col, build)` to the new column.
2. Walk the worksheet: change each wire/part/lead hole that was chosen to touch a moved pin.
3. Leave rail holes, unrelated LED columns, and later-build parts alone.
4. Do not change the chip's `c.chain` pin numbers - they are package pins, not holes.

**Pass C - check and repair.**

```powershell
python maintainer\tools\circuit_status.py --id month_01_isp --verbose
```

Read the problems from the bottom up:

* `net X ... NOT all connected` -> find the pin of net X whose hole is wrong. The message names
  the net; the pin table from step 7.1 tells you where that pin now is.
* `SHORT: nets [A, B]` -> find the strip shared by a pin of A and a pin of B. Move the
  branch that is easier to move (usually the one that was just shifted).
* `stray connection` -> a wire/part touches a pin it should not; same method.
* `KeyError: 'R9'` -> the board uses a part that no chain declares.

Repeat until every build prints `PASS`. This loop is instant and writes nothing.

### 7.4 Regenerate and run the full check

```powershell
cd maintainer\tools
python make_all.py            # or: python make_all.py --no-png
python check_all.py
```

On Windows, `check_all.py` needs Node.js on PATH and MSYS2 bash at
`C:\msys64\usr\bin\bash.exe` (or `bash` on PATH). The logic tests also need `g++`.

Then look at the generated SVGs/PNGs for the changed builds. The checker proves topology, not
legibility: overlapping labels or a chip drawn over the power module will still pass.

### 7.5 After a successful change

* Confirm the build pages changed only **between** markers (the sync should have updated the
  placement and connection tables).
* Confirm the BOM/netlist CSVs changed only where expected (`make_hardware.py` runs inside
  `check_all`).
* Confirm the bench sheet for the month was regenerated.
* Confirm no image links broke: `check_all` step 13 covers this.
* Update `maintainer/VERIFICATION_LOG.md` if the change affects what has been verified.
* Record the change in `CHANGELOG.md` when you commit.

### 7.6 Checklist

```text
[ ] baseline passed before editing
[ ] segments/columns chosen from a pin worksheet, not by eye
[ ] chip pin numbers in chains unchanged
[ ] only pin-touching holes moved
[ ] circuit_status.py: every build PASS
[ ] make_all.py: every build drew
[ ] check_all.py: ALL CHECKS PASSED
[ ] images reviewed for the changed builds
[ ] pages/CSVs/bench sheet reviewed
[ ] verification log updated
```

---

## 8. Worked example: moving U1 in Month 1 Part B from column 5 to column 8

### 8.1 The change

`month_01_isp()` describes an ATmega328P programmer (`U1`) plus a second chip (`U2`) added in
build 3. The request was to move **U1 from column 5 to column 8** and keep every connector and
wire correct.

### 8.2 Why the earlier attempt failed (diagnosis)

Two separate faults, both worth recognising. Both are now fixed in the tree; the table below
uses the line numbers of the version that failed.

**(a) The module no longer imports.** In the version before this fix, `b = Board(c)` was
indented by 8 spaces inside a function whose body uses 4:

```python
        b = Board(c)
```

`python -c "import circuits"` reports `SyntaxError: unexpected indent`. Because
`check_all.py` imports `circuits` at the top, **nothing runs at all**: no verification, no
images, no page sync. `make_all.py` fails the same way. That is the "images are not built"
symptom.

**(b) The board still pointed at column 5.** In that same version the IC was already placed at
column 8, but these board lines still used the holes for column 5:

|    Line | Code                             | Assumes pin                | Actual hole at column 8  |
| ------: | -------------------------------- | -------------------------- | ------------------------ |
|     226 | `b.wire("11j", "BP11", ...)`     | pin 7 at column 11         | pin 7 is at `14f`        |
|     229 | `b.two("R1", "5i", "BP5", ...)`  | pin 1 at column 5          | pin 1 is at `8f`         |
|     231 | `b.lead("J2", 2, "6h", ...)`     | pin 2 at column 6          | pin 2 is at `9f`         |
|     232 | `b.lead("J2", 3, "7h", ...)`     | pin 3 at column 7          | pin 3 is at `10f`        |
|     235 | `b.two("Y1", "13h", "14h", ...)` | pins 9/10 at columns 13/14 | pins 9/10 at `16f`/`17f` |
| 241-243 | `b.wire("18b", "22a", ...)` etc. | pin 15 at column 18        | pin 15 at `21e`          |
|     248 | `b.wire("17c", "30g", ...)`      | pin 16 at column 17        | pin 16 at `20e`          |
|     252 | `b.wire("16b", "41b", ...)`      | pin 17 at column 16        | pin 17 at `19e`          |

`verify()` therefore reports both halves of the problem: nets that are "not all connected" (the
pin is no longer under the hole) and `SHORT` messages (a hole that used to touch pin A now
touches pin B). Changing the rail hole as well (`BP14` -> `BP11`) does nothing useful: every
`BP` hole is the same +5V rail.

### 8.3 The pin worksheet for this move (+3 columns)

| chip pin | name       | hole at col 5 | hole at col 8 |
| -------: | ---------- | ------------- | ------------- |
|        1 | RESET      | 5f            | 8f            |
|        2 | RXD (PD0)  | 6f            | 9f            |
|        3 | TXD (PD1)  | 7f            | 10f           |
|        7 | VCC        | 11f           | 14f           |
|        8 | GND        | 12f           | 15f           |
|        9 | XTAL1      | 13f           | 16f           |
|       10 | XTAL2      | 14f           | 17f           |
|       13 | D7 (PD7)   | 17f           | 20f           |
|       14 | D8 (PB0)   | 18f           | 21f           |
|       15 | D9 (PB1)   | 18e           | 21e           |
|       16 | D10 (PB2)  | 17e           | 20e           |
|       17 | MOSI (PB3) | 16e           | 19e           |
|       18 | MISO (PB4) | 15e           | 18e           |
|       19 | SCK (PB5)  | 14e           | 17e           |
|       20 | AVCC       | 13e           | 16e           |
|       21 | AREF       | 12e           | 15e           |
|       22 | GND        | 11e           | 14e           |

Note the top row counts *down* as the column rises: pin 15 moves from `18e` to `21e`, while
pin 22 moves from `11e` to `14e`. Both are +3 columns.

### 8.4 The board edit

Applied to the saved baseline (`working/maintainer/tools/circuits/month_01.py.bak`, which passes
all three builds), this is the board section now in the tree. Changes from that baseline: C5 now
decouples AVCC (pin 20) instead of AREF (pin 21); C1, C5 and C6 use the closest free holes to
their pins; C4 and its DTR lead were moved right so the MB102 no longer hides them; U2 gained its
own AVCC decoupling capacitor, C9, across pins 20/22; and the four same-rail `31`/`32` bridges are
gone because the breadboard rails are continuous. The chains and the LED columns (22/23/24 for U1,
46 for U2) are otherwise unchanged. All four supply capacitors use `c.decoupleIC(...)` between
their two pins (7/8 and 20/22), so the schematic draws each one across the pair (`+5V` at the
supply pin, `GND` at the ground pin) instead of listing it in the panel under the drawing.

```python
    b = Board(c)
    # IC at column 8 (the MB102 covers columns 1-3 and hangs off the left end)
    b.ic("U1", 8, 1)
    # MB102 on the rails at column 1: TP/BP = +5V, TN/BN = GND (the rails are continuous)
    b.mb102(build=1, col=1, voltage="5 V")
    # power: pin 7 VCC = 14f, pin 8 GND = 15f; C1 sits on the next free holes below the pins
    b.wire("14j", "BP14", 1, "+5V"); b.wire("15j", "BN15", 1, "GND"); b.two("C1", "14g", "15g", 1)
    # AVCC pin 20 = 16e, GND pin 22 = 14e; C5 sits across those two strips, just above the chip
    b.wire("16b", "TP16", 1, "+5V"); b.wire("14b", "TN14", 1, "GND"); b.two("C5", "16d", "14d", 1)
    # reset (pin 1 = 8f); C4 and its DTR lead sit clear of the MB102 at columns 6-8
    b.two("R1", "8i", "BP8", 1); b.two("C4", "6h", "8h", 1)
    b.lead("J2", 4, "6j", 1, "DTR")
    b.lead("J2", 2, "9h", 1, "TXD")        # pin 2 = 9f
    b.lead("J2", 3, "10h", 1, "RXD")       # pin 3 = 10f
    b.lead("J2", 1, "BN8", 1, "GND")
    # crystal on pins 9/10 = 16f/17f
    b.two("Y1", "16h", "17h", 1); b.two("C2", "16i", "BN16", 1); b.two("C3", "17i", "BN17", 1)
    # USBasp leads (removed after build 1): MISO 18e, SCK 17e, MOSI 19e, RESET 8f
    b.lead("J3", 1, "18c", 1, "MISO", until=1); b.lead("J3", 3, "17c", 1, "SCK", until=1)
    b.lead("J3", 4, "19c", 1, "MOSI", until=1); b.lead("J3", 5, "8j", 1, "RESET", until=1)
    b.lead("J3", 6, "TN6", 1, "GND", until=1)
    # LED units: D9 pin 15 = 21e, D8 pin 14 = 21f, D7 pin 13 = 20f
    b.wire("21b", "22a", 1, "D9"); b.two("R2", "22d", "22g", 1); b.two("D1", "22h", "BN22", 1)
    b.wire("21h", "23a", 2, "D8"); b.two("R5", "23d", "23g", 2); b.two("D2", "23h", "BN23", 2)
    b.wire("20h", "24a", 2, "D7"); b.two("R6", "24d", "24g", 2); b.two("D3", "24h", "BN24", 2)
    # build 3: the target
    b.ic("U2", 30, 3)
    b.two("R3", "30i", "BP30", 3); b.wire("20c", "30g", 3, "D10 reset")   # U1 pin 16 = 20e
    b.wire("36j", "BP36", 3, "+5V"); b.wire("37j", "BN37", 3, "GND"); b.two("C6", "36g", "37g", 3)
    b.wire("38b", "TP38", 3, "+5V"); b.wire("36b", "TN36", 3, "GND"); b.two("C9", "38d", "36d", 3)
    b.two("Y2", "38h", "39h", 3); b.two("C7", "38i", "BN38", 3); b.two("C8", "39i", "BN39", 3)
    b.wire("19b", "41b", 3, "MOSI"); b.wire("18b", "40b", 3, "MISO"); b.wire("17b", "39b", 3, "SCK")
    b.wire("43b", "46a", 3, "D9"); b.two("R4", "46d", "46g", 3); b.two("D4", "46h", "BN46", 3)
    return c, b
```

There are **no rail bridges** in the installed layout. A real breadboard's rails run the full
length, so nothing has to join `TP`/`BP` or `TN`/`BN` to itself, and the MB102 already feeds all
four rail pairs at column 1.

The rest of `month_01_isp()` (chains and connectors) is unchanged.

### 8.5 Verification result

Running this exact layout through the real checker gives:

```text
build 1: PASS
build 2: PASS
build 3: PASS
```

and the pin map printed by `circuit_status.py --pins U1` matches the worksheet in 8.3.

### 8.6 The installed choice: MB102 on, no rail bridges

The version now in the tree powers **both** rail pairs from the MB102 at column 1 and has no wire
joining a top rail to a bottom rail. That is enough because:

* `classes()` joins the MB102 to `TP`/`BP` (+5V) and `TN`/`BN` (GND), so every rail hole is on the
  right net;
* `RAIL_SPLIT = 63` keeps each rail a single node in the model, so no bridge is needed for the
  checker either.

The older bridged variant (MB102 commented out; `TP2`-`BP2` and `TN1`-`BN1` in its place) also
passed all three builds, so either is electrically valid. The installed one matches a board that
is actually fed by the MB102, and it removes the last top-to-bottom rail wires.

Three practical notes for a real board:

* keep the MB102 at `col=1` so it sits clear of the chip body at column 8;
* the MB102 body covers the rail ends on a real breadboard, so connectors J2/J3 are best plugged in
  at the left edge as drawn, with their leads going over the module;
* the row letters are printed on both edges of the drawing, so the right-hand set stays readable
  when the module covers the left-hand set.

---

## 9. Adding a new circuit, build or month

### 9.1 A new month module

1. Create `maintainer/tools/circuits/month06.py` (the scaffold command `menu.py 10 --month 6
   --slug month-06-spi-memory` writes one starting file).
2. Give it a build-title dict, for example `MONTH_06_BUILDS = {1: "Build 1 - ...", 2: ...}`.
3. Write `def month_06():` returning `(c, b)`.
4. Register it in `circuits/__init__.py`: import the function and the build dict, add them to
   `__all__`, and add one `CIRCUITS` entry. Minimal fields used by the generators:

   ```python
   {
       "id": "month_06",                    # also the folder name under maintainer/sim/ if you add tests
       "month": 6,
       "folder": "month-06-spi-memory",
       "prefix": "month-06",
       "img_prefix": "month-06-build",
       "title": "Month 6",
       "hw_title": "Month 6",
       "builds": MONTH_06_BUILDS,
       "fn": month_06,
       "sheet_file": "month-06-bench",
       "sheet_title": "Month 6 (...)",
       "pages": ["month-06-build-1-....md", ...],
       "tools": "...",
       "assumptions": [ ... ],
   }
   ```

   Optional fields used elsewhere: `doc_key` (default marker key for the folder),
   `proj_label`, `pic_device`, `compiler`, `proj_note` (make_projects), `sheet_prefix`/
   `sheet_filename` (bench sheet name).

   **`proj_label` or `compiler` must be present if the month has PIC or AVR builds**, otherwise
   `make_projects.py` skips the folder: the month disappears from `PROJECT_STATUS.md`, its
   `projects/README.md` files are not written, and an AVR build can be mistaken for a PIC build.
   Month 1 sets them on the PIC entry (the entry that carries the shared month-01 folder);
   Months 2 to 6 set `proj_label`, `pic_device` and `compiler` on their single entry.

5. Create the month folder, its build pages and `code/<build>/main.c`.
6. Put the four marker types in each page where the generated content belongs.
7. Run `circuit_status.py` for the new id until every build passes, then `make_all.py` and
   `check_all.py`.

### 9.2 Minimal working skeleton

```python
from mhc_draw import Circuit, Board
from ._helpers import add_standard_rails

MONTH_06_BUILDS = {1: "Build 1 - Blink"}

def month_06():
    c = Circuit("Month 6")
    c.ic("U1", "PIC16F18857-I/SP", 28, "skinny",
         {1: "MCLR", 8: "VSS", 19: "VSS", 20: "VDD"},
         at=(330, 40), sides={1: "L", 8: "L", 19: "L", 20: "L"})
    c.chain(("U1", 20), ["+5V"], 1)
    c.chain(("U1", 8), ["GND"], 1)
    c.chain(("U1", 19), ["GND"], 1)
    c.chain(("U1", 1), ["NET:MCLR"], 1)
    c.chain(("NET", "MCLR"), ["R:R1:10k", "+5V"], 1)

    b = Board(c)
    b.ic("U1", 8, 1)
    add_standard_rails(b, build=1)          # ties TP2-BP2 and TN1-BN1
    b.wire("16b", "TP16", 1, "+5V")         # pin 20 VDD = 16e
    b.wire("15j", "BN15", 1, "GND")         # pin 8  VSS = 15f
    b.wire("17b", "BN17", 1, "GND")         # pin 19 VSS = 17e
    b.two("R1", "8i", "BP8", 1)             # pin 1  MCLR = 8f
    return c, b
```

`add_standard_rails` and the other helpers in `circuits/_helpers.py` are conveniences, not
requirements; every helper ends in the same `b.wire`/`b.two`/`b.lead` calls.

### 9.3 Adding a build to an existing circuit

1. Add the build number and title to the month's `*_BUILDS` dict.
2. Give every new chain and every new board item that build number.
3. Use `until=` on parts and leads that are removed again (for example, a programmer cable used
   only while burning a bootloader). Keep chain and board `until` in step.
4. Add the page to the registry's `pages` list, with `<!-- placement:N -->` and
   `<!-- connections:N -->` markers.
5. No renumbering of earlier builds; the images and tables are keyed by the number.

### 9.4 Adding a part

1. New reference/value: just write the chain; `c.parts` is automatic.
2. New **kind** (a new component type): extend
   * `Circuit.chain`'s allowed prefixes and `Circuit.netlist`,
   * `Board.classes` and `Board.two`/special placement,
   * both renderers (`BBDraw.draw_part`, `SchDraw.symbol`),
   * `pin_table`, `sync_docs.describe`/`bom_counts`/`bom_md`,
   * `make_hardware.FOOT` and its kind-to-text map.
3. New IC package width: only `skinny` and `wide` exist; a 600 mil part uses rows `d`/`h`.

---

## 10. Invariants and pitfalls

1. **The chip's pin number and the breadboard hole are independent.** Chains use package pins.
   Board items use holes. A move changes one, not the other.
2. **A strip is five holes.** `14a` and `14e` are the same node; `14e` and `14f` are not. Most
   "SHORT" reports are two nets sharing one strip.
3. **Place each IC once.** `ic_pin_hole` uses the first matching placement, ignoring build.
4. **Connectors need both halves.** A `c.chain` from the connector pin to a net, and a
   `b.lead` from that pin to a hole on the net. A lead alone is not connected in the schematic.
5. **The model's rails are continuous.** Bridging wires at column 31/32 are drawn but do not
   change connectivity. A real split rail is not simulated.
6. **Top rails are always +5V/GND.** Bottom rails need a supply item or bridges.
7. **`+5V` is the token for the supply even at 3.3 V.** Use `c.supply_label` for the printed
   voltage.
8. **Unnamed nets get pin-derived names** such as `R2.1/U1.15`. That is normal.
9. **Build numbers are absolute.** A part added in build 2 is not present in build 1, so any
   wire that relies on it must also start at build 2+.
10. **`until` must match** between a chain and its lead/board item, or the two layers diverge.
11. **The drawing crop is shared by all builds** (it uses every item in the circuit). Moving a
    part can change the framing of earlier builds.
12. **`check_all` writes files.** It is a build step, not just a test. Run it when you intend to
    keep its output.
13. **Do not edit generated blocks.** Markers, images, CSVs, bench sheets and project copies are
    all output.
14. **`verify()` is topology only.** A green check is not a bench test; mark status honestly.
15. **A syntax error in any month module stops every circuit**, because `circuits/__init__.py`
    imports all of them. Run `python -c "import circuits"` after any edit.

---

## 11. Command cheat sheet (PowerShell, from the repository root)

```powershell
# Fast, read-only health check of every circuit and build
python maintainer\tools\circuit_status.py

# One circuit, with the full problem list and the pin map of the chip you are moving
python maintainer\tools\circuit_status.py --id month_01_isp --verbose --pins U1

# Can Python even import the circuit package?
python -c "import sys; sys.path.insert(0, r'maintainer\tools'); import circuits; print('import ok')"

# Regenerate diagrams only (verify first, refuses bad builds); add --no-png to skip Node
cd maintainer\tools
python make_all.py

# Full pipeline (needs Node.js, MSYS2 bash for the logic tests, g++)
python check_all.py

# Individual steps
python sync_docs.py
python make_hardware.py
python make_bench_sheets.py
python make_projects.py --check
python make_purchasing.py

# Menu, if you prefer numbers
python maintainer\tools\menu.py
```

After moving a part the usual sequence is:

```text
circuit_status.py  ->  fix  ->  circuit_status.py  ->  make_all.py  ->  check_all.py
```

---

## Appendix A - pin-hole formula for any DIP

For `npins`, placement column `C`, and `half = npins // 2`:

```text
pin p <= half :  column = C + p - 1          row = bottom row
pin p >  half :  column = C + (npins - p)    row = top row

skinny (300 mil): bottom = f, top = e
wide   (600 mil): bottom = h, top = d
```

Examples:

| Package       | Column | Pin 1 | Pin `half`     | Pin `half+1`   | Last pin      |
| ------------- | ------ | ----- | -------------- | -------------- | ------------- |
| 8-pin DIP     | 10     | `10f` | pin 4 = `13f`  | pin 5 = `13e`  | pin 8 = `10e` |
| 28-pin skinny | 8      | `8f`  | pin 14 = `21f` | pin 15 = `21e` | pin 28 = `8e` |
| 40-pin wide   | 3      | `3h`  | pin 20 = `22h` | pin 21 = `22d` | pin 40 = `3d` |

To print the table for a real circuit, use
`circuit_status.py --id <id> --pins <REF>` (add `--verbose` for every problem).

---

## Appendix B - what each error really means

| Error text (as printed)                                           | Read it as                                               | First thing to try                                                                             |
| ----------------------------------------------------------------- | -------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `net X: its pins are NOT all connected on the breadboard`         | one end of net X is not on the same strip as the rest    | compare the net's pins with the pin map; fix the hole that no longer touches its pin           |
| `SHORT: nets ['A', 'B'] are connected together on the breadboard` | a strip is shared by A and B                             | move the branch that was just edited by one column, or choose a different row in the same half |
| `stray connection between U1.16, R3.1`                            | two pins are joined with no schematic reason             | check the strip under both pins; a wire or part is bridging them                               |
| `U1 pin 15 (net R2.1/U1.15) is not placed on the breadboard`      | the schematic refers to an IC not placed at this build   | place it earlier, or move the chain to a later build                                           |
| `something is plugged into a reserved switch-leg strip`           | a part or IC pin is in the switch's unused legs          | keep `(col+2,e)` and `(col,f)` clear                                                           |
| `Code file not found for ...` (sync)                              | `<!-- code:path -->` does not resolve from the page      | match `code/<page-stem>/<file>` or a unique folder ending                                      |
| `unknown circuit key` (sync)                                      | the marker's circuit name is not a registry prefix/alias | use the registry `prefix`, or add the key                                                      |
| `SyntaxError` during import                                       | Python cannot parse a circuit module                     | fix indentation/quoting; run the import command from section 11                                |
| `FileNotFoundError: ... run_tests.sh`                             | the sim folder for a registry id is missing              | create `maintainer/sim/<id>/` or remove `id` from the check                                    |

---

## Appendix C - one-page change record

Copy this into your notes for each circuit change:

```text
Circuit / build(s):
What changed (part, position, pin):
Pin worksheet: yes / no
Builds passing before:
Builds passing after:
Images regenerated:
Pages re-synced (markers only):
BOM / netlist changed:
Bench sheet changed:
check_all result:
Remaining manual steps (bench test, photos, verification log):
```
