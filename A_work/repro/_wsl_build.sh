#!/bin/bash
# Lab4 A: 在 WSL2 中用 ASAN 构建 net-snmp snmplib @ vul_commit + snmp_api_fuzzer
set -e
SRC=/mnt/d/files/hwhw/hw/hw4/net-snmp-763e9cd5c005c95729c89085a854f159e88da32c
BUILD=$HOME/netsnmp-asan
echo "== copy source to linux fs"
rm -rf "$BUILD"
cp -r "$SRC" "$BUILD"
cd "$BUILD"

echo "== configure"
export CC=gcc CXX=g++
export CFLAGS="-g -O1 -fsanitize=address -fno-omit-frame-pointer"
export CXXFLAGS="$CFLAGS"
export LDFLAGS="-fsanitize=address"
./configure \
  --without-openssl \
  --disable-applications \
  --disable-manuals \
  --disable-scripts \
  --disable-embedded-perl \
  --without-perl-modules \
  --disable-perl-cc-checks \
  < /dev/null > configure.log 2>&1 || { tail -30 configure.log; exit 1; }
echo "configure OK"

echo "== make snmplib only"
make -C snmplib -j"$(nproc)" > make_snmplib.log 2>&1 || { tail -40 make_snmplib.log; exit 1; }
echo "snmplib OK"

echo "== build fuzzer (snmplib + agentx protocol.c)"
mkdir -p fuzz_out
clang-18 -g -O1 -fsanitize=fuzzer,address -fno-omit-frame-pointer \
  -I"$BUILD/include" -I"$SRC/include" -I"$SRC/agent/mibgroup" \
  -I"$SRC/testing/fuzzing" \
  "$SRC/testing/fuzzing/snmp_api_fuzzer.c" \
  "$SRC/agent/mibgroup/agentx/protocol.c" \
  "$BUILD/snmplib/.libs/libnetsnmp.a" \
  -lm -o "$BUILD/fuzz_out/snmp_api_fuzzer" 2> fuzz_build.log || { tail -30 fuzz_build.log; exit 1; }
echo "fuzzer built OK"
ls -la fuzz_out/
