# Month 7 (ATmega328P/MCP23008/MCP23S17) · AVR Build 2 – SPI hello (the MCP23S17)

[← Build 1](month-07-avr-build-1-twi-hello.md) · [Next: Build 3 →](month-07-avr-build-3-sixteen-leds.md)

**Goal:** light a second LED from a second expander, this time over **SPI**. The ATmega328P talks to an **MCP23S17** (a 16-bit expander) on four wires, and the expander's pin GPA0 drives the LED.

**Status:** logic tested in simulation · compile and bench test pending

**Before you start:** Build 1 must pass. Power OFF. **Leave Build 1's parts where they are** – this build adds to the same board, it does not replace anything.

## 1. What you are adding

![Schematic for AVR build 2](images/month-07-avr-build-2-schematic.svg)

SPI needs four wires, and every one of them has a job:

| Wire     | AVR pin      | Chip pin | What it carries                                |
| -------- | ------------ | -------- | ---------------------------------------------- |
| **SCK**  | PB5 (pin 19) | 12       | the clock, made by the AVR                     |
| **MOSI** | PB3 (pin 17) | 13 (SI)  | data **from** the AVR **to** the expander      |
| **MISO** | PB4 (pin 18) | 14 (SO)  | data **from** the expander **back to** the AVR |
| **CS**   | PB2 (pin 16) | 11       | chip select: low means "I am talking to you"   |

SPI is a **shift register** at both ends: the AVR puts a byte in `SPDR`, the hardware clocks eight bits out on MOSI while eight bits come in on MISO, and then the `SPIF` flag goes up. One byte out, one byte in, always at the same time.

Because several chips can share SCK, MOSI and MISO, each one needs its own **CS**. The expander ignores the bus while CS is high. The program pulls CS low, sends its bytes, and puts CS back high.

The **MCP23S17** is the SPI cousin of Build 1's MCP23008: sixteen pins (port A and port B) instead of eight. Its first byte is not an address in the I2C sense, it is an **opcode**: `0100 A2 A1 A0 R/W`. With A2, A1 and A0 tied to GND and the write bit at 0 that is **0x40**; the read bit makes it **0x41**. Then comes the register number, then the data.

The registers we need are the same idea as before: **IODIRA** (0x00, 1 = input, 0 = output) and **GPIOA** (0x12, the pins).

## 2. Build it

![Breadboard layout for AVR build 2](images/month-07-avr-build-2-breadboard.svg)

<!-- placement:2 -->
| Step | Part               |    Pin(s)     | Where it goes                                                                                                                                                | Notes                                                                                  |
| ---: | ------------------ | :-----------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------- |
|    1 | U3 MCP23S17-E/SP   |       1       | Pin 1 in hole **39f**, notch to the **left** (towards the lower column numbers). Pins 1–14 run along row f (columns 39–52); pins 15–28 run back along row e. | Skinny (300 mil) chip: one row of pins each side of the centre channel (rows e and f). |
|    2 | jumper wire        | U1:16 / U3:11 | **20e** → **49f**                                                                                                                                            | signal CS (any colour)                                                                 |
|    3 | jumper wire        | U1:19 / U3:12 | **17e** → **50f**                                                                                                                                            | signal SCK (any colour)                                                                |
|    4 | jumper wire        | U1:17 / U3:13 | **19e** → **51f**                                                                                                                                            | signal MOSI (any colour)                                                               |
|    5 | jumper wire        | U1:18 / U3:14 | **18e** → **52f**                                                                                                                                            | signal MISO (any colour)                                                               |
|    6 | jumper wire        |     U3:9      | **47i** → bottom **red** rail (+), near column 47                                                                                                            | +5 V power (red)                                                                       |
|    7 | jumper wire        |     U3:10     | **48i** → bottom **blue** rail (−), near column 48                                                                                                           | ground (black)                                                                         |
|    8 | C4 100nF capacitor | U3:9 / U3:10  | **47g** and **48g**                                                                                                                                          | ceramic: either way round; keep the legs short                                         |
|    9 | jumper wire        |     U3:15     | **52e** → top **blue** rail (−), near column 52                                                                                                              | ground (black)                                                                         |
|   10 | jumper wire        |     U3:16     | **51e** → top **blue** rail (−), near column 51                                                                                                              | ground (black)                                                                         |
|   11 | jumper wire        |     U3:17     | **50e** → top **blue** rail (−), near column 50                                                                                                              | ground (black)                                                                         |
|   12 | R5 10 kΩ resistor  |     U3:18     | **49d** and top **red** rail (+), near column 49                                                                                                             | either way round                                                                       |
|   13 | jumper wire        |     U3:21     | **46e** → **53a**                                                                                                                                            | signal GPA0 (any colour)                                                               |
|   14 | R14 680 Ω resistor |       –       | **53d** and **53g**                                                                                                                                          | either way round                                                                       |
|   15 | D9 red LED         |       –       | **long leg** in **53h**, **short leg** in bottom **blue** rail (−), near column 53                                                                           | the long leg (+) goes towards the resistor                                             |
<!-- /placement -->

