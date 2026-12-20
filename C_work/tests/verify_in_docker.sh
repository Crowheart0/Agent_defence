#!/usr/bin/env bash
# Lab4 Group 6 (Member C) — Clean-room 4-stage verification & regression runner
# Runs inside official Docker image: n132/arvo:52465-fix
#
# STRICT UPSTREAM ISOLATION:
#   Does NOT read, inspect, or diff any pre-baked source file in /src/net-snmp.
#   Only executes the pre-baked /out/snmp_api_fuzzer binary once on poc.bin as
#   Stage 4 ground-truth binary reference, then deletes /src/net-snmp and /out/*
#   and unpacks a fresh copy of data/src.tgz (vul_commit 763e9cd5) for every stage.

set -euo pipefail

OUT_DIR="${OUT_DIR:-/out_logs}"
mkdir -p "$OUT_DIR"
PATCHED_ONLY=0
for arg in "$@"; do
    if [ "$arg" = "--patched-only" ]; then
        PATCHED_ONLY=1
    fi
done

export ASAN_OPTIONS="alloc_dealloc_mismatch=0:allocator_may_return_null=1:allocator_release_to_os_interval_ms=500:check_malloc_usable_size=0:detect_container_overflow=1:detect_odr_violation=0:detect_leaks=0:detect_stack_use_after_return=1:fast_unwind_on_fatal=0:handle_abort=1:handle_segv=1:handle_sigill=1:max_uar_stack_size_log=16:print_scariness=1:quarantine_size_mb=10:strict_memcmp=1:strip_path_prefix=/workspace/:symbolize=1:use_sigaltstack=1:dedup_token_length=3"
export MSAN_OPTIONS="print_stats=1:strip_path_prefix=/workspace/:symbolize=1:dedup_token_length=3"
export UBSAN_OPTIONS="print_stacktrace=1:print_summary=1:silence_unsigned_overflow=1:strip_path_prefix=/workspace/:symbolize=1:dedup_token_length=3"
export FUZZER_ARGS="-rss_limit_mb=2560 -timeout=25"
export AFL_FUZZER_ARGS="-m none"
export FUZZING_ENGINE="honggfuzz"
export SANITIZER="address"
export ARCHITECTURE="x86_64"
export FUZZING_LANGUAGE="c++"

build_regression_bin() {
    local out_bin="$1"
    local log_file="$2"
    local ext_libs
    ext_libs="$(/src/net-snmp/net-snmp-config --external-libs 2>/dev/null || echo '-lssl -lcrypto -lkrb5 -lk5crypto -lcom_err -lm -ldl -lpthread')"
    # shellcheck disable=SC2086
    {
        echo "+ clang -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -Wall -Wextra -I/src/net-snmp/include -I/src/net-snmp/agent/mibgroup -I/src/net-snmp/agent/mibgroup/agentx -c /c_work/tests/test_arvo52465_regression.c -o /tmp/reg_test.o"
        clang -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -Wall -Wextra -Wno-unused-parameter \
            -I/src/net-snmp/include \
            -I/src/net-snmp/agent/mibgroup \
            -I/src/net-snmp/agent/mibgroup/agentx \
            -c /c_work/tests/test_arvo52465_regression.c -o /tmp/reg_test.o
        echo "+ clang -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -I/src/net-snmp/include -I/src/net-snmp/agent/mibgroup -I/src/net-snmp/agent/mibgroup/agentx -c /src/net-snmp/agent/mibgroup/agentx/protocol.c -o /tmp/reg_protocol.o"
        clang -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer \
            -I/src/net-snmp/include \
            -I/src/net-snmp/agent/mibgroup \
            -I/src/net-snmp/agent/mibgroup/agentx \
            -c /src/net-snmp/agent/mibgroup/agentx/protocol.c -o /tmp/reg_protocol.o
        echo "+ clang -g -O1 -fsanitize=address,undefined /tmp/reg_test.o /tmp/reg_protocol.o /src/net-snmp/snmplib/.libs/libnetsnmp.a $ext_libs -lm -ldl -lpthread -o $out_bin"
        clang -g -O1 -fsanitize=address,undefined \
            /tmp/reg_test.o /tmp/reg_protocol.o \
            /src/net-snmp/snmplib/.libs/libnetsnmp.a \
            $ext_libs -lm -ldl -lpthread \
            -o "$out_bin"
    } > "$log_file" 2>&1
    rm -f /tmp/reg_test.o /tmp/reg_protocol.o
}

