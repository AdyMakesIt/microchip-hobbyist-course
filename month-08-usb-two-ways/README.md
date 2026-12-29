# Month 8 (PIC16F1455/PIC16F1454/PIC18F47K42) · USB two ways

**Time:** three or four evenings  **Chips:** PIC16F1455-I/P (USB-serial bridge) and PIC16F1454-I/P (native USB device), both free samples, plus the PIC18F47K42 from Month 2  **Supply:** **5 V**
**Everything for this month is in this folder:** pages, pictures and code.

Up to now your microcontrollers have talked to your PC through an off-board USB-serial cable (MCP2221A or similar). This month you build the **USB serial interface yourself**, and then write a program that speaks **native USB**.

* **Build 1** uses a **PIC16F1455** as a USB-to-UART bridge. The PC sees a standard COM port, and the chip echoes everything you type back to the terminal.
* **Build 2** plugs that bridge into the **PIC18F47K42** command chip from Month 2. Your PC keyboard now commands the workshop panel over USB and UART.
* **Build 3** replaces the bridge with a **PIC16F1454**: the same USB silicon, but this time running a native USB CDC stack on the chip itself.

## The three builds

Do them in order. Each ends with a **pass check**.

|  #  | Build                                                       | You add                                         | You prove                                             |
| :-: | ----------------------------------------------------------- | ----------------------------------------------- | ----------------------------------------------------- |
|  1  | [USB serial echo](month-08-usb-build-1-bridge.md)           | the PIC16F1455, USB-A breakout, one LED         | USB enumeration, polling tasks, and serial bridging   |
|  2  | [A PC command console](month-08-usb-build-2-console.md)     | the PIC18F47K42 command chip on UART            | two chips talking: PC terminal to 40-pin MCU          |
|  3  | [A native USB device](month-08-usb-build-3-native.md)       | the PIC16F1454 running native USB               | USB stack running directly on a small 8-bit PIC       |

**Status:** written from datasheets and published examples · bench test pending. If something does not work, that is useful information, so please report it.

## What you need

### Free samples (order these in month 8)

| Part                              | Order | Used for                        |
| ----------------------------------| ----: | ------------------------------- |
| **PIC16F1455-I/P** (14-pin PDIP)  |     3 | USB-to-UART bridge              |
| **PIC16F1454-I/P** (14-pin PDIP)  |     3 | Native USB device               |

You also need the **PIC18F47K42-I/P** from Month 2, an off-board USB-A breakout connector with four wires (VBUS, GND, D+, D−), and your PICkit 3 programming leads.

### Parts used (counted automatically from the circuit)

<!-- bom -->
| Part | Value | Qty used | Buy at least |
|---|---|---:|---:|
| Resistor | 10 kΩ | 3 | 4 |
| Resistor | 680 Ω | 4 | 5 |
| Ceramic capacitor | 100nF | 6 | 8 |
| Ceramic capacitor | 470nF | 2 | 3 |
| LED, 5 mm |  | 4 | 5 |
| Jumper wires, solid or male-to-male | assorted lengths | 35 | 42 |
| Female-to-male Dupont leads (PICkit 3 ICSP → breadboard) |  | 5 | 6 |
<!-- /bom -->

### Tools

**MPLAB X v6.20**, **XC8**, **MPLAB Code Configurator (MCC)**, **PICkit 3**, and a multimeter.

## Before you start: the 5 V rule and USB connections

1. Set **both** supply jumpers on the breadboard power module to **5 V**, and **measure the rails**: **4.9 V to 5.1 V**.
2. **USB requires 5 V.** The `-I/P` through-hole parts operate from 2.3 V to 5.5 V, so they run safely on the 5 V rail while powering their internal 3.3 V USB transceiver regulators (`VUSB3V3`).
3. **VUSB3V3 needs its 470 nF capacitor** (C2 and C6) between pin 14 and ground. Without it the internal USB transceiver fails to stabilise.
4. **Only one chip is wired to the PICkit header at a time.** Each build moves the three programming leads (`MCLR`, `PGD`, `PGC`) to whichever chip is being programmed.

## Ready-made projects and hardware files

* **Working projects:** [`projects/`](projects/README.md) holds complete MPLAB X projects and structure notes.
* **Hardware files:** [`hardware/`](hardware/README.md) holds the KiCad schematic location, parts list, and connection list.

## Folder contents

```text
month-08-usb-two-ways/
  README.md                             this page
  month-08-usb-build-1-bridge.md ...    month-08-usb-build-3-native.md
  month-08-usb-bench.md                 printable validation sheet
  images/                               schematic + breadboard picture for every build
  projects/                             MPLAB X projects guide
  hardware/                             KiCad files, BOM and connection list
  code/
    month-08-usb-build-1-bridge/main.c
    month-08-usb-build-2-console/main.c
    month-08-usb-build-3-native/main.c
```
