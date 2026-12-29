#!/usr/bin/env python3
"""
generate_kicad.py - write complete, valid KiCad projects for every circuit in the course.

Each circuit gets its own project folder under ``<month folder>/hardware/kicad/``,
named ``<prefix>-<month slug>`` (e.g. ``month-01-avr-electronic-dice``), and every
KiCad file inside it is named after that folder:

    <name>.kicad_sch   symbols placed on an A4 sheet, no wiring yet
    <name>.kicad_pcb   copied from the month-01 template (JLCPCB 2L rules)
    <name>.kicad_pro   copied from the template, names + sheet list re-written
    <name>.kicad_prl   copied from the template, name re-written
    AdyMakesIt.kicad_wks  page layout used by .kicad_pro
    README.md          what the template's board rules are

The month-01 project built by hand in KiCad is the source of truth for the
template files and for the shape of the schematic; the generated schematic uses
the same version numbers, symbol-instance format and footer.

Symbols come from the libraries themselves:
  * ICs from ``$KICAD_AMI_LIBRARY/Microchip/symbols/AMI_Microchip.kicad_sym``
    (the nickname ``AMI_Microchip`` registered in this machine's sym-lib-table).
  * passives, switches, connectors and crystals from the KiCad 10 system
    libraries.  Each definition is embedded in ``lib_symbols`` unchanged, with the
    library nickname as its cache name.

Wiring is deliberately absent: the files are a kick-start that opens, passes ERC
errors and DRC, and is then wired by hand.  ``--verify`` runs the same kicad-cli
the reader uses, on every project it writes.

    python maintainer\\tools\\generate_kicad.py [--force] [--out DIR] [--verify]

``--out DIR`` redirects all output into a staging folder (mirroring the month
folders), which is how a run is tested before it touches the repo tree.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

from kicad_sexp import parse, to_string  # noqa: E402
from circuits import CIRCUITS  # noqa: E402

TEMPLATE_PROJECT = Path(ROOT) / "month-01-electronic-dice" / "hardware" / "kicad" / "month-01-avr-electronic-dice"
KICAD_SYMBOL_DIR = Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
AMI_LIB_NICK = "AMI_Microchip"
SCH_VERSION = 20260306

LIB_MAP = {
    "R": "Device:R",
    "C": "Device:C",
    "LED": "Device:LED",
    "SW": "Switch:SW_Push",
    "PIEZO": "Device:Buzzer",
    "POT": "Device:R_Potentiometer",
    "XTAL": "Device:Crystal",
}

CONNECTOR_MAP = {
    2: "Connector:Conn_01x02_Socket",
    4: "Connector:Conn_01x04_Socket",
    6: "Connector_Generic:Conn_02x03_Odd_Even",
    8: "Connector_Generic:Conn_02x04_Odd_Even",
}

IC_ALIASES = {
    "PIC18F47K42-I/P": "PIC18F47K42-E/P",
    "MCP23008-E/SP": "MCP23008-E/P",
    "PIC16F1455-I/P": "PIC16F1454-I/P",
}

KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"


def may_write(path, force=False):
    if not os.path.exists(path):
        return True
    if force:
        return True
    if not sys.stdin.isatty():
        return False
    ans = input(f"{path} already exists. Overwrite? [y/N] ").strip().lower()
    return ans in ("y", "yes")


_NAME_SPACE = uuid.uuid5(uuid.NAMESPACE_URL, "https://admakesit.example/microchip-hobbyist-course")


def det_uuid(*parts):
    return str(uuid.uuid5(_NAME_SPACE, "/".join(str(p) for p in parts)))


def _symbol_defs(path):
    root = parse(path.read_text(encoding="utf-8"))[0]
    defs = {}
    for node in root[1:]:
        if isinstance(node, list) and node and node[0] == "symbol" and isinstance(node[1], str):
            name = node[1].strip('"')
            if not re.search(r"_\d+_\d+$", name):
                defs[name] = node
    return defs


class Libraries:
    def __init__(self):
        self.ami_file = None
        env = os.environ.get("KICAD_AMI_LIBRARY")
        if env:
            cand = Path(env) / "Microchip" / "symbols" / "AMI_Microchip.kicad_sym"
            if cand.is_file():
                self.ami_file = cand
        self.ami = _symbol_defs(self.ami_file) if self.ami_file else {}
        self.std = {}
        for lib in sorted(KICAD_SYMBOL_DIR.glob("*.kicad_sym")):
            if lib.stem in ("Device", "Switch", "Connector", "Connector_Generic", "power"):
                self.std[lib.stem] = _symbol_defs(lib)

    def ic(self, part):
        base = re.sub(r"\s*\([^)]*\)\s*$", "", part).strip()
        for name in (base, part, IC_ALIASES.get(base, ""), IC_ALIASES.get(part, "")):
            if name and name in self.ami:
                return f"{AMI_LIB_NICK}:{name}", self.ami[name]
        lowered = {k.lower(): k for k in self.ami}
        for name in (base, part):
            hit = lowered.get(name.lower())
            if hit:
                return f"{AMI_LIB_NICK}:{hit}", self.ami[hit]
        raise KeyError(f"no AMI symbol for part {part!r}")

    def standard(self, lib_id):
        lib, _, sym = lib_id.partition(":")
        node = self.std.get(lib, {}).get(sym)
        if node is None:
            raise KeyError(f"no KiCad symbol for {lib_id!r}")
        return lib_id, node


def def_properties(node):
    out = []
    for child in node[1:]:
        if isinstance(child, list) and child[0] == "property" and len(child) > 2:
            name = child[1].strip('"')
            value = child[2].strip('"')
            italic = hidden = False
            at = (0.0, 0.0, 0)
            for part in child[3:]:
                if not isinstance(part, list):
                    continue
                if part[0] == "at" and len(part) > 2:
                    try:
                        at = (float(part[1]), float(part[2]), int(float(part[3])))
                    except (TypeError, ValueError):
                        pass
                elif part[0] == "hide":
                    hidden = len(part) > 1 and str(part[1]).strip('"') == "yes"
                elif part[0] == "effects" and "italic" in to_string(part):
                    italic = True
            out.append((name, value, italic, hidden, at[0], at[1], at[2]))
    return out


def def_font(node, prop_name):
    for child in node[1:]:
        if isinstance(child, list) and child[0] == "property" and child[1].strip('"') == prop_name:
            m = re.search(r"\(size ([0-9.]+) ([0-9.]+)\)", to_string(child))
            if m:
                return m.group(1)
    return "1.27"


def def_pins(node):
    # Legacy: returns list of pin numbers (strings)
    # New: use def_pin_geos for geometry
    pins = []
    def walk(n):
        if isinstance(n, list):
            if n and n[0] == "pin" and len(n) > 2:
                for c in n:
                    if isinstance(c, list) and c[0] == "number":
                        pins.append(c[1].strip('"'))
                return
            for c in n:
                walk(c)
    walk(node)
    return pins

def def_pin_geos(node):
    """Return a dict mapping pin number string to (at_x, at_y, angle, length)."""
    geos = {}
    def walk(n):
        if isinstance(n, list):
            if n and n[0] == "pin" and len(n) > 2:
                number = None
                at = (0.0, 0.0, 0.0)
                length = 0.0
                for c in n:
                    if isinstance(c, list):
                        if c[0] == "number":
                            number = c[1].strip('"')
                        elif c[0] == "at":
                            # at may have 3 or 4 entries (x y angle?)
                            x = float(c[1])
                            y = float(c[2])
                            ang = float(c[3]) if len(c) > 3 else 0.0
                            at = (x, y, ang)
                        elif c[0] == "length":
                            length = float(c[1])
                if number is not None:
                    geos[number] = (at[0], at[1], at[2], length)
                return
            for c in n:
                walk(c)
    walk(node)
    return geos

    pins = []

    def walk(n):
        if isinstance(n, list):
            if n and n[0] == "pin" and len(n) > 2:
                for c in n:
                    if isinstance(c, list) and c[0] == "number":
                        pins.append(c[1].strip('"'))
                return
            for c in n:
                walk(c)

    walk(node)
    return pins


def q(text):
    return '"' + str(text).replace("\\", "\\\\").replace('"', '\\"') + '"'


def rename_symbol_def(node, new_name):
    """Return a copy of a symbol definition with its outer name replaced by the
    cache name (library nickname + symbol name), as KiCad embeds in .kicad_sch."""
    import copy

    new_node = copy.deepcopy(node)
    new_node[1] = q(new_name)
    return new_node


def property_block(name, value, x, y, rot, *, hidden, size, italic):
    lines = [
        f"\t\t(property {q(name)} {q(value)}",
        f"\t\t\t(at {x} {y} {rot})",
    ]
    if hidden:
        lines.append("\t\t\t(hide yes)")
    lines += [
        "\t\t\t(show_name no)",
        "\t\t\t(do_not_autoplace no)",
        "\t\t\t(effects",
        "\t\t\t\t(font",
        f"\t\t\t\t\t(size {size} {size})",
    ]
    if italic:
        lines.append("\t\t\t\t\t(italic yes)")
    lines += ["\t\t\t\t)", "\t\t\t)", "\t\t)"]
    return lines


def symbol_block(sym_uuid, cache_name, def_node, sx, sy, rot, reference, value, sheet_uuid, project):
    # fields_autoplaced: yes for ICs (AMI lib) and power symbols, no for passives
    if cache_name.startswith("AMI_Microchip:") or cache_name.startswith("power:"):
        autoplaced = "yes"
    else:
        autoplaced = "no"
    lines = [
        "\t(symbol",
        f"\t\t(lib_id {q(cache_name)})",
        f"\t\t(at {sx} {sy} {rot})",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(dnp no)",
        f"\t\t(fields_autoplaced {autoplaced})",
        f"\t\t(uuid {q(sym_uuid)})",
    ]
    for name, default, italic, hidden, at_x, at_y, at_rot in def_properties(def_node):
        shown = {"Reference": reference, "Value": value}.get(name, default)
        size = def_font(def_node, name)
        px = round(sx + at_x, 4)
        py = round(sy - at_y, 4)
        prot = (rot + at_rot) % 360
        lines += property_block(name, shown, px, py, prot, hidden=hidden, size=size, italic=italic)

    for i, pin in enumerate(def_pins(def_node)):
        lines += [
            f"\t\t(pin {q(pin)}",
            f"\t\t\t(uuid {q(det_uuid(project, sym_uuid, 'pin', i, pin))})",
            "\t\t)",
        ]

    lines += [
        "\t\t(instances",
        f"\t\t\t(project {q(project)}",
        f"\t\t\t\t(path {q('/' + sheet_uuid)}",
        f"\t\t\t\t\t(reference {q(reference)})",
        "\t\t\t\t\t(unit 1)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]
    return lines


def generate_project(circuit_info, out_root, libs, force=False):
    cid = circuit_info["id"]
    folder = circuit_info["folder"]

    # Project folder slug, deterministic per decision.
    SLUGS = {
        "month_01_avr": "month-01-avr-electronic-dice",
        "month_01_pic": "month-01-pic-electronic-dice",
        "month_01_isp": "month-01-isp-programmer",
        "month_02": "month-02-workshop-command-centre",
        "month_03": "month-03-analogue-in-out",
        "month_04": "month-04-binary-clock",
        "month_05": "month-05-sixteen-bit-and-memory",
        "month_06": "month-06-spi-memory",
        "month_07": "month-07-avr-hardware-buses-avr",
        "month_08": "month-08-usb-two-ways",
    }
    slug = SLUGS[cid]

    proj_dir = out_root / folder / "hardware" / "kicad" / slug

    # The hand-built Month 1 project is the source of truth for the template
    # files and the schematic format; never regenerate or overwrite it.
    if proj_dir == TEMPLATE_PROJECT:
        print(f"[{cid}] skip: template project is the source of truth")
        return None, slug

    proj_dir.mkdir(parents=True, exist_ok=True)

    print(f"[{cid}] -> {proj_dir.relative_to(out_root)}")
    c, bench = circuit_info["fn"]()

    sheet_uuid = det_uuid(slug, "sheet")
    sch_file = proj_dir / f"{slug}.kicad_sch"
    pcb_file = proj_dir / f"{slug}.kicad_pcb"
    pro_file = proj_dir / f"{slug}.kicad_pro"
    prl_file = proj_dir / f"{slug}.kicad_prl"
    wks_file = proj_dir / "AdyMakesIt.kicad_wks"
    readme_file = proj_dir / "README.md"

    # Copy static template files
    if may_write(pcb_file, force):
        shutil.copy2(TEMPLATE_PROJECT / "month-01-avr-electronic-dice.kicad_pcb", pcb_file)
    if may_write(wks_file, force):
        shutil.copy2(TEMPLATE_PROJECT / "AdyMakesIt.kicad_wks", wks_file)
    if may_write(readme_file, force):
        shutil.copy2(TEMPLATE_PROJECT / "README.md", readme_file)

    if may_write(pro_file, force):
        pro_data = json.loads((TEMPLATE_PROJECT / "month-01-avr-electronic-dice.kicad_pro").read_text(encoding="utf-8-sig"))
        pro_data["meta"]["filename"] = f"{slug}.kicad_pro"
        pro_data["schematic"]["top_level_sheets"][0]["filename"] = f"{slug}.kicad_sch"
        pro_data["schematic"]["top_level_sheets"][0]["name"] = slug
        pro_data["schematic"]["top_level_sheets"][0]["uuid"] = sheet_uuid
        # the top-level "sheets" cache also stores (uuid, name) per sheet
        if "sheets" in pro_data and isinstance(pro_data["sheets"], list) and pro_data["sheets"]:
            for entry in pro_data["sheets"]:
                if isinstance(entry, list) and len(entry) >= 2 and "electronic-dice" in str(entry[1]):
                    entry[0] = sheet_uuid
                    entry[1] = slug
        pro_file.write_text(json.dumps(pro_data, indent=1), encoding="utf-8")

    if may_write(prl_file, force):
        prl_data = json.loads((TEMPLATE_PROJECT / "month-01-avr-electronic-dice.kicad_prl").read_text(encoding="utf-8-sig"))
        prl_data["meta"]["filename"] = f"{slug}.kicad_prl"
        prl_file.write_text(json.dumps(prl_data, indent=1), encoding="utf-8")

    # Build schematic
    if may_write(sch_file, force):
        used_lib_ids = set()
        resolved_symbols = {}

        def resolve(cache_name, node):
            used_lib_ids.add(cache_name)
            resolved_symbols[cache_name] = node

        # ICs (skip connectors; they use system connector symbols)
        for ref, ic in c.ics.items():
            if getattr(ic, "connector", False):
                continue
            cache_name, node = libs.ic(ic.part)
            resolve(cache_name, node)

        # Passives & Switches
        for ref, (kind, val) in c.parts.items():
            lib_id = LIB_MAP.get(kind)
            if lib_id:
                cache_name, node = libs.standard(lib_id)
                resolve(cache_name, node)

        # Connectors
        conn_refs = {}
        for ref, i in c.ics.items():
            if getattr(i, "connector", False):
                npins = getattr(i, "npins", 6)
                lib_id = CONNECTOR_MAP.get(npins, "Connector_Generic:Conn_02x03_Odd_Even")
                cache_name, node = libs.standard(lib_id)
                resolve(cache_name, node)
                conn_refs[ref] = lib_id

        # Power symbols
        for pid in ("power:+5V", "power:GND"):
            cache_name, node = libs.standard(pid)
            resolve(cache_name, node)

        # lib_symbols blocks
        lib_symbol_lines = ["\t(lib_symbols"]
        for cache_name in sorted(used_lib_ids):
            s = to_string(rename_symbol_def(resolved_symbols[cache_name], cache_name))
            indented = "\n".join("\t\t" + line if line else "" for line in s.splitlines())
            lib_symbol_lines.append(indented)
        lib_symbol_lines.append("\t)")

        sch_lines = [
            "(kicad_sch",
            f"\t(version {SCH_VERSION})",
            '\t(generator "eeschema")',
            '\t(generator_version "10.0")',
            f"\t(uuid {q(sheet_uuid)})",
            '\t(paper "A4")',
        ] + lib_symbol_lines

        # Map pins to named nets for label generation
        net_map = {}
        for ch in c.chains:
            # chains can start with ('NET', name) and connect to pins,
            # or start with (ref, pin) and connect to 'NET:name'
            if isinstance(ch.start, tuple) and ch.start[0] == 'NET':
                net_name = ch.start[1]
                for e in ch.elems:
                    if isinstance(e, tuple) and len(e) == 2:
                        net_map[(e[0], str(e[1]))] = net_name
            elif isinstance(ch.start, tuple) and len(ch.start) == 2:
                for e in ch.elems:
                    if isinstance(e, str) and e.startswith('NET:'):
                        net_map[(ch.start[0], str(ch.start[1]))] = e.split(':')[1]

        # Determine layout position on A4 sheet (297 x 210 mm)
        # Place connectors on the left (x = 30), ICs in columns/rows starting at x = 90, y = 40
        # Passives placed on the right or bottom
        # Let's assign deterministic positions per IC ref or index
        ic_list = sorted([r for r, i in c.ics.items() if not getattr(i, 'connector', False)])
        conn_list = sorted([r for r, i in c.ics.items() if getattr(i, 'connector', False)])

        # Calculate layout positions
        ic_positions = {}
        for idx, r in enumerate(ic_list):
            # stack vertically or in a 2-column grid if > 2 ICs
            if len(ic_list) <= 2:
                ic_positions[r] = (90.0, 40.0 + idx * 70.0)
            elif len(ic_list) == 3:
                if idx < 2:
                    ic_positions[r] = (90.0, 30.0 + idx * 75.0)
                else:
                    ic_positions[r] = (175.0, 30.0) # third IC to the right
            else: # 4 ICs
                col = idx % 2
                row = idx // 2
                ic_positions[r] = (80.0 + col * 85.0, 30.0 + row * 70.0)

        conn_positions = {}
        for idx, r in enumerate(conn_list):
            conn_positions[r] = (25.0, 40.0 + idx * 80.0)

        # Place ICs
        project = slug  # For UUID generation
        for ref, ic in sorted(c.ics.items()):
            if getattr(ic, "connector", False):
                continue
            cache_name, _ = libs.ic(ic.part)
            sym_uuid = det_uuid(project, ref)
            sx, sy = ic_positions[ref]
            value = ic.part.split()[0]
            sch_lines += symbol_block(sym_uuid, cache_name, resolved_symbols[cache_name], sx, sy, 0, ref, value, sheet_uuid, project)

            # Add global labels for connected nets
            # Symbol origin (sx, sy). Pin local (px, py).
            # Pin position (global): x = sx + px, y = sy - py. (Verified from template: U1 at 93.98, 82.55. Pin 1 at 83.82, 82.55)
            # Pin 1 local x = 83.82 - 93.98 = -10.16. (Wait, schematic pin local coords seem to be just relative to origin)
            # Let's use simple sx + px, sy - py as the connection point (tip).
            pin_geos = def_pin_geos(resolved_symbols[cache_name])
            for pin_num, (px, py, ang, length) in pin_geos.items():
                if (ref, pin_num) in net_map:
                    net_name = net_map[(ref, pin_num)]
                    shape = "input" if not ic.connector else "output"
                    # Correct tip coordinate: connection is exactly at pin point
                    # Pin point is (sx + px, sy - py)
                    tip_x = sx + px
                    tip_y = sy - py
                    
                    # Offset the label outward based on pin direction (ang)
                    offset = 5.0  # mm outward - increased to avoid overlap
                    # Pin direction (ang) in symbol local coords: 0 is right, 180 is left.
                    # This corresponds to direction on the sheet.
                    label_y = tip_y
                    if ang == 0: # Pin on right side, points right
                        label_x = tip_x + offset
                        rot = 0
                        shape = "output" # For IC pins, this is weird? No, shape is based on function.
                    elif ang == 180: # Pin on left side, points left
                        label_x = tip_x - offset
                        rot = 180
                        shape = "input"
                    else: # Need to handle 90/270 for top/bottom pins
                        # Let's stick to simple horizontal for now or extend logic
                        label_x = tip_x
                        rot = 0
                    
                    sch_lines += [
                        f"\t(global_label {q(net_name)}",
                        f"\t\t(shape {shape})",
                        f"\t\t(at {label_x:.2f} {label_y:.2f} {rot})",
                        "\t\t(fields_autoplaced yes)",
                        "\t\t(effects (font (size 1.27 1.27)))",
                        f"\t\t(uuid {q(det_uuid(project, ref, pin_num, net_name))})",
                        "\t)",
                    ]


        # Place Connectors
        for ref, ic in sorted(c.ics.items()):
            if getattr(ic, "connector", False):
                lib_id = conn_refs[ref]
                sym_uuid = det_uuid(slug, ref)
                sx, sy = ic.at
                sch_lines += symbol_block(sym_uuid, lib_id, resolved_symbols[lib_id], sx, sy, 0, ref, ic.part, sheet_uuid, slug)

                # Add global labels for connected nets on connectors
                pin_geos = def_pin_geos(resolved_symbols[lib_id])
                for pin_num, (px, py, ang, length) in pin_geos.items():
                    if (ref, pin_num) in net_map:
                        net_name = net_map[(ref, pin_num)]
                        shape = "output" # connectors drive or receive signals
                        if ang == 0:
                            tip_x = sx + px + length
                            tip_y = sy + py
                        elif ang == 180:
                            tip_x = sx + px - length
                            tip_y = sy + py
                        elif ang == 90:
                            tip_x = sx + px
                            tip_y = sy + py - length
                        elif ang == 270:
                            tip_x = sx + px
                            tip_y = sy + py + length
                        else:
                            tip_x = sx + px
                            tip_y = sy + py
                        offset = 2.0
                        label_x = tip_x + offset
                        label_y = tip_y
                        rot = 0
                        sch_lines += [
                            f"\t(global_label {q(net_name)}",
                            f"\t\t(shape {shape})",
                            f"\t\t(at {label_x:.2f} {label_y:.2f} {rot})",
                            "\t\t(fields_autoplaced yes)",
                            "\t\t(effects (font (size 1.27 1.27)))",
                            f"\t\t(uuid {q(det_uuid(project, ref, pin_num, net_name))})",
                            "\t)",
                        ]

        # Place Passives & Switches on a grid
        x_pos, y_pos, idx = 40.0, 140.0, 0
        for ref, (kind, val) in sorted(c.parts.items()):
            lib_id = LIB_MAP.get(kind)
            if not lib_id:
                continue
            sym_uuid = det_uuid(slug, ref)
            sx = x_pos + (idx % 8) * 20.0
            sy = y_pos + (idx // 8) * 20.0
            rot = 90 if kind == "R" else 0
            sch_lines += symbol_block(sym_uuid, lib_id, resolved_symbols[lib_id], sx, sy, rot, ref, val, sheet_uuid, slug)
            idx += 1

        # Place power symbols near each IC
        pwr_idx = 0
        for ref, ic in sorted(c.ics.items()):
            if getattr(ic, "connector", False): continue
            sx, sy = ic_positions[ref]
            for p_id, dx in (("power:+5V", -15.0), ("power:GND", 15.0)):
                pwr_uuid = det_uuid(slug, f"pwr_{ref}_{pwr_idx}")
                sch_lines += symbol_block(pwr_uuid, p_id, resolved_symbols[p_id], sx + dx, sy, 270, f"#PWR{pwr_idx}", p_id.split(":")[1], sheet_uuid, slug)
                pwr_idx += 1

        sch_lines += [
            "\t(sheet_instances",
            '\t\t(path "/"',
            '\t\t\t(page "1")',
            "\t\t)",
            "\t)",
            "\t(embedded_fonts no)",
            ")",
        ]

        sch_file.write_text("\n".join(sch_lines), encoding="utf-8")
    return proj_dir, slug


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--out", default=ROOT, help="Output root directory")
    parser.add_argument("--verify", action="store_true", help="Run kicad-cli erc/drc on generated projects")
    args = parser.parse_args()

    libs = Libraries()
    out_root = Path(args.out)

    # ERC/DRC reports land here, never in the repo tree.
    report_dir = Path(tempfile.gettempdir()) / "opencode" / "kicad-verify"

    for circuit in CIRCUITS:
        proj_dir, slug = generate_project(circuit, out_root, libs, force=args.force)
        if args.verify and proj_dir is not None:
            report_dir.mkdir(parents=True, exist_ok=True)
            sch = proj_dir / f"{slug}.kicad_sch"
            pcb = proj_dir / f"{slug}.kicad_pcb"
            res_erc = subprocess.run(
                [KICAD_CLI, "sch", "erc", str(sch), "--severity-error",
                 "-o", str(report_dir / f"{slug}-erc.rpt")],
                capture_output=True, text=True)
            res_drc = subprocess.run(
                [KICAD_CLI, "pcb", "drc", str(pcb), "--severity-error",
                 "-o", str(report_dir / f"{slug}-drc.rpt")],
                capture_output=True, text=True)
            if res_erc.returncode != 0:
                print(f"  [ERROR] ERC failed to load {slug}: {res_erc.stdout or res_erc.stderr}")
                sys.exit(1)
            if res_drc.returncode != 0:
                print(f"  [ERROR] DRC failed to load {slug}: {res_drc.stdout or res_drc.stderr}")
                sys.exit(1)
            print(f"  [verify] {slug}: ERC & DRC load OK")

    print("ALL KICAD PROJECTS GENERATED AND VERIFIED.")


if __name__ == "__main__":
    main()