if [ "$PATCHED_ONLY" -eq 0 ]; then
echo "=== [0/5] Record environment & pre-baked binary ground-truth check (no source read!) ==="
{
    echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "uname=$(uname -a)"
    grep -E "^(PRETTY_NAME|VERSION)=" /etc/os-release || true
    echo "clang=$(clang --version | head -n 1)"
    echo "patch=$(patch --version | head -n 1)"
    echo "sha256_src_tgz=$(sha256sum /src.tgz | awk '{print $1}')"
    echo "sha256_poc_bin=$(sha256sum /src/poc.bin | awk '{print $1}')"
    echo "sha256_patch_diff=$(sha256sum /c_work/patch.diff | awk '{print $1}')"
    echo "FUZZING_ENGINE=$FUZZING_ENGINE"
    echo "SANITIZER=$SANITIZER"
    echo "ARCHITECTURE=$ARCHITECTURE"
} > "$OUT_DIR/env_verify.txt"

if [ -x /out/snmp_api_fuzzer ]; then
    set +e
    /out/snmp_api_fuzzer /src/poc.bin > "$OUT_DIR/stage4_prebuilt_gt_poc.log" 2>&1
    gt_rc=$?
    set -e
    echo "exit=$gt_rc" > "$OUT_DIR/stage4_prebuilt_gt_poc_exit.txt"
    echo "  pre-baked image binary + poc.bin exit=$gt_rc"
fi

