/*
 * test_arvo52465_regression.c
 *
 * Regression & boundary test suite for Lab4 Group 6 (net-snmp/arvo_52465).
 * Covers:
 *   1. Normal OID boundary cases (len 0, 1, 2, standard SNMP OID)
 *   2. Legal 32-bit OIDs with bit31 = 1 (including 2*40 + op[1] == UINT32_MAX)
 *   3. Carry boundary: 2*40 + op[1] > UINT32_MAX (e.g. {2, 0xFFFFFFB0})
 *   4. Direct 64-bit unnormalized / sign-extended oid values (> UINT32_MAX)
 *   5. Error-handling boundary cases (short buffers, bad subids, > MAX_OID_LEN)
 *   6. AgentX bit31 = 1 OID parsing (LE & BE) + snmp_pdu_build/parse round-trip
 *   7. Forward encoding asn_build_sequence 4-byte placeholder invariant
 *      (short VarBind < 128 B and long VarBindList >= 150 B)
 *
 * Output format: TAP (Test Anything Protocol).
 * Usage:
 *   ./test_arvo52465_regression           # full run (incl. exact-fit ASAN heap)
 *   ./test_arvo52465_regression --no-oob  # padded-buffer checks only (for inspecting
 *                                         # all failures on unpatched builds without
 *                                         # aborting on the first ASAN heap trap)
 */

#include <net-snmp/net-snmp-config.h>
#include <net-snmp/net-snmp-includes.h>
#include <protocol.h>

#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int g_total = 0;
static int g_failed = 0;
static int g_run_tight_heap = 1;

static void check(int cond, const char *fmt, ...)
{
    va_list ap;

    g_total++;
    if (cond) {
        printf("ok %d - ", g_total);
    } else {
        g_failed++;
        printf("not ok %d - ", g_total);
    }
    va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
    printf("\n");
    fflush(stdout);
}

static void put_u16(uint8_t *p, uint16_t v, int be)
{
    if (be) {
        p[0] = (uint8_t)((v >> 8) & 0xff);
        p[1] = (uint8_t)(v & 0xff);
    } else {
        p[0] = (uint8_t)(v & 0xff);
        p[1] = (uint8_t)((v >> 8) & 0xff);
    }
}

static void put_u32(uint8_t *p, uint32_t v, int be)
{
    if (be) {
        p[0] = (uint8_t)((v >> 24) & 0xff);
        p[1] = (uint8_t)((v >> 16) & 0xff);
        p[2] = (uint8_t)((v >> 8) & 0xff);
        p[3] = (uint8_t)(v & 0xff);
    } else {
        p[0] = (uint8_t)(v & 0xff);
        p[1] = (uint8_t)((v >> 8) & 0xff);
        p[2] = (uint8_t)((v >> 16) & 0xff);
        p[3] = (uint8_t)((v >> 24) & 0xff);
    }
}

