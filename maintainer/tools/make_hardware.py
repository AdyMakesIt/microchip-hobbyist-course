#!/usr/bin/env python3
"""
make_hardware.py - writes the KiCad head-start files for every circuit, from the verified circuit descriptions:

  <month>/hardware/exports/<name>-bom.csv       parts list with SUGGESTED KiCad footprints
  <month>/hardware/exports/<name>-netlist.csv   every net and the pins on it
  <month>/hardware/README.md                    what lives in the hardware folder
  <month>/hardware/kicad/README.md              where the KiCad project goes, and how to name it

The schematic itself (.kicad_sch) is drawn in KiCad and committed to hardware/kicad/ (see the guide).
"""
import os, csv
from circuits import CIRCUITS
from mhc_draw import pretty_ohms

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

FOOT = {
    "R": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
    "C": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "LED": "LED_THT:LED_D5.0mm",
    "SW": "Button_Switch_THT:SW_PUSH_6mm",
    "PIEZO": "Buzzer_Beeper:Buzzer_12x9.5RM7.6",
    "POT": "Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical",
}


def xtal_foot(value):
    return "Crystal:Crystal_C26-LF_D2.1mm_L6.5mm_Vertical" if "kHz" in value else "Crystal:Crystal_HC49-U_Vertical"


