# Month 1 – Electronic Dice (ATmega328P and PIC16F18857)

**Time:** four or five evenings  **Chips:** ATmega328P and PIC16F18857, both free samples  **Supply:** 5 V
**Everything for this month is in this folder:** pages, pictures and code.

You will build the same pocket dice **twice, on two different chips**: press a button and seven LEDs "roll" and settle on a number from 1 to 6.
Building one project on two chips shows you what is the same (the ideas) and what is different (the tools and register names).

* The **ATmega328P** is the chip inside an Arduino Uno. Here you program it in plain C, **without the Arduino IDE**, so you see what the IDE was doing for you.
* The **PIC16F18857** is Microchip's own 8-bit family, programmed with MPLAB X and a PICkit 3.

## Two tracks

Do the **AVR track first**: it is the gentler start, especially if you have used an Arduino. Then do the **PIC track**.

| Track   | Chip          | Builds                                                                                                                         | Programmer                   | Software                                                      |
| ------- | ------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------- | ------------------------------------------------------------- |
| **AVR** | ATmega328P-PU | [1 Blink](month-01-avr-build-1-blink.md) · [2 Button](month-01-avr-build-2-button.md) · [3 Dice](month-01-avr-build-3-dice.md) | USBasp **or** Arduino Uno R3 | VS Code + PlatformIO ([setup](../start-here/03-avr-setup.md)) |
| **PIC** | PIC16F18857   | [1 Blink](month-01-pic-build-1-blink.md) · [2 Button](month-01-pic-build-2-button.md) · [3 Dice](month-01-pic-build-3-dice.md) | PICkit 3                     | MPLAB X + XC8 ([setup](../start-here/04-pic-setup.md))        |

Each build ends with a **pass check**. Do not move on until it passes.

**The two tracks share one board layout.** The seven LED units (columns 25 to 35) and the push button (column 22) are in the same holes for both.
When you move from the AVR track to the PIC track you keep the LEDs, resistors and button, and replace only the chip, its power and programming leads, and the wires from the chip.

## What you need

### Free samples (order these in month 1)

| Part                                | Order | Used for      |
| ----------------------------------- | ----: | ------------- |
| **ATmega328P-PU** (28-pin PDIP)     |     3 | the AVR track |
| **PIC16F18857-I/SP** (28-pin SPDIP) |     3 | the PIC track |

Order three of each: spares are useful when a chip gets damaged.

### Parts used (counted automatically; the two tracks reuse the same parts)

<!-- bom:pic+avr -->
| Part                                                                      | Value            | Qty used | Buy at least |
| ------------------------------------------------------------------------- | ---------------- | -------: | -----------: |
| Resistor                                                                  | 10 kΩ            |        1 |            2 |
| Resistor                                                                  | 680 Ω            |        7 |            9 |
| Ceramic capacitor                                                         | 100nF            |        2 |            3 |
| LED, 5 mm                                                                 | red              |        7 |            9 |
| Push button (4-leg tact switch)                                           | 6 mm             |        1 |            2 |
| Jumper wires, solid or male-to-male                                       | assorted lengths |       13 |           19 |
| Female-to-male Dupont leads (ISP programmer / PICkit 3 ICSP → breadboard) |                  |        5 |            6 |
<!-- /bom -->

### Tools

* Solderless breadboard (830 points) and a 5 V breadboard power supply (MB102 style, or any clean 5 V USB supply)
* **For the AVR track:** a **USBasp** *or* an **Arduino Uno R3** to use as a programmer
* **For the PIC track:** a **PICkit 3** (original or clone) and its USB cable
* Multimeter
* A computer with VS Code (AVR) and MPLAB X (PIC) set up as described in the setup pages

## Before you start

1. Read [How the course works](../start-here/01-how-the-course-works.md) (5 minutes).
2. Do [AVR software and programmer setup](../start-here/03-avr-setup.md). The PIC setup can wait until you reach the PIC track.
3. Skim [Electronics and breadboard basics](../start-here/05-electronics-and-breadboard-basics.md) if you have not used a breadboard before.

## Optional: ISP, build your own AVR programmer

After both tracks, you can turn a second ATmega328P into a programmer yourself and use it to program a third. This teaches crystals, fuses, bootloaders and the ISP connection.
See [ISP](../month-01-programmer/README.md). Skip it if you would rather move on.

**Status:** the logic of all six programs has been tested in simulation (see
[`../maintainer/VERIFICATION_LOG.md`](../maintainer/VERIFICATION_LOG.md)). The wiring in the pictures has been machine-checked against the schematics.
Nothing here has been built on a real bench yet. If something does not work, that is useful information, so please report it.

## Ready-made projects and hardware files

* **Working projects:** [`projects/`](projects/README.md) holds complete, ready-to-open projects for the builds (PlatformIO for the ATmega328P, MPLAB X for the PIC).
* **Hardware files:** [`hardware/`](hardware/README.md) holds a **drawn KiCad schematic and PCB for the AVR dice**, the location for the PIC one, plus a **parts list** and a **connection list** you can use to design a PCB. See [Taking a project further](../start-here/07-taking-a-project-further.md).

## Folder contents

```text
month-01-electronic-dice/
  README.md                this page
  month-01-avr-build-1-blink.md ...       one page per AVR build
  month-01-pic-build-1-blink.md ...       one page per PIC build
  month-01-avr-bench.md                   printable validation sheet (AVR track)
  month-01-pic-bench.md                   printable validation sheet (PIC track)
  images/                  schematic + breadboard picture for every build
                         (month-01-avr-build-N-..., month-01-pic-build-N-..., SVG and PNG)
  projects/              ready-to-open projects (see projects/README.md)
  hardware/              KiCad folder (the AVR dice schematic is drawn here),
                         parts list and connection list
  code/
    month-01-avr-build-1-blink/main.c     one complete file per build
    month-01-avr-build-2-button/main.c
    month-01-avr-build-3-dice/main.c
    month-01-pic-build-1-blink/main.c
    month-01-pic-build-2-button/main.c
    month-01-pic-build-3-dice/main.c
```
