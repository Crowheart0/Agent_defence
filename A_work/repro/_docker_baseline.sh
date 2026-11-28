#!/bin/bash
# 官方环境：完整基线日志落盘（供 results/ 归档）
set -e
LOG=/out_logs
mkdir -p "$LOG"
echo "== replace /src/net-snmp with vul snapshot"
rm -rf /src/net-snmp
tar -xzf /src.tgz -C /src
echo "== compile (official env)"
export ASAN_OPTIONS=alloc_dealloc_mismatch=0:allocator_may_return_null=1:detect_leaks=0:detect_stack_use_after_return=1:handle_abort=1:handle_segv=1:strict_memcmp=1:strip_path_prefix=/workspace/:symbolize=1
export FUZZER_ARGS="-rss_limit_mb=2560 -timeout=25"
export FUZZING_ENGINE=honggfuzz
export SANITIZER=address
export ARCHITECTURE=x86_64
export FUZZING_LANGUAGE=c++
cd /src/net-snmp
compile > "$LOG/compile.log" 2>&1 || { tail -30 "$LOG/compile.log"; exit 1; }
echo "== poc (crash expected)"
set +e
/out/snmp_api_fuzzer /src/poc.bin > "$LOG/poc_run.log" 2>&1
echo "poc exit=$?" > "$LOG/poc_exit.txt"
set -e
echo "== baseline snmpv3"
cd /src/net-snmp/testing
./RUNFULLTESTS -g snmpv3 > "$LOG/baseline_snmpv3.log" 2>&1
echo "snmpv3 exit=$?" > "$LOG/baseline_snmpv3_exit.txt"
echo "== baseline unit-tests"
./RUNFULLTESTS -g unit-tests > "$LOG/baseline_unit.log" 2>&1 || true
echo "== env snapshot"
env | grep -E "FUZZING|SANITIZER|ARCH|CC=|CXX=" > "$LOG/env.txt" || true
cd /src/net-snmp
git init -q 2>/dev/null; git add -A 2>/dev/null; git commit -qm vul_snapshot 2>/dev/null
echo "ALL DONE"
ls -la "$LOG"
