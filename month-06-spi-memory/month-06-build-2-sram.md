# Month 6 (PIC24FJ64GA002/25LC1024/23LC1024) · Build 2 – The SRAM

[← Build 1](month-06-build-1-hello-spi.md) · [Month 6](README.md) · [Next: Build 3 →](month-06-build-3-fast-and-slow.md)

**Goal:** a second memory chip, the 23LC1024 SRAM, joins the same three SPI wires. The program stores 256 bytes in it, reads them back, and then shows them one at a time on the LEDs as a binary count.

**Status:** SRAM modes, bus sharing and data checking tested against a simulated 23LC1024 · compile and bench test pending

**Before you start:** Build 1 must pass. Power OFF. Supply at **3.3 V**.

## 1. Two chips, one bus

SPI shares **three wires** between any number of chips: the clock (SCK), the data out of the PIC (SI on the chip) and the data into the PIC (SO on the chip). Each chip has its own **chip select (CS)** wire. **A chip listens only while its CS is LOW.**
The PIC sets one CS LOW, talks to that chip, and sets it HIGH again. The other chip ignores everything, and its SO output goes "high-impedance" (disconnected), so the two chips can share the wire that comes back to the PIC.

| Chip            | Chip select | Pin    |
| --------------- | ----------- | ------ |
| 25LC1024 EEPROM | RB4         | pin 11 |
| 23LC1024 SRAM   | RB3         | pin 7  |

The program starts with **both chip selects HIGH**, so neither chip is listening until it is asked.

## 2. The 23LC1024 SRAM

SRAM (static RAM) is the fast kind of memory. It forgets everything when the power is removed, but it has **no write delay**: a byte is stored as soon as it arrives.

The commands are similar to the EEPROM's, but there are fewer:

| Command |  Byte  | What it does                           |
| ------- | :----: | -------------------------------------- |
| READ    | `0x03` | a 24-bit address, then bytes come back |
| WRITE   | `0x02` | a 24-bit address, then bytes go in     |
| RDMR    | `0x05` | read the **mode register**             |
| WRMR    | `0x01` | write the **mode register**            |

The **mode register** decides how many bytes one command may carry:

| Mode           | Register value | What happens                               |
| -------------- | :------------: | ------------------------------------------ |
| Byte           |     `0x00`     | one byte per command                       |
| Page           |     `0x80`     | bytes wrap around inside a 32-byte page    |
| **Sequential** |   **`0x40`**   | any number of bytes; the address counts up |

This program **always sets the mode itself** (sequential) and then reads the mode register back. It does not rely on whatever mode the chip woke up in. Reading back what you wrote is also a built-in test that the chip is alive.

## 3. What you are adding

![Schematic for build 2](images/month-06-build-2-schematic.svg)

* **U3, the 23LC1024:** the same three SPI wires as the EEPROM; **CS** to RB3 (pin 7). Pin 3 (SIO2) and pin 7 (HOLD) go to 3.3 V: HOLD must be HIGH, and SIO2 is only used in the chip's special four-wire mode, which we do not use.
* **C4 (100 nF)** across its power pins.

## 4. Build it

![Breadboard layout for build 2](images/month-06-build-2-breadboard.svg)

