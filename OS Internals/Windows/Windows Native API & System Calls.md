---
title: "Windows Native API & System Calls"
aliases: ["Native API", "NTAPI", "Windows Syscalls", "System Service Dispatch", "KiSystemCall64", "SSDT"]
tags:
  - tree/os
  - cyber/foundations/windows
  - type/concept
  - difficulty/hard
Domain:
  - "[[Windows]]"
Color: "#FFA500"
visual-verified: 2026-10-13
---

# 🪟 Windows Native API & System Calls

> [!abstract] Note of [[Windows]]
> Every documented Windows API that needs the kernel ends in a 24-byte stub in `ntdll.dll` that loads a service number and executes one `syscall` instruction. This note follows that number across the privilege boundary to the kernel routine it selects, shows where validation actually happens, and explains why security products watch the stub — and why the kernel, not the stub, is where enforcement lives.

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## Twenty-Four Bytes Between a Program and the Kernel

> *When `ledgerview.exe` on `WS-014` opens a file and execution reaches `ntdll!NtCreateFile`, how much code runs in user mode before the processor is in the kernel — and how much of it checks the arguments?*
>
> Hold your answer — the section below is the response.

Here is the whole of `ntdll!NtCreateFile`, disassembled in WinDbg attached to `ledgerview.exe`:

