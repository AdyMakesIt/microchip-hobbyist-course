# Month 7 (ATmega328P/MCP23008/MCP23S17) · AVR Build 3 – Both buses: 16 LEDs

[← Build 2](month-07-avr-build-2-spi-hello.md) · [Month 7](README.md)

**Goal:** use **both** expanders at once. Eight LEDs on the MCP23008 (TWI) and eight on the MCP23S17 (SPI) make a sixteen-LED bar graph that fills up one LED at a time and then empties again.

**Status:** logic tested in simulation · compile and bench test pending

**Before you start:** Build 2 must pass. Power OFF. This build changes **no wiring** – it adds the seven LED units that are already sitting on the board and replaces the program.

## 1. What you are adding

![Schematic for AVR build 3](images/month-07-avr-build-3-schematic.svg)

Seven more LED units: D2–D8 on the MCP23008's GP1–GP7, and D10–D16 on the MCP23S17's GPA1–GPA7. Each has its own **680 Ω** resistor (R7–R13 and R15–R21), so sixteen LEDs can be on at once without overloading either chip.

The two chips have **different addresses and different protocols**, but from the program's point of view they are just two places to write a byte:

| LEDs   | Chip            | Bus | Register     | Bits                   |
| ------ | --------------- | --- | ------------ | ---------------------- |
| D1–D8  | MCP23008 (0x20) | TWI | GPIO (0x09)  | GP0 = D1 … GP7 = D8    |
| D9–D16 | MCP23S17 (0)    | SPI | GPIOA (0x12) | GPA0 = D9 … GPA7 = D16 |

A sixteen-bit number holds the whole picture. The **low byte** goes to the MCP23008, the **high byte** to the MCP23S17. Shifting that number left by one and setting the bottom bit lights one more LED; shifting it left lights one fewer. That is the entire bar graph.

## 2. Build it

![Breadboard layout for AVR build 3](images/month-07-avr-build-3-breadboard.svg)

