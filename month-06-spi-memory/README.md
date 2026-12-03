# Month 6 – SPI Memory (PIC24FJ64GA002, 25LC1024, 23LC1024)

**Time:** three or four evenings  **Chips:** 25LC1024 (EEPROM) and 23LC1024 (SRAM), both free samples, plus the PIC24FJ64GA002 from Month 5  **Supply:** **3.3 V**
**Everything for this month is in this folder:** pages, pictures and code.

In Month 3 you made SPI **by hand**: your program wiggled one pin for the clock and another for the data. This month you let the chip do it. The PIC24 has a built-in **SPI module** that sends and receives a whole byte by itself, and it can be connected to **any of several pins you choose** ("pin mapping").

You will put two different memory chips on the same three SPI wires and compare them:

* the **25LC1024 EEPROM** keeps what you store when the power is off, but each write takes several milliseconds,
* the **23LC1024 SRAM** is very fast, but forgets everything when the power goes off.

## The three builds

Do them in order. Each ends with a **pass check**.

|  #  | Build                                                     | You add                              | You prove                                                |
| :-: | --------------------------------------------------------- | ------------------------------------ | -------------------------------------------------------- |
|  1  | [Hello, SPI](month-06-build-1-hello-spi.md)               | the PIC, eight LEDs, the 25LC1024    | the SPI module, the pin mapping and the EEPROM all work  |
|  2  | [The SRAM](month-06-build-2-sram.md)                      | the 23LC1024 on the same three wires | two chips can share a bus, each with its own chip select |
|  3  | [Fast and slow memory](month-06-build-3-fast-and-slow.md) | a button                             | you can measure how much slower the EEPROM is            |

**Status:** the logic of all three programs, including the SPI module, the pin mapping, both memory chips (the EEPROM's write-enable, status polling and 5 ms busy time; the SRAM's modes) and the timing measurement,
has been tested against a simulated PIC24 (see [`../maintainer/VERIFICATION_LOG.md`](../maintainer/VERIFICATION_LOG.md)). The wiring pictures are machine-checked against the schematics.
Nothing here has been run on a real bench yet. If something does not work, that is useful information, so please report it.

## What you need

### Free samples (order these in month 6)

| Part                          | Order | Used for                      |
| ----------------------------- | ----: | ----------------------------- |
| **25LC1024-I/P** (8-pin PDIP) |     3 | 1 megabit (128 KB) SPI EEPROM |
| **23LC1024-I/P** (8-pin PDIP) |     3 | 1 megabit (128 KB) SPI SRAM   |

You also need the **PIC24FJ64GA002-I/SP** from Month 5 and the same PICkit 3 programming leads.

### Parts used (counted automatically from the circuit)

<!-- bom -->
| Part                                                     | Value            | Qty used | Buy at least |
| -------------------------------------------------------- | ---------------- | -------: | -----------: |
| Resistor                                                 | 10 kΩ            |        2 |            3 |
| Resistor                                                 | 330 Ω            |        9 |           11 |
| Ceramic capacitor                                        | 100nF            |        3 |            4 |
| Ceramic capacitor                                        | 10uF             |        1 |            2 |
| LED, 5 mm                                                | red              |        9 |           11 |
| Push button (4-leg tact switch)                          | 6 mm             |        1 |            2 |
| Jumper wires, solid or male-to-male                      | assorted lengths |       32 |           38 |
| Female-to-male Dupont leads (PICkit 3 ICSP → breadboard) |                  |        4 |            5 |
<!-- /bom -->

### Tools

Everything from Month 5, including the **XC16 compiler** ([PIC setup](../start-here/04-pic-setup.md#pic24-and-dspic-the-xc16-compiler)).

## Before you start: the 3.3 V rule

Everything this month runs at **3.3 V**, exactly as in Month 5.

1. Set **both** supply jumpers on your breadboard power module to **3.3 V**, and **measure the rails** with the multimeter before the chip goes in: **3.2 V to 3.4 V**.
2. **Never connect a 5 V signal to this board.** The PIC24's supply must stay between 2.0 V and 3.6 V.
3. The **MB102 powers the board**; the PICkit 3's VDD lead is **not connected** (as in Month 5).
4. LEDs use **330 Ω** resistors.
5. **Take a photo of your Month 5 board**, then clear it. Month 6 uses the same PIC24 with a new layout.

Both memory chips work from 2.5 V to 5.5 V, so they are happy at 3.3 V.

## Ready-made projects and hardware files

* **Working projects:** [`projects/`](projects/README.md) holds complete, ready-to-open projects for the builds (MPLAB X).
* **Hardware files:** [`hardware/`](hardware/README.md) holds the KiCad schematic location, a **parts list** and a **connection list** you can use to design a PCB. See [Taking a project further](../start-here/07-taking-a-project-further.md).

## Folder contents

```text
month-06-spi-memory/
  README.md                          this page
  month-06-build-1-hello-spi.md ... month-06-build-3-fast-and-slow.md
  month-06-bench.md                    printable validation sheet
  images/                            schematic + breadboard picture for every build
  projects/              ready-to-open projects (see projects/README.md)
  hardware/              KiCad folder, parts list and connection list
  code/
    month-06-build-1-hello-spi/main.c      one complete file per build
    month-06-build-2-sram/main.c
    month-06-build-3-fast-and-slow/main.c
```