<!-- placement:2 -->
| Step | Part                   |   Pin(s)    | Where it goes                                                                                                                                             | Notes                                                                                  |
| ---: | ---------------------- | :---------: | --------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
|    1 | U3 23LC1024-I/P (SRAM) |      1      | Pin 1 in hole **29f**, notch to the **left** (towards the lower column numbers). Pins 1–4 run along row f (columns 29–32); pins 5–8 run back along row e. | Skinny (300 mil) chip: one row of pins each side of the centre channel (rows e and f). |
|    2 | jumper wire            |    U3:8     | **29b** → top **red** rail (+), near column 29                                                                                                            | +3.3 V power (red)                                                                     |
|    3 | jumper wire            |    U3:7     | **30b** → top **red** rail (+), near column 30                                                                                                            | +3.3 V power (red)                                                                     |
|    4 | jumper wire            |    U3:3     | **31i** → bottom **red** rail (+), near column 31                                                                                                         | +3.3 V power (red)                                                                     |
|    5 | jumper wire            |    U3:4     | **32i** → bottom **blue** rail (−), near column 32                                                                                                        | ground (black)                                                                         |
|    6 | C4 100nF capacitor     |    U3:8     | **29c** and top **blue** rail (−), near column 29                                                                                                         | ceramic: either way round; keep the legs short                                         |
|    7 | jumper wire            | U1:7 / U3:1 | **14h** → **29h**                                                                                                                                         | signal CS SRAM (any colour)                                                            |
|    8 | jumper wire            | U2:6 / U3:6 | **26c** → **31c**                                                                                                                                         | signal SCK (any colour)                                                                |
|    9 | jumper wire            | U2:5 / U3:5 | **27c** → **32c**                                                                                                                                         | signal MOSI (any colour)                                                               |
|   10 | jumper wire            | U2:2 / U3:2 | **25h** → **30g**                                                                                                                                         | signal MISO (any colour)                                                               |
<!-- /placement -->

Same circuit as a connection list:

<!-- connections:2 -->
| Starts at                    | Then goes through  |
| ---------------------------- | ------------------ |
| U1 pin **7** (RB3 (CS SRAM)) | net **CS_SR**      |
| U3 pin **8** (VCC)           | **+3.3 V**         |
| U3 pin **3** (SIO2)          | **+3.3 V**         |
| U3 pin **7** (HOLD)          | **+3.3 V**         |
| U3 pin **4** (VSS)           | **GND**            |
| net **+5V**                  | C4 100nF → **GND** |
| U3 pin **1** (CS)            | net **CS_SR**      |
| U3 pin **2** (SO)            | net **MISO**       |
| U3 pin **5** (SI)            | net **MOSI**       |
| U3 pin **6** (SCK)           | net **SCK**        |
<!-- /connections -->

## 5. Check before you power it

1. 3.3 V rail to GND rail: no short.
2. 23LC1024: pins **8, 7** and **3** to 3.3 V; pin **4** to GND.
3. Its SCK (pin 6), SI (pin 5) and SO (pin 2) are on the **same wires** as the EEPROM's pins 6, 5 and 2. Its **CS (pin 1)** goes to **PIC pin 7**, and **not** to pin 11.
4. Power on: SRAM pin 8 to pin 4 reads about **3.3 V**.

## 6. Program it

