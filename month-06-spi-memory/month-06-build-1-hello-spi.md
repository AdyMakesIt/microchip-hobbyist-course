# Month 6 (PIC24FJ64GA002/25LC1024/23LC1024) · Build 1 – Hello, SPI

[← Month 6](README.md) · [Next: Build 2 →](month-06-build-2-sram.md)

**Goal:** the PIC24's built-in SPI module talks to the 25LC1024 EEPROM. You will see the EEPROM's **status register** on eight LEDs change when you send it commands.

**Status:** SPI module, pin mapping and EEPROM commands tested against a simulated PIC24 and EEPROM · compile and bench test pending

**Before you start:** the **3.3 V rule** on the [month page](README.md#before-you-start-the-33-v-rule), XC16 installed, Month 5 board cleared. Power OFF.

## 1. Hardware SPI and pin mapping

In Month 3 your program did all the work of SPI. Here the chip has an **SPI module**. You write a byte to a register called `SPI1BUF`; the module sends it out, one bit at a time, at 1 MHz, and at the same moment collects the byte coming back. Your program only waits for it to finish.

On the PIC16 and PIC18 chips the SPI signals live on fixed pins. On this chip they do not. **Pin mapping** lets you connect each SPI signal to any pin labelled `RPn`:

| SPI signal      | What it does                    | Pin used here          | Set by              |
| --------------- | ------------------------------- | ---------------------- | ------------------- |
| SCK1 (clock)    | the PIC's clock output          | RB5 = **RP5** (pin 14) | `RPOR2`, function 8 |
| SDO1 (data out) | bytes from the PIC to the chips | RB6 = **RP6** (pin 15) | `RPOR3`, function 7 |
| SDI1 (data in)  | bytes from the chips to the PIC | RB7 = **RP7** (pin 16) | `RPINR20`, value 7  |

The mapping registers are **locked** to protect them. The program unlocks them, sets the three values, and locks them again. After that, the three pins belong to the SPI module.
The two **chip select** pins (RB3 and RB4) are ordinary pins that the program switches by hand, as in Month 3.

## 2. Talking to the 25LC1024

The EEPROM understands a handful of one-byte commands. You send the command, then any address or data bytes it needs:

| Command |  Byte  | What it does                                          |
| ------- | :----: | ----------------------------------------------------- |
| WREN    | `0x06` | **write enable**: must be sent before every write     |
| WRDI    | `0x04` | write disable                                         |
| RDSR    | `0x05` | read the **status register** (one byte comes back)    |
| READ    | `0x03` | read data: a 24-bit address, then any number of bytes |
| WRITE   | `0x02` | write data: a 24-bit address, then up to 256 bytes    |

The **status register** holds two bits you will use:

| Bit | Name    | Meaning                                                             |
| :-: | ------- | ------------------------------------------------------------------- |
|  0  | **WIP** | write in progress: the chip is busy storing data                    |
|  1  | **WEL** | write enable latch: 1 after WREN, 0 after WRDI or a completed write |

This build only sends WREN and WRDI and watches **WEL** change. If WEL follows your commands, SPI is working in both directions.

## 3. What you are building

![Schematic for build 1](images/month-06-build-1-schematic.svg)

* **U1, the PIC24:** wired exactly as in Month 5 (3.3 V on VDD and AVDD, the 10 µF **VCAP** capacitor, MCLR pull-up, programmer leads).
* **Eight LEDs** on RB8 to RB15 (the top byte of port B), and the heartbeat LED on RA0.
* **U2, the 25LC1024:** SCK, SI and SO to the three SPI wires, **CS** to RB4. Its **WP** (write protect) and **HOLD** pins are tied to 3.3 V, because both are active-low: leaving them floating or low would stop the chip working.
* **C3 (100 nF)** across the EEPROM's power pins.

## 4. Build it

![Breadboard layout for build 1](images/month-06-build-1-breadboard.svg)

Power OFF, and **breadboard supply at 3.3 V**. Check [which way your row letters run](../start-here/05-electronics-and-breadboard-basics.md#check-which-way-your-row-letters-run) before you start.

<!-- placement:1 -->
| Step | Part                                  |    Pin(s)    | Where it goes                                                                                                                                              | Notes                                                                                                   |
| ---: | ------------------------------------- | :----------: | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
|    1 | U1 PIC24FJ64GA002-I/SP                |      1       | Pin 1 in hole **8f**, notch to the **left** (towards the lower column numbers). Pins 1–14 run along row f (columns 8–21); pins 15–28 run back along row e. | Skinny (300 mil) chip: one row of pins each side of the centre channel (rows e and f).                  |
|    2 | U2 25LC1024-I/P (EEPROM)              |      1       | Pin 1 in hole **24f**, notch to the **left** (towards the lower column numbers). Pins 1–4 run along row f (columns 24–27); pins 5–8 run back along row e.  | Skinny (300 mil) chip: one row of pins each side of the centre channel (rows e and f).                  |
|    3 | MB102 breadboard power supply (3.3 V) |      -       | plugged into the left end of the power rails at column 1 (`TP1`, `TN1`, `BN1`, `BP1`)                                                                      | set the yellow jumpers to **3.3 V**; check the rail voltage with your multimeter before inserting chips |
|    4 | jumper wire                           |    U1:13     | **20j** → bottom **red** rail (+), near column 20                                                                                                          | +3.3 V power (red)                                                                                      |
|    5 | C1 100nF capacitor                    |    U1:13     | **20i** and bottom **blue** rail (−), near column 20                                                                                                       | ceramic: either way round; keep the legs short                                                          |
|    6 | jumper wire                           |     U1:8     | **15j** → bottom **blue** rail (−), near column 15                                                                                                         | ground (black)                                                                                          |
|    7 | jumper wire                           |    U1:19     | **17b** → top **blue** rail (−), near column 17                                                                                                            | ground (black)                                                                                          |
|    8 | C2 10uF capacitor                     |    U1:20     | **16b** and top **blue** rail (−), near column 16                                                                                                          | ceramic: either way round; keep the legs short                                                          |
|    9 | jumper wire                           |    U1:28     | **8b** → top **red** rail (+), near column 8                                                                                                               | +3.3 V power (red)                                                                                      |
|   10 | jumper wire                           |    U1:27     | **9b** → top **blue** rail (−), near column 9                                                                                                              | ground (black)                                                                                          |
|   11 | R1 10 kΩ resistor                     |     U1:1     | **8i** and bottom **red** rail (+), near column 8                                                                                                          | either way round                                                                                        |
|   12 | PICkit 3 ICSP lead: MCLR              |     U1:1     | from PICkit 3 ICSP pin **1** (MCLR) to **8j**                                                                                                              | female-to-male Dupont lead                                                                              |
|   13 | PICkit 3 ICSP lead: VSS               |      –       | from PICkit 3 ICSP pin **3** (VSS) to top **blue** rail (−), near column 10                                                                                | female-to-male Dupont lead                                                                              |
|   14 | PICkit 3 ICSP lead: PGD               |     U1:4     | from PICkit 3 ICSP pin **4** (PGD) to **11j**                                                                                                              | female-to-male Dupont lead                                                                              |
|   15 | PICkit 3 ICSP lead: PGC               |     U1:5     | from PICkit 3 ICSP pin **5** (PGC) to **12j**                                                                                                              | female-to-male Dupont lead                                                                              |
|   16 | jumper wire                           |     U1:2     | **9h** → **45a**                                                                                                                                           | signal RA0 (any colour)                                                                                 |
|   17 | R2 330 Ω resistor                     |      –       | **45d** and **45g**                                                                                                                                        | either way round                                                                                        |
|   18 | D1 red LED                            |      –       | **long leg** in **45h**, **short leg** in bottom **blue** rail (−), near column 45                                                                         | the long leg (+) goes towards the resistor                                                              |
|   19 | jumper wire                           |    U1:17     | **19b** → **35a**                                                                                                                                          | signal RB8 (any colour)                                                                                 |
|   20 | R3 330 Ω resistor                     |      –       | **35d** and **35g**                                                                                                                                        | either way round                                                                                        |
|   21 | D2 red LED                            |      –       | **long leg** in **35h**, **short leg** in bottom **blue** rail (−), near column 35                                                                         | the long leg (+) goes towards the resistor                                                              |
|   22 | jumper wire                           |    U1:18     | **18b** → **36a**                                                                                                                                          | signal RB9 (any colour)                                                                                 |
|   23 | R4 330 Ω resistor                     |      –       | **36d** and **36g**                                                                                                                                        | either way round                                                                                        |
|   24 | D3 red LED                            |      –       | **long leg** in **36h**, **short leg** in bottom **blue** rail (−), near column 36                                                                         | the long leg (+) goes towards the resistor                                                              |
|   25 | jumper wire                           |    U1:21     | **15b** → **37a**                                                                                                                                          | signal RB10 (any colour)                                                                                |
|   26 | R5 330 Ω resistor                     |      –       | **37d** and **37g**                                                                                                                                        | either way round                                                                                        |
|   27 | D4 red LED                            |      –       | **long leg** in **37h**, **short leg** in bottom **blue** rail (−), near column 37                                                                         | the long leg (+) goes towards the resistor                                                              |
|   28 | jumper wire                           |    U1:22     | **14b** → **38a**                                                                                                                                          | signal RB11 (any colour)                                                                                |
|   29 | R6 330 Ω resistor                     |      –       | **38d** and **38g**                                                                                                                                        | either way round                                                                                        |
|   30 | D5 red LED                            |      –       | **long leg** in **38h**, **short leg** in bottom **blue** rail (−), near column 38                                                                         | the long leg (+) goes towards the resistor                                                              |
|   31 | jumper wire                           |    U1:23     | **13b** → **39a**                                                                                                                                          | signal RB12 (any colour)                                                                                |
|   32 | R7 330 Ω resistor                     |      –       | **39d** and **39g**                                                                                                                                        | either way round                                                                                        |
|   33 | D6 red LED                            |      –       | **long leg** in **39h**, **short leg** in bottom **blue** rail (−), near column 39                                                                         | the long leg (+) goes towards the resistor                                                              |
|   34 | jumper wire                           |    U1:24     | **12b** → **40a**                                                                                                                                          | signal RB13 (any colour)                                                                                |
|   35 | R8 330 Ω resistor                     |      –       | **40d** and **40g**                                                                                                                                        | either way round                                                                                        |
|   36 | D7 red LED                            |      –       | **long leg** in **40h**, **short leg** in bottom **blue** rail (−), near column 40                                                                         | the long leg (+) goes towards the resistor                                                              |
|   37 | jumper wire                           |    U1:25     | **11b** → **41a**                                                                                                                                          | signal RB14 (any colour)                                                                                |
|   38 | R9 330 Ω resistor                     |      –       | **41d** and **41g**                                                                                                                                        | either way round                                                                                        |
|   39 | D8 red LED                            |      –       | **long leg** in **41h**, **short leg** in bottom **blue** rail (−), near column 41                                                                         | the long leg (+) goes towards the resistor                                                              |
|   40 | jumper wire                           |    U1:26     | **10b** → **42a**                                                                                                                                          | signal RB15 (any colour)                                                                                |
|   41 | R10 330 Ω resistor                    |      –       | **42d** and **42g**                                                                                                                                        | either way round                                                                                        |
|   42 | D9 red LED                            |      –       | **long leg** in **42h**, **short leg** in bottom **blue** rail (−), near column 42                                                                         | the long leg (+) goes towards the resistor                                                              |
|   43 | jumper wire                           |     U2:8     | **24b** → top **red** rail (+), near column 24                                                                                                             | +3.3 V power (red)                                                                                      |
|   44 | jumper wire                           |     U2:7     | **25b** → top **red** rail (+), near column 25                                                                                                             | +3.3 V power (red)                                                                                      |
|   45 | jumper wire                           |     U2:3     | **26i** → bottom **red** rail (+), near column 26                                                                                                          | +3.3 V power (red)                                                                                      |
|   46 | jumper wire                           |     U2:4     | **27i** → bottom **blue** rail (−), near column 27                                                                                                         | ground (black)                                                                                          |
|   47 | C3 100nF capacitor                    |     U2:8     | **24c** and top **blue** rail (−), near column 24                                                                                                          | ceramic: either way round; keep the legs short                                                          |
|   48 | jumper wire                           | U1:11 / U2:1 | **18h** → **24h**                                                                                                                                          | signal CS EEPROM (any colour)                                                                           |
|   49 | jumper wire                           | U1:14 / U2:6 | **21i** → **26b**                                                                                                                                          | signal SCK (any colour)                                                                                 |
|   50 | jumper wire                           | U1:15 / U2:5 | **21b** → **27b**                                                                                                                                          | signal MOSI (any colour)                                                                                |
|   51 | jumper wire                           | U1:16 / U2:2 | **20c** → **25g**                                                                                                                                          | signal MISO (any colour)                                                                                |
<!-- /placement -->

Same circuit as a connection list:

<!-- connections:1 -->
| Starts at                       | Then goes through                                            |
| ------------------------------- | ------------------------------------------------------------ |
| J1 pin **6** (NC)               | **not connected**                                            |
| J1 pin **2** (VDD)              | **not connected**                                            |
| U1 pin **13** (VDD)             | **+3.3 V**                                                   |
| U1 pin **28** (AVDD)            | **+3.3 V**                                                   |
| U1 pin **8** (VSS)              | **GND**                                                      |
| U1 pin **19** (VSS)             | **GND**                                                      |
| U1 pin **27** (AVSS)            | **GND**                                                      |
| U1 pin **20** (VCAP)            | C2 10uF → **GND**                                            |
| net **+5V**                     | C1 100nF → **GND**                                           |
| U1 pin **1** (MCLR)             | net **MCLR**                                                 |
| net **MCLR**                    | R1 10 kΩ → **+3.3 V**                                        |
| U1 pin **4** (RB0 (PGED1))      | net **PGD**                                                  |
| U1 pin **5** (RB1 (PGEC1))      | net **PGC**                                                  |
| J1 pin **1** (MCLR)             | net **MCLR**                                                 |
| J1 pin **3** (VSS)              | **GND**                                                      |
| J1 pin **4** (PGD)              | net **PGD**                                                  |
| J1 pin **5** (PGC)              | net **PGC**                                                  |
| U1 pin **2** (RA0 (heartbeat))  | R2 330 Ω → D1 LED (long leg towards the resistor) → **GND**  |
| U1 pin **17** (RB8)             | R3 330 Ω → D2 LED (long leg towards the resistor) → **GND**  |
| U1 pin **18** (RB9)             | R4 330 Ω → D3 LED (long leg towards the resistor) → **GND**  |
| U1 pin **21** (RB10)            | R5 330 Ω → D4 LED (long leg towards the resistor) → **GND**  |
| U1 pin **22** (RB11)            | R6 330 Ω → D5 LED (long leg towards the resistor) → **GND**  |
| U1 pin **23** (RB12)            | R7 330 Ω → D6 LED (long leg towards the resistor) → **GND**  |
| U1 pin **24** (RB13)            | R8 330 Ω → D7 LED (long leg towards the resistor) → **GND**  |
| U1 pin **25** (RB14)            | R9 330 Ω → D8 LED (long leg towards the resistor) → **GND**  |
| U1 pin **26** (RB15)            | R10 330 Ω → D9 LED (long leg towards the resistor) → **GND** |
| U1 pin **14** (RB5 (SCK1))      | net **SCK**                                                  |
| U1 pin **15** (RB6 (SDO1))      | net **MOSI**                                                 |
| U1 pin **16** (RB7 (SDI1))      | net **MISO**                                                 |
| U1 pin **11** (RB4 (CS EEPROM)) | net **CS_EE**                                                |
| U2 pin **8** (VCC)              | **+3.3 V**                                                   |
| U2 pin **3** (WP)               | **+3.3 V**                                                   |
| U2 pin **7** (HOLD)             | **+3.3 V**                                                   |
| U2 pin **4** (VSS)              | **GND**                                                      |
| net **+5V**                     | C3 100nF → **GND**                                           |
| U2 pin **1** (CS)               | net **CS_EE**                                                |
| U2 pin **2** (SO)               | net **MISO**                                                 |
| U2 pin **5** (SI)               | net **MOSI**                                                 |
| U2 pin **6** (SCK)              | net **SCK**                                                  |
<!-- /connections -->

## 5. Check before you power it

1. 3.3 V rail to GND rail: no short.
2. PIC24: pins **13** and **28** to 3.3 V; pins **8, 19** and **27** to GND; the **VCAP** capacitor between pin 20 and ground.
3. 25LC1024: pin **8** (VCC), pin **7** (HOLD) and pin **3** (WP) all to 3.3 V; pin **4** to GND.
4. The three SPI wires: PIC pin 14 to EEPROM pin 6 (SCK), PIC pin 15 to EEPROM pin 5 (SI), PIC pin 16 to EEPROM pin 2 (SO). **Chip select:** PIC pin 11 to EEPROM pin 1.
5. Power on: PIC pin 13 to pin 8 reads **3.2–3.4 V**, and so does EEPROM pin 8 to pin 4.

## 6. Program it

Follow the [PIC setup](../start-here/04-pic-setup.md#pic24-and-dspic-the-xc16-compiler) with device **PIC24FJ64GA002**, compiler **XC16**.

<!-- code:code/month-06-build-1-hello-spi/main.c -->
```c
/*
 * Month 6 - Build 1: Hello, SPI (the EEPROM)
 *
 * Chip     : PIC24FJ64GA002-I/SP with a 25LC1024 SPI EEPROM, using the PIC24's HARDWARE SPI
 * Compiler : MPLAB XC16
 * Supply   : 3.3 V
 * Clock    : internal 8 MHz oscillator
 *
 * What it does:
 *   1. Switches on the SPI module and maps it onto pins RB5, RB6 and RB7.
 *   2. Self-test: sends the EEPROM "write enable" and reads its status register: bit 1 (WEL) must be 1.
 *      Then sends "write disable": WEL must be 0 again. This proves the chip is listening and answering.
 *   3. Forever: shows the EEPROM's status register on the eight LEDs, once with write enabled (LED 1 lit,
 *      value 0x02) and once with it disabled (all LEDs off). The heartbeat LED changes every second.
 *
 * Fault codes on the heartbeat LED (RA0):
 *   1 blink  = after "write enable" the status did not show WEL (the EEPROM is not answering)
 *   2 blinks = after "write disable" the status still showed WEL (the data line is stuck HIGH)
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

/* ---- The 25LC1024 EEPROM (128 KB, chip select = RB4) ---------------------- */
#define EE_READ   0x03     /* read data                          */
#define EE_WRITE  0x02     /* write data (needs "write enable")  */
#define EE_WRDI   0x04     /* write disable                      */
#define EE_RDSR   0x05     /* read status register               */
#define EE_WREN   0x06     /* write enable                       */

static void eeSelect(void)   { LATB &= ~CS_EEPROM; }
static void eeDeselect(void) { LATB |= CS_EEPROM;  }

/* A one-byte command such as "write enable". The chip runs it when the chip select goes back HIGH. */
static void eeCommand(unsigned char command)
{
    eeSelect();
    spiTransfer(command);
    eeDeselect();
}

/* Status register: bit 0 = WIP ("write in progress"), bit 1 = WEL ("write enable latch"). */
static unsigned char eeStatus(void)
{
    unsigned char status;
    eeSelect();
    spiTransfer(EE_RDSR);
    status = spiTransfer(0x00);                  /* send anything; the chip answers with the status */
    eeDeselect();
    return status;
}

int main(void)
{
    setup();
    spiSetup();

    eeCommand(EE_WREN);
    if (!(eeStatus() & 0x02)) fault(1);          /* WEL (write-enable latch) must now be 1 */
    eeCommand(EE_WRDI);
    if (eeStatus() & 0x02)    fault(2);          /* ...and 0 again                         */

    while (1)
    {
        eeCommand(EE_WREN);
        showLeds(eeStatus());                    /* 0x02: LED 1 lit    */
        LATA ^= HEARTBEAT;
        __delay_ms(1000);

        eeCommand(EE_WRDI);
        showLeds(eeStatus());                    /* 0x00: all LEDs off */
        LATA ^= HEARTBEAT;
        __delay_ms(1000);
    }
}
```
<!-- /code -->

What to read first: `main()` at the bottom (fifteen lines). Then `spiSetup()` and `spiTransfer()`, then the EEPROM functions.

* `spiSetup()` unlocks the pin mapping, connects the three SPI signals, locks it again, and sets the SPI module to **master, mode 0, 1 MHz**. The constant `0x013E` is explained bit by bit in the comment above it.
* `spiTransfer()` is the whole of SPI in three lines: write the byte, wait for a byte to arrive, read it.
* `eeCommand()` pulls the chip select LOW, sends the command byte, and pushes it HIGH again. The chip carries out one-byte commands like WREN **when the chip select goes HIGH**.
* `eeStatus()` sends RDSR and reads the answer.

## 7. Pass check

* [ ] **LED 1** (the second LED in the row) lights for one second, then all eight LEDs are off for one second, and so on. The lit pattern is `0x02` = WEL set: "write enabled".
* [ ] The heartbeat LED (RA0) changes state every second.

### Fault codes (the heartbeat LED is talking to you)

| Blinks, pause, repeat | Meaning                                                                       | Look at                                                                   |
| :-------------------: | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
|         **1**         | after "write enable" the status did not show WEL: the EEPROM is not answering | power and WP/HOLD on the EEPROM; SCK, SI and SO wires; chip select on RB4 |
|         **2**         | after "write disable" WEL was still set: the data line is stuck HIGH          | SO wire (EEPROM pin 2 to PIC pin 16); something else driving that wire    |

## 8. If it does not work

| What you see              | Most likely cause                                   | What to do                                                                                               |
| ------------------------- | --------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Fault 1                   | the three SPI wires are neighbours and easy to swap | SCK ↔ pin 14, **SDO ↔ pin 15 to the EEPROM's SI (pin 5)**, **SDI ↔ pin 16 from the EEPROM's SO (pin 2)** |
| Fault 1, wires right      | WP or HOLD floating                                 | pins 3 and 7 to 3.3 V                                                                                    |
| Fault 2                   | SO not connected, so the line floats high           | check pin 2 to pin 16                                                                                    |
| "Target device not found" | the programmer                                      | as Month 5: **PICkit VDD lead to the 3.3 V rail**, PGED1 on pin 4, PGEC1 on pin 5                        |
| LEDs very dim             | 680 Ω resistors instead of 330 Ω                    | use 330 Ω                                                                                                |

## 9. Try this

* Send **WREN** but never **WRDI**: the LEDs stay on `0x02`. Now send a **WRITE** of one byte (see Build 3) and watch the status change.
* Change `SPI1CON1` from `0x013E` to `0x003E` (which turns off the "CKE" bit, the clock-edge setting). **Predict first:** will the EEPROM still answer? Then test it. Why does the SPI mode matter?
* Read the datasheet's table of **status register** bits. Which other bits are there, and what do they do?

<details>
<summary>Answer: WREN without WRDI</summary>

The program sends `WREN` once and never sends `WRDI`, so the write-enable latch stays set and LED 1 stays on. Then it `WRITEs` a single byte: while the chip is storing, WIP (bit 0) reads 1, so the LEDs briefly show `0x03`, and once the chip finishes they settle back on `0x02` because the latch was never cleared.

<!-- code:code/month-06-build-1-hello-spi/try-this-1/main.c -->

</details>

[← Month 6](README.md) · [Next: Build 2 →](month-06-build-2-sram.md)