```text
0:000> u ntdll!NtCreateFile L8
ntdll!NtCreateFile:
00007ffc`8f46d8a0 4c8bd1          mov     r10,rcx
00007ffc`8f46d8a3 b855000000      mov     eax,55h
00007ffc`8f46d8a8 f604250803fe7f01 test    byte ptr [SharedUserData+0x308 (00000000`7ffe0308)],1
00007ffc`8f46d8b0 7503            jne     ntdll!NtCreateFile+0x15 (00007ffc`8f46d8b5)
00007ffc`8f46d8b2 0f05            syscall
00007ffc`8f46d8b4 c3              ret
00007ffc`8f46d8b5 cd2e            int     2Eh
00007ffc`8f46d8b7 c3              ret
```

That is the answer: four instructions, then `syscall`. Twenty-four bytes in total, and **none of them inspects a single argument**. The file name, the access mask, the buffer pointers — all eleven parameters of `NtCreateFile` pass through untouched. Every check that decides whether the call succeeds happens on the other side of that `syscall`.

This is the **Native API**: the set of `Nt*` functions exported by `ntdll.dll` that form the real interface between user mode and the Windows kernel. The documented Win32 functions — `CreateFileW`, `ReadFile`, `OpenProcess` — live in `kernel32.dll` and `KernelBase.dll`, translate their arguments into Native API form, and end in one of these stubs. Most Native API functions are undocumented or only partly documented, because Microsoft treats them as an implementation detail it is free to change.

The module they live in is the same `ntdll.dll` that the kernel mapped into the process before the loader ran, at the same base the previous note's `!peb` output showed:

```text
0:000> lm m ntdll
start             end                 module name
00007ffc`8f3d0000 00007ffc`8f5c8000   ntdll      (pdb symbols)          C:\ProgramData\dbg\sym\ntdll.pdb\4C1A9E27D1B0F3A6C2E5D8B7A9F04E621\ntdll.pdb
```

`NtCreateFile` at `00007ffc8f46d8a0` sits inside that range, `0x9d8a0` bytes from the start of the image.

An analogy helps at the start: the stub is a numbered slot in a bank's outer wall. The customer writes a form, drops it through the slot labelled 55, and every verification — identity, balance, signature — happens inside the vault. The analogy breaks in one place that turns out to matter for security: the slot is only the *conventional* way in. The `syscall` instruction can be executed by any user-mode code, from anywhere, with any number in `eax`; the wall has as many openings as there are copies of those two bytes. What does not change is the vault — every request still goes through the same kernel checks.

## Reading the Stub Instruction by Instruction

| Bytes | Instruction | Why it is there |
|:--|:--|:--|
| `4c 8b d1` | `mov r10, rcx` | The x64 calling convention passes the first argument in `rcx`, but the `syscall` instruction overwrites `rcx` with the return address. The stub moves the argument to `r10`, where the kernel expects it. |
| `b8 55 00 00 00` | `mov eax, 55h` | The **system service number (SSN)**: the only thing that tells the kernel which service is wanted. The kernel never sees the name `NtCreateFile`. |
| `f6 04 25 08 03 fe 7f 01` | `test byte ptr [7FFE0308h], 1` | Reads `KUSER_SHARED_DATA.SystemCall`, a field in the page the kernel maps read-only into every process at `0x7FFE0000`. On configurations that require the legacy path, the bit is set. |
| `75 03` | `jne +3` | Takes the legacy `int 2Eh` path when that bit is set. |
| `0f 05` | `syscall` | The transition. The processor jumps to the kernel entry point and returns here when the service completes. |
| `c3` | `ret` | Returns the service's `NTSTATUS`, which the kernel left in `rax`. |
| `cd 2e` / `c3` | `int 2Eh` / `ret` | The interrupt-based path, used only when `SystemCall` says so. |

Laid out in memory, the fast path is the first eighteen bytes:

```text
offset  +0 +1 +2 | +3 +4 +5 +6 +7 | +8 ... +F                | +10 +11 | +12 +13 | +14
bytes   4c 8b d1 | b8 55 00 00 00 | f6 04 25 08 03 fe 7f 01   | 75  03  | 0f  05  | c3
        mov r10  | mov eax, SSN   | test SharedUserData bit   | jne     | syscall | ret
```

**The Twin.** Disassemble a completely different service and the shape repeats:

```text
0:000> u ntdll!NtOpenProcess L2
ntdll!NtOpenProcess:
00007ffc`8f46d2c0 4c8bd1          mov     r10,rcx
00007ffc`8f46d2c3 b826000000      mov     eax,26h
```

Opening a file and opening another process look like unrelated operations, and their Win32 wrappers share nothing. Their stubs are byte-for-byte identical except for the immediate in `mov eax`: `55h` versus `26h`. The stubs are generated from one template, and each is 32 bytes (24 of code plus alignment padding), which is why `NtOpenProcess` sits exactly `(0x55 − 0x26) × 0x20 = 0x5E0` bytes before `NtCreateFile`. The lesson the comparison carries is the deep one: at the boundary, a Windows system call is **a number and a register state**, nothing more. Everything that gives it meaning is on the kernel side.

That is also why the numbers are unstable. Service numbers are assigned when the kernel is built and shift whenever services are added; `NtCreateFile` is `0x55` on the Windows 10 and 11 builds used here and has been other values on other releases. Software that calls documented APIs never notices. Software that hard-codes a number breaks on the next feature update.

## Crossing Into Ring 0: `KiSystemCall64`

The `syscall` instruction does three things in hardware and nothing else: it saves the user `RIP` into `rcx` and `RFLAGS` into `r11`, masks `RFLAGS` with the value in the `IA32_FMASK` register (clearing the interrupt flag, among others), and loads a new `RIP` from the `IA32_LSTAR` model-specific register while switching to privilege level 0. It does **not** switch stacks — the kernel's first instructions run on the user's stack pointer, which is why the entry routine's opening move is `swapgs`, exchanging the user `GS` base for the kernel's per-processor control region so it can find a kernel stack.

The entry point is whatever Windows wrote into `IA32_LSTAR` (MSR `0xC0000082`) at boot. From a kernel debugger attached to `WS-014`:

```text
0: kd> rdmsr c0000082
msr[c0000082] = fffff802`1aa2b140
0: kd> ln fffff802`1aa2b140
(fffff802`1aa2b140)   nt!KiSystemCall64Shadow   |  (fffff802`1aa2b3c0)   nt!KiSystemCall64ShadowCommon
Exact matches:
    nt!KiSystemCall64Shadow (KiSystemCall64Shadow)
```

**The deliberate break:** you would expect the system-call entry point to be `nt!KiSystemCall64`, the routine every description of Windows system calls names. On this machine it is `KiSystemCall64Shadow`. Since the 2018 Meltdown mitigations, Windows on affected processors uses **kernel virtual address shadowing**: user mode runs with a page-table set that maps almost none of the kernel, so the entry point must first switch to the full kernel page tables before it can touch anything else. `KiSystemCall64Shadow` does that switch and then continues into the common path. On processors that are not vulnerable, `LSTAR` points at `KiSystemCall64` directly. The value in the MSR tells you which mitigation the system is running, not merely where the code is.

```mermaid
sequenceDiagram
    autonumber
    participant APP as ledgerview.exe<br/>CreateFileW
    participant KB as KernelBase.dll
    participant ND as ntdll!NtCreateFile<br/>(stub)
    participant CPU as CPU
    participant KE as nt!KiSystemCall64(Shadow)
    participant SV as nt!NtCreateFile<br/>(service)
    APP->>KB: CreateFileW(path, GENERIC_READ, ...)
    KB->>KB: Convert path to NT form, build OBJECT_ATTRIBUTES
    KB->>ND: NtCreateFile(handle out, access, object attributes, ...)
    ND->>CPU: mov r10,rcx · mov eax,55h · syscall
    CPU->>KE: RIP = IA32_LSTAR, CPL 0, rcx = return RIP
    KE->>KE: swapgs, kernel stack, build trap frame,<br/>PreviousMode = UserMode
    KE->>KE: Index KiServiceTable with eax = 0x55
    KE->>SV: Call with arguments from r10, rdx, r8, r9 + user stack
    SV->>SV: Probe user buffers, access checks, I/O
    SV-->>KE: NTSTATUS in rax
    KE-->>ND: sysret to saved RIP
    ND-->>KB: ret (rax = NTSTATUS)
    KB-->>APP: HANDLE or INVALID_HANDLE_VALUE + GetLastError
```

Read the diagram as two halves around step 5. Everything above it is user mode and could, in principle, have been different code producing the same register state. Everything from step 5 down is kernel code the caller cannot alter: the trap frame records that the call came from user mode, and that `PreviousMode` value travels with the request and decides how much the service trusts its arguments.

## Finding the Service: `KiServiceTable` and the Service Number

After the entry routine has saved the user state, the dispatcher uses `eax` to find the service. Bits 0–11 are an index; bit 12 selects the table — 0 for the kernel's own services in `KiServiceTable`, 1 for the graphics services of `win32k.sys`. The number `0x55` therefore means index `0x55` in the kernel table.

On x64 the table does not hold pointers. Each entry is a 32-bit value packing two things:

```text
 31                                            4 3        0
+-----------------------------------------------+----------+
|   signed offset from KiServiceTable (28 bits) | stack    |
|                                               | args     |
+-----------------------------------------------+----------+
   target = KiServiceTable + (entry >> 4)     arguments beyond the four in registers
```

Decoding entry `0x55` by hand:

```text
0: kd> dd nt!KiServiceTable+0x55*4 L1
fffff802`1a8c7c64  0389b507
0: kd> ln nt!KiServiceTable + (0x0389b507 >> 4)
(fffff802`1ac51660)   nt!NtCreateFile   |  (fffff802`1ac51a20)   nt!NtCreateNamedPipeFile
Exact matches:
    nt!NtCreateFile (NtCreateFile)
```

The entry `0389b507` shifted right four bits is `0x389b50`, and the table base plus that offset lands exactly on `nt!NtCreateFile`. The low nibble, `7`, is the number of arguments the dispatcher must copy from the user stack to the kernel stack: `NtCreateFile` takes eleven, the first four arrive in `r10`, `rdx`, `r8` and `r9`, and seven remain. The table encodes that count because the dispatcher copies arguments before it calls the service — it never parses a prototype.

The compact 32-bit format is a deliberate design choice: it halves the table's size compared with 64-bit pointers and, because the offsets are relative, the table needs no relocation fixups wherever the kernel is loaded.

It is also the reason security products on 64-bit Windows do not intercept system calls here. On 32-bit Windows, drivers commonly overwrote table entries to redirect services. On x64, **Kernel Patch Protection** (PatchGuard) periodically verifies critical kernel structures, `KiServiceTable` among them, and stops the system with bug check `0x109 CRITICAL_STRUCTURE_CORRUPTION` if one has been modified. That single decision is why the monitoring layer moved into two other places — documented kernel callbacks, and user-mode hooks in `ntdll` — covered in **Why Security Products Watch `ntdll`, and Where That Stops**.

## `Nt` Versus `Zw`, and Why `PreviousMode` Matters

`ntdll.dll` exports every service twice, once with an `Nt` prefix and once with `Zw`:

```text
0:000> x ntdll!NtCreateFile
00007ffc`8f46d8a0 ntdll!NtCreateFile (NtCreateFile)
0:000> x ntdll!ZwCreateFile
00007ffc`8f46d8a0 ntdll!ZwCreateFile (ZwCreateFile)
```

In user mode the two names are the same address — there is no difference to observe. In the kernel they differ, and the difference is a classic driver bug.

Every system call carries a **`PreviousMode`** value in the current thread: `UserMode` if the request crossed from user mode, `KernelMode` if kernel code made it. Services read it to decide whether to distrust their arguments. With `PreviousMode == UserMode`, a service *probes* every pointer — confirms it lies in user address space and is accessible — and applies full access checks. With `KernelMode`, it assumes the caller is the kernel and skips both.

A kernel-mode caller using a `Zw` routine goes through a small internal dispatcher that sets `PreviousMode` to `KernelMode` before reaching the service. Calling the `Nt` routine directly from a driver leaves `PreviousMode` as whatever the current thread already had — `UserMode` if the driver is running in the context of a user's request. Microsoft's guidance is therefore that drivers use `Zw` routines for their own requests and `Nt` routines only deliberately.

The bug class, which recurs in third-party drivers: a driver receives a user-supplied pointer through an I/O control request and passes it to a `Zw` routine. The `Zw` path sets `PreviousMode` to `KernelMode`, the service skips its probe, and an address the user chose is now trusted as if the kernel had supplied it. Call it **previous-mode confusion** — the request crossed the boundary, but the record of where it came from did not.

## Where the Kernel Says No

Because the stub checks nothing, every refusal comes from the kernel service. A process on `WS-014` asks for its own basic information with a buffer that is too small:

```text
0:000> p
ntdll!NtQueryInformationProcess+0x14:
00007ffc`8f46d134 c3              ret
0:000> r rax
rax=00000000c0000004
0:000> !error c0000004
Error code: (NTSTATUS) 0xc0000004 (3221225476) - The specified information record length does not match the length required for the specified information class.
```

**Why it failed:** the rejection came from `nt!NtQueryInformationProcess` in the kernel, at the argument-validation stage that runs before any data is copied. For the `ProcessBasicInformation` class the service requires a buffer of exactly the size of `PROCESS_BASIC_INFORMATION` — `0x30` bytes on x64 — and it checks the caller's `ProcessInformationLength` against that before probing the buffer. The caller passed a smaller length, so the service returned `STATUS_INFO_LENGTH_MISMATCH` in `rax` without touching the buffer. The `ntdll` stub merely carried that value back: the `ret` at `+0x14` is the end of the stub, and `rax` is exactly what the kernel produced.

`NTSTATUS` values are structured so that a glance gives the severity:

| Top bits | Severity | Example |
|:--|:--|:--|
| `0x0…` | Success | `0x00000000 STATUS_SUCCESS` |
| `0x4…` | Informational | `0x40000000 STATUS_OBJECT_NAME_EXISTS` |
| `0x8…` | Warning | `0x80000005 STATUS_BUFFER_OVERFLOW` |
| `0xC…` | Error | `0xC0000022 STATUS_ACCESS_DENIED` |

Win32 wrappers translate these into the older error codes that `GetLastError` returns, through `RtlNtStatusToDosError`: `STATUS_ACCESS_DENIED` becomes `ERROR_ACCESS_DENIED` (5). The translation loses detail — several `NTSTATUS` values map to one Win32 code — which is why a debugger session that shows the raw `rax` is often more informative than an application's error message.

## Why Security Products Watch `ntdll`, and Where That Stops

With the kernel table off-limits, endpoint security products took the next layer up. A common technique is an **inline hook**: when the product's DLL is loaded into a process, it overwrites the first bytes of selected `ntdll` stubs with a jump into its own code, which inspects the arguments and then performs the original instructions. In the same `ledgerview.exe` on a machine with such a product:

```text
0:000> u ntdll!NtCreateFile L1
ntdll!NtCreateFile:
00007ffc`8f46d8a0 e95b27fdbf      jmp     00007ffc`4f440000
0:000> !chkimg -d ntdll
    00007ffc8f46d8a0-00007ffc8f46d8a4  5 bytes - ntdll!NtCreateFile
	[ 4c 8b d1 b8 55:e9 5b 27 fd bf ]
5 errors : ntdll (00007ffc8f46d8a0-00007ffc8f46d8a4)
```

`!chkimg` compares the module in memory with its file on disk and reports every byte that differs. Here five bytes differ, all at the start of `NtCreateFile`. Before the colon are the original bytes — `mov r10, rcx` and the first two bytes of `mov eax, 55h`. After the colon is `e9` followed by a 32-bit relative displacement: a `jmp` to `0x00007ffc4f440000`, an address in the security product's own DLL. The "5 errors" line is a diff count, not a malfunction.

![[ntdll-syscall-stub.svg|The 24 bytes of ntdll!NtCreateFile at 0x00007ffc8f46d8a0, drawn twice to the same scale. The original stub reads 4c 8b d1 (mov r10, rcx), b8 55 00 00 00 (mov eax, 0x55, the service number), f6 04 25 08 03 fe 7f 01 (test the SystemCall byte in KUSER_SHARED_DATA at 0x7ffe0308), 75 03 (jne to the int 2Eh path), 0f 05 (syscall), c3 (ret), cd 2e (int 2Eh) and c3 (ret). The hooked copy differs only in its first five bytes, which are e9 5b 27 fd bf: a jmp whose 32-bit displacement 0xbffd275b, added to the next instruction at 0x00007ffc8f46d8a5, gives 0x00007ffc4f440000 in the security product's DLL. The hook overwrites mov r10, rcx and the first two bytes of the service-number instruction, and leaves the syscall instruction itself unchanged.]]

Read the two strips against each other. The bytes that changed are the start of the stub, not the `syscall`: the product needs control *before* the transition so it can see the arguments in user mode. The service number itself is partly overwritten, which is why a stub that does not begin with `4c 8b d1 b8` is the recognition cue.

**The Tell:** in a 64-bit process, every unmodified `Nt*` stub in `ntdll` begins `4c 8b d1 b8`. A stub that begins with `e9` (or `ff 25`, an indirect jump) has been patched. `!chkimg` finds all of them at once, and comparing against the file on disk distinguishes a security product's hooks from anything else that modified the image.

The limit of this design follows from the opening analogy. The hook lives in memory the process itself controls, and it intercepts only code that passes through the hooked stub. Code that reaches the kernel by another route, or that restores the original bytes, is not seen by it. The offensive side of that gap — direct and indirect system calls, and unhooking — is covered in **Process Injection & Direct Syscalls** and in **In-Memory Evasion — Unhooking, Sleep Masking & Call-Stack Spoofing**. What matters at the internals level is where the robust telemetry sits:

```mermaid
flowchart TD
    U["User-mode code"] -->|"usual path"| H["ntdll stub<br/>(may be hooked)"]
    U -->|"any other route"| S["syscall instruction"]
    H --> S
    S --> K["KiSystemCall64(Shadow)<br/>dispatch via KiServiceTable"]
    K --> SV["Service routine<br/>probe · access check · object manager"]
    SV --> CB["Kernel callbacks<br/>process · thread · image-load notify,<br/>object-handle callbacks"]
    SV --> TI["ETW providers, including<br/>Microsoft-Windows-Threat-Intelligence"]
    style H fill:#2a2f38,stroke:#9BA3AF
    style CB fill:#1f2a1f,stroke:#51cf66
    style TI fill:#1f2a1f,stroke:#51cf66
```

Everything below the `syscall` box is reached no matter which route the caller took. Kernel callbacks — registered with `PsSetCreateProcessNotifyRoutineEx`, `PsSetCreateThreadNotifyRoutine`, `PsSetLoadImageNotifyRoutine` and `ObRegisterCallbacks` — fire inside the services themselves. The `Microsoft-Windows-Threat-Intelligence` ETW provider reports sensitive operations such as allocating executable memory in another process or queuing user APCs, and it can be consumed only by anti-malware software running as a protected process. Neither depends on `ntdll`.

There is also a cue at the boundary itself. A legitimate system call returns to an address inside `ntdll`'s code section, because that is where the `syscall` instruction lives. A system call whose return address points into a private memory region, or into some other module, did not come through the normal stub. Products that examine the user-mode call stack at a kernel callback, or that use the per-process instrumentation callback, use that discrepancy as a detection signal.

## Security Implications

| Layer | What it can enforce | What it can observe | Who can tamper with it |
|:--|:--|:--|:--|
| Win32 wrapper (`KernelBase.dll`) | Nothing authoritative | Arguments in friendly form | The process |
| `ntdll` stub | Nothing | Arguments at the last user-mode point | The process |
| Kernel service routine | Probing, access checks, object rules | Every call, regardless of route | Only kernel code |
| Kernel callbacks and ETW | Allow or deny some operations; report | Process, thread, image, handle and memory events | Only kernel code (guarded by PatchGuard) |

The design principle the table expresses: **authorization lives in the kernel, observation is spread across layers.** Bypassing `ntdll` never bypasses an access check, because the stub never performed one. It can only bypass a monitor that chose to live in user mode. That is why detection engineering that relies on a single user-mode hook is fragile, and why the stronger signals come from kernel callbacks, Threat-Intelligence ETW and call-stack anomalies at the transition.

For driver developers and reviewers, the recurring kernel-side flaw is previous-mode confusion: passing user-controlled pointers to `Zw` routines, or calling `Nt` routines without understanding which `PreviousMode` will apply. For incident responders, `!chkimg` against `ntdll` in a captured process is a fast way to see which stubs were modified and to compare that list with what the installed security product is expected to hook.

> [!warning] Authorized use
> Debugging other processes, attaching kernel debuggers and inspecting security-product hooks should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Read an `ntdll` system-call stub byte by byte and explain why `rcx` is copied to `r10`, where the service number is, and what the `SharedUserData` test selects.
- Explain why a Windows system call at the boundary is only a service number and a register state, and why service numbers change between builds.
- Describe what the `syscall` instruction does in hardware and why the kernel entry point may be `KiSystemCall64Shadow` rather than `KiSystemCall64`.
- Decode an x64 `KiServiceTable` entry into its target routine and stack-argument count.
- Explain the `Nt`/`Zw` distinction in the kernel, the role of `PreviousMode`, and the previous-mode confusion bug class.
- Attribute an `NTSTATUS` failure to the kernel service that produced it, and read its severity from the top bits.
- Recognise an inline hook on an `ntdll` stub with `u` and `!chkimg`, and explain why kernel callbacks, Threat-Intelligence ETW and call-stack checks are the more robust telemetry.

---
> 🔼 Up: [[Windows]]
