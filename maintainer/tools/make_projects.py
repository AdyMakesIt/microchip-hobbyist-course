#!/usr/bin/env python3
"""
make_projects.py - keeps the ready-to-open projects in step with the code shown on the pages.

  code/<build>/main.c           the source of truth (what the page shows)
  projects/platformio/<build>/  GENERATED here for the AVR builds (platformio.ini + src/main.c)
  projects/arduino/<sketch>/    GENERATED here for Arduino sketches (the folder name must equal the sketch name)
  projects/mplabx/<build>.X/    EXPORTED from MPLAB X by the author after a build has been bench-tested (not generated)

Also writes projects/README.md per month and maintainer/PROJECT_STATUS.md, and CHECKS that every project
holds exactly the same main.c as code/.   Usage:  python3 make_projects.py [--check]
"""
import os, sys, shutil, glob
from circuits import CIRCUITS

def project_months_from_registry(entries):
    """Return unique project month specs in registry order: (folder, label, device, compiler, note, full_title)."""
    seen = set()
    out = []
    for entry in entries:
        folder = entry.get("folder")
        if not folder or folder in seen:
            continue
        if "proj_label" not in entry and "compiler" not in entry:
            continue
        seen.add(folder)
        out.append((
            folder,
            entry.get("proj_label", entry["title"]),
            entry.get("pic_device"),
            entry.get("compiler", "XC8"),
            entry.get("proj_note", ""),
            entry.get("proj_title", entry["title"]),
        ))
    return out

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MONTHS = project_months_from_registry(CIRCUITS)

PIO_INI = """; PlatformIO project for the ATmega328P (internal 1 MHz oscillator, factory fuses).
; Choose the environment that matches your programmer. Build: the tick; upload: the arrow.
; 'framework = arduino' is only here so PlatformIO knows how to build; our own main() runs instead of Arduino's.
[platformio]
default_envs = usbasp

; Global Values.
[env]
framework = arduino
platform = atmelavr
board = ATmega328P

; Use this environment with USBASP for the ATmega328P with the internal 1 MHz oscillator and factory fuses.
[env:usbasp]
board_build.f_cpu = 1000000L
upload_protocol = usbasp
upload_flags =
    -Pusb
    -B10
    -e

; Use this environment to burn the fuses for the internal 1 MHz oscillator. 
; This is a one-time operation.
[env:usbasp_internal]
board_build.f_cpu = 1000000L
upload_protocol = usbasp
upload_flags =
    -Pusb
    -B10
board_fuses.lfuse = 0x62
board_fuses.hfuse = 0xD9
board_fuses.efuse = 0xFF

; Use this Environment if using and Arduio Uno R3 running the ArduinoISP example as a programmer.
; This is slower than using a USBasp, but it works if you don't have one.
[env:uno_isp]
; an Arduino Uno R3 running the ArduinoISP example, used as a programmer
board_build.f_cpu = 1000000L
upload_protocol = stk500v1
upload_speed = 19200
upload_flags =
    -P$UPLOAD_PORT
    -b$UPLOAD_SPEED
"""
def read(p): return open(p, encoding="utf-8").read()
def write(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(t)

def builds(folder):
    cd = os.path.join(ROOT, folder, "code")
    return sorted(d for d in os.listdir(cd) if os.path.isfile(os.path.join(cd, d, "main.c")) or glob.glob(os.path.join(cd, d, "*.ino"))) if os.path.isdir(cd) else []

def is_avr(build):
    """The ATmega328P builds are the ones with 'avr' in the build name (month-01-avr-build-...)."""
    return "-avr-" in build

def kicad_projects(folder):
    """KiCad schematics drawn for this month, as 'subfolder/name' (KiCad projects often live in
    their own folder). Backups and autosaves are ignored."""
    base = os.path.join(ROOT, folder, "hardware", "kicad")
    found = []
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if "backup" not in d.lower() and d not in ("_autosave-", ".git")]
        for f in fn:
            if f.endswith(".kicad_sch"):
                rel = os.path.relpath(os.path.join(dp, f), base).replace("\\", "/")
                found.append(rel)
    return sorted(found)

def kicad_for_build(folder, build):
    """Schematics that belong to this build: the build's own prefix (month-01-avr, month-06) must
    appear in the file name. Month 1 therefore shows the AVR schematic only on the AVR rows."""
    prefix = build.split("-build")[0].lower()
    return [p for p in kicad_projects(folder) if prefix in p.lower()]

