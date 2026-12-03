/*
 * Month 6 - Build 3: Fast and slow memory
 *
 * Chip     : PIC24FJ64GA002-I/SP with a 25LC1024 EEPROM and a 23LC1024 SRAM
 * Compiler : MPLAB XC16
 * Supply   : 3.3 V
 * Clock    : internal 8 MHz oscillator
 * Button   : RA1 (pin 3) -> button -> GND (with a 10k pull-up to 3.3 V)
 *
 * What it does:
 *   1. Self-tests both memories (as in Builds 1 and 2).
 *   2. Times how long it takes to store the SAME 256 bytes in each, using timer 1 (one tick = 2 microseconds),
 *      and checks that each memory returns the data correctly.
 *   3. Shows the times on the eight LEDs, in tenths of a millisecond. Each press of the button switches between:
 *        the SRAM time   (heartbeat LED blinks SLOWLY)
 *        the EEPROM time (heartbeat LED blinks FAST)
 *      You will find the EEPROM is roughly three times slower: it must wait for its write cycle.
 *
 * Fault codes on the heartbeat LED (RA0):
 *   1 blink  = a memory is not answering (EEPROM write-enable test, or the SRAM mode register)
 *   2 blinks = the EEPROM's write-enable latch will not clear
 *   3 blinks = data read back differs from the data written
 *   4 blinks = the EEPROM never finished storing (still busy after about 30 ms)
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

/* Write up to 256 bytes that all lie in one 256-byte page (a "page" starts at an address that is a multiple of 256). */
static void eeWritePage(unsigned long address, const unsigned char *data, unsigned int count)
{
    unsigned int i;

    eeCommand(EE_WREN);                          /* every write must be preceded by "write enable" */
    eeSelect();
    spiTransfer(EE_WRITE);
    sendAddress(address);
    for (i = 0; i < count; i++) spiTransfer(data[i]);
    eeDeselect();                                /* the chip starts storing when CS goes HIGH      */
}

/* Wait for the chip to finish storing (up to 6 ms): keep reading the status until WIP is 0. */
static unsigned char eeWaitReady(void)
{
    unsigned int tries;

    for (tries = 0; tries < 1000; tries++)
    {
        if (!(eeStatus() & 0x01)) return 1;
        __delay_us(10);
    }
    return 0;                                    /* still busy after about 30 ms: something is wrong */
}

static void eeRead(unsigned long address, unsigned char *data, unsigned int count)
{
    unsigned int i;

    eeSelect();
    spiTransfer(EE_READ);
    sendAddress(address);
    for (i = 0; i < count; i++) data[i] = spiTransfer(0x00);
    eeDeselect();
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

unsigned char pattern[256];
unsigned char check[256];

static unsigned char sameData(void)
{
    unsigned int i;
    for (i = 0; i < 256; i++) if (check[i] != pattern[i]) return 0;
    return 1;
}

int main(void)
{
    unsigned int i, t0, sramTicks, eepromTicks;
    unsigned char sramTenths, eepromTenths;
    unsigned char showEeprom = 0, down, wasDown = 0, ticks = 0;

    setup();
    spiSetup();
    T1CON = 0x8010;                              /* timer 1 on, counting instruction clock / 8: one tick = 2 microseconds */

    eeCommand(EE_WREN);
    if (!(eeStatus() & 0x02)) fault(1);
    eeCommand(EE_WRDI);
    if (eeStatus() & 0x02)    fault(2);
    sramSetMode(SRAM_SEQUENTIAL_MODE);
    if (sramGetMode() != SRAM_SEQUENTIAL_MODE) fault(1);

    for (i = 0; i < 256; i++) pattern[i] = (unsigned char)i;

    t0 = TMR1;                                   /* --- time the SRAM --- */
    sramWrite(0x02300UL, pattern, 256);
    sramTicks = (unsigned int)(TMR1 - t0);
    for (i = 0; i < 256; i++) check[i] = 0x00;
    sramRead(0x02300UL, check, 256);
    if (!sameData()) fault(3);

    t0 = TMR1;                                   /* --- time the EEPROM (one whole 256-byte page) --- */
    eeWritePage(0x01200UL, pattern, 256);
    if (!eeWaitReady()) fault(4);
    eepromTicks = (unsigned int)(TMR1 - t0);
    for (i = 0; i < 256; i++) check[i] = 0x00;
    eeRead(0x01200UL, check, 256);
    if (!sameData()) fault(3);

    sramTenths   = (unsigned char)(sramTicks / 50);     /* 50 ticks of 2 microseconds = 0.1 millisecond */
    eepromTenths = (unsigned char)(eepromTicks / 50);

    while (1)
    {
        down = ((PORTA & BUTTON) == 0);          /* 0 = pressed (pulled to GND)   */
        if (down && !wasDown) showEeprom = !showEeprom;
        wasDown = down;

        showLeds(showEeprom ? eepromTenths : sramTenths);

        ticks++;                                 /* heartbeat: slow for the SRAM, fast for the EEPROM */
        if (ticks >= (showEeprom ? 12 : 50)) { ticks = 0; LATA ^= HEARTBEAT; }

        __delay_ms(10);
    }
}
