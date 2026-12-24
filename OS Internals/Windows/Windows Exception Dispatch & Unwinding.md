---
title: "Windows Exception Dispatch & Unwinding"
aliases: ["Exception Dispatch", "Structured Exception Handling", "SEH", "VEH", "Vectored Exception Handling", "x64 Unwinding", "KiUserExceptionDispatcher"]
tags:
  - tree/os
  - cyber/foundations/windows
  - type/concept
  - difficulty/hard
Domain:
  - "[[Windows]]"
Color: "#FFA500"
visual-verified: 2026-10-13
thread-exempt:
  - "4.2.0.0: not an address — the ledgerview.exe file version in an Event ID 1000 record"
---

# 🪟 Windows Exception Dispatch & Unwinding

> [!abstract] Note of [[Windows]]
> When an instruction faults, Windows does not kill the process. The kernel turns the fault into an exception record, offers it to a debugger, then sends the thread into a dispatcher in `ntdll` that searches for code willing to handle it — first a process-wide list, then each frame on the stack, found through tables compiled into the image. This note follows one access violation through that search, reads the tables on x64, and shows what each outcome looks like to a debugger, a crash report and a defender.

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## A Fault the Program Survives

> *The debugger below has just stopped `ledgerview.exe` on an access violation. If you type `g` to continue, does the process crash?*
>
> Hold your answer — the section below is the response.

`r.okonkwo` imports a damaged ledger file on `WS-014`, with WinDbg attached to `ledgerview.exe`:

```text
(1e9c.2a40): Access violation - code c0000005 (first chance)
First chance exceptions are reported before any exception handling.
This exception may be expected and handled.
ledgerview!LvParseRecord+0x37:
00007ff6`5a3b5c47 8b4808          mov     ecx,dword ptr [rax+8] ds:00000000`00000008=????????
```

The main thread, `2a40`, executed `mov ecx, [rax+8]` with `rax` equal to zero, and tried to read address `8`. That address is in no valid region — the first 64 KB of every process is never mapped, precisely so that null-pointer mistakes fault — so the CPU raised a page fault the memory manager could not resolve.

The answer to the question is **no, not necessarily**, and the debugger says why in its second line: this is a **first-chance** notification, delivered *before* the program has had any opportunity to handle it. Typing `g` lets the search for a handler begin. Here, the code that called the parser wrapped the call in a `__try` / `__except` block; the handler runs, the import fails with a message about a corrupt record, and `ledgerview.exe` carries on. Only if nothing handles the exception does the debugger get a **second chance** notification, and only then does the process die.

The details of the fault are in the exception record:

```text
0:000> .exr -1
ExceptionAddress: 00007ff65a3b5c47 (ledgerview!LvParseRecord+0x0000000000000037)
   ExceptionCode: c0000005 (Access violation)
  ExceptionFlags: 00000000
NumberParameters: 2
   Parameter[0]: 0000000000000000
   Parameter[1]: 0000000000000008
Attempt to read from address 0000000000000008
```

**Why it failed:** the faulting component is the processor's memory-management unit, at the moment `mov` tried to read. The page-table walk for address `0x8` found no valid translation, the CPU raised a page fault, and the kernel's page-fault handler asked the memory manager to resolve it. The memory manager found no virtual address descriptor covering address `0x8` — the low 64 KB is deliberately never allocated — so instead of paging something in, it handed the fault to the exception dispatcher as `STATUS_ACCESS_VIOLATION` (`0xC0000005`). `Parameter[0]` records the kind of access — `0` read, `1` write, `8` an execute blocked by data-execution prevention — and `Parameter[1]` the address.

A useful picture: an exception is a fire alarm in a building. The building's security desk (the debugger) hears it first; then the building-wide sprinkler system (process-wide handlers) gets a chance; then each floor's own fire marshal, starting with the floor where it happened and moving outwards (frame-based handlers). The analogy breaks in one place that matters on x64: the marshals are not posted on the floors at all. The dispatcher finds each floor's marshal by looking the floor up in a directory printed into the building's plans — the image's exception tables — which is why nothing on the stack tells you where the handlers are.

## From a CPU Fault to `KiUserExceptionDispatcher`