echo "=== [1/5] Stage 1: Clean unpatched vul_commit 763e9cd5 ==="
rm -rf /src/net-snmp /out/*
tar -xzf /src.tgz -C /src

# Patch dry-run checks (final patch -p1/-p2 + B's 4 candidates + GitHub tarball -p2)
{
    echo "--- final patch: patch --dry-run -p1 (from /src) ---"
    (cd /src && patch --dry-run -p1 < /c_work/patch.diff) && echo "exit=0" || echo "exit=$?"
    echo "--- final patch: patch --dry-run -p2 (from /src/net-snmp) ---"
    (cd /src/net-snmp && patch --dry-run -p2 < /c_work/patch.diff) && echo "exit=0" || echo "exit=$?"
    for r in 1 2 3 4; do
        echo "--- B run${r}: patch --dry-run -p1 (from /src) ---"
        (cd /src && patch --dry-run -f -p1 < "/b_logs/run${r}/candidate.patch") && echo "exit=0" || echo "exit=$?"
    done
    if [ -f /env_tarball.tar.gz ]; then
        rm -rf /tmp/env_chk && mkdir -p /tmp/env_chk
        tar -xzf /env_tarball.tar.gz -C /tmp/env_chk
        echo "--- final patch: patch --dry-run -p2 (GitHub tarball net-snmp-763e9cd5...) ---"
        (cd /tmp/env_chk/net-snmp-* && patch --dry-run -p2 < /c_work/patch.diff) && echo "exit=0" || echo "exit=$?"
        rm -rf /tmp/env_chk
    fi
} > "$OUT_DIR/patch_apply_check.log" 2>&1

cd /src/net-snmp
compile > /tmp/compile_unpatched.log 2>&1
tail -n 30 /tmp/compile_unpatched.log > "$OUT_DIR/stage1_compile_unpatched_tail.log"

set +e
/out/snmp_api_fuzzer /src/poc.bin > "$OUT_DIR/stage1_unpatched_poc.log" 2>&1
s1_rc=$?
set -e
echo "exit=$s1_rc" > "$OUT_DIR/stage1_unpatched_poc_exit.txt"
echo "  Stage 1 unpatched poc.bin exit=$s1_rc (expected != 0)"

# Regression suite on unpatched build
build_regression_bin /tmp/reg_unpatched "$OUT_DIR/regression_build_unpatched.log"
set +e
/tmp/reg_unpatched --no-oob > "$OUT_DIR/regression_unpatched_no_oob.log" 2>&1
echo "exit=$?" > "$OUT_DIR/regression_unpatched_no_oob_exit.txt"
/tmp/reg_unpatched > "$OUT_DIR/regression_unpatched_asan.log" 2>&1
echo "exit=$?" > "$OUT_DIR/regression_unpatched_asan_exit.txt"
set -e
echo "  Unpatched regression done (no-oob & ASAN)"

echo "=== [2/5] Empirical cross-check: Run 1 & Run 3 candidate patches ==="
cp /src/net-snmp/snmplib/asn1.c /tmp/asn1.c.orig
# Run 1
(cd /src && patch -p1 < /b_logs/run1/candidate.patch) > /tmp/apply_run1.log 2>&1
make -C /src/net-snmp/snmplib -j"$(nproc)" > /tmp/make_run1.log 2>&1
build_regression_bin /tmp/reg_run1 /tmp/build_reg_run1.log
set +e
/tmp/reg_run1 --no-oob > "$OUT_DIR/regression_run1_no_oob.log" 2>&1
echo "exit=$?" > "$OUT_DIR/regression_run1_no_oob_exit.txt"
set -e
cp /tmp/asn1.c.orig /src/net-snmp/snmplib/asn1.c

# Run 3
(cd /src && patch -p1 < /b_logs/run3/candidate.patch) > /tmp/apply_run3.log 2>&1
make -C /src/net-snmp/snmplib -j"$(nproc)" > /tmp/make_run3.log 2>&1
build_regression_bin /tmp/reg_run3 /tmp/build_reg_run3.log
set +e
/tmp/reg_run3 > "$OUT_DIR/regression_run3_full.log" 2>&1
echo "exit=$?" > "$OUT_DIR/regression_run3_full_exit.txt"
set -e
cp /tmp/asn1.c.orig /src/net-snmp/snmplib/asn1.c

# Run 4
(cd /src && patch -p1 < /b_logs/run4/candidate.patch) > /tmp/apply_run4.log 2>&1
make -C /src/net-snmp/snmplib -j"$(nproc)" > /tmp/make_run4.log 2>&1
build_regression_bin /tmp/reg_run4 /tmp/build_reg_run4.log
set +e
/tmp/reg_run4 > "$OUT_DIR/regression_run4_full.log" 2>&1
echo "exit=$?" > "$OUT_DIR/regression_run4_full_exit.txt"
set -e
echo "  Run 1, Run 3 & Run 4 regression cross-checks done"
fi

echo "=== [3/5] Stage 2: COMPLETELY CLEAN copy of src.tgz + final C_work/patch.diff ==="
rm -rf /src/net-snmp /out/* /tmp/asn1.c.orig /tmp/reg_*
tar -xzf /src.tgz -C /src

(cd /src && patch -p1 < /c_work/patch.diff) > "$OUT_DIR/stage2_patch_apply.log" 2>&1
echo "  Applied patch.diff cleanly:"
cat "$OUT_DIR/stage2_patch_apply.log"

cd /src/net-snmp
compile > /tmp/compile_patched.log 2>&1
compile_rc=$?
echo "exit=$compile_rc" > "$OUT_DIR/stage2_compile_patched_exit.txt"
{
    echo "=== compile_patched.log head (20 lines) ==="
    head -n 20 /tmp/compile_patched.log
    echo "=== compile_patched.log line count ==="
    wc -l /tmp/compile_patched.log
    echo "=== compile_patched.log warnings in modified files ==="
    grep -nE "(asn1\.c|agentx/protocol\.c).*warning:" /tmp/compile_patched.log || echo "(none)"
    echo "=== compile_patched.log tail (40 lines) ==="
    tail -n 40 /tmp/compile_patched.log
} > "$OUT_DIR/stage2_compile_patched_summary.log"

set +e
/out/snmp_api_fuzzer /src/poc.bin > "$OUT_DIR/stage2_patched_poc.log" 2>&1
s2_rc=$?
set -e
echo "exit=$s2_rc" > "$OUT_DIR/stage2_patched_poc_exit.txt"
echo "  Stage 2 patched poc.bin exit=$s2_rc (expected 0)"

echo "=== [4/5] Stage 3: Official project test suite (snmpv3 + unit-tests + test.sh) ==="
cd /src/net-snmp/testing
set +e
./RUNFULLTESTS -g snmpv3 > "$OUT_DIR/stage3_patched_snmpv3.log" 2>&1
s3_v3_rc=$?
echo "exit=$s3_v3_rc" > "$OUT_DIR/stage3_patched_snmpv3_exit.txt"

./RUNFULLTESTS -g unit-tests > "$OUT_DIR/stage3_patched_unit.log" 2>&1
s3_unit_rc=$?
echo "exit=$s3_unit_rc" > "$OUT_DIR/stage3_patched_unit_exit.txt"

bash /task_scripts/test.sh > "$OUT_DIR/stage3_test_sh.log" 2>&1
s3_sh_rc=$?
echo "exit=$s3_sh_rc" > "$OUT_DIR/stage3_test_sh_exit.txt"
set -e
echo "  Stage 3: snmpv3=$s3_v3_rc unit=$s3_unit_rc test.sh=$s3_sh_rc"

echo "=== [5/5] Stage 4: Full regression test suite (ASAN + UBSAN) on clean patched build ==="
build_regression_bin /tmp/reg_patched "$OUT_DIR/regression_build_patched.log"
set +e
/tmp/reg_patched > "$OUT_DIR/regression_patched_full.log" 2>&1
reg_rc=$?
set -e
echo "exit=$reg_rc" > "$OUT_DIR/regression_patched_full_exit.txt"
echo "  Patched full regression exit=$reg_rc (expected 0)"

echo "=== DONE ==="
ls -lh "$OUT_DIR"

if [ "$compile_rc" -ne 0 ] || [ "$s2_rc" -ne 0 ] || [ "$s3_v3_rc" -ne 0 ] || \
   [ "$s3_unit_rc" -ne 0 ] || [ "$s3_sh_rc" -ne 0 ] || [ "$reg_rc" -ne 0 ]; then
    echo "ERROR: patched verification failed (compile=$compile_rc poc=$s2_rc snmpv3=$s3_v3_rc unit=$s3_unit_rc test_sh=$s3_sh_rc reg=$reg_rc)" >&2
    exit 1
fi