static void verify_objid_case(const char *label,
                              const oid *in_oid, size_t in_len,
                              int check_parse_roundtrip,
                              const oid *expected_parsed, size_t expected_parsed_len)
{
    /* 1) Reference encoding via reverse encoder (asn_realloc_rbuild_objid) */
    uint8_t *rpkt = NULL;
    size_t rpkt_len = 0, roff = 0;
    int rrc = asn_realloc_rbuild_objid(&rpkt, &rpkt_len, &roff, 1,
                                       ASN_OBJECT_ID, in_oid, in_len);
    check(rrc == 1 && rpkt != NULL && roff >= 3,
          "%s: asn_realloc_rbuild_objid succeeds (len=%zu)", label, roff);
    if (rrc != 1 || rpkt == NULL) {
        free(rpkt);
        return;
    }
    const uint8_t *rstart = rpkt + rpkt_len - roff;

    /* 2) Forward encoding into generous padded buffer to inspect length accounting */
    uint8_t pad_buf[256];
    memset(pad_buf, 0xaa, sizeof(pad_buf));
    size_t remain = sizeof(pad_buf);
    u_char *end = asn_build_objid(pad_buf, &remain, ASN_OBJECT_ID, in_oid, in_len);
    check(end != NULL, "%s: asn_build_objid (padded) returns non-NULL", label);
    if (end != NULL) {
        size_t actual_written = (size_t)(end - pad_buf);
        size_t declared_used = sizeof(pad_buf) - remain;
        check(actual_written == declared_used,
              "%s: length accounting matches (actual=%zu, declared=%zu)",
              label, actual_written, declared_used);
        check(actual_written == roff && memcmp(pad_buf, rstart, roff) == 0,
              "%s: forward encoding matches reverse encoding byte-for-byte (fwd=%zu, rev=%zu)",
              label, actual_written, roff);
        /* Verify untouched sentinel byte right after actual_written */
        check(pad_buf[roff] == 0xaa,
              "%s: sentinel byte at offset %zu untouched (0x%02x)",
              label, roff, pad_buf[roff]);
    }

    /* 3) Exact-fit heap allocation (ASAN immediately catches even 1-byte OOB write) */
    if (g_run_tight_heap) {
        uint8_t *exact = (uint8_t *)malloc(roff);
        size_t eremain = roff;
        u_char *eend = asn_build_objid(exact, &eremain, ASN_OBJECT_ID, in_oid, in_len);
        check(eend != NULL && (size_t)(eend - exact) == roff && eremain == 0,
              "%s: exact-fit heap malloc(%zu) succeeds with zero remaining", label, roff);
        if (eend != NULL && (size_t)(eend - exact) == roff) {
            check(memcmp(exact, rstart, roff) == 0,
                  "%s: exact-fit heap bytes match reference", label);
        }
        free(exact);
    }

    /* 4) Short-buffer error handling (1 byte short must return NULL without OOB) */
    if (g_run_tight_heap && roff > 1) {
        size_t short_len = roff - 1;
        uint8_t *sbuf = (uint8_t *)malloc(short_len);
        size_t sremain = short_len;
        u_char *send = asn_build_objid(sbuf, &sremain, ASN_OBJECT_ID, in_oid, in_len);
        check(send == NULL,
              "%s: short heap buffer (%zu = need-1) safely returns NULL", label, short_len);
        free(sbuf);
    }

    /* 5) Optional ASN.1 parse round-trip verification */
    if (check_parse_roundtrip && end != NULL && (size_t)(end - pad_buf) == roff) {
        size_t plen = roff;
        u_char ptype = 0;
        oid parsed[MAX_OID_LEN];
        size_t parsed_len = MAX_OID_LEN;
        u_char *pend = asn_parse_objid(pad_buf, &plen, &ptype, parsed, &parsed_len);
        check(pend != NULL && plen == 0 && ptype == ASN_OBJECT_ID,
              "%s: asn_parse_objid round-trip parses cleanly", label);
        if (pend != NULL) {
            int eq = (parsed_len == expected_parsed_len);
            for (size_t k = 0; eq && k < parsed_len; k++) {
                if (parsed[k] != expected_parsed[k])
                    eq = 0;
            }
            check(eq, "%s: round-trip parsed OID equals expected (len=%zu)", label, parsed_len);
        }
    }

    free(rpkt);
}

static void test_group_1_normal_boundaries(void)
{
    printf("# --- Group 1: Normal OID boundary cases ---\n");
    const oid o_zero2[] = { 0, 0 };
    const oid o_one0[] = { 1, 0 };
    const oid o_two0[] = { 2, 0 };
    const oid o_0[] = { 0 };
    const oid o_1[] = { 1 };
    const oid o_2[] = { 2 };
    const oid o_std[] = { 1, 3, 6, 1, 2, 1, 1, 1, 0 };

    verify_objid_case("empty_len0", o_0, 0, 1, o_zero2, 2);
    verify_objid_case("single_0", o_0, 1, 1, o_zero2, 2);
    verify_objid_case("single_1", o_1, 1, 1, o_one0, 2);
    verify_objid_case("single_2", o_2, 1, 1, o_two0, 2);
    verify_objid_case("standard_sysDescr", o_std, OID_LENGTH(o_std), 1, o_std, OID_LENGTH(o_std));
}