<!-- placement:3 -->
| Step | Part               | Pin(s) | Where it goes                                                                      | Notes                                      |
| ---: | ------------------ | :----: | ---------------------------------------------------------------------------------- | ------------------------------------------ |
|    1 | jumper wire        | U2:11  | **29e** → **32a**                                                                  | signal GP1 (any colour)                    |
|    2 | R7 680 Ω resistor  |   –    | **32d** and **32g**                                                                | either way round                           |
|    3 | D2 LED             |   –    | **long leg** in **32h**, **short leg** in bottom **blue** rail (−), near column 32 | the long leg (+) goes towards the resistor |
|    4 | jumper wire        | U2:12  | **28e** → **33a**                                                                  | signal GP2 (any colour)                    |
|    5 | R8 680 Ω resistor  |   –    | **33d** and **33g**                                                                | either way round                           |
|    6 | D3 LED             |   –    | **long leg** in **33h**, **short leg** in bottom **blue** rail (−), near column 33 | the long leg (+) goes towards the resistor |
|    7 | jumper wire        | U2:13  | **27e** → **34a**                                                                  | signal GP3 (any colour)                    |
|    8 | R9 680 Ω resistor  |   –    | **34d** and **34g**                                                                | either way round                           |
|    9 | D4 LED             |   –    | **long leg** in **34h**, **short leg** in bottom **blue** rail (−), near column 34 | the long leg (+) goes towards the resistor |
|   10 | jumper wire        | U2:14  | **26e** → **35a**                                                                  | signal GP4 (any colour)                    |
|   11 | R10 680 Ω resistor |   –    | **35d** and **35g**                                                                | either way round                           |
|   12 | D5 LED             |   –    | **long leg** in **35h**, **short leg** in bottom **blue** rail (−), near column 35 | the long leg (+) goes towards the resistor |
|   13 | jumper wire        | U2:15  | **25e** → **36a**                                                                  | signal GP5 (any colour)                    |
|   14 | R11 680 Ω resistor |   –    | **36d** and **36g**                                                                | either way round                           |
|   15 | D6 LED             |   –    | **long leg** in **36h**, **short leg** in bottom **blue** rail (−), near column 36 | the long leg (+) goes towards the resistor |
|   16 | jumper wire        | U2:16  | **24e** → **37a**                                                                  | signal GP6 (any colour)                    |
|   17 | R12 680 Ω resistor |   –    | **37d** and **37g**                                                                | either way round                           |
|   18 | D7 LED             |   –    | **long leg** in **37h**, **short leg** in bottom **blue** rail (−), near column 37 | the long leg (+) goes towards the resistor |
|   19 | jumper wire        | U2:17  | **23e** → **38a**                                                                  | signal GP7 (any colour)                    |
|   20 | R13 680 Ω resistor |   –    | **38d** and **38g**                                                                | either way round                           |
|   21 | D8 LED             |   –    | **long leg** in **38h**, **short leg** in bottom **blue** rail (−), near column 38 | the long leg (+) goes towards the resistor |
|   22 | jumper wire        | U3:22  | **45e** → **54a**                                                                  | signal GPA1 (any colour)                   |
|   23 | R15 680 Ω resistor |   –    | **54d** and **54g**                                                                | either way round                           |
|   24 | D10 LED            |   –    | **long leg** in **54h**, **short leg** in bottom **blue** rail (−), near column 54 | the long leg (+) goes towards the resistor |
|   25 | jumper wire        | U3:23  | **44e** → **55a**                                                                  | signal GPA2 (any colour)                   |
|   26 | R16 680 Ω resistor |   –    | **55d** and **55g**                                                                | either way round                           |
|   27 | D11 LED            |   –    | **long leg** in **55h**, **short leg** in bottom **blue** rail (−), near column 55 | the long leg (+) goes towards the resistor |
|   28 | jumper wire        | U3:24  | **43e** → **56a**                                                                  | signal GPA3 (any colour)                   |
|   29 | R17 680 Ω resistor |   –    | **56d** and **56g**                                                                | either way round                           |
|   30 | D12 LED            |   –    | **long leg** in **56h**, **short leg** in bottom **blue** rail (−), near column 56 | the long leg (+) goes towards the resistor |
|   31 | jumper wire        | U3:25  | **42e** → **57a**                                                                  | signal GPA4 (any colour)                   |
|   32 | R18 680 Ω resistor |   –    | **57d** and **57g**                                                                | either way round                           |
|   33 | D13 LED            |   –    | **long leg** in **57h**, **short leg** in bottom **blue** rail (−), near column 57 | the long leg (+) goes towards the resistor |
|   34 | jumper wire        | U3:26  | **41e** → **58a**                                                                  | signal GPA5 (any colour)                   |
|   35 | R19 680 Ω resistor |   –    | **58d** and **58g**                                                                | either way round                           |
|   36 | D14 LED            |   –    | **long leg** in **58h**, **short leg** in bottom **blue** rail (−), near column 58 | the long leg (+) goes towards the resistor |
|   37 | jumper wire        | U3:27  | **40e** → **59a**                                                                  | signal GPA6 (any colour)                   |
|   38 | R20 680 Ω resistor |   –    | **59d** and **59g**                                                                | either way round                           |
|   39 | D15 LED            |   –    | **long leg** in **59h**, **short leg** in bottom **blue** rail (−), near column 59 | the long leg (+) goes towards the resistor |
|   40 | jumper wire        | U3:28  | **39e** → **60a**                                                                  | signal GPA7 (any colour)                   |
|   41 | R21 680 Ω resistor |   –    | **60d** and **60g**                                                                | either way round                           |
|   42 | D16 LED            |   –    | **long leg** in **60h**, **short leg** in bottom **blue** rail (−), near column 60 | the long leg (+) goes towards the resistor |
<!-- /placement -->

A few things to notice:

* The board is now **63 columns wide**: AVR at 8, MCP23008 at 22, its LEDs at 31–38, MCP23S17 at 39, its LEDs at 53–60.
* Every LED unit is the same three parts: a wire from the chip pin into the top of the channel, a **680 Ω** resistor across the channel, and the LED down to the bottom blue (GND) rail. The LED's **long leg** goes to the resistor.
* The two buses share nothing except power and ground. SCK/MOSI/MISO are SPI; SDA/SCL are TWI. That is the point of the build: they run at the same time without getting in each other's way.
* All sixteen resistors are **680 Ω**. Do not substitute 220 Ω – sixteen LEDs at once would draw more current than the expanders should supply.

Connections, as a list:

