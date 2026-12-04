#pragma once
#include <cstdint>
#include <vector>

struct SimEnd7 {};
struct Ev7 { uint64_t t; int v; };

struct Sim7 {
    uint64_t now_us = 0, end_us = 0;

    // the two expanders, as their register files
    uint8_t mcp23008[0x0B];   // 0x00 IODIR ... 0x09 GPIO, 0x0A OLAT
    uint8_t mcp23s17[0x16];   // 0x00 IODIRA ... 0x12 GPIOA, 0x14 OLATA

    // observations
    std::vector<Ev7> i2c_gpio_events;    // every byte written to the MCP23008 GPIO register
    std::vector<Ev7> spi_gpioa_events;   // every byte written to the MCP23S17 GPIOA register
    int i2c_reads = 0, i2c_writes = 0;
    int spi_reads = 0, spi_writes = 0;
    int i2c_nacks = 0, spi_bad_opcodes = 0, spi_cs_transactions = 0;

    void reset();
    void run(int (*entry)(void), uint64_t ms);
};

extern Sim7 sim7;
