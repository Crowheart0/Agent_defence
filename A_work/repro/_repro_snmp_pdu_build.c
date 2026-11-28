/* Lab4 A: 复现 OSS-Fuzz 52465 — snmp_pdu_build 越界写（基于 T029 触发输入） */
#include <net-snmp/net-snmp-config.h>
#include <net-snmp/net-snmp-includes.h>
#include <protocol.h>
#include <stdio.h>
#include <stdlib.h>

static const uint8_t data[] = {
    0x20, 0x0e, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
    0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0xff, 0x20,
    0x5c, 0x00, 0x00, 0x00, 0x46, 0x00, 0x20, 0x20,
    0x0a, 0x00, 0x20, 0x20, 0x02, 0x00, 0x00, 0x00,
    0x20, 0x20, 0x20, 0xff, 0x20, 0x20, 0x20, 0x20,
    0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
    0x20, 0xff, 0x20, 0x20, 0xff, 0x20, 0x20, 0x20,
    0x20, 0x20, 0xff, 0x20, 0x20, 0x20, 0x20, 0x20,
    0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
    0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
    0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
    0x20, 0x20, 0xff, 0x20, 0x20, 0x20, 0x20, 0x20,
    0x20, 0x20, 0x20, 0xff, 0x20, 0x20, 0x20, 0xff,
    0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
};

int main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    netsnmp_pdu *pdu = calloc(1, sizeof(*pdu));
    netsnmp_session session = { .version = AGENTX_VERSION_1 };
    int rc = agentx_parse(&session, pdu, (u_char *) data, sizeof(data));
    printf("agentx_parse rc=%d command=%d vars=%p\n", rc, pdu->command,
           (void *) pdu->variables);
    for (netsnmp_variable_list *v = pdu->variables; v; v = v->next_variable) {
        printf("  var type=0x%02x name_len=%u val_len=%u\n", v->type,
               (unsigned) v->name_length, (unsigned) v->val_len);
        printf("    oid: ");
        for (unsigned k = 0; k < v->name_length; k++)
            printf("%u ", (unsigned) v->name[k]);
        printf("\n    val(hex): ");
        for (unsigned k = 0; k < v->val_len && k < 16; k++)
            printf("%02x ", v->val.string[k]);
        printf("\n");
    }
    oid name[] = { 2, 1, 0 };
    size_t name_len = OID_LENGTH(name);
    snmp_add_var(pdu, name, name_len, (char) data[20], (const char *) data);
    printf("after snmp_add_var(0x%02x): vars=%p\n", data[20],
           (void *) pdu->variables);
    for (netsnmp_variable_list *v = pdu->variables; v; v = v->next_variable) {
        printf("  var type=0x%02x name_len=%u val_len=%u\n", v->type,
               (unsigned) v->name_length, (unsigned) v->val_len);
    }

    size_t build_out_length = 75;
    uint8_t *encoded = malloc(100);
    u_char *end = snmp_pdu_build(pdu, encoded, &build_out_length);
    printf("snmp_pdu_build end=%p start=%p used=%td out_length_remain=%zu\n",
           (void *) end, (void *) encoded, end ? (end - encoded) : -1,
           build_out_length);
    printf("dump: ");
    for (int i = 0; i < 100; i++)
        printf("%02x ", encoded[i]);
    printf("\n");
    snmp_free_pdu(pdu);
    free(encoded);
    printf("done, no crash\n");
    return 0;
}