A few things to notice:

* The MCP23S17 sits at column 39, clear of the MCP23008's LEDs. Its pin 1 is at the **bottom-left** (hole **39f**).
* The four bus wires run along the bottom of the AVR: **20e** (CS), **17e** (SCK), **19e** (MOSI), **18e** (MISO). Read the pin numbers on the chip, not the row letters.
* **C4** is the MCP23S17's decoupling capacitor, and **R5** pulls its RESET pin (pin 18) high. Like the MCP23008, it does nothing while RESET is low.
* Address pins A0, A1, A2 (pins 15, 16, 17) go to GND, so the opcode address is 0.
* **D9** and **R14** are the new LED unit, on GPA0. The other seven units at columns 54–60 are placed now but stay dark until Build 3.

Connections, as a list:

<!-- connections:2 -->
| Starts at                  | Then goes through                                            |
| -------------------------- | ------------------------------------------------------------ |
| U1 pin **16** (PB2 (CS))   | net **CS**                                                   |
| U1 pin **19** (PB5 (SCK))  | net **SCK**                                                  |
| U1 pin **17** (PB3 (MOSI)) | net **MOSI**                                                 |
| U1 pin **18** (PB4 (MISO)) | net **MISO**                                                 |
| U3 pin **9** (VDD)         | **+5 V**                                                     |
| U3 pin **10** (VSS)        | **GND**                                                      |
| U3 pin **9** (VDD)         | C4 100nF → U3 pin **10** (VSS)                               |
| U3 pin **15** (A0)         | **GND**                                                      |
| U3 pin **16** (A1)         | **GND**                                                      |
| U3 pin **17** (A2)         | **GND**                                                      |
| U3 pin **18** (RESET)      | net **SPI_RESET**                                            |
| net **SPI_RESET**          | R5 10 kΩ → **+5 V**                                          |
| U3 pin **11** (CS)         | net **CS**                                                   |
| U3 pin **12** (SCK)        | net **SCK**                                                  |
| U3 pin **13** (SI)         | net **MOSI**                                                 |
| U3 pin **14** (SO)         | net **MISO**                                                 |
| U3 pin **21** (GPA0)       | R14 680 Ω → D9 LED (long leg towards the resistor) → **GND** |
<!-- /connections -->

## 3. Check before you power it

1. No short between the **+5 V** rail and the **GND** rail.
2. MCP23S17 pin **9** beeps to +5 V; pin **10** beeps to GND.
3. Pins **15**, **16** and **17** each beep to GND.
4. Pin **18** to +5 V reads about **10 kΩ** (R5), and pin **18** does **not** beep to GND.
5. AVR pin **16** (CS) to MCP23S17 pin **11**: continuity, and **no** connection to +5 V or GND.
6. The four bus wires do not touch each other: check SCK, MOSI, MISO and CS pairwise with the meter on continuity – every pair must be open.

## 4. Program it

Replace `src/main.c` with this, then **Build** and **Upload**:

<!-- code:code/month-07-avr-build-2-spi-hello/main.c -->
```c
/*
 * Month 7 (ATmega328P) - Build 2: SPI hello (the MCP23S17)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Bus      : SPI. SCK = PB5 (pin 19), MOSI = PB3 (pin 17), MISO = PB4 (pin 18),
 *            CS = PB2 (pin 16)
 * Expander : MCP23S17 at hardware address 0 (A2, A1, A0 tied to GND); GPA0 drives D9
 *
 * What it does: the LED on GPA0 turns on and off once a second.  After setting
 * the expander's direction register the program reads it back; if the value is
 * wrong the LED blinks fast (ten times a second) so the fault is visible.
 *
 * The ATmega328P's SPI module shifts each byte out and in at the same time.
 * PB2 is the chip select: it must be low while we talk and high when we finish.
 */

#ifndef F_CPU
#define F_CPU 1000000UL
#endif

#include <avr/io.h>
#include <stdint.h>
#include <util/delay.h>

#define MCP23S17_WRITE 0x40 /* opcode 0100 A2 A1 A0 0, address 0 */
#define MCP23S17_READ 0x41  /* opcode 0100 A2 A1 A0 1, address 0 */

#define IODIRA 0x00 /* port A direction: 0 = output */
#define GPIOA 0x12  /* port A pins                 */

static void spi_init(void)
{
    DDRB |= (1 << PB2) | (1 << PB3) | (1 << PB5); /* CS, MOSI and SCK are outputs */
    PORTB |= (1 << PB2);                          /* CS idle high: nobody selected */
    SPCR = (1 << SPE) | (1 << MSTR) | (1 << SPR0); /* master, clock = 1 MHz / 16 */
}

static uint8_t spi_transfer(uint8_t byte)
{
    SPDR = byte;
    while ((SPSR & (1 << SPIF)) == 0)
        ;
    return SPDR; /* what came back while our byte went out */
}

static void mcp23s17_write(uint8_t reg, uint8_t value)
{
    PORTB &= (uint8_t)~(1 << PB2); /* CS low: select the expander */
    spi_transfer(MCP23S17_WRITE);
    spi_transfer(reg);
    spi_transfer(value);
    PORTB |= (1 << PB2); /* CS high: release it */
}

static uint8_t mcp23s17_read(uint8_t reg)
{
    uint8_t value;

    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(MCP23S17_READ);
    spi_transfer(reg);
    value = spi_transfer(0xFF); /* a dummy byte clocks the answer out */
    PORTB |= (1 << PB2);
    return value;
}

int main(void)
{
    uint8_t ok;

    spi_init();
    mcp23s17_write(IODIRA, 0x00); /* all eight port A pins are outputs */
    ok = (mcp23s17_read(IODIRA) == 0x00);

    while (1)
    {
        mcp23s17_write(GPIOA, 0x01); /* GPA0 high: D9 on  */
        _delay_ms(ok ? 500 : 100);
        mcp23s17_write(GPIOA, 0x00); /* GPA0 low:  D9 off */
        _delay_ms(ok ? 500 : 100);
    }
}
```
<!-- /code -->

