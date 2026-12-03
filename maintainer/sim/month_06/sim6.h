#pragma once
#include <cstdint>
#include <string>
#include <vector>
struct SimEnd {};
struct Event { uint64_t t; int v; };
struct Sim {
    uint64_t now_us = 0, end_us = 0;
    // knobs for the tests
    bool eeprom_present = true, sram_present = true, ee_never_ready = false, ee_corrupt = false, sram_corrupt = false;
    int miso_idle = 0x00;                  // what a read returns when nothing answers
    uint32_t ee_write_us = 5000;           // the EEPROM's busy time after a write
    // the memories
    uint8_t ee[131072], sram[131072];
    uint8_t sram_mode = 0x00;              // powers up in byte mode in this model: the firmware must set the mode itself
    bool wel = false; uint64_t busy_until = 0;
    // observations
    std::vector<Event> led_events, hb_events;
    std::vector<std::string> errors;
    int spi_bytes = 0, routing_errors = 0, mode_errors = 0, ee_page_wraps = 0, pps_writes_while_locked = 0, overruns = 0;
    int ee_writes = 0;
    bool iolock = false;
    struct Press { uint64_t t_down, t_up; bool bounce; };
    std::vector<Press> presses;
    void reset(bool keep_memory = false);
    void run(int (*entry)(void), uint64_t duration_ms);
    void press(uint64_t down_ms, uint64_t up_ms, bool bounce = true);
};
extern Sim sim;
