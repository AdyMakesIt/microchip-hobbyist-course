# Maintainer guide

Everything here is for the person *writing* the course, not the learner.

## Folder contents

```text
maintainer/
  README.md                             this page
  AUTHORING_GUIDE.md                    the rules and the template for writing a new month
  CIRCUIT_TOOLING_GUIDE.md              how one Python description becomes pictures, tables and lists
  PROJECTS_AND_HARDWARE_GUIDE.md        how the ready-to-open projects and KiCad files are stored
  PROJECT_STATUS.md                     generated table: which builds have projects and KiCad files
  VERIFICATION_LOG.md                   what has been checked, what has not, and what was assumed
  GITHUB_GUIDE.md                       publishing the course and bundling it month by month
  sim/                                  logic tests that run each `main.c` on a PC (see sim/README.md)
  tools/                                the generators, checkers and sync scripts (listed below)
```

## Guides

| File                                                             | What it is                                                        |
| ---------------------------------------------------------------- | ----------------------------------------------------------------- |
| [AUTHORING_GUIDE.md](AUTHORING_GUIDE.md)                         | the rules and the template for writing a new month                |
| [CIRCUIT_TOOLING_GUIDE.md](CIRCUIT_TOOLING_GUIDE.md)             | how the circuit descriptions drive the pictures and tables        |
| [PROJECTS_AND_HARDWARE_GUIDE.md](PROJECTS_AND_HARDWARE_GUIDE.md) | how the ready-to-open projects and KiCad files are added          |
| [PROJECT_STATUS.md](PROJECT_STATUS.md)                           | generated status of every build's project and KiCad files         |
| [VERIFICATION_LOG.md](VERIFICATION_LOG.md)                       | what has been checked, what has not, and what was assumed         |
| [GITHUB_GUIDE.md](GITHUB_GUIDE.md)                               | how to put the course on GitHub and bundle it month by month      |
| `sim/`                                                           | logic tests that run each `main.c` on a PC ([how](sim/README.md)) |
| `tools/`                                                         | the scripts listed below                                          |

## `tools/` at a glance

| Script                                | What it does                                                                         |
| ------------------------------------- | ------------------------------------------------------------------------------------ |
| `check_all.py`                        | runs every check in one command (the gate before a commit)                           |
| `course_data.py`                      | the course plan: all 24 months, chips, lab stock, links                              |
| `circuits/`                           | one Python file per month (`month_01.py` … `month_06.py`) plus `mhc_draw.py` helpers |
| `mhc_draw.py`                         | draws the schematic and breadboard SVGs, and verifies layout against schematic       |
| `make_all.py`                         | regenerates every diagram (SVG + PNG) after verifying each layout                    |
| `make_extra.py`                       | the teaching diagrams in `start-here/`                                               |
| `make_hardware.py`                    | each month's KiCad parts list and connection list                                    |
| `make_projects.py`                    | the ready-to-open PlatformIO / MPLAB X / Arduino projects, and `PROJECT_STATUS.md`   |
| `make_purchasing.py`                  | course overview, purchasing plan and parts catalogue                                 |
| `make_bench_sheets.py`                | the printable `month-NN-bench.md` validation sheets                                  |
| `make_month_zips.py`                  | one ZIP per month (plus `start-here`) in `dist/` for a GitHub release                |
| `sync_docs.py`                        | fills the marked blocks in the build pages with code, tables and parts lists         |
| `sync_readme_months.py`               | the months table in the root `README.md`                                             |
| `circuit_status.py`                   | prints nets and parts for a month's builds (used when checking a circuit by hand)    |
| `format_tables.py`                    | pads the Markdown tables in the generated lists so they line up                      |
| `svg2png.js`, `update_png_to_svg.ps1` | PNG export helpers (Node.js + `sharp`)                                               |
| `menu.py`, `menu.cmd`, `menu.sh`      | the interactive menu that runs any of the above                                      |

## The workflow for any change

```text
edit  ->  python3 maintainer/tools/check_all.py  ->  commit
```

`check_all.py` runs the logic tests, **re-verifies every breadboard layout against its schematic**, regenerates all pictures, re-injects code and
tables into the pages, and checks every link. If it passes, the package is internally consistent.

It scans only learner-facing files: `working/`, `dist/`, `node_modules/` and the tool caches are
skipped, as are the maintainer notes `MEMORY.md` and `AGENTS.md` at the repository root, so scratch
copies can never turn a check red.

## How the pieces fit

* `tools/course_data.py` holds **the course plan and every part** (chips, lab stock, links). Edit it to change the plan; `make_purchasing.py` regenerates the overview, purchasing plan and parts catalogue.
* `tools/circuits/` holds **one description per month**: the schematic chains and the breadboard holes, registered in `circuits/__init__.py`.
* `tools/mhc_draw.py` draws the schematic and breadboard SVGs and **refuses to produce a picture** if the two disagree.
* `tools/sync_docs.py` fills marked blocks in the pages (`<!-- code:... -->`, `<!-- placement:N -->`, `<!-- connections:N -->`, `<!-- bom -->`).
  **Never edit between those markers by hand**: the next sync will overwrite it. Edit the circuit or code instead.
* Requirements: Python 3, `g++`, and Node.js with the `sharp` package (only for PNG export).