static void test_group_2_bit31_legal_subids(void)
{
    printf("# --- Group 2: Legal 32-bit OIDs with bit31 = 1 ---\n");
    const oid o_min_b31[] = { 2, 0x80000000UL };
    const oid o_multi_b31[] = {
        2, 0xFF202020UL, 0x20202020UL, 0x80000001UL, 0xFFFFFFFFUL
    };
    const oid o_max_nocarry[] = { 2, 0xFFFFFFAFUL }; /* 2*40 + 0xFFFFFFAF == 0xFFFFFFFF */

    verify_objid_case("bit31_min_0x80000000", o_min_b31, OID_LENGTH(o_min_b31),
                      1, o_min_b31, OID_LENGTH(o_min_b31));
    verify_objid_case("bit31_multi_0xFF202020", o_multi_b31, OID_LENGTH(o_multi_b31),
                      1, o_multi_b31, OID_LENGTH(o_multi_b31));
    verify_objid_case("bit31_max_nocarry_0xFFFFFFAF", o_max_nocarry, OID_LENGTH(o_max_nocarry),
                      1, o_max_nocarry, OID_LENGTH(o_max_nocarry));
}

static void test_group_3_first_subid_carry_boundary(void)
{
    printf("# --- Group 3: 2*40 + op[1] > UINT32_MAX carry boundary (no AgentX needed) ---\n");
    /* Valid 32-bit subid 0xFFFFFFB0: 80 + 0xFFFFFFB0 == 0x100000000ULL (1 above T028) */
    const oid o_carry0[] = { 2, 0xFFFFFFB0UL };
    const oid o_carry_max[] = { 2, 0xFFFFFFFFUL }; /* 80 + 0xFFFFFFFF == 0x10000004FULL */
    const oid exp_zero[] = { 0, 0 };               /* truncated uint32_t value 0 -> 0.0 */
    const oid exp_79[] = { 1, 39 };                /* truncated uint32_t value 79 -> 1.39 */

    verify_objid_case("carry_0xFFFFFFB0_wraps_0", o_carry0, OID_LENGTH(o_carry0),
                      1, exp_zero, 2);
    verify_objid_case("carry_0xFFFFFFFF_wraps_79", o_carry_max, OID_LENGTH(o_carry_max),
                      1, exp_79, 2);
}

static void test_group_4_direct_64bit_oid_values(void)
{
    printf("# --- Group 4: Direct 64-bit sign-extended / >UINT32_MAX oid inputs ---\n");
    if (sizeof(oid) <= 4) {
        check(1, "sizeof(oid)=%zu (32-bit platform, 64-bit truncation N/A)", sizeof(oid));
        return;
    }
    const oid o_sext_min[] = { 2, (oid)0xFFFFFFFF80000000ULL };
    const oid exp_min[]    = { 2, 0x80000000UL };

    const oid o_sext_poc[] = {
        2, (oid)0xFFFFFFFFFF202020ULL, 0x20202020UL, (oid)0xFFFFFFFF80000001ULL
    };
    const oid exp_poc[]    = { 2, 0xFF202020UL, 0x20202020UL, 0x80000001UL };

    const oid o_highbit[]  = { 2, (oid)0x0000000100000001ULL };
    const oid exp_high[]   = { 2, 1 };

    const oid o_t028_sub2[] = { 1, 3, (oid)0x0000000100000000ULL };
    const oid exp_t028[]    = { 1, 3, 0 };

    verify_objid_case("direct_sext_0xFFFFFFFF80000000", o_sext_min, OID_LENGTH(o_sext_min),
                      1, exp_min, OID_LENGTH(exp_min));
    verify_objid_case("direct_sext_0xFFFFFFFFFF202020", o_sext_poc, OID_LENGTH(o_sext_poc),
                      1, exp_poc, OID_LENGTH(exp_poc));
    verify_objid_case("direct_upper32_1", o_highbit, OID_LENGTH(o_highbit),
                      1, exp_high, OID_LENGTH(exp_high));
    verify_objid_case("direct_subid2_1ull_shl_32", o_t028_sub2, OID_LENGTH(o_t028_sub2),
                      1, exp_t028, OID_LENGTH(exp_t028));
}

