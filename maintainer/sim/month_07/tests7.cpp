// ATmega328P Month 7 logic tests. Build with -DBUILD=1|2|3 against the matching main.c
#include "sim7.h"
#include "avr/io.h"
#include <cstdio>
#include <cstdlib>

extern int sim_main(void);

static int fails = 0, passes = 0;
#define CHECK(c, m)                        \
    do                                     \
    {                                      \
        if (c)                             \
            passes++;                      \
        else                               \
        {                                  \
            fails++;                       \
            printf("  FAIL: %s\n", m);     \
        }                                  \
    } while (0)

static bool spaced(const std::vector<Ev7> &e, size_t from, size_t to, uint64_t gap)
{
    for (size_t i = from + 1; i < to && i < e.size(); i++)
        if (e[i].t - e[i - 1].t != gap)
            return false;
    return true;
}

int main()
{
#if BUILD == 1
    printf("Month 7 ATmega328P Build 1 (TWI hello, MCP23008)\n");
    sim7.reset();
    sim7.run(sim_main, 2200);

    CHECK(sim7.mcp23008[0x00] == 0x00, "MCP23008 IODIR set to all outputs");
    CHECK(sim7.i2c_writes >= 2, "GPIO written at least twice");
    CHECK(sim7.i2c_reads >= 1, "IODIR read back over the bus");
    CHECK(sim7.i2c_nacks == 0, "every I2C address was acknowledged");
    CHECK(sim7.spi_cs_transactions == 0, "SPI not used in this build");
    CHECK(sim7.i2c_gpio_events.size() >= 5, "the LED toggles repeatedly");
    bool alt = true;
    for (size_t i = 0; i < sim7.i2c_gpio_events.size(); i++)
        if (sim7.i2c_gpio_events[i].v != (i % 2 ? 0x00 : 0x01))
            alt = false;
    CHECK(alt, "GP0 alternates 1,0,1,0...");
    CHECK(spaced(sim7.i2c_gpio_events, 0, sim7.i2c_gpio_events.size(), 500000),
          "half a second on, half a second off");
    CHECK(sim7.mcp23008[0x0A] == 0x00 || sim7.mcp23008[0x0A] == 0x01,
          "the output latch holds a single LED value");

#elif BUILD == 2
    printf("Month 7 ATmega328P Build 2 (SPI hello, MCP23S17)\n");
    sim7.reset();
    sim7.run(sim_main, 2200);

    CHECK(sim7.mcp23s17[0x00] == 0x00, "MCP23S17 IODIRA set to all outputs");
    CHECK(sim7.spi_writes >= 2, "GPIOA written at least twice");
    CHECK(sim7.spi_reads >= 1, "IODIRA read back over SPI");
    CHECK(sim7.spi_bad_opcodes == 0, "every SPI opcode was 0x40 or 0x41");
    CHECK(sim7.i2c_writes == 0, "I2C not used in this build");
    CHECK(sim7.spi_cs_transactions >= 3, "chip select was used for each transfer");
    CHECK(sim7.spi_gpioa_events.size() >= 5, "the LED toggles repeatedly");
    bool alt = true;
    for (size_t i = 0; i < sim7.spi_gpioa_events.size(); i++)
        if (sim7.spi_gpioa_events[i].v != (i % 2 ? 0x00 : 0x01))
            alt = false;
    CHECK(alt, "GPA0 alternates 1,0,1,0...");
    CHECK(spaced(sim7.spi_gpioa_events, 0, sim7.spi_gpioa_events.size(), 500000),
          "half a second on, half a second off");
    CHECK(sim7.mcp23s17[0x14] == 0x00 || sim7.mcp23s17[0x14] == 0x01,
          "the output latch holds a single LED value");

#else
    printf("Month 7 ATmega328P Build 3 (both buses, 16 LEDs)\n");
    sim7.reset();
    sim7.run(sim_main, 4500);

    CHECK(sim7.mcp23008[0x00] == 0x00, "MCP23008 IODIR set to all outputs");
    CHECK(sim7.mcp23s17[0x00] == 0x00, "MCP23S17 IODIRA set to all outputs");
    CHECK(sim7.i2c_nacks == 0 && sim7.spi_bad_opcodes == 0, "both buses used correctly");
    CHECK(sim7.i2c_gpio_events.size() == sim7.spi_gpioa_events.size(),
          "both expanders are updated together");

    size_t n = sim7.i2c_gpio_events.size();
    CHECK(n >= 33, "at least one full fill-and-empty cycle");

    bool fill = true, empty = true;
    uint16_t want = 0x0000;
    for (size_t i = 0; i < n && i < 16; i++)
    {
        want = (uint16_t)((want << 1) | 1);
        uint16_t got = (uint16_t)(sim7.i2c_gpio_events[i].v | (sim7.spi_gpioa_events[i].v << 8));
        if (got != want)
            fill = false;
    }
    CHECK(fill, "the first 16 steps fill 0x0001 to 0xFFFF, one LED at a time");

    for (size_t i = 16; i < n && i < 32; i++)
    {
        want = (uint16_t)(want << 1);
        uint16_t got = (uint16_t)(sim7.i2c_gpio_events[i].v | (sim7.spi_gpioa_events[i].v << 8));
        if (got != want)
            empty = false;
    }
    CHECK(empty, "the next 16 steps empty 0xFFFE back to 0x0000");

    CHECK(spaced(sim7.i2c_gpio_events, 0, 32, 120000), "one step every 120 ms");
    CHECK(sim7.i2c_gpio_events[0].v == 0x01 && sim7.spi_gpioa_events[0].v == 0x00,
          "D1 is the first LED and D9 the first high-byte LED");
#endif

    printf("%s  (%d checks passed, %d failed)\n", fails ? "FAILED" : "PASS", passes, fails);
    return fails != 0;
}
