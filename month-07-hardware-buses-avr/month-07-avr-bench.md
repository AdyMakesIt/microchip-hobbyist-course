# Bench validation sheet: Month 7 (ATmega328P/MCP23008/MCP23S17)

**Tools:** VS Code + PlatformIO, USBasp or Uno R3, multimeter

Date: ____________   Photo of the breadboard taken: [ ]

Work through the builds **in order**. Tick what happened, and write down any message you saw (compiler, programmer, avrdude) exactly as it appeared.

## Month 7 (ATmega328P/MCP23008/MCP23S17) · AVR Build 1 – TWI hello (the MCP23008)

Page: `month-07-avr-build-1-twi-hello.md`

**Before power (meter checks):**

- [ ] No short between the **+5 V** rail and the **GND** rail.
- [ ] ATmega328P pins **7** and **20** beep to +5 V; pins **8** and **22** beep to GND.
- [ ] MCP23008 pin **18** beeps to +5 V; pin **9** beeps to GND.
- [ ] With the power off, SDA (pin 27) to +5 V reads about **4.7 kΩ**, and SCL (pin 28) to +5 V reads about **4.7 kΩ**. If either reads 0 Ω, the bus is shorted to the supply.
- [ ] The expander's RESET pin **6** to +5 V reads about **10 kΩ** (R4).
- [ ] Pin **6** of the expander must **not** beep to GND.

**Programming:**

- [ ] Built with no errors
- [ ] Programmed
- [ ] Program runs

**Pass checks:**

- [ ] The LED on D1 is on for half a second, off for half a second, repeating.
- [ ] Ten blinks take about ten seconds on a stopwatch.
- [ ] Unplugging and re-plugging the power starts the slow blink again.
- [ ] If you unplug the SDA wire, the LED switches to the fast blink (the read-back fails).

| Result                               | Notes / exact messages |
| ------------------------------------ | ---------------------- |
| [ ] passed   [ ] partly   [ ] failed |                        |

## Month 7 (ATmega328P/MCP23008/MCP23S17) · AVR Build 2 – SPI hello (the MCP23S17)

Page: `month-07-avr-build-2-spi-hello.md`

**Before power (meter checks):**

- [ ] No short between the **+5 V** rail and the **GND** rail.
- [ ] MCP23S17 pin **9** beeps to +5 V; pin **10** beeps to GND.
- [ ] Pins **15**, **16** and **17** each beep to GND.
- [ ] Pin **18** to +5 V reads about **10 kΩ** (R5), and pin **18** does **not** beep to GND.
- [ ] AVR pin **16** (CS) to MCP23S17 pin **11**: continuity, and **no** connection to +5 V or GND.
- [ ] The four bus wires do not touch each other: check SCK, MOSI, MISO and CS pairwise with the meter on continuity – every pair must be open.

**Programming:**

- [ ] Built with no errors
- [ ] Programmed
- [ ] Program runs

**Pass checks:**

- [ ] D9 is on for half a second, off for half a second, repeating.
- [ ] D1 (Build 1) is **still** blinking slowly at the same time – the two buses do not interfere.
- [ ] Ten blinks of D9 take about ten seconds on a stopwatch.
- [ ] Pulling the **CS** wire out usually freezes D9 at whatever it was doing; pushing it back starts the blink again.
- [ ] Pulling **MISO** out makes D9 blink fast (the read-back returns something other than 0x00).

| Result                               | Notes / exact messages |
| ------------------------------------ | ---------------------- |
| [ ] passed   [ ] partly   [ ] failed |                        |

## Month 7 (ATmega328P/MCP23008/MCP23S17) · AVR Build 3 – Both buses: 16 LEDs

Page: `month-07-avr-build-3-sixteen-leds.md`

**Before power (meter checks):**

- [ ] No short between the **+5 V** rail and the **GND** rail.
- [ ] Each LED: with the meter on diode test, the **anode** (long leg, at the resistor) to the **cathode** (at the GND rail) lights the LED one way and reads open the other.
- [ ] Each chip pin GP0–GP7 and GPA0–GPA7 beeps to one end of its own resistor, and **only** that one.
- [ ] No resistor end beeps to the +5 V rail – the LEDs are switched on the **low** side of the resistor, from the chip pin.
- [ ] Both expanders still read +5 V on VDD and 0 V on VSS, and both RESET pins are still high.

**Programming:**

- [ ] Built with no errors
- [ ] Programmed
- [ ] Program runs

**Pass checks:**

- [ ] The bar fills from D1 to D16, one LED every 120 ms, then empties in the same direction.
- [ ] All sixteen LEDs light at the top of the fill – none is dead, dim or backwards.
- [ ] The whole cycle takes about four seconds.
- [ ] Unplugging **SDA** or **SCL** stops the TWI half and leaves the SPI half running (or the fault pattern, if the read-back failed at start-up).
- [ ] Unplugging **CS** stops the SPI half and leaves the TWI half running.

| Result                               | Notes / exact messages |
| ------------------------------------ | ---------------------- |
| [ ] passed   [ ] partly   [ ] failed |                        |

## Assumptions to confirm this month

These were written from datasheets and published examples, not from a real build. Tick each when you have confirmed it, or note what differs.

|  #  | Assumption                                                                                                                                                                                                                                              | Confirmed? |
| :-: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------: |
|  2  | Pin numbers for the PIC18F47K42 (40-pin PDIP), MCP23017, MCP3008, 24LC512, 25LC1024, 23LC1024, ATmega328P and PIC24FJ64GA002 (28-pin SPDIP) were taken from recalled datasheet tables; the PIC16F18857 pins are bench-proven for RC0 and the power pins |    [ ]     |
|  6  | The AVR track: the chip's factory fuses give 1 MHz; `-B10` is slow enough for a factory-fresh chip with your USBasp; the USBasp header numbering matches your board; an Uno works as programmer without the reset capacitor                             |    [ ]     |
| 20  | Month 7: the MCP23008 and MCP23S17 pin tables, TWI address 0x20 and SPI opcode 0x40/0x41 with A2:A0 at 0, the ATmega328P TWI pins PC4/PC5 and SPI pins PB2..PB5, and `TWBR = 0` giving about 62.5 kHz at 1 MHz                                          |    [ ]     |

## Summary

Overall: [ ] all builds passed   [ ] some failed.   Biggest problem: ______________________________
