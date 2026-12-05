# Month 7 (ATmega328P/MCP23008/MCP23S17) · AVR Build 1 – TWI hello (the MCP23008)

[← Month 7](README.md) · [Next: Build 2 →](month-07-avr-build-2-spi-hello.md)

**Goal:** make one LED light from a chip that is not the microcontroller. The ATmega328P talks to an **MCP23008** port expander over **TWI** (Microchip's name for I2C), and the expander's pin GP0 drives the LED.

**Status:** logic tested in simulation · compile and bench test pending

**Before you start:** the ATmega328P from Month 1, programmed through its ISP header. Power OFF. This month uses a **new layout**, so take the Month 1 board apart first (or use a second breadboard).

## 1. What you are adding

![Schematic for AVR build 1](images/month-07-avr-build-1-schematic.svg)

The ATmega328P has a **TWI module** built in. Two wires carry everything:

* **SDA** (serial data) on **PC4**, chip pin 27,
* **SCL** (serial clock) on **PC5**, chip pin 28.

Both wires are **open-drain**: a chip can pull a line low, but it cannot drive it high. Two **4.7 kΩ pull-up resistors** (R2 and R3) do the pulling high. Without them the bus stays low and nothing works.

The **MCP23008** is an 8-bit port expander. It has eight pins, GP0 to GP7, which your program can read or write over the two-wire bus. Its address is **0x20** when A2, A1 and A0 are tied to GND. The register we need first is **IODIR** (address 0x00): a 1 makes a pin an input, a 0 makes it an output. **GPIO** (address 0x09) is the pins themselves.

Why bother? The ATmega328P has plenty of pins, but the same idea lets you add eight, sixteen or a hundred inputs and outputs while using only two wires. Build 3 uses two expanders at once.

## 2. Build it

![Breadboard layout for AVR build 1](images/month-07-avr-build-1-breadboard.svg)

<!-- placement:1 -->
| Step | Part                                |    Pin(s)     | Where it goes                                                                                                                                               | Notes                                                                                                 |
| ---: | ----------------------------------- | :-----------: | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
|    1 | U1 ATmega328P-PU                    |       1       | Pin 1 in hole **8f**, notch to the **left** (towards the lower column numbers). Pins 1–14 run along row f (columns 8–21); pins 15–28 run back along row e.  | Skinny (300 mil) chip: one row of pins each side of the centre channel (rows e and f).                |
|    2 | U2 MCP23008-E/SP                    |       1       | Pin 1 in hole **22f**, notch to the **left** (towards the lower column numbers). Pins 1–9 run along row f (columns 22–30); pins 10–18 run back along row e. | Skinny (300 mil) chip: one row of pins each side of the centre channel (rows e and f).                |
|    3 | MB102 breadboard power supply (5 V) |       -       | plugged into the left end of the power rails at column 1 (`TP1`, `TN1`, `BN1`, `BP1`)                                                                       | set the yellow jumpers to **5 V**; check the rail voltage with your multimeter before inserting chips |
|    4 | jumper wire                         |     U1:7      | **14h** → bottom **red** rail (+), near column 14                                                                                                           | +5 V power (red)                                                                                      |
|    5 | jumper wire                         |     U1:8      | **15h** → bottom **blue** rail (−), near column 15                                                                                                          | ground (black)                                                                                        |
|    6 | C1 100nF capacitor                  |  U1:7 / U1:8  | **14g** and **15g**                                                                                                                                         | ceramic: either way round; keep the legs short                                                        |
|    7 | jumper wire                         |     U1:20     | **16c** → top **red** rail (+), near column 16                                                                                                              | +5 V power (red)                                                                                      |
|    8 | jumper wire                         |     U1:22     | **14c** → top **blue** rail (−), near column 14                                                                                                             | ground (black)                                                                                        |
|    9 | C2 100nF capacitor                  | U1:20 / U1:22 | **16d** and **14d**                                                                                                                                         | ceramic: either way round; keep the legs short                                                        |
|   10 | R1 10 kΩ resistor                   |     U1:1      | **8i** and bottom **red** rail (+), near column 8                                                                                                           | either way round                                                                                      |
|   11 | ISP programmer lead: RESET          |     U1:1      | from ISP programmer **RESET** to **8h**                                                                                                                     | female-to-male Dupont lead                                                                            |
|   12 | ISP programmer lead: MISO           |     U1:18     | from ISP programmer **MISO** to **18c**                                                                                                                     | female-to-male Dupont lead                                                                            |
|   13 | ISP programmer lead: SCK            |     U1:19     | from ISP programmer **SCK** to **17c**                                                                                                                      | female-to-male Dupont lead                                                                            |
|   14 | ISP programmer lead: MOSI           |     U1:17     | from ISP programmer **MOSI** to **19c**                                                                                                                     | female-to-male Dupont lead                                                                            |
|   15 | ISP programmer lead: GND            |       –       | from ISP programmer **GND** to top **blue** rail (−), near column 6                                                                                         | female-to-male Dupont lead                                                                            |
|   16 | jumper wire                         |     U1:27     | **9e** → **5a**                                                                                                                                             | signal SDA (any colour)                                                                               |
|   17 | jumper wire                         |     U1:28     | **8e** → **6a**                                                                                                                                             | signal SCL (any colour)                                                                               |
|   18 | R2 4.7 kΩ resistor                  |       –       | **5d** and top **red** rail (+), near column 5                                                                                                              | either way round                                                                                      |
|   19 | R3 4.7 kΩ resistor                  |       –       | **6d** and top **red** rail (+), near column 6                                                                                                              | either way round                                                                                      |
|   20 | jumper wire                         | U1:27 / U2:2  | **9e** → **23f**                                                                                                                                            | signal SDA (any colour)                                                                               |
|   21 | jumper wire                         | U1:28 / U2:1  | **8e** → **22f**                                                                                                                                            | signal SCL (any colour)                                                                               |
|   22 | jumper wire                         |     U2:18     | **22d** → top **red** rail (+), near column 22                                                                                                              | +5 V power (red)                                                                                      |
|   23 | jumper wire                         |     U2:9      | **30i** → bottom **blue** rail (−), near column 30                                                                                                          | ground (black)                                                                                        |
|   24 | C3 100nF capacitor                  |     U2:18     | **22c** and top **blue** rail (−), near column 22                                                                                                           | ceramic: either way round; keep the legs short                                                        |
|   25 | jumper wire                         |     U2:3      | **24i** → bottom **blue** rail (−), near column 24                                                                                                          | ground (black)                                                                                        |
|   26 | jumper wire                         |     U2:4      | **25i** → bottom **blue** rail (−), near column 25                                                                                                          | ground (black)                                                                                        |
|   27 | jumper wire                         |     U2:5      | **26i** → bottom **blue** rail (−), near column 26                                                                                                          | ground (black)                                                                                        |
|   28 | R4 10 kΩ resistor                   |     U2:6      | **27i** and bottom **red** rail (+), near column 27                                                                                                         | either way round                                                                                      |
|   29 | jumper wire                         |     U2:10     | **30e** → **31a**                                                                                                                                           | signal GP0 (any colour)                                                                               |
|   30 | R6 680 Ω resistor                   |       –       | **31d** and **31g**                                                                                                                                         | either way round                                                                                      |
|   31 | D1 red LED                          |       –       | **long leg** in **31h**, **short leg** in bottom **blue** rail (−), near column 31                                                                          | the long leg (+) goes towards the resistor                                                            |
<!-- /placement -->

A few things to notice:

* The ATmega328P sits at column 8, exactly as in Month 1.
* The MCP23008 sits at column 22. Its pin 1 is at the **bottom-left** of the chip (hole **22f**), and the notch is to the left.
* The two 4.7 kΩ pull-ups (R2 and R3) live in the free columns 5 and 6. They pull **SDA** and **SCL** up to the top red (+5 V) rail.
* **C3** is the expander's decoupling capacitor: 100 nF between VDD (pin 18) and GND, as close to the chip as the board allows.
* **R4** pulls the expander's RESET pin (pin 6) high. The MCP23008 is held in reset while that pin is low.

Connections, as a list:

<!-- connections:1 -->
| Starts at                  | Then goes through                                           |
| -------------------------- | ----------------------------------------------------------- |
| U1 pin **7** (VCC)         | **+5 V**                                                    |
| U1 pin **20** (AVCC)       | **+5 V**                                                    |
| U1 pin **8** (GND)         | **GND**                                                     |
| U1 pin **22** (GND)        | **GND**                                                     |
| U1 pin **7** (VCC)         | C1 100nF → U1 pin **8** (GND)                               |
| U1 pin **20** (AVCC)       | C2 100nF → U1 pin **22** (GND)                              |
| U1 pin **1** (RESET)       | net **RESET**                                               |
| net **RESET**              | R1 10 kΩ → **+5 V**                                         |
| J1 pin **1** (MISO)        | net **MISO**                                                |
| U1 pin **18** (PB4 (MISO)) | net **MISO**                                                |
| J1 pin **2** (SCK)         | net **SCK**                                                 |
| U1 pin **19** (PB5 (SCK))  | net **SCK**                                                 |
| J1 pin **3** (MOSI)        | net **MOSI**                                                |
| U1 pin **17** (PB3 (MOSI)) | net **MOSI**                                                |
| J1 pin **4** (RESET)       | net **RESET**                                               |
| J1 pin **5** (GND)         | **GND**                                                     |
| U1 pin **27** (PC4 (SDA))  | net **SDA**                                                 |
| U1 pin **28** (PC5 (SCL))  | net **SCL**                                                 |
| net **SDA**                | R2 4.7 kΩ → **+5 V**                                        |
| net **SCL**                | R3 4.7 kΩ → **+5 V**                                        |
| U2 pin **18** (VDD)        | **+5 V**                                                    |
| U2 pin **9** (VSS)         | **GND**                                                     |
| U2 pin **18** (VDD)        | C3 100nF → U2 pin **9** (VSS)                               |
| U2 pin **3** (A2)          | **GND**                                                     |
| U2 pin **4** (A1)          | **GND**                                                     |
| U2 pin **5** (A0)          | **GND**                                                     |
| U2 pin **6** (RESET)       | net **I2C_RESET**                                           |
| net **I2C_RESET**          | R4 10 kΩ → **+5 V**                                         |
| U2 pin **1** (SCL)         | net **SCL**                                                 |
| U2 pin **2** (SDA)         | net **SDA**                                                 |
| U2 pin **10** (GP0)        | R6 680 Ω → D1 LED (long leg towards the resistor) → **GND** |
<!-- /connections -->

## 3. Check before you power it

1. No short between the **+5 V** rail and the **GND** rail.
2. ATmega328P pins **7** and **20** beep to +5 V; pins **8** and **22** beep to GND.
3. MCP23008 pin **18** beeps to +5 V; pin **9** beeps to GND.
4. With the power off, SDA (pin 27) to +5 V reads about **4.7 kΩ**, and SCL (pin 28) to +5 V reads about **4.7 kΩ**. If either reads 0 Ω, the bus is shorted to the supply.
5. The expander's RESET pin **6** to +5 V reads about **10 kΩ** (R4).
6. Pin **6** of the expander must **not** beep to GND.

## 4. Program it

Replace `src/main.c` with this, then **Build** and **Upload**:

<!-- code:code/month-07-avr-build-1-twi-hello/main.c -->
```c
/*
 * Month 7 (ATmega328P) - Build 1: TWI hello (the MCP23008)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Bus      : TWI (I2C). SDA = PC4 (pin 27), SCL = PC5 (pin 28), 4.7k pull-ups to +5 V
 * Expander : MCP23008 at address 0x20 (A2, A1, A0 tied to GND); GP0 drives D1
 *
 * What it does: the LED on GP0 turns on and off once a second.  After setting
 * the expander's direction register the program reads it back; if the value is
 * wrong the LED blinks fast (ten times a second) so the fault is visible.
 *
 * The ATmega328P's TWI module does the bit timing for us.  We only tell it
 * what to put on the bus and wait for the TWINT flag after each step.
 */

#ifndef F_CPU
#define F_CPU 1000000UL
#endif

#include <avr/io.h>
#include <stdint.h>
#include <util/delay.h>

#define MCP23008_WRITE 0x40 /* 0x20 address, write bit = 0 */
#define MCP23008_READ 0x41  /* 0x20 address, read bit = 1  */

#define IODIR 0x00 /* direction register: 0 = output */
#define GPIO 0x09  /* the eight pins             */

static void twi_start(void)
{
    TWCR = (1 << TWINT) | (1 << TWSTA) | (1 << TWEN);
    while ((TWCR & (1 << TWINT)) == 0)
        ;
}

static void twi_stop(void)
{
    TWCR = (1 << TWINT) | (1 << TWSTO) | (1 << TWEN);
    while ((TWCR & (1 << TWSTO)) != 0)
        ;
}

static void twi_write(uint8_t byte)
{
    TWDR = byte;
    TWCR = (1 << TWINT) | (1 << TWEN);
    while ((TWCR & (1 << TWINT)) == 0)
        ;
}

static uint8_t twi_read_nack(void)
{
    TWCR = (1 << TWINT) | (1 << TWEN); /* no TWEA: NACK the last byte */
    while ((TWCR & (1 << TWINT)) == 0)
        ;
    return TWDR;
}

static void mcp23008_write(uint8_t reg, uint8_t value)
{
    twi_start();
    twi_write(MCP23008_WRITE);
    twi_write(reg);
    twi_write(value);
    twi_stop();
}

static uint8_t mcp23008_read(uint8_t reg)
{
    uint8_t value;

    twi_start();
    twi_write(MCP23008_WRITE);
    twi_write(reg);

    twi_start(); /* repeated START: turn the bus round without letting go */
    twi_write(MCP23008_READ);
    value = twi_read_nack();
    twi_stop();
    return value;
}

int main(void)
{
    uint8_t ok;

    TWBR = 0; /* SCL = 1 MHz / 16 = 62.5 kHz (standard mode is up to 100 kHz) */
    TWSR = 0; /* prescaler 1 */

    mcp23008_write(IODIR, 0x00); /* all eight GP pins are outputs */
    ok = (mcp23008_read(IODIR) == 0x00);

    while (1)
    {
        mcp23008_write(GPIO, 0x01); /* GP0 high: D1 on  */
        _delay_ms(ok ? 500 : 100);
        mcp23008_write(GPIO, 0x00); /* GP0 low:  D1 off */
        _delay_ms(ok ? 500 : 100);
    }
}
```
<!-- /code -->

How it works:

* `TWBR = 0; TWSR = 0;` set the TWI clock. At 1 MHz, the formula gives **62.5 kHz**, comfortably inside the 100 kHz standard-mode limit. A slower bus is easier to debug.
* `TWCR` is the control register. `TWSTA` asks for a **START**; `TWSTO` asks for a **STOP**; `TWEN` switches the module on; `TWINT` is the flag that says "this step finished".
* The program writes a byte to `TWDR` and then waits for `TWINT`. The status in `TWSR` tells you what happened (0x08 = START sent, 0x18 = address acknowledged, 0x28 = data acknowledged, and so on).
* `mcp23008_write()` sends three bytes: the address with the write bit (**0x40**), the register number, and the value.
* `mcp23008_read()` sends the address and register, then a **repeated START**, then the address with the read bit (**0x41**). A repeated START turns the bus round without letting another master in.
* The program writes `IODIR = 0x00` (all outputs), then **reads it back**. If the value is not 0x00, the expander is not answering, and the LED blinks fast instead of slowly.

## 5. Pass check

* [ ] The LED on D1 is on for half a second, off for half a second, repeating.
* [ ] Ten blinks take about ten seconds on a stopwatch.
* [ ] Unplugging and re-plugging the power starts the slow blink again.
* [ ] If you unplug the SDA wire, the LED switches to the fast blink (the read-back fails).

## 6. If it does not work

| What you see                   | Most likely cause                       | What to do                                                                            |
| ------------------------------ | --------------------------------------- | ------------------------------------------------------------------------------------- |
| LED never lights               | expander not powered, or RESET held low | meter: pin 18 to +5 V, pin 9 to GND, pin 6 to +5 V                                    |
| LED blinks fast                | the read-back failed                    | check SDA (pin 27 ↔ **9e** ↔ **23f**) and SCL (pin 28 ↔ **8e** ↔ **22f**)             |
| LED is always on or always off | GP0 not an output                       | check the code writes `IODIR = 0x00` before `GPIO`                                    |
| Nothing on the bus at all      | pull-ups missing                        | R2 and R3 must be **4.7 kΩ**, not 10 kΩ, and go to +5 V                               |
| AVR will not program           | ISP leads moved                         | the five leads are RESET **8h**, MISO **18c**, SCK **17c**, MOSI **19c**, GND **TN6** |

## 7. Try this

* Change the address pins: tie A0 to +5 V and change the code's address bytes from **0x40/0x41** to **0x42/0x43**. The expander stops answering until you do both. This is how you put several MCP23008s on one bus.
* Make the LED follow a pattern (two short blinks, a pause) by writing GPIO several times in a row.
* Read the GPIO register while GP0 is an **input** and touch GP0 to +5 V or GND. The byte you read tells you which pins are high.

[← Month 7](README.md) · [Next: Build 2 →](month-07-avr-build-2-spi-hello.md)