<!-- code:code/month-06-build-2-sram/main.c -->
```c
/*
 * Month 6 - Build 2: The SRAM
 *
 * Chip     : PIC24FJ64GA002-I/SP with a 25LC1024 EEPROM and a 23LC1024 SRAM sharing one SPI bus
 * Compiler : MPLAB XC16
 * Supply   : 3.3 V
 * Clock    : internal 8 MHz oscillator
 *
 * What it does:
 *   1. Sets the SRAM to "sequential" mode and reads the mode register back: it must read 0x40.
 *   2. Writes 256 bytes (0, 1, 2 ... 255) into the SRAM, wipes the PIC's own copy, reads them back from the SRAM
 *      and checks every byte.
 *   3. Then reads the SRAM one byte at a time, ten times a second, and shows each byte on the eight LEDs:
 *      the LEDs count up in binary from 0 to 255, and every number comes out of the SRAM.
 *
 * Fault codes on the heartbeat LED (RA0):
 *   1 blink  = the SRAM's mode register did not read back correctly (the SRAM is not answering)
 *   3 blinks = a byte read back from the SRAM was different from the one written
 */

#include <xc.h>

/* ---- Configuration bits: how the chip starts up -------------------------
 * Leave these alone. If the compiler rejects one, see
 * start-here/04-pic-setup.md  ("PIC24 and dsPIC: the XC16 compiler").
 */
#pragma config JTAGEN   = OFF    /* JTAG off: its pins are free for other uses   */
#pragma config GCP      = OFF    /* no code protection                           */
#pragma config GWRP     = OFF    /* no write protection                          */
#pragma config ICS      = PGx1   /* programmer on PGEC1 / PGED1 (pins 5 and 4)   */
#pragma config FWDTEN   = OFF    /* watchdog OFF, or the chip keeps resetting    */
#pragma config WINDIS   = OFF
#pragma config FWPSA    = PR32
#pragma config WDTPS    = PS1
#pragma config POSCMOD  = NONE   /* no external crystal                          */
#pragma config OSCIOFNC = ON
#pragma config FCKSM    = CSDCMD
#pragma config FNOSC    = FRC    /* start on the internal 8 MHz oscillator       */

#define FCY 4000000UL            /* instruction clock: 8 MHz / 2 = 4 MHz          */
#include <libpic30.h>            /* provides __delay_ms() and __delay_us()        */

/* ---- Pins ----------------------------------------------------------------
 * Heartbeat LED   : RA0 (pin 2)
 * Button          : RA1 (pin 3), with an external 10k pull-up to 3.3 V (Build 3)
 * SPI chip selects: RB3 (pin 7) = SRAM, RB4 (pin 11) = EEPROM   (ordinary pins, switched by hand)
 * SPI clock       : RB5 (pin 14), which is "RP5"  } these three pins are connected to the
 * SPI data out    : RB6 (pin 15), which is "RP6"  } PIC24's built-in SPI module by "pin
 * SPI data in     : RB7 (pin 16), which is "RP7"  } mapping" (see spiSetup)
 * Eight LEDs      : RB8 .. RB15 (pins 17, 18, 21 to 26)
 */
#define HEARTBEAT  0x0001
#define BUTTON     0x0002
#define CS_SRAM    0x0008
#define CS_EEPROM  0x0010
#define SCK_PIN    0x0020
#define SDO_PIN    0x0040
#define SDI_PIN    0x0080
#define LED_MASK   0xFF00

/* Show an 8-bit value on the eight LEDs (they are the top byte of port B). */
static void showLeds(unsigned char value)
{
    LATB = (unsigned int)((LATB & 0x00FF) | ((unsigned int)value << 8));
}

/* If something is wrong, flash the heartbeat LED 'code' times, pause, repeat, forever. */
static void fault(unsigned char code)
{
    unsigned char n;

    showLeds(0x00);
    while (1)
    {
        for (n = 0; n < code; n++)
        {
            LATA |= HEARTBEAT;  __delay_ms(200);
            LATA &= ~HEARTBEAT; __delay_ms(200);
        }
        __delay_ms(1000);
    }
}

static void setup(void)
{
    CLKDIV   = 0x0000;           /* run the internal oscillator at its full 8 MHz        */
    AD1PCFG  = 0xFFFF;           /* every pin digital (a 1 means "digital" on this chip) */
    LATA     = 0x0000;
    LATB     = CS_SRAM | CS_EEPROM;       /* both chip selects HIGH: the memories are not listening */
    TRISA    = 0xFFFE;           /* RA0 (heartbeat) is an output, the rest inputs        */
    TRISB    = (unsigned int)~(CS_SRAM | CS_EEPROM | SCK_PIN | SDO_PIN | LED_MASK);
                                 /* outputs: chip selects, SPI clock, SPI data out, LEDs.
                                    The SPI data-in pin (RB7) stays an input.            */
}

/* ---- The PIC24's hardware SPI -------------------------------------------
 * Month 3 made SPI by hand: one pin wiggled in software. This chip has an SPI module that does
 * the wiggling itself. Two things to set up:
 *
 * 1. PIN MAPPING. On this chip the SPI signals are not tied to fixed pins: you choose any "RPn" pin
 *    for each. The mapping registers are locked at power-up, so unlock, set them, lock again.
 *      RPINR20  : which pin feeds the SPI data input (SDI1)            -> RP7
 *      RPOR2    : what RP5 (and RP4) drive: function 8 = SPI clock     -> RP5
 *      RPOR3    : what RP6 (and RP7) drive: function 7 = SPI data out  -> RP6
 *
 * 2. THE SPI MODULE. SPI1CON1 = 0x013E means:
 *      MSTEN (bit 5) = 1   the PIC is the master
 *      CKE   (bit 8) = 1  and CKP (bit 6) = 0, SMP (bit 9) = 0   -> "SPI mode 0": what both memories expect
 *      MODE16 (bit 10) = 0 bytes, not 16-bit words
 *      PPRE = 10 (4:1) and SPRE = 111 (1:1)                       -> 4 MHz / 4 = 1 MHz clock
 */
static void spiSetup(void)
{
    __builtin_write_OSCCONL(OSCCON & 0xBF);     /* unlock the pin-mapping registers          */
    RPINR20 = 0x1F07;                            /* SDI1 = RP7; the SPI clock *input* (high byte) is unused: 0x1F = none */
    RPOR2   = (RPOR2 & 0x00FF) | (8u << 8);      /* RP5 = SPI clock out                       */
    RPOR3   = (RPOR3 & 0xFF00) | 7u;             /* RP6 = SPI data out                        */
    __builtin_write_OSCCONL(OSCCON | 0x40);     /* lock them again                           */

    SPI1CON1 = 0x013E;
    SPI1CON2 = 0x0000;
    SPI1STAT = 0x8000;                           /* bit 15 = SPIEN: switch the SPI module on  */
}

/* Send one byte and receive one byte (SPI always does both at once). */
static unsigned char spiTransfer(unsigned char out)
{
    SPI1BUF = out;                               /* writing starts the transfer               */
    while (!(SPI1STAT & 0x0001)) { }             /* bit 0 = SPIRBF: a byte has arrived        */
    return (unsigned char)SPI1BUF;               /* reading it empties the buffer             */
}

/* Both memories take a 24-bit address, top byte first. */
static void sendAddress(unsigned long address)
{
    spiTransfer((unsigned char)(address >> 16));
    spiTransfer((unsigned char)(address >> 8));
    spiTransfer((unsigned char)address);
}

/* ---- The 23LC1024 SRAM (128 KB, chip select = RB3) ------------------------ */
#define SR_READ   0x03
#define SR_WRITE  0x02
#define SR_RDMR   0x05     /* read mode register  */
#define SR_WRMR   0x01     /* write mode register */
#define SRAM_BYTE_MODE        0x00     /* one byte per command                              */
#define SRAM_SEQUENTIAL_MODE  0x40     /* any number of bytes; the address counts up        */

static void srSelect(void)   { LATB &= ~CS_SRAM; }
static void srDeselect(void) { LATB |= CS_SRAM;  }

static void sramSetMode(unsigned char mode)
{
    srSelect();
    spiTransfer(SR_WRMR);
    spiTransfer(mode);
    srDeselect();
}

static unsigned char sramGetMode(void)
{
    unsigned char mode;
    srSelect();
    spiTransfer(SR_RDMR);
    mode = spiTransfer(0x00);
    srDeselect();
    return mode;
}

static void sramWrite(unsigned long address, const unsigned char *data, unsigned int count)
{
    unsigned int i;

    srSelect();
    spiTransfer(SR_WRITE);
    sendAddress(address);
    for (i = 0; i < count; i++) spiTransfer(data[i]);
    srDeselect();
}

static void sramRead(unsigned long address, unsigned char *data, unsigned int count)
{
    unsigned int i;

    srSelect();
    spiTransfer(SR_READ);
    sendAddress(address);
    for (i = 0; i < count; i++) data[i] = spiTransfer(0x00);
    srDeselect();
}

unsigned char buffer[256];                       /* the PIC's own copy of the data */

int main(void)
{
    unsigned int i;
    unsigned char value, ticks = 0;

    setup();
    spiSetup();

    sramSetMode(SRAM_SEQUENTIAL_MODE);
    if (sramGetMode() != SRAM_SEQUENTIAL_MODE) fault(1);

    for (i = 0; i < 256; i++) buffer[i] = (unsigned char)i;
    sramWrite(0x01200UL, buffer, 256);           /* store the pattern in the SRAM at address 0x1200 */

    for (i = 0; i < 256; i++) buffer[i] = 0x00;  /* wipe our copy, so what we read next must come from the SRAM */
    sramRead(0x01200UL, buffer, 256);
    for (i = 0; i < 256; i++)
    {
        if (buffer[i] != (unsigned char)i) fault(3);
    }

    i = 0;
    while (1)
    {
        sramRead(0x01200UL + i, &value, 1);      /* one byte from the SRAM...  */
        showLeds(value);                         /* ...straight onto the LEDs  */
        i = (i + 1) & 0xFF;

        ticks++;                                 /* heartbeat: toggle every 5 steps */
        if (ticks >= 5) { ticks = 0; LATA ^= HEARTBEAT; }

        __delay_ms(100);
    }
}
```
<!-- /code -->

