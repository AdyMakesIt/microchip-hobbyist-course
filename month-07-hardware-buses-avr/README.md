# Month 7 – Hardware SPI and I2C on AVR (ATmega328P, MCP23008, MCP23S17)

**Time:** three or four evenings  **Chips:** MCP23008 (8-bit I2C expander) and MCP23S17 (16-bit SPI expander), both free samples, plus the ATmega328P from Month 1  **Supply:** **5 V**
**Everything for this month is in this folder:** pages, pictures and code.

Up to now the AVR has done everything on its own pins. This month it stops: two **port expanders** do the work, and the ATmega328P only talks to them.

* The **MCP23008** hangs on **TWI** (Microchip's name for I2C): two wires, SDA and SCL, shared by every chip on the bus, each with its own address.
* The **MCP23S17** hangs on **SPI**: four wires, a clock, two data lines and a chip select for each chip.

Both buses are **built into the ATmega328P as hardware**. In Month 3 you made SPI by hand by wiggling pins; now one register write sends a whole byte and the hardware does the timing. You will write a small driver for each, and in the last build run both buses at the same time to drive **sixteen LEDs**.

## The three builds

Do them in order. Each ends with a **pass check**.

|  #  | Build                                                 | You add                               | You prove                                             |
| :-: | ----------------------------------------------------- | ------------------------------------- | ----------------------------------------------------- |
|  1  | [TWI hello](month-07-avr-build-1-twi-hello.md)        | the ATmega328P, the MCP23008, one LED | the TWI module, the address and the expander all work |
|  2  | [SPI hello](month-07-avr-build-2-spi-hello.md)        | the MCP23S17 on four more wires       | SPI, chip select and a second expander work           |
|  3  | [Both: 16 LEDs](month-07-avr-build-3-sixteen-leds.md) | seven more LEDs on each expander      | two buses can run side by side in one program         |

**Status:** the logic of all three programs, including the ATmega328P's TWI and SPI modules, both expanders (registers, addressing, chip select, read-back) and the sixteen-LED pattern,
has been tested against a simulated ATmega328P (see [`../maintainer/VERIFICATION_LOG.md`](../maintainer/VERIFICATION_LOG.md)). The wiring pictures are machine-checked against the schematics.
Nothing here has been run on a real bench yet. If something does not work, that is useful information, so please report it.

## What you need

### Free samples (order these in month 7)

| Part                            | Order | Used for                        |
| ------------------------------- | ----: | ------------------------------- |
| **MCP23008-E/SP** (18-pin PDIP) |     3 | 8 inputs/outputs over I2C (TWI) |
| **MCP23S17-E/SP** (28-pin PDIP) |     3 | 16 inputs/outputs over SPI      |

You also need the **ATmega328P-PU** from Month 1 and the same ISP programming leads.

### Parts used (counted automatically from the circuit)

<!-- bom -->
| Part                                                      | Value            | Qty used | Buy at least |
| --------------------------------------------------------- | ---------------- | -------: | -----------: |
| Resistor                                                  | 10 kΩ            |        3 |            4 |
| Resistor                                                  | 4.7 kΩ           |        2 |            3 |
| Resistor                                                  | 680 Ω            |       16 |           20 |
| Ceramic capacitor                                         | 100nF            |        4 |            5 |
| LED, 5 mm                                                 | red              |       16 |           20 |
| Jumper wires, solid or male-to-male                       | assorted lengths |       38 |           44 |
| Female-to-male Dupont leads (ISP programmer → breadboard) |                  |        5 |            6 |
<!-- /bom -->

### Tools

Everything from Month 1: **VS Code with PlatformIO** (or the Arduino IDE), the **USBasp** or an Arduino-as-programmer, and the multimeter. No new software this month.

## Before you start: the 5 V rule

Everything this month runs at **5 V**, exactly as in Month 1.

1. Set **both** supply jumpers on the breadboard power module to **5 V**, and **measure the rails** before any chip goes in: **4.9 V to 5.1 V**.
2. The **MB102 powers the board**. Do not power it from the programmer.
3. LEDs use **680 Ω** resistors. Sixteen of them can be on at once; do not use 220 Ω.
4. **This month uses a new, wider layout.** Take a photo of your Month 1 board, then clear it – the AVR moves to a different column and the two expanders need the space.
5. The ATmega328P keeps its **internal 1 MHz clock** and factory fuses, so nothing needs changing in PlatformIO.

Both expanders work from 1.8 V to 5.5 V, so they are happy at 5 V and their pins are 5 V-tolerant – no level shifting needed.

## Ready-made projects and hardware files

* **Working projects:** [`projects/`](projects/README.md) holds complete, ready-to-open PlatformIO projects for the builds.
* **Hardware files:** [`hardware/`](hardware/README.md) holds the KiCad schematic location, a **parts list** and a **connection list** you can use to design a PCB. See [Taking a project further](../start-here/07-taking-a-project-further.md).

## Folder contents

```text
month-07-hardware-buses-avr/
  README.md                          this page
  month-07-avr-build-1-twi-hello.md ... month-07-avr-build-3-sixteen-leds.md
  month-07-avr-bench.md                printable validation sheet
  images/                            schematic + breadboard picture for every build
  projects/              ready-to-open projects (see projects/README.md)
  hardware/              KiCad folder, parts list and connection list
  code/
    month-07-avr-build-1-twi-hello/main.c      one complete file per build
    month-07-avr-build-2-spi-hello/main.c
    month-07-avr-build-3-sixteen-leds/main.c
```
