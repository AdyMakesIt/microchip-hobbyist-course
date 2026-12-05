# KiCad project files: Month 1 (ATmega328P/PIC16F18857)

Put this month's KiCad project here. Use these names so every month looks the same:

| File                     | Name                                                                           |
| ------------------------ | ------------------------------------------------------------------------------ |
| project                  | `month-01-electronic-dice.kicad_pro`                                           |
| schematic                | `month-01-electronic-dice.kicad_sch`                                           |
| PCB (if you make one)    | `month-01-electronic-dice.kicad_pcb`                                           |
| schematic printed to PDF | `month-01-electronic-dice-schematic.pdf` (so people can read it without KiCad) |

Rules:

* One KiCad project per month. Mark which build each ISPelongs to with a **field** (for example `Build = 2`), or draw one sheet per build.
* Use KiCad's standard symbol and footprint libraries. If a part is missing, make it in KiCad's editors and store the library **in this folder** (`mhc-parts.kicad_sym`, `mhc-parts.pretty/`), so the project opens on any computer.
* Use the **parts list** in `../exports/` for values and footprints, and the **connection list** to check your wiring.
* Do **not** commit KiCad backups or caches (the repository's `.gitignore` already excludes them).

**Present in this folder:**

* `month-01-avr-electronic-dice/month-01-avr-electronic-dice.kicad_pcb`
* `month-01-avr-electronic-dice/month-01-avr-electronic-dice.kicad_pro`
* `month-01-avr-electronic-dice/month-01-avr-electronic-dice.kicad_sch`

Check the names above against the table: if a KiCad project sits in its own subfolder, say so here so people can find it.
