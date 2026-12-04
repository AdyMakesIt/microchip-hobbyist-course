// Logic simulator for Month 7: an ATmega328P's TWI and SPI peripherals, an MCP23008
// (I2C, 8-bit) and an MCP23S17 (SPI, 16-bit), each following its datasheet protocol.
//
// It checks LOGIC, not electronics: register values, bus sequences, chip-select use,
// read-back and the LED patterns. It cannot tell you whether your wiring is right or
// whether avr-gcc accepts the code on a real toolchain.
#include "avr/io.h"
#include "sim7.h"
#include <cstring>

Reg8 DDRB(R_DDRB), PORTB(R_PORTB), DDRC(R_DDRC), PORTC(R_PORTC), DDRD(R_DDRD), PORTD(R_PORTD);
Reg8 SPCR(R_SPCR), SPSR(R_SPSR), SPDR(R_SPDR);
Reg8 TWBR(R_TWBR), TWSR(R_TWSR), TWDR(R_TWDR), TWCR(R_TWCR);
Sim7 sim7;

// ---------- SPI chip-select state ----------
static int prev_cs = 1;
static bool spi_selected = false;
static int spi_state = 0;            // 0 = opcode, 1 = register, 2 = data
static bool spi_read_mode = false;
static uint8_t spi_ptr = 0, spi_out = 0xFF;

// ---------- TWI state ----------
static bool twi_started = false, twi_read = false, twi_expect_ptr = false;
static uint8_t twi_ptr = 0;
static int twi_index = 0;

// ---------- MCP23008 (I2C, address 0x20) ----------
static uint8_t mcp23008_read(uint8_t r)
{
    if (r >= 0x0B)
        return 0xFF;
    if (r == 0x09) // GPIO reads the pins: outputs follow OLAT, inputs read 0
        return (uint8_t)((sim7.mcp23008[0x0A] & ~sim7.mcp23008[0x00]) | (sim7.mcp23008[0x00] & 0x00));
    return sim7.mcp23008[r];
}
static void mcp23008_write(uint8_t r, uint8_t v)
{
    if (r >= 0x0B)
        return;
    if (r == 0x09)
    {
        sim7.mcp23008[0x0A] = v; // writing GPIO writes the output latch
        sim7.i2c_gpio_events.push_back({sim7.now_us, v});
    }
    else
        sim7.mcp23008[r] = v;
}

// ---------- MCP23S17 (SPI, hardware address 0) ----------
static uint8_t mcp23s17_read(uint8_t r)
{
    if (r >= 0x16)
        return 0xFF;
    if (r == 0x12)
        return (uint8_t)(sim7.mcp23s17[0x14] & ~sim7.mcp23s17[0x00]);
    if (r == 0x13)
        return (uint8_t)(sim7.mcp23s17[0x15] & ~sim7.mcp23s17[0x01]);
    return sim7.mcp23s17[r];
}
static void mcp23s17_write(uint8_t r, uint8_t v)
{
    if (r >= 0x16)
        return;
    if (r == 0x12 || r == 0x14)
    {
        sim7.mcp23s17[0x14] = v;
        sim7.spi_gpioa_events.push_back({sim7.now_us, v});
    }
    else
        sim7.mcp23s17[r] = v;
}

// ---------- one SPI byte ----------
static void spi_cs_begin(void)
{
    spi_selected = true;
    spi_state = 0;
    spi_read_mode = false;
    spi_ptr = 0;
    sim7.spi_cs_transactions++;
}
static uint8_t spi_transfer(uint8_t b)
{
    if (!spi_selected)
        return 0xFF;

    if (spi_state == 0)
    {
        if (b == 0x40 || b == 0x41)
            spi_read_mode = (b & 1) != 0;
        else
        {
            sim7.spi_bad_opcodes++;
            spi_read_mode = false;
        }
        spi_state = 1;
        return 0xFF;
    }
    if (spi_state == 1)
    {
        spi_ptr = (uint8_t)(b & 0x1F);
        if (spi_read_mode)
        {
            spi_out = mcp23s17_read(spi_ptr);
            sim7.spi_reads++;
        }
        spi_state = 2;
        return 0xFF;
    }
    if (spi_read_mode)
    {
        uint8_t r = spi_out;
        spi_ptr = (uint8_t)((spi_ptr + 1) & 0x1F);
        spi_out = mcp23s17_read(spi_ptr);
        sim7.spi_reads++;
        return r;
    }
    mcp23s17_write(spi_ptr, b);
    sim7.spi_writes++;
    spi_ptr = (uint8_t)((spi_ptr + 1) & 0x1F);
    return 0xFF;
}

