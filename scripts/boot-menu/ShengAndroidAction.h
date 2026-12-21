/* SPDX-License-Identifier: MIT
 * Standalone UEFI entry for the sheng single-slot boot selector.
 * The SPMI helper is from SharkyWoA/UEFI-sheng, MIT-licensed BootResetCore.h.
 */
#define BOOT_RESET_CORE_TYPES
typedef UINT8 uint8_t;
typedef UINT32 uint32_t;
#include "ShengBootResetCore.h"

STATIC UINT64 ShengMenuSmc(UINT64 function, UINT64 count, UINT64 a, UINT64 b, UINT64 *result) {
    register UINT64 x0 __asm__("x0") = function;
    register UINT64 x1 __asm__("x1") = count;
    register UINT64 x2 __asm__("x2") = a;
    register UINT64 x3 __asm__("x3") = b;
    register UINT64 x4 __asm__("x4") = 0;
    register UINT64 x5 __asm__("x5") = 0;
    register UINT64 x6 __asm__("x6") = 0;
    register UINT64 x7 __asm__("x7") = 0;
    __asm__ __volatile__("dsb sy\n\tsmc #0" : "+r"(x0), "+r"(x1), "+r"(x2), "+r"(x3), "+r"(x4), "+r"(x5), "+r"(x6), "+r"(x7) : : "x8", "x9", "x10", "x11", "x12", "x13", "x14", "x15", "x16", "x17", "memory");
    if (result != NULL) *result = x1;
    return x0;
}

STATIC EFI_STATUS ShengMenuFail(EFI_SYSTEM_TABLE *system) {
    if (system->ConOut != NULL) system->ConOut->OutputString(system->ConOut, L"Android boot selector: PMIC mailbox operation failed.\r\n");
    return EFI_DEVICE_ERROR;
}

STATIC EFI_STATUS RunShengAndroid(VOID) {
    EFI_SYSTEM_TABLE *system = gST;
    struct br_arbiter arbiter = {(volatile uint32_t *)(UINTN)0x0c400000, (volatile uint32_t *)(UINTN)0x0c42d000, 0};
    volatile uint32_t *observer = (volatile uint32_t *)(UINTN)0x0c440000;
    volatile uint32_t *channels = (volatile uint32_t *)(UINTN)0x0c500000;
    struct br_found normal, cookie;
    uint8_t before, after;
    uint32_t verified;
    if (br_find(&arbiter, &normal) || normal.owner != 0 || br_find_ppid(&arbiter, BR_SDAM2_PPID, &cookie) || cookie.owner != 0) return ShengMenuFail(system);
    if (br_set_reboot_reason(observer, channels, &arbiter, normal.apid, BR_REBOOT_NORMAL, &before, &after)) return ShengMenuFail(system);
    if (br_set_dualboot_magic(observer, channels, &arbiter, cookie.apid, BR_DUALBOOT_MAGIC, &verified)) {
        (void)br_set_dualboot_magic(observer, channels, &arbiter, cookie.apid, 0, &verified);
        return ShengMenuFail(system);
    }
    __asm__ __volatile__("dsb sy" ::: "memory");
    // Qualcomm's documented SCM reset preparation, as used by the sheng UEFI port.
    UINT64 r1_64 = 0, r1_32 = 0, r1 = 0;
    UINT64 r0_64 = ShengMenuSmc(0xc2000601, 1, 0x02000601, 0, &r1_64);
    UINT64 r0_32 = ShengMenuSmc(0x82000601, 1, 0x02000601, 0, &r1_32);
    UINT64 base = (r0_64 == 0 && r1_64 == 1) ? 0xc2000000 : ((r0_32 == 0 && r1_32 == 1) ? 0x82000000 : 0xc2000000);
    (void)ShengMenuSmc(base | 0x0109, 2, 1, 0, &r1);
    (void)ShengMenuSmc(base | 0x0502, 2, 0x01fd9000, 0, &r1);
    (void)ShengMenuSmc(base | 0x0110, 2, 0x10, 0, &r1);
    (void)ShengMenuSmc(0x84000009, 0, 0, 0, NULL);
    gRT->ResetSystem(EfiResetCold, EFI_SUCCESS, 0, NULL);
    (void)br_set_dualboot_magic(observer, channels, &arbiter, cookie.apid, 0, &verified);
    return EFI_DEVICE_ERROR;
}
