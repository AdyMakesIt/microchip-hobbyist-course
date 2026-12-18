/*
 * Month 6 - Build 3: Fast and slow memory  (Try this: measure the write cycle alone)
 *
 * Chip     : PIC24FJ64GA002-I/SP with a 25LC1024 EEPROM and a 23LC1024 SRAM sharing one SPI bus
 * Compiler : MPLAB XC16
 * Supply   : 3.3 V
 * Clock    : internal 8 MHz oscillator
 *
 * One extra over the build: it times the EEPROM's WRITE CYCLE ALONE. The build
 * times the whole write (sending the command, address and 256 data bytes, then
 * waiting for the chip). Here the timer starts only AFTER the last data byte has
 * gone out (CS has gone HIGH), and stops at the end of `eeWaitReady()`, so the
 * number shown is just how long the EEPROM spends storing the page.
 *
 * The SPI setup and all the EEPROM and SRAM helpers are unchanged from the build.
 */

#include <xc.h>

/* ---- Configuration bits: how the chip starts up ------------------------- */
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
 * Button          : RA1 (pin 3), with an external 10k pull-up to 3.3 V
 * SPI chip selects: RB3 (pin 7) = SRAM, RB4 (pin 11) = EEPROM
 * SPI clock       : RB5 (pin 14), which is "RP5"
 * SPI data out    : RB6 (pin 15), which is "RP6"
 * SPI data in     : RB7 (pin 16), which is "RP7"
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
    CLKDIV   = 0x0000;
    AD1PCFG  = 0xFFFF;
    LATA     = 0x0000;
    LATB     = CS_SRAM | CS_EEPROM;
    TRISA    = 0xFFFE;
    TRISB    = (unsigned int)~(CS_SRAM | CS_EEPROM | SCK_PIN | SDO_PIN | LED_MASK);
}

static void spiSetup(void)
{
    __builtin_write_OSCCONL(OSCCON & 0xBF);
    RPINR20 = 0x1F07;
    RPOR2   = (RPOR2 & 0x00FF) | (8u << 8);
    RPOR3   = (RPOR3 & 0xFF00) | 7u;
    __builtin_write_OSCCONL(OSCCON | 0x40);

    SPI1CON1 = 0x013E;
    SPI1CON2 = 0x0000;
    SPI1STAT = 0x8000;
}

static unsigned char spiTransfer(unsigned char out)
{
    SPI1BUF = out;
    while (!(SPI1STAT & 0x0001)) { }
    return (unsigned char)SPI1BUF;
}

static void sendAddress(unsigned long address)
{
    spiTransfer((unsigned char)(address >> 16));
    spiTransfer((unsigned char)(address >> 8));
    spiTransfer((unsigned char)address);
}

/* ---- The 25LC1024 EEPROM (128 KB, chip select = RB4) ---------------------- */
#define EE_READ   0x03
#define EE_WRITE  0x02
#define EE_WRDI   0x04
#define EE_RDSR   0x05
#define EE_WREN   0x06

static void eeSelect(void)   { LATB &= ~CS_EEPROM; }
static void eeDeselect(void) { LATB |= CS_EEPROM;  }

static void eeCommand(unsigned char command)
{
    eeSelect();
    spiTransfer(command);
    eeDeselect();
}

static unsigned char eeStatus(void)
{
    unsigned char status;
    eeSelect();
    spiTransfer(EE_RDSR);
    status = spiTransfer(0x00);
    eeDeselect();
    return status;
}

static void eeWritePage(unsigned long address, const unsigned char *data, unsigned int count)
{
    unsigned int i;

    eeCommand(EE_WREN);
    eeSelect();
    spiTransfer(EE_WRITE);
    sendAddress(address);
    for (i = 0; i < count; i++) spiTransfer(data[i]);
    eeDeselect();                                /* the chip starts storing when CS goes HIGH */
}

static unsigned char eeWaitReady(void)
{
    unsigned int tries;

    for (tries = 0; tries < 1000; tries++)
    {
        if (!(eeStatus() & 0x01)) return 1;
        __delay_us(10);
    }
    return 0;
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
#define SR_RDMR   0x05
#define SR_WRMR   0x01
#define SRAM_BYTE_MODE        0x00
#define SRAM_SEQUENTIAL_MODE  0x40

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
    unsigned int i, t0, sramTicks, writeTicks;
    unsigned char sramTenths, writeTenths;
    unsigned char showEeprom = 0, down, wasDown = 0, ticks = 0;

    setup();
    spiSetup();
    T1CON = 0x8010;                              /* timer 1 on: one tick = 2 microseconds */

    eeCommand(EE_WREN);
    if (!(eeStatus() & 0x02)) fault(1);
    eeCommand(EE_WRDI);
    if (eeStatus() & 0x02)    fault(2);
    sramSetMode(SRAM_SEQUENTIAL_MODE);
    if (sramGetMode() != SRAM_SEQUENTIAL_MODE) fault(1);

    for (i = 0; i < 256; i++) pattern[i] = (unsigned char)i;

    t0 = TMR1;                                   /* --- time the SRAM write --- */
    sramWrite(0x02300UL, pattern, 256);
    sramTicks = (unsigned int)(TMR1 - t0);
    for (i = 0; i < 256; i++) check[i] = 0x00;
    sramRead(0x02300UL, check, 256);
    if (!sameData()) fault(3);

    /* --- time ONLY the EEPROM write cycle ---
     * `eeWritePage()` sends the command, address and data and then returns the
     * instant the last byte has gone out (CS HIGH). Start the timer THERE, not
     * before the data, so the 256-byte transfer is not counted. */
    eeWritePage(0x01200UL, pattern, 256);
    t0 = TMR1;                                   /* end of the data: the store is about to begin */
    if (!eeWaitReady()) fault(4);
    writeTicks = (unsigned int)(TMR1 - t0);      /* only the wait = the write cycle */
    for (i = 0; i < 256; i++) check[i] = 0x00;
    eeRead(0x01200UL, check, 256);
    if (!sameData()) fault(3);

    sramTenths   = (unsigned char)(sramTicks / 50);
    writeTenths  = (unsigned char)(writeTicks / 50);

    while (1)
    {
        down = ((PORTA & BUTTON) == 0);
        if (down && !wasDown) showEeprom = !showEeprom;
        wasDown = down;

        showLeds(showEeprom ? writeTenths : sramTenths);

        ticks++;
        if (ticks >= (showEeprom ? 12 : 50)) { ticks = 0; LATA ^= HEARTBEAT; }

        __delay_ms(10);
    }
}