// ---------- one TWI step ----------
static void twi_step(void)
{
    uint8_t c = TWCR.v;

    if (c & (1 << TWSTA))
    {
        TWSR.v = twi_started ? 0x10 : 0x08; // repeated START / START
        twi_started = true;
        twi_index = 0;
        twi_read = false;
        twi_expect_ptr = false;
        TWCR.v = (1 << TWINT) | (1 << TWEN);
        return;
    }
    if (c & (1 << TWSTO))
    {
        twi_started = false;
        TWSR.v = 0xF8;
        TWCR.v = (1 << TWEN);
        return;
    }
    if (c & (1 << TWINT))
    {
        if (twi_index == 0)
        {
            uint8_t addr = (uint8_t)(TWDR.v >> 1);
            bool rw = (TWDR.v & 1) != 0;
            if (addr == 0x20)
            {
                twi_read = rw;
                twi_expect_ptr = !rw;
                TWSR.v = rw ? 0x40 : 0x18; // SLA+R ACK / SLA+W ACK
            }
            else
            {
                TWSR.v = rw ? 0x48 : 0x20; // not acknowledged
                sim7.i2c_nacks++;
            }
            twi_index = 1;
        }
        else if (!twi_read)
        {
            if (twi_expect_ptr)
            {
                twi_ptr = (uint8_t)(TWDR.v & 0x0F);
                twi_expect_ptr = false;
            }
            else
            {
                mcp23008_write(twi_ptr, TWDR.v);
                sim7.i2c_writes++;
                twi_ptr = (uint8_t)((twi_ptr + 1) & 0x0F);
            }
            TWSR.v = 0x28; // data byte acknowledged
            twi_index++;
        }
        else
        {
            TWDR.v = mcp23008_read(twi_ptr);
            sim7.i2c_reads++;
            twi_ptr = (uint8_t)((twi_ptr + 1) & 0x0F);
            TWSR.v = (c & (1 << TWEA)) ? 0x50 : 0x58; // data received, ACK / NACK
            twi_index++;
        }
        TWCR.v = (1 << TWINT) | (1 << TWEN);
        return;
    }
    TWCR.v = (1 << TWEN);
}

// ---------- register writes ----------
void sim_reg_written(int which)
{
    if (which == R_PORTB)
    {
        int cs = (PORTB.v >> PB2) & 1;
        if (prev_cs && !cs)
            spi_cs_begin();
        prev_cs = cs;
    }
    else if (which == R_SPDR)
    {
        uint8_t received = spi_transfer(SPDR.v);
        SPDR.v = received;
        SPSR.v = (1 << SPIF);
    }
    else if (which == R_TWCR)
    {
        twi_step();
    }
}

void sim_delay_us(unsigned long us)
{
    sim7.now_us += us;
    if (sim7.now_us >= sim7.end_us)
        throw SimEnd7();
}

// ---------- Sim API ----------
void Sim7::reset()
{
    now_us = 0;
    end_us = 0;

    memset(mcp23008, 0, sizeof mcp23008);
    mcp23008[0x00] = 0xFF; // IODIR: inputs at power-up
    memset(mcp23s17, 0, sizeof mcp23s17);
    mcp23s17[0x00] = mcp23s17[0x01] = 0xFF; // IODIRA/B: inputs

    i2c_gpio_events.clear();
    spi_gpioa_events.clear();
    i2c_reads = i2c_writes = spi_reads = spi_writes = 0;
    i2c_nacks = spi_bad_opcodes = spi_cs_transactions = 0;

    DDRB.v = PORTB.v = DDRC.v = PORTC.v = DDRD.v = PORTD.v = 0;
    SPCR.v = SPSR.v = SPDR.v = 0;
    TWBR.v = TWSR.v = TWDR.v = TWCR.v = 0;

    prev_cs = 1;
    spi_selected = false;
    spi_state = 0;
    spi_read_mode = false;
    spi_ptr = 0;
    spi_out = 0xFF;

    twi_started = false;
    twi_read = false;
    twi_expect_ptr = false;
    twi_ptr = 0;
    twi_index = 0;
}

void Sim7::run(int (*entry)(void), uint64_t ms)
{
    end_us = ms * 1000;
    try
    {
        entry();
    }
    catch (SimEnd7 &)
    {
    }
}
