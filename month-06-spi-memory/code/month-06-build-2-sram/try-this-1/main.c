/*
 * Month 6 - Build 2: The SRAM  (Try this: store a name and scroll it across the LEDs)
 *
 * Chip     : PIC24FJ64GA002-I/SP with a 25LC1024 EEPROM and a 23LC1024 SRAM sharing one SPI bus
 * Compiler : MPLAB XC16
 * Supply   : 3.3 V
 * Clock    : internal 8 MHz oscillator
 *
 * One extra over the build: a short message (a name, in ASCII) is stored in
 * the SRAM and then scrolled across the eight LEDs, one bit at a time, so the
 * letters move left along the row like a sign.
 *
 * The SPI setup and the SRAM helpers are unchanged from the build.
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
 * Button          : RA1 (pin 3), with an external 10k pull-up to 3.3 V (Build 3)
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

/* Where the name lives in the SRAM, and how long it is (without the terminator). */
#define MSG_ADDRESS  0x02000UL
#define MSG_LENGTH   5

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

int main(void)
{
    unsigned char message[MSG_LENGTH] = { 'A', 'D', 'R', 'I', 'A' };
    unsigned int  i;
    unsigned char left, right;

    setup();
    spiSetup();

    sramSetMode(SRAM_SEQUENTIAL_MODE);
    if (sramGetMode() != SRAM_SEQUENTIAL_MODE) fault(1);

    sramWrite(MSG_ADDRESS, message, MSG_LENGTH);     /* store the name in the SRAM */

    i = 0;
    while (1)
    {
        /* Build a 16-bit window: the current character on the left, the next on the right. */
        sramRead(MSG_ADDRESS + i,     &left,  1);
        sramRead(MSG_ADDRESS + (i + 1) % MSG_LENGTH, &right, 1);
        showLeds((unsigned char)((left << 1) | (right >> 7)));

        i++;
        if (i >= MSG_LENGTH) i = 0;

        LATA ^= HEARTBEAT;
        __delay_ms(80);                              /* the scroll speed */
    }
}