def dip_foot(ic):
    if ic.connector:
        return {
            5: "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
            4: "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            6: "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical",
        }.get(ic.npins, "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
    return f"Package_DIP:DIP-{ic.npins}_W{'15.24' if ic.width == 'wide' else '7.62'}mm"


def intro_build(b, ref):
    bl = [it["build"] for it in b.items if it.get("ref") == ref or it.get("conn") == ref]
    return min(bl) if bl else ""


def export(folder, fn, prefix, title):
    c, b = fn()
    d = os.path.join(ROOT, folder, "hardware", "exports")
    os.makedirs(d, exist_ok=True)
    top = max(it["build"] for it in b.items)
    rows = [["Reference", "Value / part", "Type", "Suggested KiCad footprint (check it matches your part)", "Added in build"]]
    for ref, ic in c.ics.items():
        rows.append([ref, ic.part, "connector" if ic.connector else "IC", dip_foot(ic), intro_build(b, ref)])

    def keyfn(r):
        return (r[0].rstrip("0123456789"), int("".join(ch for ch in r[0] if ch.isdigit()) or 0))

    for ref, (kind, val) in sorted(c.parts.items(), key=lambda kv: keyfn([kv[0]])):
        foot = xtal_foot(val) if kind == "XTAL" else FOOT[kind]
        shown = pretty_ohms(val) if kind == "R" else val
        rows.append([
            ref,
            shown,
            {"R": "resistor", "C": "capacitor", "LED": "LED", "SW": "push button", "PIEZO": "piezo", "XTAL": "crystal", "POT": "potentiometer"}[kind],
            foot,
            intro_build(b, ref),
        ])
    with open(os.path.join(d, f"{prefix}-bom.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

    nets = c.netlist(top)
    nrows = [["Net", "Pins on this net"]]

    def pinlabel(ref, pin):
        if ref in c.ics:
            nm = c.ics[ref].pins.get(pin, "")
            return f"{ref}.{pin}" + (f" ({nm})" if nm else "")
        return f"{ref}.{pin}"

    supply = c.supply_label.replace(" ", "")
    for name in sorted(nets, key=lambda n: (n not in ("+5V", "GND"), n)):
        pins = sorted(nets[name], key=lambda p: (p[0], str(p[1])))
        shown = supply if name == "+5V" else (name if not name.startswith("U") and "." not in name else "(unnamed) " + name)
        nrows.append([shown, "; ".join(pinlabel(r, p) for r, p in pins)])
    with open(os.path.join(d, f"{prefix}-netlist.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(nrows)
    return len(rows) - 1, len(nrows) - 1


HW_README = """# Hardware files: {title}

This folder holds everything you need to turn this month's circuit into a printed circuit board (PCB).

| Folder | What is in it |
|---|---|
| [`kicad/`](kicad/README.md) | the **KiCad** schematic and project files (see the note there) |
| [`exports/`](exports/) | **parts lists** (`*-bom.csv`, with suggested KiCad footprints) and **connection lists** (`*-netlist.csv`, every wire and the pins on it), generated from the same circuit description as the pictures |

The pictures in `../images/` show the circuit on a breadboard. The files here are for designing a board. How to use them: [Taking a project further]({up}start-here/07-taking-a-project-further.md).
"""
KICAD_README = """# KiCad project files

Put this month's KiCad project here. Use these names so every month looks the same:

| File | Name |
|---|---|
| project | `{slug}.kicad_pro` |
| schematic | `{slug}.kicad_sch` |
| PCB (if you make one) | `{slug}.kicad_pcb` |
| schematic printed to PDF | `{slug}-schematic.pdf` (so people can read it without KiCad) |

Rules:

* One KiCad project per month. Mark which build each part belongs to with a **field** (for example `Build = 2`), or draw one sheet per build.
* Use KiCad's standard symbol and footprint libraries. If a part is missing, make it in KiCad's editors and store the library **in this folder** (`mhc-parts.kicad_sym`, `mhc-parts.pretty/`), so the project opens on any computer.
* Use the **parts list** in `../exports/` for values and footprints, and the **connection list** to check your wiring.
* Do **not** commit KiCad backups or caches (the repository's `.gitignore` already excludes them).

{status}"""


def kicad_contents(folder):
    """KiCad files actually present under hardware/kicad (ignoring backups and autosaves)."""
    base = os.path.join(ROOT, folder, "hardware", "kicad")
    out = []
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if "backup" not in d.lower() and d != "_autosave-"]
        for f in sorted(fn):
            if f.endswith((".kicad_pro", ".kicad_sch", ".kicad_pcb")):
                out.append(os.path.relpath(os.path.join(dp, f), base).replace("\\", "/"))
    return sorted(out)


def kicad_status_line(folder):
    files = kicad_contents(folder)
    if not files:
        return "*No schematic has been drawn here yet.*"
    lines = ["**Present in this folder:**", ""]
    lines += [f"* `{f}`" for f in files]
    lines += ["", "Check the names above against the table: if a KiCad project sits in its own "
                  "subfolder, say so here so people can find it.", ""]
    return "\n".join(lines)


def write_readmes(folder, title):
    hw = os.path.join(ROOT, folder, "hardware")
    os.makedirs(os.path.join(hw, "kicad"), exist_ok=True)
    open(os.path.join(hw, "README.md"), "w", encoding="utf-8").write(
        HW_README.format(title=title, up="../" * (folder.count("/") + 2))
    )
    slug = os.path.basename(folder) if "/" not in folder else os.path.basename(os.path.dirname(folder)) + "-" + os.path.basename(folder)
    path = os.path.join(hw, "kicad", "README.md")
    generated = KICAD_README.format(slug=slug, status=kicad_status_line(folder))
    if os.path.exists(path):
        old = open(path, encoding="utf-8").read()
        if old != generated and not old.startswith("# KiCad project files\n\nPut this month's KiCad project here."):
            print(f"NOTE: {folder}/hardware/kicad/README.md looks hand-written; left alone")
            return
    open(path, "w", encoding="utf-8").write(generated)


if __name__ == "__main__":
    done = set()
    for entry in CIRCUITS:
        if "folder" not in entry or "prefix" not in entry:
            continue
        folder = entry["folder"]
        fn = entry["fn"]
        prefix = entry["prefix"]
        title = entry.get("hw_title", entry.get("title", fn.__name__))
        n_parts, n_nets = export(folder, fn, prefix, title)
        if folder not in done:
            write_readmes(folder, title)
            done.add(folder)
        print(f"{folder}: {prefix}: {n_parts} parts, {n_nets} nets")
        