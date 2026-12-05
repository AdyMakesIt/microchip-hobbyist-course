# Bench validation sheet: Month 6 (PIC24FJ64GA002/25LC1024/23LC1024)

**Tools:** MPLAB X v6.20, XC16, PICkit 3, multimeter

Date: ____________   Photo of the breadboard taken: [ ]

Work through the builds **in order**. Tick what happened, and write down any message you saw (compiler, programmer, avrdude) exactly as it appeared.

## Month 6 (PIC24FJ64GA002/25LC1024/23LC1024) · Build 1 – Hello, SPI

Page: `month-06-build-1-hello-spi.md`

**Before power (meter checks):**

- [ ] 3.3 V rail to GND rail: no short.
- [ ] PIC24: pins **13** and **28** to 3.3 V; pins **8, 19** and **27** to GND; the **VCAP** capacitor between pin 20 and ground.
- [ ] 25LC1024: pin **8** (VCC), pin **7** (HOLD) and pin **3** (WP) all to 3.3 V; pin **4** to GND.
- [ ] The three SPI wires: PIC pin 14 to EEPROM pin 6 (SCK), PIC pin 15 to EEPROM pin 5 (SI), PIC pin 16 to EEPROM pin 2 (SO). **Chip select:** PIC pin 11 to EEPROM pin 1.
- [ ] Power on: PIC pin 13 to pin 8 reads **3.2–3.4 V**, and so does EEPROM pin 8 to pin 4.

**Programming:**

- [ ] Built with no errors
- [ ] Programmed
- [ ] Program runs

**Pass checks:**

- [ ] **LED 1** (the second LED in the row) lights for one second, then all eight LEDs are off for one second, and so on. The lit pattern is `0x02` = WEL set: "write enabled".
- [ ] The heartbeat LED (RA0) changes state every second.

| Result                               | Notes / exact messages |
| ------------------------------------ | ---------------------- |
| [ ] passed   [ ] partly   [ ] failed |                        |

## Month 6 (PIC24FJ64GA002/25LC1024/23LC1024) · Build 2 – The SRAM

Page: `month-06-build-2-sram.md`

**Before power (meter checks):**

- [ ] 3.3 V rail to GND rail: no short.
- [ ] 23LC1024: pins **8, 7** and **3** to 3.3 V; pin **4** to GND.
- [ ] Its SCK (pin 6), SI (pin 5) and SO (pin 2) are on the **same wires** as the EEPROM's pins 6, 5 and 2. Its **CS (pin 1)** goes to **PIC pin 7**, and **not** to pin 11.
- [ ] Power on: SRAM pin 8 to pin 4 reads about **3.3 V**.

**Programming:**

- [ ] Built with no errors
- [ ] Programmed
- [ ] Program runs

**Pass checks:**

- [ ] The eight LEDs **count up in binary**, ten steps a second, from 0 to 255 and then round again. Every number is fetched from the SRAM.
- [ ] The heartbeat LED blinks.

| Result                               | Notes / exact messages |
| ------------------------------------ | ---------------------- |
| [ ] passed   [ ] partly   [ ] failed |                        |

## Month 6 (PIC24FJ64GA002/25LC1024/23LC1024) · Build 3 – Fast and slow memory

Page: `month-06-build-3-fast-and-slow.md`

**Before power (meter checks):**

- [ ] 3.3 V to GND: no short.
- [ ] Pin 3 to ground does **not** beep until you press the button, then it does.
- [ ] Pin 3 to the 3.3 V rail reads about **10 kΩ**.

**Programming:**

- [ ] Built with no errors
- [ ] Programmed
- [ ] Program runs

**Pass checks:**

- [ ] Start-up takes about a second, and then the LEDs show a **binary number**: the SRAM's time in tenths of a millisecond. **Expect about 26** (`0001 1010`), the heartbeat blinking slowly.
- [ ] **Press the button.** The LEDs change to the EEPROM's time and the heartbeat blinks fast. **Expect about 76** (`0100 1100`).
- [ ] The EEPROM time is **between two and four times** the SRAM time.
- [ ] Press again: back to the SRAM time.

| Result                               | Notes / exact messages |
| ------------------------------------ | ---------------------- |
| [ ] passed   [ ] partly   [ ] failed |                        |

## Assumptions to confirm this month

These were written from datasheets and published examples, not from a real build. Tick each when you have confirmed it, or note what differs.

|  #  | Assumption                                                                                                                                                                                                                                              | Confirmed? |
| :-: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------: |
|  1  | The **PICkit 3 supports** the PIC18F47K42, PIC16F18446 and PIC24FJ64GA002 in MPLAB X v6.20                                                                                                                                                              |    [ ]     |
|  2  | Pin numbers for the PIC18F47K42 (40-pin PDIP), MCP23017, MCP3008, 24LC512, 25LC1024, 23LC1024, ATmega328P and PIC24FJ64GA002 (28-pin SPDIP) were taken from recalled datasheet tables; the PIC16F18857 pins are bench-proven for RC0 and the power pins |    [ ]     |
| 19  | Month 6: the 25LC1024 and 23LC1024 pin tables (HOLD and WP tied high, CS on PIC pins 11 and 7), the SPI pin-map entries for SCK1/SDO1/SDI1, the 23LC1024 needing its mode register set before use, and the EEPROM write cycle being under 6 ms          |    [ ]     |

## Summary

Overall: [ ] all builds passed   [ ] some failed.   Biggest problem: ______________________________