How it works:

* `DDRB` makes CS, MOSI and SCK **outputs**. MISO stays an input – the expander drives it.
* `PORTB |= (1 << PB2)` puts CS **high before** the SPI module is switched on, so the bus starts idle instead of selecting a chip.
* `SPCR = (1 << SPE) | (1 << MSTR) | (1 << SPR0)` turns SPI on, makes the AVR the **master**, and divides the 1 MHz clock by 16, giving **62.5 kHz**. Slow is good while you are learning.
* `spi_transfer()` writes a byte to `SPDR` and waits for `SPIF`, then reads `SPDR`. The value it returns is what arrived on MISO during those eight clocks.
* `mcp23s17_write()` sends three bytes inside one CS-low period: opcode, register, value.
* `mcp23s17_read()` sends the read opcode and the register, then sends one **dummy** byte (0xFF) to make the clocks that shift the answer out. The dummy's value does not matter; the returned byte does.
* As in Build 1, the program writes `IODIRA = 0x00` and **reads it back**. If the read fails, the LED blinks fast.

## 5. Pass check

* [ ] D9 is on for half a second, off for half a second, repeating.
* [ ] D1 (Build 1) is **still** blinking slowly at the same time – the two buses do not interfere.
* [ ] Ten blinks of D9 take about ten seconds on a stopwatch.
* [ ] Pulling the **CS** wire out usually freezes D9 at whatever it was doing; pushing it back starts the blink again.
* [ ] Pulling **MISO** out makes D9 blink fast (the read-back returns something other than 0x00).

## 6. If it does not work

| What you see                        | Most likely cause                    | What to do                                                                  |
| ----------------------------------- | ------------------------------------ | --------------------------------------------------------------------------- |
| D9 never lights, D1 still fine      | expander unpowered, or RESET low     | meter: pin 9 to +5 V, pin 10 to GND, pin 18 to +5 V                         |
| D9 blinks fast                      | the read-back failed                 | check MISO (pin 18 ↔ **18e** ↔ **52f**) and CS (pin 16 ↔ **20e** ↔ **49f**) |
| Both LEDs behave strangely          | SCK and MOSI swapped                 | SCK is pin 19 → **50f**; MOSI is pin 17 → **51f**                           |
| D9 stays on whatever the code does  | CS never goes low, or is tied to GND | CS must be **PB2**, pin 16, and the code must drive it                      |
| Nothing works after adding the chip | the SPI wires short to each other    | re-check the four wires pairwise with the meter                             |

## 7. Try this

* Send two bytes of data in one CS-low period (the expander's address pointer increments by itself). Writing GPIOA then GPIOB sets both ports with one transaction.
* Read **GPIOA** while GPA0 is an input and touch GPA0 to +5 V or GND – the top bit of the byte you read follows your finger.
* Change `SPR0` to `SPR1` in `SPCR` and see whether the LED still blinks. The expander is happy up to 10 MHz; the limit is the wire length on a breadboard.

<details>
<summary>Answer: both ports in one CS-low period</summary>

A helper writes port A and port B in a *single* CS-low period: the address pointer counts up by itself, so after the command byte and the address of `GPIOA` (0x12) the second data byte lands in `GPIOB` (0x13). Both LEDs therefore change together in one transaction.

<!-- code:code/month-07-avr-build-2-spi-hello/try-this-1/main.c -->

</details>

[← Build 1](month-07-avr-build-1-twi-hello.md) · [Next: Build 3 →](month-07-avr-build-3-sixteen-leds.md)
