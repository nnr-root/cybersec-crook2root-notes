---
title: "Windows Threads, APCs & TLS"
aliases: ["Windows Threads", "Asynchronous Procedure Calls", "APC", "Alertable Wait", "Thread Local Storage", "TLS Callbacks", "TEB"]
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

# 🪟 Windows Threads, APCs & TLS

> [!abstract] Note of [[Windows]]
> A thread is the unit Windows schedules: a stack, a register context and a small per-thread block of memory called the TEB. This note follows a user thread from the moment it is created, through the loader code that runs on it before its own start routine, to the two ways code can be made to run on a thread without the thread calling it — TLS callbacks and asynchronous procedure calls.

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## Four Threads in a Process That Started One

> *`ledgerview.exe`'s main thread calls `Sleep(5000)`. Another thread queues a function to it. Does that function run during the five seconds?*
>
> Hold your answer — the section below is the response.

`ledgerview.exe` on `WS-014` created one thread at start-up. A minute later, WinDbg lists four:

```text
0:000> ~*
.  0  Id: 1e9c.2a40 Suspend: 1 Teb: 000000a3`c95f7000 Unfrozen
      Start: ledgerview!wWinMainCRTStartup (00007ff6`5a3b1d30)
      Priority: 0  Priority class: 32  Affinity: ff
   1  Id: 1e9c.1f88 Suspend: 1 Teb: 000000a3`c95f9000 Unfrozen
      Start: ntdll!TppWorkerThread (00007ffc`8f4116b0)
      Priority: 0  Priority class: 32  Affinity: ff
   2  Id: 1e9c.2c14 Suspend: 1 Teb: 000000a3`c95fb000 Unfrozen
      Start: ntdll!TppWorkerThread (00007ffc`8f4116b0)
      Priority: 0  Priority class: 32  Affinity: ff
   3  Id: 1e9c.0e70 Suspend: 1 Teb: 000000a3`c95fd000 Unfrozen
      Start: ledgerview!AutosaveThread (00007ff6`5a3b4a10)
      Priority: 0  Priority class: 32  Affinity: ff
```

Each line pairs the process ID with a thread ID — `1e9c` is PID 7836, the same `ledgerview.exe` as the previous notes, and `2a40` is the main thread that raised the delay-load exception in **Windows Imports, IAT & API Sets**. Each thread has its own **TEB** at a different address, and each has a start routine. Thread 0 is the main thread; thread 3 is one the program created for autosaving; threads 1 and 2 belong to the Windows **thread pool**, started by `ntdll` on the program's behalf the first time it used a pool API. Nobody wrote "create four threads".

The answer to the question is **no**. A function queued to another thread in this way — an **asynchronous procedure call (APC)** — runs only when the target thread is in an **alertable** wait, and `Sleep` is not alertable. The queued function waits in the thread's APC queue until the thread next enters an alertable wait; if it never does, the function never runs. `SleepEx(5000, TRUE)` is the alertable version, and with it the APC would run and the sleep would end early. Section **Asynchronous Procedure Calls** shows that difference in the debugger.

A useful picture of a thread is a worker at a desk with an in-tray. The worker follows their own task list (the start routine); others can drop notes in the tray (APCs), but the worker reads the tray only when they deliberately pause to check it (an alertable wait). The analogy breaks in two places: the "desk" — the TEB and stack — is ordinary memory that any code in the process can read and write, and there is a second kind of note, the **special** user APC, that is delivered without the worker ever pausing.

## Where a Thread Really Starts

The `Start:` addresses above are not where those threads began executing. Thread 3's stack shows the real chain:

```text
0:000> ~3k
 # Child-SP          RetAddr               Call Site
00 000000a3`c9dff8a8 00007ffc`8cb3b2ce     ntdll!NtWaitForSingleObject+0x14
01 000000a3`c9dff8b0 00007ff6`5a3b4a6c     KERNELBASE!WaitForSingleObjectEx+0x8e
02 000000a3`c9dff950 00007ffc`8e2d7344     ledgerview!AutosaveThread+0x5c
03 000000a3`c9dff980 00007ffc`8f42cc91     KERNEL32!BaseThreadInitThunk+0x14
04 000000a3`c9dff9b0 00000000`00000000     ntdll!RtlUserThreadStart+0x21
```

Read it from the bottom. Frame 04 is the outermost: **every user-mode thread in Windows runs `ntdll!RtlUserThreadStart` before anything else of its own.** That routine sets up the outermost exception handler and calls `KERNEL32!BaseThreadInitThunk`, which calls the start routine the program supplied — here `AutosaveThread` — and, when it returns, calls `ExitThread` with its return value. Frame 00 is `NtWaitForSingleObject+0x14`: the instruction after the `syscall` in exactly the stub layout traced in **Windows Native API & System Calls**. The thread is blocked in the kernel.

**The deliberate break:** you would expect the `Start:` address WinDbg prints to be the thread's first instruction. It is the **Win32 start address**, the routine passed to `CreateThread`, which the kernel stores separately in the thread object purely so tools can display something meaningful. The address the kernel actually placed in the new thread's context is `RtlUserThreadStart`, and before even that, the thread passes through the loader. If every tool reported the true first instruction, every thread in every process would show the same two addresses.

The creation path, end to end:

```mermaid
sequenceDiagram
    autonumber
    participant C as Creating thread
    participant KB as KernelBase.dll<br/>CreateRemoteThreadEx
    participant K as ntoskrnl<br/>NtCreateThreadEx
    participant T as New thread
    C->>KB: CreateThread(start = AutosaveThread, param)
    KB->>K: NtCreateThreadEx(process, start, param, ...)
    K->>K: Create ETHREAD; reserve and commit the user stack;<br/>allocate and fill the TEB
    K->>K: Initial context: RIP = RtlUserThreadStart,<br/>rcx = start routine, rdx = param
    K-->>C: Thread handle (and thread ID)
    K->>T: First user-mode instruction: LdrInitializeThunk
    T->>T: Per-thread loader work: TLS data, TLS callbacks,<br/>DllMain(DLL_THREAD_ATTACH) for each DLL
    T->>T: NtContinue into the saved context
    T->>T: RtlUserThreadStart -> BaseThreadInitThunk -> AutosaveThread
```

Step 6 is the part that surprises people. The kernel does not start a new thread at its start routine, or even at `RtlUserThreadStart`: it arranges for the first user-mode instruction to be `LdrInitializeThunk` in `ntdll`, carrying the prepared context. For the **first** thread of a process, that routine performs the whole process initialisation described in **Windows Loader & Process Creation Flow**. For every later thread it does a smaller per-thread job — allocating static thread-local storage and notifying every loaded DLL with `DLL_THREAD_ATTACH` — and then resumes the prepared context with `NtContinue`. Every thread in the process therefore runs loader code, and DLL code, before its own routine.

## The TEB: Each Thread's Own Page

The **Thread Environment Block** is the per-thread counterpart of the PEB: a user-mode structure the kernel creates for each thread and reaches through the `gs` register (`gs:[0x30]`, as shown in the loader note). WinDbg summarises thread 3's:

```text
0:003> !teb
TEB at 000000a3c95fd000
    ExceptionList:        0000000000000000
    StackBase:            000000a3c9e00000
    StackLimit:           000000a3c9dfc000
    SubSystemTib:         0000000000000000
    FiberData:            0000000000001e00
    ArbitraryUserPointer: 0000000000000000
    Self:                 000000a3c95fd000
    EnvironmentPointer:   0000000000000000
    ClientId:             0000000000001e9c . 0000000000000e70
    RpcHandle:            0000000000000000
    Tls Storage:          000001f24c4b8a40
    PEB Address:          000000a3c95f6000
    LastErrorValue:       0
    LastStatusValue:      0
    Count Owned Locks:    0
    HardErrorMode:        0
```

The fields that carry this note, with their x64 offsets from the public symbols:

```text
0:003> dt ntdll!_TEB @$teb NtTib. ClientId ThreadLocalStoragePointer ProcessEnvironmentBlock LastErrorValue DeallocationStack TlsSlots
   +0x000 NtTib            :
      +0x008 StackBase        : 0x000000a3`c9e00000 Void
      +0x010 StackLimit       : 0x000000a3`c9dfc000 Void
      +0x030 Self             : 0x000000a3`c95fd000 _NT_TIB
   +0x040 ClientId         : _CLIENT_ID
   +0x058 ThreadLocalStoragePointer : 0x000001f2`4c4b8a40 Void
   +0x060 ProcessEnvironmentBlock : 0x000000a3`c95f6000 _PEB
   +0x068 LastErrorValue   : 0
   +0x1478 DeallocationStack : 0x000000a3`c9d00000 Void
   +0x1480 TlsSlots         : [64] (null)
```

| Field | What it holds |
|:--|:--|
| `StackBase` | The top of the thread's stack — the highest address. Stacks grow downwards from here. |
| `StackLimit` | The lowest address currently committed. Below it is a guard page, then reserved address space. |
| `DeallocationStack` | The bottom of the whole reservation. `StackBase − DeallocationStack` is `0x100000`: the default 1 MB stack reserve. |
| `Self` | The TEB's own address — what `gs:[0x30]` returns. |
| `ClientId` | Process ID `0x1e9c` and thread ID `0x0e70`, matching `~*`. |
| `ProcessEnvironmentBlock` | The same PEB every thread in the process shares, `0xa3c95f6000` from the loader note. |
| `LastErrorValue` | Where `SetLastError` writes and `GetLastError` reads. It is per thread because it lives here. |
| `ThreadLocalStoragePointer` | Static TLS: an array of per-module data blocks for this thread. |
| `TlsSlots` | Dynamic TLS: 64 pointer-sized slots, indexed by `TlsAlloc`. |

The TEB addresses in `~*` step by `0x2000`, starting one page after the PEB: on x64 the TEB is larger than one page, so each occupies two. `FiberData` showing `0x1e00` is not a fiber pointer — when a thread is not a fiber, that field's union holds the TIB version number instead.

![[teb-stack-map.svg|Thread 3's TEB and the stack it describes. TEB fields: StackBase at offset 0x008 is 0xa3c9e00000, StackLimit at 0x010 is 0xa3c9dfc000, Self at 0x030 is the TEB itself at 0xa3c95fd000, ClientId at 0x040 is 1e9c.0e70, ThreadLocalStoragePointer at 0x058, ProcessEnvironmentBlock at 0x060 is 0xa3c95f6000, LastErrorValue at 0x068 is 0, DeallocationStack at 0x1478 is 0xa3c9d00000, and TlsSlots begin at 0x1480. The stack region runs from StackBase down to DeallocationStack, 1 MB in total. The top 16 KB, from 0xa3c9e00000 down to 0xa3c9dfc000, is committed; the 4 KB page below it is the guard page; the remaining reservation is not committed. The thread's current stack pointer, 0xa3c9dff8a8 in NtWaitForSingleObject, lies 0x758 bytes below StackBase, inside the committed part.]]

Read the right side of the drawing from the top down, because that is the direction the stack grows. The committed part is small — 16 KB of a 1 MB reservation. When a function's frame reaches past `StackLimit` into the guard page, the access triggers a guard-page exception that the memory manager handles itself: it commits that page, makes the next page down the new guard page, and lowers `StackLimit` in the TEB. The program never sees it. Only when growth reaches the end of the reservation does the thread get `STATUS_STACK_OVERFLOW`. The mechanics of guard pages are covered in **Windows Memory Internals & Exploit Mitigations**; what matters here is that the TEB is where the current boundary is recorded.

## Thread-Local Storage: Two Mechanisms

Some data must be global to a thread's code yet separate for each thread — an error code, a per-thread cache, a random-number state. Windows provides two mechanisms, both rooted in the TEB.

**Dynamic TLS** is an API: `TlsAlloc` returns an index, and `TlsSetValue` / `TlsGetValue` read and write `TEB.TlsSlots[index]` for the calling thread. The first 64 indexes live in the TEB itself; more are supported through a second array, `TlsExpansionSlots`, allocated on demand.

**Static TLS** is a compiler feature: a variable declared `__declspec(thread)` or `thread_local` lives in a dedicated `.tls` section, and the PE header's **Thread Storage Directory** describes it:

```text
C:\Users\r.okonkwo> dumpbin /headers "C:\Program Files\LedgerView\ledgerview.exe" | findstr /c:"Thread Storage"
           2A1E0 [      28] RVA [size] of Thread Storage Directory
0:000> dqs ledgerview+0x2a1e0 L5
00007ff6`5a3da1e0  00007ff6`5a3e0000 ledgerview!_tls_start
00007ff6`5a3da1e8  00007ff6`5a3e0010 ledgerview!_tls_end
00007ff6`5a3da1f0  00007ff6`5a3dc8a8 ledgerview!_tls_index
00007ff6`5a3da1f8  00007ff6`5a3d2128 ledgerview!__xl_a+0x8
00007ff6`5a3da200  00000000`00000000
```

The directory is an `IMAGE_TLS_DIRECTORY64`, `0x28` bytes: the start and end of the template data (16 bytes here), the address where the loader stores this module's TLS index, the address of a **callback array**, and a final 8 bytes holding the zero-fill size and characteristics. Unlike the import directory in the previous note, these fields are full virtual addresses rather than RVAs, so the loader must relocate them when ASLR moves the image — which is why they already show the `0x7ff65a3b0000` base.

For each thread, the loader copies the template into a new block and stores a pointer to it in the array at `ThreadLocalStoragePointer`, at the slot `_tls_index` names. Compiled code reaches a static TLS variable by loading `gs:[0x58]`, indexing that array with the module's TLS index, and adding the variable's offset — three steps the compiler emits on every access.

## TLS Callbacks Run Before the Entry Point

The fourth field is the one with security weight. The callback array lists functions the loader calls at every thread's start and exit — and at process start, **before** the image's entry point:

```text
0:000> dqs ledgerview+0x22128 L3
00007ff6`5a3d2128  00007ff6`5a3b1a90 ledgerview!__dyn_tls_init
00007ff6`5a3d2130  00007ff6`5a3b1f40 ledgerview!LvTlsInit
00007ff6`5a3d2138  00000000`00000000
```

Two callbacks: one the C++ runtime adds to initialise `thread_local` objects, and one the program's authors wrote. Setting a breakpoint on the second and starting the process shows who calls it, and when:

```text
0:000> bp ledgerview!LvTlsInit
0:000> g
Breakpoint 0 hit
ledgerview!LvTlsInit:
00007ff6`5a3b1f40 4883ec28        sub     rsp,28h
0:000> k
 # Child-SP          RetAddr               Call Site
00 000000a3`c977f4b8 00007ffc`8f3fe7d1     ledgerview!LvTlsInit
01 000000a3`c977f4c0 00007ffc`8f3f9c25     ntdll!LdrpCallInitRoutine+0x61
02 000000a3`c977f530 00007ffc`8f45b4d4     ntdll!LdrpCallTlsInitializers+0xa5
03 000000a3`c977f5a0 00007ffc`8f47dbbf     ntdll!LdrpInitializeProcess+0x1c34
04 000000a3`c977f9c0 00007ffc`8f47da6e     ntdll!LdrpInitializeInternal+0x6b
05 000000a3`c977fcc0 00000000`00000000     ntdll!LdrInitializeThunk+0xe
```

There is no `RtlUserThreadStart`, no `BaseThreadInitThunk` and no `wWinMainCRTStartup` on this stack: the callback runs inside `LdrpInitializeProcess`, the same loader routine whose flowchart in **Windows Loader & Process Creation Flow** listed "Run TLS callbacks and `DllMain`" before "jump to the image entry point". The program's entry point has not executed yet.

**The Tell.** That ordering is why TLS callbacks appear in malware analysis. A debugger told to stop at the program's entry point stops *after* every TLS callback has already run, so code placed in a callback executes before an analyst's first breakpoint. Analysts look for a non-empty Thread Storage Directory with a non-zero callback address in any sample, and debuggers offer an option to break on TLS callbacks for exactly this reason. A legitimate program has callbacks too — the C++ runtime's `__dyn_tls_init` above is one — so their presence is a cue to read them, not a verdict.

## Asynchronous Procedure Calls

An **APC** is a function queued to run in the context of one specific thread. The kernel keeps two queues per thread. **Kernel APCs** run kernel-mode code when the thread is about to run at a low enough interrupt level; the I/O manager uses them to complete requests in the requesting thread's context, as covered in **Windows Architecture & Kernel**. **User APCs** run user-mode code, and are delivered only at moments the thread chooses.

That choice is the alertable wait. Functions such as `SleepEx`, `WaitForSingleObjectEx`, `WaitForMultipleObjectsEx` and `MsgWaitForMultipleObjectsEx` take an `alertable` flag. When it is `TRUE` and the thread has user APCs queued, the wait ends, the kernel returns towards user mode with status `STATUS_USER_APC`, and `ntdll!KiUserApcDispatcher` calls each queued APC routine before resuming the interrupted code. The wait function then returns `WAIT_IO_COMPLETION` (`0xC0`) instead of its normal result, telling the caller that it was interrupted to run APCs.

A kernel debugger shows the property on each thread's wait:

```text
0: kd> !thread ffffb30a8d4e2080 0
THREAD ffffb30a8d4e2080  Cid 1e9c.0e70  Teb: 000000a3c95fd000 Win32Thread: 0000000000000000 WAIT: (UserRequest) UserMode Alertable
0: kd> !thread ffffb30a8c9f1080 0
THREAD ffffb30a8c9f1080  Cid 1e9c.2a40  Teb: 000000a3c95f7000 Win32Thread: ffffb30a8d1e3a20 WAIT: (DelayExecution) UserMode Non-Alertable
```

Thread `0e70`, the autosave thread, waits alertably in `WaitForSingleObjectEx(h, INFINITE, TRUE)`. Thread `2a40`, the main thread, is in `DelayExecution` — the kernel's name for a `Sleep` — and is **Non-Alertable**: anything queued to it now waits. After a user APC is queued to the autosave thread, its wait returns early:

```text
0:003> gu
KERNELBASE!WaitForSingleObjectEx+0x8e:
00007ffc`8cb3b2ce 8bd8            mov     ebx,eax
0:003> r eax
eax=c0
```

`0xC0` here is `STATUS_USER_APC`, the status the kernel returned through the stub after `KiUserApcDispatcher` ran the APC; `WaitForSingleObjectEx` hands the same value back to its caller as `WAIT_IO_COMPLETION`. Either way it means the APC ran and the wait did not complete because the handle was signalled. A program that waits alertably must treat that return as "check your condition and wait again", or it will act as though the event happened.

```mermaid
sequenceDiagram
    autonumber
    participant Q as Queuing thread
    participant K as Kernel
    participant T as Target thread (0e70)
    Q->>K: QueueUserAPC(routine, hThread, data)<br/>NtQueueApcThread
    K->>K: Check handle has THREAD_SET_CONTEXT;<br/>insert KAPC in target's user APC queue
    Note over T: Blocked in WaitForSingleObjectEx(..., TRUE)
    K->>T: Alertable wait ends with STATUS_USER_APC
    T->>T: KiUserApcDispatcher -> routine(data)
    T->>T: NtContinue back into the wait function
    T-->>T: WaitForSingleObjectEx returns WAIT_IO_COMPLETION (0xC0)
```

Queuing requires a handle to the thread with `THREAD_SET_CONTEXT` access. Without it, the request fails before anything is queued:

```text
0:000> r rax
rax=0000000000000000
0:000> !gle
LastErrorValue: (Win32) 0x5 (5) - Access is denied.
LastStatusValue: (NTSTATUS) 0xc0000022 - {Access Denied}  A process has requested access to an object, but has not been granted those access rights.
```

**Why it failed:** `QueueUserAPC` returned zero, and the rejection came from the kernel's handle check inside `NtQueueApcThread`, at the stage where it converts the caller's handle into a thread object. That conversion compares the access the handle was **granted** when it was opened — here only `THREAD_QUERY_LIMITED_INFORMATION` — with the access the operation requires, `THREAD_SET_CONTEXT`, and returns `STATUS_ACCESS_DENIED` without touching the target's queue. The authorization decision was made when the handle was opened, against the thread's security descriptor and the caller's token; the queue call only checks the result. `!gle` shows both layers: the Win32 code `ERROR_ACCESS_DENIED` and the underlying `NTSTATUS`.

Since Windows 10 version 1809 the kernel supports a third kind, the **special user APC** — queued natively through `NtQueueApcThreadEx`, and exposed to Win32 programs on Windows 11 as `QueueUserAPC2` with the `QUEUE_USER_APC_FLAGS_SPECIAL_USER_APC` flag. The kernel delivers it at the thread's next return to user mode whether or not it is waiting alertably. It exists for runtime components that must interrupt a thread promptly, and it removes the in-tray analogy's assumption that the worker chooses when to look.

## Borrowed Execution: TLS Callbacks and APCs Compared

**The Twin.** A TLS callback and a user APC look like unrelated features — one a PE-format table, the other a kernel queue. Structurally they are the same thing: code that runs **on a thread** without that thread's own code calling it. Call the pattern **borrowed execution**.

| | TLS callback | User APC |
|:--|:--|:--|
| Who decides *what* runs | The image's Thread Storage Directory | Whoever holds a thread handle with `THREAD_SET_CONTEXT` |
| Who decides *when* | The loader, at thread start and exit (and before the process entry point) | The target thread, at its next alertable wait (or immediately, for a special APC) |
| Visible as | A callback array in the PE file | A queued `KAPC` on the thread; a `WAIT_IO_COMPLETION` return |

The comparison is useful because the questions are the same for both: *who chose the code*, and *who chose the moment*. A TLS callback's code is fixed by whoever built the file; an APC's code is chosen at run time by any process that obtained the right handle, which is what makes APCs a cross-process technique. Queuing an APC to a thread in another process — including to the first thread of a process created suspended, before it has run any code — is a documented injection method, examined from the attacker's side in **Process Injection & Direct Syscalls**.

## Security Implications

| Mechanism | Where the evidence is | What makes it suspicious |
|:--|:--|:--|
| Thread creation | Sysmon Event ID 8 (`CreateRemoteThread`) with `StartAddress`, `StartModule`, `StartFunction`; kernel thread-notify callbacks | A thread created by another process, or a Win32 start address in memory that belongs to no loaded image |
| TLS callbacks | The PE Thread Storage Directory and callback array | Callbacks in an unexpected binary, or ones that do real work before the entry point |
| User APCs | The `Microsoft-Windows-Threat-Intelligence` ETW provider, which reports APCs queued across processes; handle-access telemetry | An APC queued from another process, especially into a newly created, suspended process |
| TEB contents | Memory inspection | The TEB, like the PEB, is ordinary writable memory: its fields describe the thread but do not protect it |

The common defensive principle: every piece of borrowed execution needs a decision made somewhere else first — a file built with a callback, or a handle opened with `THREAD_SET_CONTEXT`. Those earlier decisions are where prevention is possible: who may open threads in which processes is governed by the security descriptors and tokens covered in **Windows Security & Access Control**, and which binaries may run at all is governed by application control.

> [!warning] Authorized use
> Debugging other processes, queuing APCs across processes and examining thread state should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Read `~*` and `~k` output and explain why every user thread's stack begins with `RtlUserThreadStart` and `BaseThreadInitThunk`, and what the displayed start address really is.
- Trace thread creation from `CreateThread` through `NtCreateThreadEx` to `LdrInitializeThunk`, and explain what per-thread loader work runs before the start routine.
- Locate a thread's stack from its TEB, and explain how `StackBase`, `StackLimit`, the guard page and `DeallocationStack` describe stack growth.
- Distinguish dynamic TLS (`TlsAlloc`, `TlsSlots`) from static TLS (`.tls`, the Thread Storage Directory, `ThreadLocalStoragePointer`).
- Explain why TLS callbacks run before the image's entry point and what that means for analysis.
- Explain when user APCs are delivered, interpret `WAIT_IO_COMPLETION`, and diagnose a failed `QueueUserAPC`.
- Compare TLS callbacks and APCs as borrowed execution, and name the telemetry for each.

---
> 🔼 Up: [[Windows]]
