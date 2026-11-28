#!/bin/bash
# 在 asn1.c 的 asn_build_objid 写入循环加调试输出，重建 snmplib + 复现
set -e
BUILD=$HOME/netsnmp-asan
SRC=/mnt/d/files/hwhw/hw/hw4/net-snmp-763e9cd5c005c95729c89085a854f159e88da32c

# 打补丁：在 data += encoded_len; 前插入调试
python3 - <<'EOF'
p = "/root/placeholder"
import os
p = os.path.expanduser("~/netsnmp-asan/snmplib/asn1.c")
s = open(p, encoding="utf-8").read()
needle = """            for (j = encoded_len - 1; j >= 0; j--) {
                data[j] = (objid_val & 0x7f) |
                    (j == encoded_len - 1 ? 0 : 0x80);
                objid_val >>= 7;
            }
            data += encoded_len;"""
add = """            for (j = encoded_len - 1; j >= 0; j--) {
                data[j] = (objid_val & 0x7f) |
                    (j == encoded_len - 1 ? 0 : 0x80);
                objid_val >>= 7;
            }
            fprintf(stderr, "DBG objid i=%d len=%u enc=%u val_now=%lu first=%lu datalen_left=%lu\\n",
                    i, (unsigned)objidlength, encoded_len,
                    (unsigned long)objid_val, (unsigned long)first_objid_val,
                    (unsigned long)*datalength);
            data += encoded_len;"""
assert needle in s, "needle not found"
s = s.replace(needle, add, 1)
open(p, "w", encoding="utf-8").write(s)
print("patched")
EOF

cd "$BUILD"
make -C snmplib -j"$(nproc)" > make2.log 2>&1 || { tail -20 make2.log; exit 1; }
echo "snmplib rebuilt"

clang-18 -g -O1 -fsanitize=address -fno-omit-frame-pointer \
  -I"$BUILD/include" -I"$SRC/include" -I"$SRC/agent/mibgroup" \
  -I"$SRC/agent/mibgroup/agentx" \
  /mnt/d/files/hwhw/hw/hw4/_repro_snmp_pdu_build.c \
  "$SRC/agent/mibgroup/agentx/protocol.c" \
  "$BUILD/snmplib/.libs/libnetsnmp.a" \
  -lm -o "$BUILD/fuzz_out/repro3" 2> repro3.log || { tail -20 repro3.log; exit 1; }

cd "$BUILD/fuzz_out"
ASAN_OPTIONS=detect_leaks=0 ./repro3 2>&1 | grep -E "DBG|oid:|var type|end=|rc=" | head -40