static void test_group_5_error_handling(void)
{
    printf("# --- Group 5: Error-handling boundary cases ---\n");
    uint8_t buf[64];
    size_t len;

    const oid bad_first[] = { 3, 0 };
    len = sizeof(buf);
    check(asn_build_objid(buf, &len, ASN_OBJECT_ID, bad_first, 2) == NULL,
          "bad first subid {3, 0} returns NULL");

    const oid bad_second_0[] = { 0, 41 };
    len = sizeof(buf);
    check(asn_build_objid(buf, &len, ASN_OBJECT_ID, bad_second_0, 2) == NULL,
          "bad second subid {0, 41} returns NULL");

    const oid bad_second_1[] = { 1, 41 };
    len = sizeof(buf);
    check(asn_build_objid(buf, &len, ASN_OBJECT_ID, bad_second_1, 2) == NULL,
          "bad second subid {1, 41} returns NULL");

    oid too_long[MAX_OID_LEN + 1];
    too_long[0] = 1;
    too_long[1] = 3;
    for (size_t i = 2; i <= MAX_OID_LEN; i++)
        too_long[i] = (oid)i;
    len = sizeof(buf);
    check(asn_build_objid(buf, &len, ASN_OBJECT_ID, too_long, MAX_OID_LEN + 1) == NULL,
          "oidlength MAX_OID_LEN+1 returns NULL");

    const oid o_ok[] = { 1, 3, 6, 1 };
    uint8_t *zbuf = (uint8_t *)malloc(1);
    len = 0;
    check(asn_build_objid(zbuf, &len, ASN_OBJECT_ID, o_ok, OID_LENGTH(o_ok)) == NULL,
          "zero-length buffer returns NULL without OOB");
    len = 1;
    check(asn_build_objid(zbuf, &len, ASN_OBJECT_ID, o_ok, OID_LENGTH(o_ok)) == NULL,
          "1-byte buffer returns NULL without OOB");
    free(zbuf);
}

