#!/bin/sh
# Month 6 logic tests. Needs only g++.  Usage:  sh run_tests.sh
cd "$(dirname "$0")" || exit 1
CODE=../../../month-06-spi-memory/code
fail=0
g++ -std=c++17 -I. -c sim_core.cpp -o /tmp/mhc_m6_core.o || exit 1
for b in 1:month-06-build-1-hello-spi 2:month-06-build-2-sram 3:month-06-build-3-fast-and-slow; do
  n=${b%%:*}; d=${b#*:}
  g++ -std=c++17 -x c++ -Dmain=sim_main -I. -Wno-unknown-pragmas -c "$CODE/$d/main.c" -o /tmp/mhc_m6_b$n.o || { echo "COMPILE FAILED: $d"; fail=1; continue; }
  g++ -std=c++17 -I. -DBUILD=$n tests6.cpp /tmp/mhc_m6_b$n.o /tmp/mhc_m6_core.o -o /tmp/mhc_m6_t$n || { fail=1; continue; }
  timeout 120 /tmp/mhc_m6_t$n || fail=1
done
exit $fail
