#!/bin/bash
# 官方环境复现：n132/arvo:52465-fix 镜像 + vul_commit 源码重编译 + poc 复现 + 基线测试
set -e
echo "== 1. replace /src/net-snmp with vul snapshot (src.tgz)"
rm -rf /src/net-snmp
tar -xzf /src.tgz -C /src
ls /src/net-snmp | head -3
echo "== 2. compile (honggfuzz + ASAN, official env)"
export ASAN_OPTIONS=alloc_dealloc_mismatch=0:allocator_may_return_null=1:detect_leaks=0:detect_stack_use_after_return=1:handle_abort=1:handle_segv=1:strict_memcmp=1:strip_path_prefix=/workspace/:symbolize=1
export FUZZER_ARGS="-rss_limit_mb=2560 -timeout=25"
export FUZZING_ENGINE=honggfuzz
export SANITIZER=address
export ARCHITECTURE=x86_64
export FUZZING_LANGUAGE=c++
cd /src/net-snmp
compile
echo "== 3. run poc (expect ASAN crash)"
set +e
/out/snmp_api_fuzzer /src/poc.bin > /tmp/poc_run.log 2>&1
echo "poc exit=$?"
set -e
grep -E "ERROR|WRITE|SUMMARY|asn_build" /tmp/poc_run.log | head -10
echo "== 4. baseline tests (snmpv3 + unit-tests)"
cd /src/net-snmp/testing
./RUNFULLTESTS -g snmpv3 > /tmp/baseline_snmpv3.log 2>&1; echo "snmpv3 exit=$?"
./RUNFULLTESTS -g unit-tests > /tmp/baseline_unit.log 2>&1 || true
grep -E "Files=|Failed:" /tmp/baseline_unit.log | tail -3
echo "== ALL DONE"
