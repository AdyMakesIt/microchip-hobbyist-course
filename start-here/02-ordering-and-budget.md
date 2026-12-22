# Ordering and budget

**Goal:** understand how ordering works. The exact lists, month by month, are in the [purchasing plan](purchasing-plan.md); what you will build is in the [course overview](course-overview.md).

## 1. One-time starter kit

The [purchasing plan](purchasing-plan.md) turns this into exact quantities and shows which round to buy each part in, with links. This page explains what to look for.

Buy this once. Prices are **rough hobby-market guides, not quotes**; they vary by supplier and change often.

| Item                                                  | What to look for                                                                                                                      |   Rough cost |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | -----------: |
| Solderless breadboard                                 | 830 tie-points (the full-size kind with 63 columns)                                                                                   |         £3–6 |
| Breadboard power supply                               | MB102 style, with a jumper for 5 V / 3.3 V, USB or barrel input                                                                       |         £2–4 |
| Jumper wires                                          | male-to-male, mixed lengths, at least 65                                                                                              |         £3–6 |
| Dupont leads                                          | **female-to-male**, at least 10 (for the PICkit 3 leads)                                                                              |         £2–4 |
| Resistor assortment                                   | ¼ W, E12 range. It will contain 100 Ω, 680 Ω, 4.7 kΩ, 10 kΩ                                                                           |         £4–8 |
| LEDs                                                  | 5 mm red, at least 20                                                                                                                 |         £2–4 |
| Ceramic capacitors                                    | assortment that includes 100 nF (0.1 µF)                                                                                              |         £3–6 |
| Push buttons                                          | 6 mm, 4-leg tact switches, at least 10                                                                                                |         £2–4 |
| Piezo discs                                           | **passive** discs (no oscillator inside), at least 2                                                                                  |         £1–3 |
| Multimeter                                            | any basic one with continuity beep and DC volts                                                                                       |       £10–20 |
| **PIC programmer: PICkit 3**                          | an original or a clone, with USB cable                                                                                                |       £10–25 |
| **AVR programmer: USBasp** *or* an **Arduino Uno R3** | either works as the ATmega328P programmer (see [AVR setup](03-avr-setup.md)); a USBasp costs a few pounds, an Uno you may already own |         £2–5 |
| USB cables / chargers                                 | for the PICkit and the breadboard supply                                                                                              | have already |

*Optional extras for the optional AVR programmer build (Month 1 ISP) are listed on [its own page](../month-01-programmer/README.md).*

A realistic one-off total is **about £45–£95**, and almost all of it is reusable for all 24 months.

**On clone programmers:** quality varies. A PICkit 3 clone is fine for this course, but if yours is unreliable,
suspect it early (see the [troubleshooting](06-troubleshooting.md)). A clone that works for Month 1 will keep working as the course goes on.

## 2. Free samples

Every month you order **two new chips**; the [purchasing plan](purchasing-plan.md) names them, with the exact part number and package, and each month's `README.md` repeats them.
The same rules apply every time:

* **Order three of each chip.** Chips are easy to damage while learning (wrong supply, backwards in the breadboard), and a spare saves waiting a month.
* **Choose the through-hole package** (named SPDIP, PDIP or DIP in the part number's suffix). Surface-mount packages cannot be used on a breadboard.
* **Use the exact part number** from the month's page where possible, but see below for safe substitutions if a variant is out of stock.
* **Check Microchip's current sample rules** (limits per part, per order and per account, and which countries and email addresses qualify) before you order. They change over time.
* **If a chip is out of stock or your order is declined,** report it, so the page can be corrected for everyone.

Order the chips for a month **a few weeks before you need them**, since delivery times vary.

#### Understanding Microchip part suffixes and substitutions
Microchip part numbers follow a standard format: `FAMILY/DEVICE - TEMPERATURE / PACKAGE` (for example, `PIC18F47K42-I/SP` or `MCP23017-E/SP`). If your preferred variant is out of stock when ordering free samples, you can safely substitute using these rules:

* **Temperature grade (`I` vs `E`):** 
  * **`I` (Industrial):** −40°C to +85°C.
  * **`E` (Extended):** −40°C to +125°C.
  * **Substitution:** **`I` and `E` are completely interchangeable** for bench and hobbyist work. An `E` rated chip works identically to an `I` rated chip at room temperature; it simply has a wider certified thermal operating window.
* **Package type (`SP`, `P`, `PU`):** 
  * **`SP` (Skinny PDIP, 0.3" width)** and **`P` / `PU` (Standard PDIP, 0.3" or 0.6" width)** are both **through-hole DIP packages** and will plug directly into breadboards (check pin count and width).
  * **`SO` / `SS` / `ML` / `ST`:** Surface-mount packages (SOIC, SSOP, QFN). **Never substitute** these unless you have a breakout adapter.

## 3. Buying the small parts

* **Resistors, LEDs, capacitors, switches, wire:** assortment kits from a marketplace are fine, and cost less than buying each value separately.
* **If you prefer to buy exactly what you need:** a general electronics distributor works, but postage often costs more than the parts. The assortments are better value.
* **Chips:** the free samples come from Microchip itself. **Avoid buying microcontrollers from marketplace sellers** (counterfeit and remarked chips exist).

## 4. What each month needs

* [Purchasing plan](purchasing-plan.md): the global guide to what to order each month and what to buy ahead in bulk.
* [Parts catalogue](parts-catalogue.md): the specification of every part, with links.
* Each month's `README.md` lists the parts that month uses, with the exact quantities.

Next: [AVR software and programmer setup](03-avr-setup.md)