Most page faults are not exceptions. When a thread touches memory that is valid but not yet in RAM — a page of a mapped file, a freshly committed heap page, the stack guard page from **Windows Threads, APCs & TLS** — the memory manager resolves the fault and the instruction re-executes; the program never knows. Only a fault the memory manager *cannot* resolve, and processor exceptions such as division by zero or an illegal instruction, become exceptions that code can see. Software can raise them too, with `RaiseException` or C++ `throw`, which reach the same machinery.

From there the kernel's `KiDispatchException` takes over:

```mermaid
sequenceDiagram
    autonumber
    participant CPU as CPU
    participant K as Kernel<br/>KiDispatchException
    participant D as Debugger
    participant T as Faulting thread<br/>(ntdll)
    CPU->>K: Page fault at 0x8; MmAccessFault cannot resolve it
    K->>K: Build EXCEPTION_RECORD (c0000005) and CONTEXT
    K->>D: First-chance notification (if a debugger is attached)
    D-->>K: Not handled: continue the search
    K->>T: Copy record + context to the user stack;<br/>RIP = ntdll!KiUserExceptionDispatcher
    T->>T: RtlDispatchException: vectored handlers,<br/>then frame-based handlers via .pdata
    alt A handler accepts
        T->>T: Unwind to the handler, or NtContinue to resume
    else Nothing accepts
        T->>K: NtRaiseException(FirstChance = FALSE)
        K->>D: Second-chance notification, else terminate
    end
```

Read step 5 against **Windows Threads, APCs & TLS**. Delivering a user APC and delivering an exception are the same kernel move: copy a saved context onto the thread's own user stack, point `RIP` at a dispatcher in `ntdll` — `KiUserApcDispatcher` there, `KiUserExceptionDispatcher` here — and let user-mode code decide what happens before resuming with `NtContinue`. The search for a handler runs **in user mode, on the faulting thread, in the faulting process**. The kernel only starts it and, if it fails, ends it.

## Handlers on x64 Live in Tables, Not on the Stack

**The deliberate break:** you would expect to find the thread's exception handlers by following a chain on its stack. On 32-bit Windows that is exactly how it works: each function that uses `__try` pushes a small record — a pointer to the previous record and a pointer to its handler — onto the stack, and the TEB's first field, `ExceptionList`, points at the newest one. Every classic exploitation tutorial that overwrites a handler on the stack depends on that chain. Look back at thread `0e70`'s `!teb` output in **Windows Threads, APCs & TLS**: `ExceptionList: 0000000000000000`. On x64 that field is always zero, because **x64 code has no handler records on the stack at all.**

Instead, the compiler emits, for every function that allocates stack or calls other functions, a 12-byte `RUNTIME_FUNCTION` entry in the image's `.pdata` section, located by the **Exception Directory**:

```text
C:\Users\r.okonkwo> dumpbin /headers "C:\Program Files\LedgerView\ledgerview.exe" | findstr /c:"Exception Directory"
           2E000 [     3C0] RVA [size] of Exception Directory
```

`0x3C0` bytes is exactly 80 entries of 12 bytes, sorted by start address, so the dispatcher can binary-search them with any instruction pointer. WinDbg decodes the entry for the function that called the parser:

```text
0:000> .fnent ledgerview!LvImportFile
Debugger function entry 000001f2`4c4e1a28 for:
(00007ff6`5a3b5a00)   ledgerview!LvImportFile   |  (00007ff6`5a3b5b60)   ledgerview!LvValidateHeader
Exact matches:
    ledgerview!LvImportFile (void)

