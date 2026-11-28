#!/bin/bash
# 在 WSL 解压官方 src.tgz 并与 GitHub 同 commit 快照 diff（排除构建产物）
set -e
OFF=/mnt/d/files/hwhw/hw/hw4/net-snmp_arvo_52465
GH=/mnt/d/files/hwhw/hw/hw4/net-snmp-763e9cd5c005c95729c89085a854f159e88da32c
cd "$OFF"
rm -rf net-snmp
tar -xzf "$OFF/projects/net-snmp/arvo_52465/src.tgz" 2>/dev/null || tar -xzf "$OFF/projects/net-snmp/arvo_52465/src.tgz" -C "$OFF" net-snmp 2>/dev/null || true
ls -d net-snmp 2>/dev/null || ls

echo "== diff (exclude build artifacts)"
diff -rq \
  -x '.libs' -x '*.o' -x '*.lo' -x '*.la' -x '*.so*' -x 'Makefile' \
  -x 'net-snmp-config.h' -x 'config.status' -x 'config.log' -x 'libtool' \
  -x '.deps' -x '*.P' \
  "$OFF/net-snmp" "$GH" 2>&1 | head -40
echo "== diff exit summary above (empty = identical)"