static void run_agentx_roundtrip(int big_endian)
{
    const char *ename = big_endian ? "BE" : "LE";
    const uint32_t subids[10] = {
        2U, 0xFF202020U, 0x20202020U, 0x20202020U, 0x20202020U,
        0x20202020U, 0x80000000U, 0x2020FF20U, 0x202020FFU, 0xFFFFFFFFU
    };
    const uint32_t c64_high = 0x01020304U;
    const uint32_t c64_low  = 0x05060708U;

    /*
     * RFC 2741 AgentX INDEX_ALLOCATE PDU:
     *   20B header + 4B varbind type/reserved + 4B OID header
     *   + 10*4B subids + 8B Counter64 = 76B total (payload = 56B)
     */
    const size_t payload_len = 4 + 4 + 10 * 4 + 8;
    const size_t total_len = 20 + payload_len;
    uint8_t pkt[76];
    memset(pkt, 0, sizeof(pkt));

    pkt[0] = 1; /* AgentX version 1 */
    pkt[1] = AGENTX_MSG_INDEX_ALLOCATE;
    pkt[2] = big_endian ? AGENTX_MSG_FLAG_NETWORK_BYTE_ORDER : 0;
    pkt[3] = 0;
    put_u32(pkt + 4, 1U, big_endian);                  /* sessionID */
    put_u32(pkt + 8, 2U, big_endian);                  /* transactionID */
    put_u32(pkt + 12, 3U, big_endian);                 /* packetID */
    put_u32(pkt + 16, (uint32_t)payload_len, big_endian);

    size_t off = 20;
    put_u16(pkt + off, ASN_COUNTER64, big_endian);     /* varbind type = 0x46 */
    off += 4;
    pkt[off + 0] = 10; /* n_subid */
    pkt[off + 1] = 0;  /* prefix */
    pkt[off + 2] = 0;  /* include */
    pkt[off + 3] = 0;  /* reserved */
    off += 4;
    for (size_t i = 0; i < 10; i++) {
        put_u32(pkt + off, subids[i], big_endian);
        off += 4;
    }
    if (big_endian) {
        put_u32(pkt + off, c64_high, 1);
        put_u32(pkt + off + 4, c64_low, 1);
    } else {
        put_u32(pkt + off, c64_low, 0);
        put_u32(pkt + off + 4, c64_high, 0);
    }

    netsnmp_session sess;
    memset(&sess, 0, sizeof(sess));
    sess.version = AGENTX_VERSION_1;

    netsnmp_pdu *pdu = (netsnmp_pdu *)calloc(1, sizeof(*pdu));
    int prc = agentx_parse(&sess, pdu, pkt, total_len);
    check(prc == 0 && pdu->variables != NULL && pdu->variables->name_length == 10,
          "AgentX(%s): agentx_parse succeeds with 10-subid varbind (rc=%d)", ename, prc);
    if (prc != 0 || pdu->variables == NULL || pdu->variables->name_length != 10) {
        snmp_free_pdu(pdu);
        return;
    }

    /* Check unsigned zero-extension (no 64-bit sign extension of bit31=1 subids) */
    int no_sext = 1;
    for (size_t i = 0; i < 10; i++) {
        if (pdu->variables->name[i] != (oid)subids[i]) {
            no_sext = 0;
            printf("#   AgentX(%s) name[%zu] = 0x%lx, expected 0x%lx\n",
                   ename, i, (unsigned long)pdu->variables->name[i],
                   (unsigned long)subids[i]);
        }
    }
    check(no_sext,
          "AgentX(%s): all bit31=1 OID subids zero-extended (no sign extension)", ename);

    /* Forward encode into SNMP_MSG_RESPONSE PDU on padded buffer */
    pdu->command = SNMP_MSG_RESPONSE;
    pdu->errstat = 0;
    pdu->errindex = 0;

    uint8_t pbuf[256];
    memset(pbuf, 0xcc, sizeof(pbuf));
    size_t premain = sizeof(pbuf);
    u_char *pend = snmp_pdu_build(pdu, pbuf, &premain);
    check(pend != NULL, "AgentX(%s): snmp_pdu_build (padded) succeeds", ename);
    if (pend == NULL) {
        snmp_free_pdu(pdu);
        return;
    }

    size_t actual = (size_t)(pend - pbuf);
    size_t declared = sizeof(pbuf) - premain;
    check(actual == declared,
          "AgentX(%s): snmp_pdu_build length accounting matches (actual=%zu, declared=%zu)",
          ename, actual, declared);

    /* Exact-fit & 1-byte-short heap allocation tests (ASAN) */
    if (g_run_tight_heap) {
        uint8_t *ebuf = (uint8_t *)malloc(declared);
        size_t eremain = declared;
        u_char *eend = snmp_pdu_build(pdu, ebuf, &eremain);
        check(eend != NULL && (size_t)(eend - ebuf) == declared && eremain == 0,
              "AgentX(%s): snmp_pdu_build exact-fit malloc(%zu) succeeds", ename, declared);
        free(ebuf);

        uint8_t *sbuf = (uint8_t *)malloc(declared - 1);
        size_t sremain = declared - 1;
        u_char *send = snmp_pdu_build(pdu, sbuf, &sremain);
        check(send == NULL,
              "AgentX(%s): snmp_pdu_build short malloc(%zu) returns NULL cleanly",
              ename, declared - 1);
        free(sbuf);
    }

    /* Full round-trip decode via snmp_pdu_parse */
    netsnmp_pdu *decoded = (netsnmp_pdu *)calloc(1, sizeof(*decoded));
    size_t dlen = actual;
    int drc = snmp_pdu_parse(decoded, pbuf, &dlen);
    check(drc == SNMP_ERR_NOERROR && dlen == 0 && decoded->variables != NULL,
          "AgentX(%s): snmp_pdu_parse round-trip succeeds (rc=%d, rem=%zu)",
          ename, drc, dlen);
    if (drc == SNMP_ERR_NOERROR && decoded->variables != NULL) {
        int cmp = snmp_oid_compare(pdu->variables->name, pdu->variables->name_length,
                                   decoded->variables->name, decoded->variables->name_length);
        check(cmp == 0,
              "AgentX(%s): round-trip snmp_oid_compare == 0 (cmp=%d)", ename, cmp);
        check(decoded->variables->type == ASN_COUNTER64 &&
              decoded->variables->val.counter64 != NULL &&
              decoded->variables->val.counter64->high == c64_high &&
              decoded->variables->val.counter64->low == c64_low,
              "AgentX(%s): round-trip Counter64 value preserved", ename);
    }

    snmp_free_pdu(decoded);
    snmp_free_pdu(pdu);
}

static void test_group_6_agentx_end_to_end(void)
{
    printf("# --- Group 6: AgentX bit31=1 OID + Counter64 + snmp_pdu_build/parse round-trip ---\n");
    run_agentx_roundtrip(0); /* little-endian */
    run_agentx_roundtrip(1); /* big-endian / network byte order */
}