<!-- connections:3 -->
| Starts at            | Then goes through                                             |
| -------------------- | ------------------------------------------------------------- |
| U2 pin **11** (GP1)  | R7 680 Ω → D2 LED (long leg towards the resistor) → **GND**   |
| U2 pin **12** (GP2)  | R8 680 Ω → D3 LED (long leg towards the resistor) → **GND**   |
| U2 pin **13** (GP3)  | R9 680 Ω → D4 LED (long leg towards the resistor) → **GND**   |
| U2 pin **14** (GP4)  | R10 680 Ω → D5 LED (long leg towards the resistor) → **GND**  |
| U2 pin **15** (GP5)  | R11 680 Ω → D6 LED (long leg towards the resistor) → **GND**  |
| U2 pin **16** (GP6)  | R12 680 Ω → D7 LED (long leg towards the resistor) → **GND**  |
| U2 pin **17** (GP7)  | R13 680 Ω → D8 LED (long leg towards the resistor) → **GND**  |
| U3 pin **22** (GPA1) | R15 680 Ω → D10 LED (long leg towards the resistor) → **GND** |
| U3 pin **23** (GPA2) | R16 680 Ω → D11 LED (long leg towards the resistor) → **GND** |
| U3 pin **24** (GPA3) | R17 680 Ω → D12 LED (long leg towards the resistor) → **GND** |
| U3 pin **25** (GPA4) | R18 680 Ω → D13 LED (long leg towards the resistor) → **GND** |
| U3 pin **26** (GPA5) | R19 680 Ω → D14 LED (long leg towards the resistor) → **GND** |
| U3 pin **27** (GPA6) | R20 680 Ω → D15 LED (long leg towards the resistor) → **GND** |
| U3 pin **28** (GPA7) | R21 680 Ω → D16 LED (long leg towards the resistor) → **GND** |
<!-- /connections -->

## 3. Check before you power it

1. No short between the **+5 V** rail and the **GND** rail.
2. Each LED: with the meter on diode test, the **anode** (long leg, at the resistor) to the **cathode** (at the GND rail) lights the LED one way and reads open the other.
3. Each chip pin GP0–GP7 and GPA0–GPA7 beeps to one end of its own resistor, and **only** that one.
4. No resistor end beeps to the +5 V rail – the LEDs are switched on the **low** side of the resistor, from the chip pin.
5. Both expanders still read +5 V on VDD and 0 V on VSS, and both RESET pins are still high.

## 4. Program it

Replace `src/main.c` with this, then **Build** and **Upload**:

<!-- code:code/month-07-avr-build-3-sixteen-leds/main.c -->
```c
/*
 * Month 7 (ATmega328P) - Build 3: Both buses - 16 LEDs
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Buses    : TWI on PC4/PC5 (MCP23008) and SPI on PB2..PB5 (MCP23S17)
 * Expanders: MCP23008 address 0x20 -> D1..D8 on GP0..GP7
 *            MCP23S17 address 0     -> D9..D16 on GPA0..GPA7
 *
 * What it does: a sixteen-LED bar graph.  One more LED lights every 120 ms
 * until all sixteen are on, then one goes out every 120 ms until all are off,
 * and the pattern repeats.
 *
 * The 16-bit number below is split into two bytes: the low byte goes to the
 * MCP23008 (D1..D8) and the high byte to the MCP23S17 (D9..D16).
 */

#ifndef F_CPU
#define F_CPU 1000000UL
#endif

#include <avr/io.h>
#include <stdint.h>
#include <util/delay.h>

#define MCP23008_WRITE 0x40
#define MCP23008_READ 0x41
#define MCP23S17_WRITE 0x40
#define MCP23S17_READ 0x41

#define IODIR 0x00
#define GPIO 0x09
#define IODIRA 0x00
#define GPIOA 0x12

/* ---- TWI ------------------------------------------------------------------ */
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
    TWCR = (1 << TWINT) | (1 << TWEN);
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
    twi_start();
    twi_write(MCP23008_READ);
    value = twi_read_nack();
    twi_stop();
    return value;
}

/* ---- SPI ------------------------------------------------------------------ */
static void spi_init(void)
{
    DDRB |= (1 << PB2) | (1 << PB3) | (1 << PB5);
    PORTB |= (1 << PB2);
    SPCR = (1 << SPE) | (1 << MSTR) | (1 << SPR0);
}

static uint8_t spi_transfer(uint8_t byte)
{
    SPDR = byte;
    while ((SPSR & (1 << SPIF)) == 0)
        ;
    return SPDR;
}

static void mcp23s17_write(uint8_t reg, uint8_t value)
{
    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(MCP23S17_WRITE);
    spi_transfer(reg);
    spi_transfer(value);
    PORTB |= (1 << PB2);
}

static uint8_t mcp23s17_read(uint8_t reg)
{
    uint8_t value;

    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(MCP23S17_READ);
    spi_transfer(reg);
    value = spi_transfer(0xFF);
    PORTB |= (1 << PB2);
    return value;
}

/* ---- the bar graph -------------------------------------------------------- */
static void set_leds(uint16_t mask)
{
    mcp23008_write(GPIO, (uint8_t)(mask & 0xFF));  /* D1..D8  */
    mcp23s17_write(GPIOA, (uint8_t)(mask >> 8));   /* D9..D16 */
}

int main(void)
{
    uint16_t mask = 0x0000;
    uint8_t i;

    TWBR = 0;
    TWSR = 0;
    mcp23008_write(IODIR, 0x00);
    if (mcp23008_read(IODIR) != 0x00)
        mask = 0xFFFF; /* wrong chip: hold every LED on as a visible fault */

    spi_init();
    mcp23s17_write(IODIRA, 0x00);
    if (mcp23s17_read(IODIRA) != 0x00)
        mask = 0xFFFF;

    while (1)
    {
        for (i = 0; i < 16; i++)
        {
            mask = (uint16_t)((mask << 1) | 1);
            set_leds(mask);
            _delay_ms(120);
        }
        for (i = 0; i < 16; i++)
        {
            mask = (uint16_t)(mask << 1);
            set_leds(mask);
            _delay_ms(120);
        }
        _delay_ms(400);
    }
}
```
<!-- /code -->