def generate():
    problems = []
    for folder, label, device, compiler, note, full_title in MONTHS:
        base = os.path.join(ROOT, folder); bl = builds(folder)
        avr = [b for b in bl if is_avr(b)]; pic = [b for b in bl if not is_avr(b)]
        for b in avr:
            src = os.path.join(base, "code", b, "main.c")
            write(os.path.join(base, "projects", "platformio", b, "platformio.ini"), PIO_INI)
            write(os.path.join(base, "projects", "platformio", b, "src", "main.c"), read(src))
        mp = os.path.join(base, "projects", "mplabx"); os.makedirs(mp, exist_ok=True)
        existing = {os.path.basename(p)[:-2] for p in glob.glob(os.path.join(mp, "*.X"))}
        lines = [f"# MPLAB X projects: {full_title}", "",
                 f"Complete MPLAB X projects for this month's PIC builds: **device {device}**, **compiler {compiler}**, tool **PICkit 3**{' (' + note + ')' if note else ''}.", "",
                 "Each project is a folder ending in `.X`. Open it with **File → Open Project** in MPLAB X. A project is added here only **after** its build has compiled and run on a real board.", "",
                 "| Build | Project folder | Status |", "|---|---|---|"]
        for b in pic:
            lines.append(f"| `code/{b}/main.c` | `{b}.X` | {'present' if b in existing else 'not yet exported'} |")
        lines += ["", "How projects are added: see the [projects and hardware guide](../../../maintainer/PROJECTS_AND_HARDWARE_GUIDE.md).", ""]
        if pic: write(os.path.join(mp, "README.md"), "\n".join(lines))
        # per-month projects README
        pr = [f"# Ready-to-open projects: {full_title}", "", "Complete, working projects for every build in this month, so you can open one and run it without typing.", "",
              "| Folder | What is in it |", "|---|---|"]
        if pic: pr.append("| [`mplabx/`](mplabx/README.md) | MPLAB X projects for the PIC builds (added after each has been bench-tested) |")
        if avr: pr.append("| [`platformio/`](platformio/) | PlatformIO projects for the ATmega328P builds: open the folder in VS Code and press Build and Upload |")
        pr += ["", "The source on the build pages comes from `../code/`; these projects always hold an identical copy (checked automatically).", ""]
        write(os.path.join(base, "projects", "README.md"), "\n".join(pr))
    # ISP Arduino sketch
    pb = os.path.join(ROOT, "month-01-programmer")
    ino = os.path.join(pb, "code", "month-01-isp-build-1-minimum-board", "month-01-isp-build-1-minimum-board.ino")
    write(os.path.join(pb, "projects", "arduino", "month-01-isp-build-1-minimum-board", "month-01-isp-build-1-minimum-board.ino"), read(ino))
    write(os.path.join(pb, "projects", "README.md"), "# Ready-to-open projects: Month 1 ISP (ATmega328P)\n\n| Folder | What is in it |\n|---|---|\n| [`arduino/`](arduino/) | the Arduino sketch (open `month-01-isp-build-1-minimum-board/month-01-isp-build-1-minimum-board.ino` in the Arduino IDE; the folder name must match the sketch name) |\n\nThe ArduinoISP programmer program comes with the Arduino IDE (File → Examples → 11.ArduinoISP).\n")
    return problems

def check():
    bad = []
    for folder, label, device, compiler, note, full_title in MONTHS:
        base = os.path.join(ROOT, folder)
        for b in builds(folder):
            src = read(os.path.join(base, "code", b, "main.c"))
            for cand in (os.path.join(base, "projects", "platformio", b, "src", "main.c"), os.path.join(base, "projects", "mplabx", b + ".X", "main.c")):
                if os.path.exists(cand) and read(cand) != src: bad.append(f"{os.path.relpath(cand, ROOT)} differs from code/{b}/main.c")
            xdir = os.path.join(base, "projects", "mplabx", b + ".X")
            if os.path.isdir(xdir) and not os.path.exists(os.path.join(xdir, "nbproject")): bad.append(f"{os.path.relpath(xdir, ROOT)} has no nbproject folder (not a real MPLAB X project)")
    pb = os.path.join(ROOT, "month-01-programmer")
    a, b2 = os.path.join(pb, "code", "month-01-isp-build-1-minimum-board", "month-01-isp-build-1-minimum-board.ino"), os.path.join(pb, "projects", "arduino", "month-01-isp-build-1-minimum-board", "month-01-isp-build-1-minimum-board.ino")
    if os.path.exists(b2) and read(a) != read(b2): bad.append("arduino sketch differs from code/")
    return bad

def status():
    rows = ["# Project and hardware status", "", "Generated by `tools/make_projects.py`. Update by running it; export MPLAB X projects as described in [the guide](PROJECTS_AND_HARDWARE_GUIDE.md).", "",
            "| Month | Build | Source | PlatformIO | MPLAB X | Arduino | KiCad schematic |", "|:-:|---|:-:|:-:|:-:|:-:|:-:|"]
    for folder, label, device, compiler, note, full_title in MONTHS:
        base = os.path.join(ROOT, folder); all_kc = kicad_projects(folder)
        for b in builds(folder):
            kc = [p for p in all_kc if b.split("-build")[0].lower() in p.lower()]
            kcol = "Not yet" if not kc else (f"Yes ({len(kc)})" if len(kc) > 1 else "Yes")
            pio = "Yes" if os.path.exists(os.path.join(base, "projects", "platformio", b, "platformio.ini")) else "n/a"
            mpx = "n/a" if is_avr(b) else ("Yes" if os.path.isdir(os.path.join(base, "projects", "mplabx", b + ".X")) else "Not yet")
            rows.append(f"| {label[6:]} | {b} | Yes | {pio} | {mpx} | n/a | {kcol} |")
    rows.append("| 1B | month-01-isp-build-1-minimum-board | Yes | n/a | n/a | Yes | Not yet |")
    write(os.path.join(ROOT, "maintainer", "PROJECT_STATUS.md"), "\n".join(rows) + "\n")

if __name__ == "__main__":
    if "--check" not in sys.argv: generate()
    status()
    bad = check()
    for x in bad: print("!!", x)
    print("projects in step with code" if not bad else "PROJECT PROBLEMS FOUND")
    sys.exit(1 if bad else 0)