What is new:

* `sramSetMode()` and `sramGetMode()` write and read the mode register. The program stops with a fault if the answer is wrong.
* The 256 bytes are stored at SRAM address `0x01200`. It is a 24-bit address: `0x01`, `0x12`, `0x00` are sent in that order. (An address like `0x01200` shows up a mix-up in the byte order that `0x00100` would hide, because that one reads the same backwards.)
* Before reading back, the program **wipes its own copy** of the data, so what it reads next can only have come from the SRAM.
* The final loop reads **one byte at a time** from the SRAM and puts it on the LEDs. The bytes are 0, 1, 2, ... 255, so the LEDs count in binary.

## 7. Pass check

* [ ] The eight LEDs **count up in binary**, ten steps a second, from 0 to 255 and then round again. Every number is fetched from the SRAM.
* [ ] The heartbeat LED blinks.

### Fault codes

| Blinks, pause, repeat | Meaning                                                                         | Look at                                                           |
| :-------------------: | ------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
|         **1**         | the SRAM's mode register did not read back correctly: the SRAM is not answering | power, HOLD, the CS wire to PIC pin 7, SCK/SI/SO                  |
|         **3**         | a byte read back differs from the byte written                                  | a loose SPI wire; two chips driving SO at once (CS wires crossed) |

