#!/bin/sh
# ATmega328P (Month 7) logic tests. Needs only g++.  Usage:  sh run_tests.sh
cd "$(dirname "$0")" || exit 1
CODE=../../../month-07-hardware-buses-avr/code
fail=0
g++ -std=c++17 -I. -c sim7.cpp -o /tmp/mhc_m7_core.o || exit 1
for b in 1:month-07-avr-build-1-twi-hello 2:month-07-avr-build-2-spi-hello 3:month-07-avr-build-3-sixteen-leds; do
  n=${b%%:*}; d=${b#*:}
  g++ -std=c++17 -x c++ -Dmain=sim_main -I. -Wno-unknown-pragmas -c "$CODE/$d/main.c" -o /tmp/mhc_m7_b$n.o || { echo "COMPILE FAILED: $d"; fail=1; continue; }
  g++ -std=c++17 -I. -DBUILD=$n tests7.cpp /tmp/mhc_m7_b$n.o /tmp/mhc_m7_core.o -o /tmp/mhc_m7_t$n || { fail=1; continue; }
  timeout 60 /tmp/mhc_m7_t$n || fail=1
done
exit $fail