BeginAddress      = 00000000`00005a00
EndAddress        = 00000000`00005b52
UnwindInfoAddress = 00000000`0002b4f0

Unwind info at 00007ff6`5a3db4f0
  version 1, flags 1, prolog 6, codes 2
  handler routine: ledgerview!__C_specific_handler (00007ff6`5a3b7e10), data 1
  00: offs 6, unwind op 2, op info b	UWOP_ALLOC_SMALL.
  01: offs 2, unwind op 0, op info 3	UWOP_PUSH_NONVOL reg: rbx.
0:000> dd ledgerview+0x2e1f8 L3
00007ff6`5a3de1f8  00005a00 00005b52 0002b4f0
```

The three 32-bit RVAs in `.pdata` — begin, end, and unwind information — are all the dispatcher needs to find this function from an instruction pointer. The `UNWIND_INFO` they point to says two things.

**How to undo the function's prologue.** Each *unwind code* records one stack operation in the prologue, by the offset at which it ends. Compare them with the prologue itself:

```text
0:000> u ledgerview!LvImportFile L2
ledgerview!LvImportFile:
00007ff6`5a3b5a00 4053            push    rbx
00007ff6`5a3b5a02 4883ec60        sub     rsp,60h
```

Code `01` says that the instruction ending at offset 2 pushed non-volatile register 3, `rbx`. Code `00` says that the instruction ending at offset 6 allocated a small area: `op info` `b` means `0xb × 8 + 8 = 0x60` bytes — the `sub rsp, 60h`. Read in that order, newest first, the codes are a recipe for reversing the prologue: add `0x60` to `rsp`, pop `rbx`, and the next value on the stack is the return address.

**Who handles exceptions inside the function.** `flags 1` is `UNW_FLAG_EHANDLER`: this function has a handler, here `__C_specific_handler`, the routine that implements `__try` / `__except` for C. Its "data" is a scope table listing each protected range.

The raw bytes, exactly as the dispatcher reads them:

```text
0:000> db ledgerview+0x2b4f0 L20
00007ff6`5a3db4f0  09 06 02 00 06 b2 02 30-10 7e 00 00 01 00 00 00  .......0.~......
00007ff6`5a3db500  20 5a 00 00 8e 5a 00 00-01 00 00 00 8e 5a 00 00   Z...Z.......Z..
```

![[x64-unwind-info.svg|The RUNTIME_FUNCTION entry and UNWIND_INFO for ledgerview!LvImportFile, byte by byte. The .pdata entry holds three little-endian RVAs: BeginAddress 0x5a00, EndAddress 0x5b52 and UnwindInfoAddress 0x2b4f0. At 0x2b4f0 the first byte 0x09 packs version 1 in its low three bits and flags 1, UNW_FLAG_EHANDLER, in its high five; then prolog size 6, two unwind codes, and no frame register. Unwind code 06 b2 means: at offset 6, UWOP_ALLOC_SMALL with op info 0xb, an allocation of 0x60 bytes. Unwind code 02 30 means: at offset 2, UWOP_PUSH_NONVOL of register 3, rbx. Next comes the handler RVA 0x7e10, __C_specific_handler, then its scope table: one scope covering 0x5a20 to 0x5a8e, a filter value of 1 meaning always handle, and a jump target of 0x5a8e. Below, the function's 0x152 bytes are drawn to scale with the protected range marked; the return address 0x5a4b, where LvParseRecord was called from, falls inside it.]]

Read the second row against the drawing's bottom bar. The scope table has one entry: instructions from RVA `0x5a20` up to `0x5a8e` are protected, the filter value `1` means `EXCEPTION_EXECUTE_HANDLER` without running any filter code, and control should continue at `0x5a8e`, the start of the `__except` block. The stack at the moment of the fault shows why that range matters:

```text
0:000> k L3
 # Child-SP          RetAddr               Call Site
00 000000a3`c977e9f0 00007ff6`5a3b5a4b     ledgerview!LvParseRecord+0x37
01 000000a3`c977ea30 00007ff6`5a3b3e91     ledgerview!LvImportFile+0x4b
02 000000a3`c977eaa0 00007ff6`5a3b3a3c     ledgerview!LvCommandImport+0x61
```

`LvParseRecord` was called from `LvImportFile+0x4b` — RVA `0x5a4b`, inside `0x5a20`–`0x5a8e`. That is the whole reason this access violation is survivable.

## The Walk: How `RtlDispatchException` Finds a Handler

The dispatcher in `ntdll` searches in a fixed order:

```mermaid
flowchart TD
    E["KiUserExceptionDispatcher<br/>RtlDispatchException"] --> V{"Vectored handlers<br/>(process-wide, registration order)"}
    V -- "CONTINUE_EXECUTION" --> R["Resume at the faulting context<br/>(vectored continue handlers run first)"]
    V -- "all CONTINUE_SEARCH" --> F["Look up the current RIP in .pdata"]
    F --> H{"Function has a handler and<br/>RIP is inside a protected scope?"}
    H -- "filter returns EXECUTE_HANDLER" --> U["RtlUnwindEx to the target frame,<br/>then jump to the __except block"]
    H -- "filter returns CONTINUE_EXECUTION" --> R
    H -- "no, or CONTINUE_SEARCH" --> N["Virtually unwind one frame<br/>using the unwind codes"]
    N --> F
    N -- "no frames left" --> X["Unhandled: second chance to the debugger,<br/>else UnhandledExceptionFilter and WER"]
```

The loop on the right is the core of x64 exception handling. For each frame, the dispatcher calls `RtlLookupFunctionEntry` with the frame's instruction pointer to find its `RUNTIME_FUNCTION`, checks whether that function has a handler covering the instruction pointer, and if not, calls `RtlVirtualUnwind` — which applies the unwind codes to a copy of the register context to compute the caller's stack pointer and instruction pointer, without changing the real stack. Then it repeats with the caller.

The `k` output above lets you check the arithmetic. Unwinding `LvImportFile`'s frame means undoing its prologue: `0x60` bytes of locals, 8 for the pushed `rbx`, 8 for the return address — `0x70` in all. Frame 01's `Child-SP` is `...ea30`; add `0x70` and you get frame 02's, `...eaa0`. The debugger's stack trace and the exception dispatcher do exactly the same computation from exactly the same tables — which is why a function without correct unwind information breaks both.

| Filter returns | Value | What the dispatcher does |
|:--|:--|:--|
| `EXCEPTION_EXECUTE_HANDLER` | `1` | Unwinds every frame between the fault and this one — running their `__finally` blocks and C++ destructors — then jumps to the `__except` block |
| `EXCEPTION_CONTINUE_SEARCH` | `0` | Keeps walking outwards to the next frame |
| `EXCEPTION_CONTINUE_EXECUTION` | `-1` | Resumes at the faulting instruction with the (possibly modified) context |

The third row is rarely right: resuming at a faulting instruction that nobody fixed faults again immediately. It exists for handlers that repair the cause — committing memory, for example — before the instruction retries.

C++ `try` / `catch` uses the same tables with a different handler routine, `__CxxFrameHandler4` in current Microsoft compilers, and C++ `throw` is implemented as `RaiseException` with code `0xE06D7363` — the bytes of `.msc` in its low three bytes. An unexpected first-chance `0xE06D7363` in a debugger is therefore an ordinary C++ exception, not a fault.

## Vectored Handlers: Process-Wide and First in Line

Before any frame is examined, the dispatcher calls **vectored exception handlers (VEH)**, registered with `AddVectoredExceptionHandler`. They are not tied to a frame or a function: one registration sees every exception on every thread in the process, in registration order (a handler added with `First = 1` goes to the front). `ntdll` keeps them in a linked list with each handler pointer encoded through `RtlEncodePointer`, so a stray memory write cannot trivially redirect it.

Legitimate users are runtime components that must see faults before application code: crash reporters, profilers, the .NET and Java runtimes — which use access violations on purpose to implement null checks and safepoints cheaply, and resolve them in a vectored handler. In a managed process, a steady stream of first-chance access violations is therefore normal behaviour, not a defect.

The same property gives VEH a role in hooking. A vectored handler combined with a hardware breakpoint — one of the four debug-address registers in a thread's context set to a function's address — receives a single-step exception (`0x80000004`) every time that function is reached, and can inspect or change the arguments without modifying a single byte of code. That makes it invisible to the `!chkimg` comparison described in **Windows Native API & System Calls**, which looks only for changed bytes. The defender's counterpart is to look where the mechanism lives: the vectored handler list, which memory-forensics tools can enumerate, and non-zero debug registers (`Dr0`–`Dr3`, `Dr7`) in thread contexts of processes that are not being debugged.

## Second Chance, and What a Crash Leaves Behind

The same parser bug on the autosave thread, `0e70`, ends differently, because `AutosaveThread` calls `LvParseRecord` without any protected scope:

```text
(1e9c.0e70): Access violation - code c0000005 (!!! second chance !!!)
ledgerview!LvParseRecord+0x37:
00007ff6`5a3b5c47 8b4808          mov     ecx,dword ptr [rax+8] ds:00000000`00000008=????????
```

**Why it failed:** the dispatcher walked thread `0e70`'s stack frame by frame — `LvParseRecord`, `AutosaveThread`, `BaseThreadInitThunk`, `RtlUserThreadStart` — and no protected scope covered any of their instruction pointers except the outermost one, which `RtlUserThreadStart` installs around every thread. That outermost filter calls `UnhandledExceptionFilter`, which checks whether the process is being debugged; because WinDbg is attached, it returns `EXCEPTION_CONTINUE_SEARCH`, the walk ends with no handler, and `ntdll` re-raises the exception as second chance. Without a debugger, the same filter would call any top-level filter the program registered with `SetUnhandledExceptionFilter`, then report the crash to Windows Error Reporting, and the process would terminate with exit code `0xC0000005`.

The crash leaves Event ID 1000 in the Application log:

```text
Faulting application name: ledgerview.exe, version: 4.2.0.0, time stamp: 0x66c1e2a4
Faulting module name: ledgerview.exe, version: 4.2.0.0, time stamp: 0x66c1e2a4
Exception code: 0xc0000005
Fault offset: 0x0000000000005c47
Faulting process id: 0x1e9c
```

The event gives everything needed to find the instruction again on any machine: the module, its PE timestamp `0x66c1e2a4` — the same value `!peb` printed for `ledgerview.exe` in **Windows Loader & Process Creation Flow** — and the **fault offset** `0x5c47`, an RVA. Add it to the module's base in a debugger session or a dump, and you land on `LvParseRecord+0x37`, whatever address ASLR chose that time.

## Security Implications

| Mechanism | Security relevance | Where the evidence is |
|:--|:--|:--|
| First-chance exceptions | Seen by a debugger before the program: code that uses exceptions to detect debuggers relies on this ordering | Debugger event logs; behaviour that differs under a debugger |
| x64 table-based handlers | No handler pointers on the stack, so x86-style handler overwrites do not apply to x64 images | `.pdata` and `UNWIND_INFO` in the image |
| Missing or forged unwind information | Code with no `RUNTIME_FUNCTION` — run-time generated, or registered with `RtlAddFunctionTable` — cannot be unwound normally, which stack-walking detections look for | Call stacks that stop or jump inconsistently; private executable memory in a stack |
| Vectored handlers | Run before everything else in the process; with hardware breakpoints they hook without patching code | The VEH list; debug registers in thread contexts |
| Unhandled exceptions | Crashes are evidence: exploitation attempts against memory bugs often fail noisily before they succeed | Event ID 1000, WER reports, crash dumps |

The 32-bit picture is the one most older material describes: handler records on the stack, overwritten by stack buffer overflows, and two mitigations built to stop that — **SafeSEH**, a link-time list of valid handlers, and **SEHOP**, a run-time check that the chain is intact. On x64 neither is needed for that purpose, because the handler list is read-only data in the image, not data on the stack. Stack-based attacks on x64 target return addresses instead, which is the territory of shadow stacks and the mitigations in **Windows Memory Internals & Exploit Mitigations**. The attacker's view of the stack-walking that depends on unwind data is covered in **In-Memory Evasion — Unhooking, Sleep Masking & Call-Stack Spoofing**.

> [!warning] Authorized use
> Attaching debuggers to other processes and inducing exceptions in software should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Explain the difference between a first-chance and a second-chance exception, and why a first-chance access violation is often harmless.
- Read `.exr` output and decode an access violation's access type and address.
- Trace a fault from the CPU through `KiDispatchException` to `KiUserExceptionDispatcher`, and compare that path with APC delivery.
- Explain why `ExceptionList` is zero on x64, and decode a `RUNTIME_FUNCTION`, its unwind codes and its scope table.
- Use unwind codes to compute a caller's stack pointer and check it against a debugger's stack trace.
- Describe the dispatcher's search order — vectored handlers, then frames — and the three values a filter can return.
- Recognise VEH-based hooking and the evidence it leaves, and use an Event ID 1000 fault offset to find the faulting instruction.

---
> 🔼 Up: [[Windows]]
