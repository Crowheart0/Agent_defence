#!/bin/bash
# Lab4 A: 编译 fuzzer（snmplib 已构建，仅链接步骤）
set -e
SRC=/mnt/d/files/hwhw/hw/hw4/net-snmp-763e9cd5c005c95729c89085a854f159e88da32c
BUILD=$HOME/netsnmp-asan
mkdir -p "$BUILD/fuzz_out"
clang-18 -g -O1 -fsanitize=fuzzer,address -fno-omit-frame-pointer \
  -I"$BUILD/include" -I"$SRC/include" -I"$SRC/agent/mibgroup" \
  -I"$SRC/agent/mibgroup/agentx" -I"$SRC/testing/fuzzing" \
  "$SRC/testing/fuzzing/snmp_api_fuzzer.c" \
  "$SRC/agent/mibgroup/agentx/protocol.c" \
  "$BUILD/snmplib/.libs/libnetsnmp.a" \
  -lm -o "$BUILD/fuzz_out/snmp_api_fuzzer" 2> "$BUILD/fuzz_build.log" \
  || { echo FAIL; tail -20 "$BUILD/fuzz_build.log"; exit 1; }
echo FUZZER_OK
ls -la "$BUILD/fuzz_out/"
