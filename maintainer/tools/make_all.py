#!/usr/bin/env python3
"""Regenerates every diagram (SVG + PNG) after VERIFYING each breadboard layout against its schematic.

It also checks that no wire is drawn over a part (BBDraw.clearance). That check is a ratchet:
the number of known overlaps per circuit may fall, never rise. Compare with the baseline in
wire_clearance_baseline.txt; update it on purpose with --update-clearance-baseline.
"""
import os, sys, subprocess
from mhc_draw import BBDraw, SchDraw
from circuits import CIRCUITS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BASELINE = os.path.join(HERE, "wire_clearance_baseline.txt")


def load_baseline():
    out = {}
    if os.path.isfile(BASELINE):
        for line in open(BASELINE, encoding="utf-8"):
            s = line.split("#", 1)[0].strip()
            if not s:
                continue
            key, _, val = s.partition(" ")
            out[key.strip()] = int(val)
    return out


def save_baseline(counts):
    with open(BASELINE, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Wires drawn over a part, per circuit (see BBDraw.clearance in mhc_draw.py).\n")
        f.write("# A ratchet: the number may go down, never up. A circuit that is not listed\n")
        f.write("# here must have 0 overlaps. After rerouting a wire with via=[...], run\n")
        f.write("#   python maintainer/tools/make_all.py --update-clearance-baseline\n")
        for k in sorted(counts):
            f.write(f"{k} {counts[k]}\n")


def main(png=True, update_baseline=False):
    bad = 0
    counts = {}
    for entry in CIRCUITS:
        folder = entry["folder"]
        fn = entry["fn"]
        builds = entry["builds"]
        label = entry["title"]
        prefix = entry.get("img_prefix", entry["prefix"])

        c, b = fn()
        img = os.path.join(ROOT, folder, "images")
        os.makedirs(img, exist_ok=True)
        found = 0
        for n, name in builds.items():
            problems = b.verify(n)
            if problems:
                bad += 1
                print(f"!! {label} build {n}: layout does NOT match schematic:")
                for p in problems:
                    print("   -", p)
                continue
            finds = BBDraw(b, n, f"{label} - {name}: breadboard").clearance(n)
            found += len(finds)
            for lab, h1, h2, ref, kind in finds:
                print(f"   clearance: {lab or '-':8} {h1[0]}{h1[1]} -> {h2[0]}{h2[1]} over {ref} ({kind})")
            sch = SchDraw(c, n, f"{label} - {name}: schematic").render()
            bb = BBDraw(b, n, f"{label} - {name}: breadboard").render()
            for nm, svg in ((f"{prefix}-{n}-schematic", sch), (f"{prefix}-{n}-breadboard", bb)):
                p = os.path.join(img, nm + ".svg")
                open(p, "w", encoding="utf-8").write(svg)
                if png:
                    subprocess.run(
                        ["node", os.path.join(HERE, "svg2png.js"), p, p[:-4] + ".png", "1500"],
                        check=True,
                        capture_output=True,
                    )
            print(f"ok  {label} build {n}")
        counts[entry["prefix"]] = found

    if update_baseline:
        save_baseline(counts)
        print(f"\nwrote {os.path.basename(BASELINE)}")
    else:
        known = load_baseline()
        regress = []
        for key, got in counts.items():
            was = known.get(key)
            if was is None and got == 0:
                continue                      # clean page: it needs no line at all
            if was is None:
                regress.append(f"{key}: new circuit with {got} wire/component overlap(s) - route them, "
                               f"or add '{key} {got}' to {os.path.basename(BASELINE)} on purpose")
            elif got > was:
                regress.append(f"{key}: {got} overlaps, baseline {was} (+{got - was})")
            elif got < was:
                print(f"improved {key}: {got} overlaps (baseline {was}) - "
                      f"run make_all.py --update-clearance-baseline")
        if regress:
            bad += 1
            print("\n!! wire clearance regressed:")
            for r in regress:
                print("   -", r)
    print(f"clearance: {sum(counts.values())} wire/component overlap(s) in {len(counts)} circuit(s)")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(png="--no-png" not in sys.argv,
                       update_baseline="--update-clearance-baseline" in sys.argv) else 0)