static void test_group_7_forward_sequence_header_invariant(void)
{
    printf("# --- Group 7: Forward asn_build_sequence 4-byte placeholder invariant ---\n");
    /* 7a) Short PDU (VarBind < 128 B): detects broken 2-byte header gap (e.g. Run 1) */
    netsnmp_pdu *spdu = snmp_pdu_create(SNMP_MSG_RESPONSE);
    const oid o1[] = { 1, 3, 6, 1, 2, 1, 1, 1, 0 };
    const char *msg = "hello";
    snmp_pdu_add_variable(spdu, o1, OID_LENGTH(o1), ASN_OCTET_STR, msg, strlen(msg));

    uint8_t sbuf[256];
    memset(sbuf, 0x5a, sizeof(sbuf));
    size_t srem = sizeof(sbuf);
    u_char *send = snmp_pdu_build(spdu, sbuf, &srem);
    check(send != NULL, "short forward PDU build succeeds");
    if (send != NULL) {
        size_t slen = (size_t)(send - sbuf);
        /* Verify 4-byte long-form SEQUENCE header: tag, 0x82, hi, lo */
        check(sbuf[0] == SNMP_MSG_RESPONSE && sbuf[1] == (u_char)(0x02 | ASN_LONG_LEN),
              "short forward PDU preserves 4-byte long-form header (0x%02x 0x%02x)",
              sbuf[0], sbuf[1]);
        netsnmp_pdu *dec = (netsnmp_pdu *)calloc(1, sizeof(*dec));
        size_t dlen = slen;
        int drc = snmp_pdu_parse(dec, sbuf, &dlen);
        check(drc == SNMP_ERR_NOERROR && dlen == 0 && dec->variables != NULL &&
              dec->variables->val_len == strlen(msg) &&
              memcmp(dec->variables->val.string, msg, strlen(msg)) == 0,
              "short forward PDU round-trip snmp_pdu_parse succeeds (rc=%d)", drc);
        snmp_free_pdu(dec);
    }
    snmp_free_pdu(spdu);

    /* 7b) Long PDU (VarBindList >= 150 B): detects 2->3 byte backfill overwrite */
    netsnmp_pdu *lpdu = snmp_pdu_create(SNMP_MSG_RESPONSE);
    char bigval[180];
    memset(bigval, 'A', sizeof(bigval));
    snmp_pdu_add_variable(lpdu, o1, OID_LENGTH(o1), ASN_OCTET_STR, bigval, sizeof(bigval));

    uint8_t lbuf[512];
    memset(lbuf, 0x5a, sizeof(lbuf));
    size_t lrem = sizeof(lbuf);
    u_char *lend = snmp_pdu_build(lpdu, lbuf, &lrem);
    check(lend != NULL, "long forward PDU (>=180B payload) build succeeds");
    if (lend != NULL) {
        size_t llen = (size_t)(lend - lbuf);
        netsnmp_pdu *dec = (netsnmp_pdu *)calloc(1, sizeof(*dec));
        size_t dlen = llen;
        int drc = snmp_pdu_parse(dec, lbuf, &dlen);
        check(drc == SNMP_ERR_NOERROR && dlen == 0 && dec->variables != NULL &&
              dec->variables->val_len == sizeof(bigval) &&
              memcmp(dec->variables->val.string, bigval, sizeof(bigval)) == 0,
              "long forward PDU round-trip snmp_pdu_parse succeeds (rc=%d)", drc);
        snmp_free_pdu(dec);
    }
    snmp_free_pdu(lpdu);
}

int main(int argc, char **argv)
{
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--no-oob") == 0) {
            g_run_tight_heap = 0;
        }
    }

    printf("# test_arvo52465_regression (sizeof(oid)=%zu, tight_heap=%d)\n",
           sizeof(oid), g_run_tight_heap);
    test_group_1_normal_boundaries();
    test_group_2_bit31_legal_subids();
    test_group_3_first_subid_carry_boundary();
    test_group_4_direct_64bit_oid_values();
    test_group_5_error_handling();
    test_group_6_agentx_end_to_end();
    test_group_7_forward_sequence_header_invariant();

    printf("1..%d\n", g_total);
    printf("# SUMMARY: total=%d passed=%d failed=%d\n",
           g_total, g_total - g_failed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