## 8. If it does not work

| What you see                       | Most likely cause                   | What to do                                                             |
| ---------------------------------- | ----------------------------------- | ---------------------------------------------------------------------- |
| Fault 1                            | CS on the wrong pin                 | SRAM pin 1 to **PIC pin 7**; EEPROM pin 1 to **PIC pin 11**            |
| Fault 3                            | the chip is still in byte mode      | check `sramSetMode(SRAM_SEQUENTIAL_MODE)` runs before the write        |
| Fault 3 or garbage                 | both chips answering at once        | check that both chip selects idle HIGH; check CS wires are not swapped |
| It worked in Build 1 but now fails | a wire disturbed during the rebuild | recheck the three shared SPI wires end to end                          |

## 9. Try this

* Comment out the **write** (`sramWrite`) and run again. After a power cycle, what do the LEDs show? Why? (This is the difference between SRAM and EEPROM.)
* Set the mode to **byte mode** (`0x00`) and run. Which fault code do you get, and why does reading 256 bytes in one command not work any more?
* Store a message (your name in ASCII) in the SRAM and scroll it across the LEDs.

<details>
<summary>Answer: store a name and scroll it</summary>

The program stores a short ASCII message at `0x02000` in the SRAM. To scroll it, it reads the current character and the next one into a 16-bit window and shows the top 8 bits: shifting left one bit at a time, then filling from the next character, makes the letters move along the row like a sign.

<!-- code:code/month-06-build-2-sram/try-this-1/main.c -->

</details>

[← Build 1](month-06-build-1-hello-spi.md) · [Month 6](README.md) · [Next: Build 3 →](month-06-build-3-fast-and-slow.md)
