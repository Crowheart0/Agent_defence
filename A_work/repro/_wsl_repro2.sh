#!/bin/bash
# 重编译 repro（带无缓冲输出）并运行，观察 varbind 结构
set -e
SRC=/mnt/d/files/hwhw/hw/hw4/net-snmp-763e9cd5c005c95729c89085a854f159e88da32c
BUILD=$HOME/netsnmp-asan
clang-18 -g -O1 -fsanitize=address -fno-omit-frame-pointer \
  -I"$BUILD/include" -I"$SRC/include" -I"$SRC/agent/mibgroup" \
  -I"$SRC/agent/mibgroup/agentx" \
  /mnt/d/files/hwhw/hw/hw4/_repro_snmp_pdu_build.c \
  "$SRC/agent/mibgroup/agentx/protocol.c" \
  "$BUILD/snmplib/.libs/libnetsnmp.a" \
  -lm -o "$BUILD/fuzz_out/repro2" 2> "$BUILD/repro2_build.log" \
  || { echo FAIL; tail -20 "$BUILD/repro2_build.log"; exit 1; }
cd "$BUILD/fuzz_out"
ASAN_OPTIONS=detect_leaks=0 ./repro2 2>&1 | head -40
