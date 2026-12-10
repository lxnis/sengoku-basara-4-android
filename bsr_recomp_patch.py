#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Static recompilation for Sengoku Basara 4 Sumeragi (CUSA01159) on the gow3_android runtime.

The recompiler and the runtime bridge are B4S-Android's (PotatoRecomp/DeZer04,
https://github.com/PotatoRecomp/B4S-Android, GPL-2.0-or-later): tools/recomp/lifter turns the player's own
eboot into C, tools/recomp/build_module.sh compiles it into recomp.so, runtime/b4s/recomp_bridge.cpp runs
those functions natively from FEX. This script copies the bridge into cpu/recomp/ and connects it to
cpu/guest_cpu_fex.cpp (gow3_android by zFitness, https://github.com/zFitness/gow3_android, GPL-2.0-or-later).

The module is derived from the game: the player makes it from their own dump, it is never in the APK.
Nothing changes unless bsr.env has BSR_RECOMP=1 (the module at <game folder>/../bsr_recomp.so) or
BSR_RECOMP=<path>.

Run from the repo root (dmc_android), after bsr_android_patch.py, with B4S-Android cloned next to it:
    python3 ../bsr_recomp_patch.py
Idempotent, marker `bsr-android-recomp`.
"""
import re
import sys
from pathlib import Path

MARK = 'bsr-android-recomp'
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
B4S = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT.resolve().parent / 'B4S-Android'

NOTICE = '''B4S static recompilation bridge, from B4S-Android by PotatoRecomp/DeZer04
https://github.com/PotatoRecomp/B4S-Android (GPL-2.0-or-later): runtime/b4s/recomp_bridge.{cpp,h,S} and
runtime/recomp/include/b4s_recomp.h, copied by bsr_recomp_patch.py with these changes:
  - b4s_cpu.h here is a small shim: b4s_host_stub is guest_cpu_host_function (cpu/guest_cpu_fex.cpp);
  - the boot file may be G3PROBE5 (gow3_android's name for the same layout as BBPROBE5), and its image size
    may be up to a page below the registered (page-rounded) image;
  - trampolines and the escape helper come from gow3_recomp_code_map (runtime_low_map, then registered
    as guest code with guest_cpu_code);
  - messages go to stdout/stderr only (no liblog).
The generated module (recomp.so) is made from the player's own eboot and is never distributed.
'''

SHIM = '''// SPDX-License-Identifier: GPL-2.0-or-later
// bsr-android-recomp: what recomp_bridge.cpp takes from B4S-Android's b4s_cpu.h, on gow3_android's guest CPU
// (cpu/guest_cpu_fex.cpp implements these).
#ifndef GOW3_B4S_CPU_SHIM_H
#define GOW3_B4S_CPU_SHIM_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
uint64_t b4s_host_stub(const void *fn, const char *name);
void *gow3_recomp_code_map(size_t size, int prot);
uintptr_t runtime_probe_image(uint64_t *size);
#ifdef __cplusplus
}
#endif
#endif
'''

INCLUDE_OLD = '#include "guest_cpu.h"\n'
INCLUDE_NEW = INCLUDE_OLD + ('#include "recomp/b4s_recomp.h"    // bsr-android-recomp: B4S-Android static recompilation\n'
                             '#include "recomp/recomp_bridge.h"\n')

FPCR_OLD = '    low_map = map;\n'
FPCR_NEW = FPCR_OLD + '    asm volatile("mrs %0, fpcr" : "=r"(host_fpcr)); // bsr-android-recomp: FPCR host functions run with\n'

GLOBALS_OLD = 'FEXCore::ArchHelpers::Arm64::UnalignedHandlerType unaligned_type;\n'
GLOBALS_NEW = GLOBALS_OLD + 'uint64_t host_fpcr; // bsr-android-recomp\n'

SYSCALL_OLD = '        Fatal("the game executed a syscall instruction (rip, rax)", rip, s.gregs[FEXCore::X86State::REG_RAX]);\n'
SYSCALL_NEW = ('        // bsr-android-recomp: the trampoline of a recompiled function (cpu/recomp/recomp_bridge.cpp) traps\n'
               '        // with a tagged number; the bridge runs the function natively and sets where FEX continues.\n'
               '        if (const uint64_t tag = s.gregs[FEXCore::X86State::REG_RAX] & 0xFFFFFFFFu;\n'
               '            (tag & ~uint64_t(B4S_RECOMP_ENTRY_MASK)) == B4S_RECOMP_ENTRY_TAG) {\n'
               '            b4s_recomp_enter_from_fex(frame, uint32_t(tag & B4S_RECOMP_ENTRY_MASK));\n'
               '            return;\n'
               '        }\n' + SYSCALL_OLD)

CALL_OLD = ('    static constexpr int arg_regs[6] = {REG_RDI, REG_RSI, REG_RDX, REG_RCX, REG_R8, REG_R9};\n'
            '    GuestThread* t = Current();\n')
CALL_NEW = ('    static constexpr int arg_regs[6] = {REG_RDI, REG_RSI, REG_RDX, REG_RCX, REG_R8, REG_R9};\n'
            '    // bsr-android-recomp: B4S_RECOMP\'s module is loaded and its entries patched before the first guest\n'
            '    // code runs (the image is relocated and patched by then; FEX has compiled nothing).\n'
            '    static std::once_flag recomp_once;\n'
            '    std::call_once(recomp_once, b4s_recomp_bridge_init);\n'
            '    GuestThread* t = Current();\n')

FAULT_OLD = ('            m.pc += *skip;\n'
             '            return 1;\n'
             '        }\n'
             '    }\n'
             '    return 0;\n'
             '}\n')


def fault_new(is_jit_param):
    if is_jit_param:
        body = ('    // bsr-android-recomp: recompiled native code makes its TSO accesses with LDAR/STLR as well; FEX\n'
                '    // emulates an unaligned one in place (IsJIT = false: not JIT code, nothing is backpatched).\n'
                '    if (sig == SIGBUS && info->si_code == BUS_ADRALN && b4s_recomp_owns_pc(m.pc)) {\n'
                '        if (const auto skip = FEXCore::ArchHelpers::Arm64::HandleUnalignedAccess(thread, unaligned_type, m.pc,\n'
                '                                                                                   reinterpret_cast<uint64_t*>(m.regs), false)) {\n'
                '            b4s_recomp_note_unaligned(m.pc);\n'
                '            m.pc += *skip;\n'
                '            return 1;\n'
                '        }\n'
                '    }\n')
    else:
        body = ('    // bsr-android-recomp: this FEX\'s HandleUnalignedAccess has no IsJIT parameter, so an unaligned\n'
                '    // LDAR/STLR in recompiled code cannot be emulated here: the fault goes on (crash report).\n')
    return ('            m.pc += *skip;\n'
            '            return 1;\n'
            '        }\n'
            '    }\n' + body +
            '    return 0;\n'
            '}\n')


EXTERN_OLD = '} // extern "C"\n'
EXTERN_NEW = r'''
// ---- bsr-android-recomp: what cpu/recomp/recomp_bridge.cpp needs from the guest CPU ----
// The game image: the guest code range at the recompiled code's base (B4S_RECOMP_IMAGE_BASE).
uintptr_t runtime_probe_image(uint64_t* size) {
    std::shared_lock lock(code_lock);
    for (const auto& [base, length] : code_ranges) {
        if (base == B4S_RECOMP_IMAGE_BASE) {
            if (size) {
                *size = length;
            }
            return base;
        }
    }
    if (size) {
        *size = 0;
    }
    return 0;
}

// Trampolines and the escape helper: guest-visible memory next to the image, registered as guest code.
void* gow3_recomp_code_map(size_t size, int prot) {
    void* p = low_map ? low_map(size, prot) : nullptr;
    if (p) {
        guest_cpu_code(reinterpret_cast<uintptr_t>(p), size);
    }
    return p;
}

uint64_t b4s_host_stub(const void* fn, const char* name) {
    (void)name;
    return guest_cpu_host_function(const_cast<void*>(fn));
}

// Native code calling an import: is `address` one of the host function stubs?
int b4s_cpu_hle_stub_info(uint64_t address, uint32_t* index, const void** fn, const char** name) {
    const auto base = reinterpret_cast<uint64_t>(stubs);
    if (!stubs || address < base + StubSize || address >= base + StubBytes || (address - base) % StubSize) {
        return 0;
    }
    const uint64_t i = (address - base) / StubSize;
    if (i >= stub_count.load(std::memory_order_acquire) || !stub_functions[i]) {
        return 0;
    }
    *index = uint32_t(i);
    *fn = stub_functions[i];
    *name = "";
    return 1;
}

// Host functions run with the host's FPCR (rounding, flush-to-zero), the guest's is put back after.
void b4s_cpu_hle_begin(uint32_t index, uint64_t call_site, B4SHleScope* scope) {
    uint64_t fpcr;
    asm volatile("mrs %0, fpcr" : "=r"(fpcr));
    scope->outer_hle = nullptr;
    scope->outer_site = call_site;
    scope->guest_fpcr = fpcr;
    scope->switched = fpcr != host_fpcr;
    if (scope->switched) {
        asm volatile("msr fpcr, %0" : : "r"(host_fpcr));
    }
    scope->index = index;
    scope->start = 0;
}

void b4s_cpu_hle_end(const B4SHleScope* scope) {
    uint64_t fpcr;
    asm volatile("mrs %0, fpcr" : "=r"(fpcr));
    if (scope->switched || fpcr != scope->guest_fpcr) {
        asm volatile("msr fpcr, %0" : : "r"(scope->guest_fpcr));
    }
}
} // extern "C"
'''

# bsr-android-recomp-stubs: the host function stubs were the first runtime_low_map allocation, at 0x800000000,
# so the game image came after them; recompiled code addresses the image at B4S_RECOMP_IMAGE_BASE
# (0x800000000). The stubs now go just below that address (still below 1 TiB), the image gets the base.
STUBS_OLD = '    stubs = static_cast<unsigned char*>(map(StubBytes, PROT_READ | PROT_WRITE));\n'
STUBS_NEW = (
    '    { // bsr-android-recomp-stubs: below the image base, so the image is at B4S_RECOMP_IMAGE_BASE\n'
    '#ifndef MAP_FIXED_NOREPLACE\n'
    '#define MAP_FIXED_NOREPLACE 0x100000\n'
    '#endif\n'
    '        void* want = reinterpret_cast<void*>(B4S_RECOMP_IMAGE_BASE - StubBytes - (uint64_t(1) << 20));\n'
    '        void* p = mmap(want, StubBytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);\n'
    '        if (p != MAP_FAILED && p != want) {\n'
    '            munmap(p, StubBytes);\n'
    '        }\n'
    '        stubs = p == want ? static_cast<unsigned char*>(p) : static_cast<unsigned char*>(map(StubBytes, PROT_READ | PROT_WRITE));\n'
    '    }\n')

CMAKE_OLD = 'add_library(gow3cpu SHARED "${GOW3CPU_DIR}/guest_cpu_fex.cpp" "${GOW3CPU_DIR}/host_call_arm64.S")\n'
CMAKE_NEW = ('add_library(gow3cpu SHARED "${GOW3CPU_DIR}/guest_cpu_fex.cpp" "${GOW3CPU_DIR}/host_call_arm64.S"\n'
             '  "${GOW3CPU_DIR}/recomp/recomp_bridge.cpp" "${GOW3CPU_DIR}/recomp/recomp_bridge.S") # bsr-android-recomp\n'
             'target_include_directories(gow3cpu PRIVATE "${GOW3CPU_DIR}" "${GOW3CPU_DIR}/recomp") # bsr-android-recomp\n')

RUN_OLD = '    echo "Basara: B4S pacing: VSync $GOW3_VSYNC'
RUN_NEW = r'''    # bsr-android-recomp: BSR_RECOMP=1 (bsr.env) runs the game's code from the recompiled module the player
    # made from their own eboot (B4S-Android's lifter), at <game folder>/../bsr_recomp.so; BSR_RECOMP=<path>
    # for another place. The bridge copies it into the app's files (/sdcard cannot hold code that runs).
    if [ -n "${BSR_RECOMP:-}" ] && [ "$BSR_RECOMP" != 0 ]; then
        bsr_mod=$BSR_RECOMP
        [ "$bsr_mod" = 1 ] && bsr_mod=$(dirname "${GOW3_GAME_DIR:-/nonexistent}")/bsr_recomp.so
        if [ -f "$bsr_mod" ]; then
            export B4S_RECOMP=$bsr_mod B4S_PRIVATE_DIR=$files B4S_RECOMP_BOOT=$base/data/boot-linked.bin
            echo "Basara: recompiled code from $bsr_mod (BSR_RECOMP)"
        else
            echo "Basara: BSR_RECOMP: no module at $bsr_mod, the game runs under FEX only"
        fi
    fi
''' + RUN_OLD


QUINA_OLD = '    if [ -n "${BSR_RECOMP:-}" ] && [ "$BSR_RECOMP" != 0 ]; then\n'
QUINA_NEW = ('    bsr_quina_mod=$files/quina_b4s/bsr_recomp.so # bsr-android-quina: the module of a personal APK\n'
             '    if [ -f "$bsr_quina_mod" ] && [ "${BSR_RECOMP:-}" != 0 ]; then\n'
             '        BSR_RECOMP=$bsr_quina_mod # wins over a module in Download; BSR_RECOMP=0 in bsr.env still turns it off\n'
             '    fi\n') + QUINA_OLD

def read(path):
    raw = path.read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    return raw.replace('\r\n', '\n'), crlf


def write(path, text, crlf):
    path.write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))


def replace_once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f'STOP: {what}: expected 1 match, found {n}')
    return text.replace(old, new)


def bridge_source(text):
    text = replace_once(text, '#include "b4s_cpu.h"\n',
                        '#include "b4s_cpu.h" // bsr-android-recomp: cpu/recomp/b4s_cpu.h, the shim\n', 'bridge include')
    text = replace_once(
        text,
        'extern "C" __attribute__((weak)) uintptr_t runtime_probe_image(uint64_t* size); // b4s/loader.c: the guest image\n'
        'extern "C" __attribute__((weak)) void* runtime_low_map(size_t size, int prot);  // pcport/runtime_memory.c\n',
        '// bsr-android-recomp: runtime_probe_image and gow3_recomp_code_map are in cpu/guest_cpu_fex.cpp (b4s_cpu.h)\n',
        'bridge runtime declarations')
    text, n = re.subn(r'runtime_low_map \? runtime_low_map\(([^()]*)\) : nullptr', r'gow3_recomp_code_map(\1)', text)
    if n != 2:
        sys.exit(f'STOP: bridge runtime_low_map calls: expected 2, found {n}')
    text = replace_once(text, '!memcmp(magic, "BBPROBE5", 8)',
                        '(!memcmp(magic, "BBPROBE5", 8) || !memcmp(magic, "G3PROBE5", 8))', 'bridge boot file magic')
    # gow3_android registers the image rounded up to pages (guest_cpu_code): the boot file's exact size is at
    # most one page below it.
    text = replace_once(text, 'ok = ok && size == g.image_size && ',
                        'ok = ok && size <= g.image_size && g.image_size - size < 0x10000 && ', 'bridge boot file size')
    text = replace_once(text, '  __android_log_write(error ? ANDROID_LOG_ERROR : ANDROID_LOG_INFO, "B4S/recomp", text);\n', '',
                        'bridge android log')
    text = replace_once(text, '#include <android/log.h>\n', '', 'bridge android log include')
    return ('// bsr-android-recomp: copied from B4S-Android (PotatoRecomp/DeZer04) by bsr_recomp_patch.py; see NOTICE.\n'
            + text)


def main():
    cpu = ROOT / 'cpu'
    if not (cpu / 'guest_cpu_fex.cpp').exists():
        sys.exit('STOP: run from the dmc_android repo root (cpu/guest_cpu_fex.cpp missing)')
    sources = {
        'recomp_bridge.cpp': B4S / 'runtime/b4s/recomp_bridge.cpp',
        'recomp_bridge.h': B4S / 'runtime/b4s/recomp_bridge.h',
        'recomp_bridge.S': B4S / 'runtime/b4s/recomp_bridge.S',
        'b4s_recomp.h': B4S / 'runtime/recomp/include/b4s_recomp.h',
    }
    for name, path in sources.items():
        if not path.exists():
            sys.exit(f'STOP: {path} missing: clone https://github.com/PotatoRecomp/B4S-Android next to dmc_android')
    out = cpu / 'recomp'
    out.mkdir(exist_ok=True)
    for name, path in sources.items():
        text = path.read_text(encoding='utf-8')
        if name == 'recomp_bridge.cpp':
            text = bridge_source(text)
        (out / name).write_text(text, encoding='utf-8')
    (out / 'b4s_cpu.h').write_text(SHIM, encoding='utf-8')
    (out / 'NOTICE').write_text(NOTICE, encoding='utf-8')
    print('cpu/recomp/: B4S-Android recomp bridge copied (recomp_bridge.cpp/.h/.S, b4s_recomp.h, b4s_cpu.h shim, NOTICE)')

    path = cpu / 'gow3cpu.cmake'
    text, crlf = read(path)
    if MARK in text:
        print('cpu/gow3cpu.cmake: already patched')
    else:
        write(path, replace_once(text, CMAKE_OLD, CMAKE_NEW, 'gow3cpu.cmake sources'), crlf)
        print('cpu/gow3cpu.cmake: patched (recomp bridge sources)')

    path = cpu / 'guest_cpu_fex.cpp'
    text, crlf = read(path)
    if MARK in text:
        print('cpu/guest_cpu_fex.cpp: already patched')
    else:
        arm64 = ROOT / 'third_party/FEX/FEXCore/include/FEXCore/Utils/ArchHelpers/Arm64.h'
        decl = arm64.read_text(encoding='utf-8', errors='replace') if arm64.exists() else ''
        m = re.search(r'HandleUnalignedAccess\s*\(([^)]*)\)', decl)
        is_jit = bool(m and m.group(1).count(',') >= 4)
        text = replace_once(text, INCLUDE_OLD, INCLUDE_NEW, 'guest_cpu_fex.cpp include')
        text = replace_once(text, GLOBALS_OLD, GLOBALS_NEW, 'guest_cpu_fex.cpp globals')
        text = replace_once(text, FPCR_OLD, FPCR_NEW, 'guest_cpu_fex.cpp host FPCR')
        text = replace_once(text, SYSCALL_OLD, SYSCALL_NEW, 'guest_cpu_fex.cpp HandleSyscall')
        text = replace_once(text, CALL_OLD, CALL_NEW, 'guest_cpu_fex.cpp guest_cpu_call')
        text = replace_once(text, FAULT_OLD, fault_new(is_jit), 'guest_cpu_fex.cpp guest_cpu_handle_fault')
        if text.count(EXTERN_OLD) != 1:
            sys.exit('STOP: guest_cpu_fex.cpp: expected one closing extern "C"')
        text = text.replace(EXTERN_OLD, EXTERN_NEW)
        write(path, text, crlf)
        print('cpu/guest_cpu_fex.cpp: patched (recomp entries, init, unaligned accesses%s, HLE stubs)'
              % ('' if is_jit else ': NOT emulated, this FEX has no IsJIT parameter'))

    text, crlf = read(path)
    if 'bsr-android-recomp-stubs' in text:
        print('cpu/guest_cpu_fex.cpp (stubs below the image): already patched')
    else:
        write(path, replace_once(text, STUBS_OLD, STUBS_NEW, 'guest_cpu_fex.cpp stubs'), crlf)
        print('cpu/guest_cpu_fex.cpp: patched (host stubs below 0x800000000, the image at the recompiled base)')

    path = ROOT / 'tools/android/device/run-bionic.sh'
    text, crlf = read(path)
    if MARK in text:
        print('tools/android/device/run-bionic.sh: already patched')
    else:
        if RUN_OLD not in text:
            sys.exit('STOP: run-bionic.sh: the Basara pacing block is missing (run bsr_android_patch.py first)')
        write(path, replace_once(text, RUN_OLD, RUN_NEW, 'run-bionic.sh recomp'), crlf)
        print('tools/android/device/run-bionic.sh: patched (BSR_RECOMP in bsr.env)')
    # bsr-android-quina: a personal APK (bsr_android_apk.sh with BSR_PERSONAL=1) installs the player's own module at
    # files/quina_b4s/bsr_recomp.so (QuinaRecomp.java); it is used unless bsr.env says BSR_RECOMP=0. Under /data the
    # bridge loads it in place (no copy at every start).
    text, crlf = read(path)
    if 'bsr-android-quina' in text:
        print('tools/android/device/run-bionic.sh (module of the personal APK): already patched')
    else:
        write(path, replace_once(text, QUINA_OLD, QUINA_NEW, 'run-bionic.sh personal module'), crlf)
        print('tools/android/device/run-bionic.sh: patched (files/quina_b4s/bsr_recomp.so of a personal APK)')


if __name__ == '__main__':
    main()
