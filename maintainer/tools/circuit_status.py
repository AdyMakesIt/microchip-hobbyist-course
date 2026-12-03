#!/usr/bin/env python3
"""
circuit_status.py - READ-ONLY report: does every breadboard layout match its schematic?

Nothing is written, no pictures are made, no pages are changed. Use it as the fast
loop while you move parts around, then run make_all.py / check_all.py when it passes.

Usage (run from anywhere):
  python maintainer/tools/circuit_status.py
  python maintainer/tools/circuit_status.py --id month_01_isp
  python maintainer/tools/circuit_status.py --id month_01_isp --verbose
  python maintainer/tools/circuit_status.py --id month_01_isp --pins U1 U2

Exit code 0 = every build passed; 1 = at least one build failed or a module would not import.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def find_tools_dir(start):
    """Use this folder if it holds the circuit package, otherwise walk up and look for it."""
    d = start
    while True:
        for cand in (d, os.path.join(d, "maintainer", "tools")):
            if os.path.isfile(os.path.join(cand, "circuits", "__init__.py")) and os.path.isfile(
                os.path.join(cand, "mhc_draw.py")
            ):
                return cand
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


TOOLS = find_tools_dir(HERE)
if TOOLS is None:
    sys.exit(
        "Could not find maintainer/tools (mhc_draw.py + circuits/).\n"
        "Put this script in that folder, or call it with the repository checked out above it."
    )
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

from circuits import CIRCUITS  # noqa: E402


def show_pins(entry, refs):
    c, _b = entry["fn"]()
    b = _b
    for ref in refs:
        ic = c.ics.get(ref)
        if ic is None:
            print(f"    {ref}: no such part in {entry['id']}")
            continue
        rows = getattr(b, "items", [])
        placed = [it for it in rows if it.get("kind") == "ic" and it.get("ref") == ref]
        if not placed:
            print(f"    {ref}: not placed on the breadboard")
            continue
        col = placed[0]["col"]
        print(f"    {ic.ref} {ic.part} placed at column {col} (first pin column {col})")
        for p in sorted(ic.pins):
            try:
                h = b.ic_pin_hole(ref, p)
            except KeyError:
                continue
            print(f"      pin {p:>2}  {ic.pins[p]:<22} hole {h[0]}{h[1]}")


def main():
    ap = argparse.ArgumentParser(description="Read-only circuit/build checker.")
    ap.add_argument("--id", action="append", default=None,
                    help="only this circuit id (repeatable), e.g. month_01_isp")
    ap.add_argument("--pins", nargs="+", default=None,
                    help="also print pin-to-hole tables for these IC references")
    ap.add_argument("--verbose", action="store_true",
                    help="show every problem line (default: first 8 per build)")
    args = ap.parse_args()

    chosen = [e for e in CIRCUITS if not args.id or e["id"] in args.id]
    if not chosen:
        print("No circuit matched --id. Available: " + ", ".join(e["id"] for e in CIRCUITS))
        return 1

    ok = True
    for entry in chosen:
        print(f"\n{entry['id']}  ({entry.get('title', '')})")
        try:
            c, b = entry["fn"]()
        except Exception as exc:                      # noqa: BLE001 - report, do not hide
            ok = False
            print(f"  FAIL could not build the circuit description: {type(exc).__name__}: {exc}")
            continue

        for n in sorted(entry["builds"]):
            name = entry["builds"][n]
            try:
                problems = b.verify(n)
            except Exception as exc:                  # noqa: BLE001
                ok = False
                print(f"  build {n}: FAIL checker crashed: {type(exc).__name__}: {exc}")
                continue
            if not problems:
                print(f"  build {n}: PASS  {name}")
                continue
            ok = False
            print(f"  build {n}: FAIL  {name}  ({len(problems)} problem(s))")
            shown = problems if args.verbose else problems[:8]
            for p in shown:
                print(f"      - {p}")
            if len(problems) > len(shown):
                print(f"      ... {len(problems) - len(shown)} more (use --verbose)")

        if args.pins:
            show_pins(entry, args.pins)

    print("\nALL CIRCUITS PASS" if ok else "\nSOME CIRCUITS FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
