#!/bin/bash
BIN=$HOME/netsnmp-asan/fuzz_out/repro2
for off in 0x1b8649 0x1b2490 0x197a5e 0x149db7; do
  echo "== $off"
  addr2line -f -C -e "$BIN" "$off"
done