How it works:

* The TWI and SPI code is the same as Builds 1 and 2, copied into one file.
* `set_leds(mask)` is the whole interface: it sends the low byte over TWI and the high byte over SPI. Everything else works on the 16-bit `mask`.
* The first loop runs sixteen times: `mask = (mask << 1) | 1` adds one LED at the bottom and pushes the rest up, so the bar **fills from D1 to D16**.
* The second loop runs sixteen times: `mask = mask << 1` pushes a zero in at the bottom, so the bar **empties from D1 upwards**.
* `_delay_ms(120)` between steps makes the movement visible. Sixteen steps up plus sixteen down plus a short pause is about **4.2 seconds** per cycle.
* Both direction registers are written first, and both are **read back**. A failure on either bus sets `mask = 0xFFFF` so all sixteen LEDs stay on – an unmistakable fault, different from a normal pattern.

## 5. Pass check

* [ ] The bar fills from D1 to D16, one LED every 120 ms, then empties in the same direction.
* [ ] All sixteen LEDs light at the top of the fill – none is dead, dim or backwards.
* [ ] The whole cycle takes about four seconds.
* [ ] Unplugging **SDA** or **SCL** stops the TWI half and leaves the SPI half running (or the fault pattern, if the read-back failed at start-up).
* [ ] Unplugging **CS** stops the SPI half and leaves the TWI half running.

That last pair of checks is the real lesson: two buses, two independent sets of wires, one program.

## 6. If it does not work

| What you see                          | Most likely cause                            | What to do                                                      |
| ------------------------------------- | -------------------------------------------- | --------------------------------------------------------------- |
| Only D1–D8 move                       | SPI half not working                         | check CS/MOSI/MISO/SCK and the MCP23S17's power                 |
| Only D9–D16 move                      | TWI half not working                         | check SDA/SCL, the two 4.7 kΩ pull-ups and the MCP23008's power |
| All sixteen stay on                   | one of the read-backs failed at start-up     | that is the fault pattern – fix the bus it is complaining about |
| One LED never lights                  | that LED or its resistor                     | swap the LED; check its resistor is 680 Ω                       |
| The bar fills but jumps two at a time | one chip pin not connected                   | check GP0–GP7 / GPA0–GPA7 one at a time                         |
| LEDs dim when many are on             | resistors too small, or a shared ground wire | use 680 Ω; add a ground wire from the bottom rail to the MB102  |

## 7. Try this

* Make a **Knight Rider**: one LED lit, running up and down, instead of a growing bar. The mask is `1 << position`.
* Make a **binary counter**: count 0 to 65535, one count every 100 ms, and watch the sixteen LEDs. D1 is the least significant bit.
* Write the two bytes in the **other order** (SPI first, then TWI) and look closely at the top of the fill. You may see one LED arrive a fraction of a millisecond late – that is the two buses running one after the other in a single-threaded program.
* Add a third MCP23S17 with A0 tied to +5 V (opcode 0x42/0x43) for eight more outputs on the same four SPI wires.

<details>
<summary>Answer: a third expander, and a Knight Rider</summary>

A third MCP23S17 is added on the same four SPI wires, with A0 tied to +5 V so it answers on opcode `0x42/0x43`. The mask grows to 24 bits, split across the three chips. Instead of a growing bar, one LED runs up and down the row – the mask is `1 << position`.

<!-- code:code/month-07-avr-build-3-sixteen-leds/try-this-1/main.c -->

</details>

[← Build 2](month-07-avr-build-2-spi-hello.md) · [Month 7](README.md)
