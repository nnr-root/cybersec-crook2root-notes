---
title: "Windows Loader & Process Creation Flow"
aliases: ["Process Creation", "NtCreateUserProcess", "Windows Image Loader", "DLL Search Order", "Ldr"]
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

# 🪟 Windows Loader & Process Creation Flow

> [!abstract] Note of [[Windows]]
> A Windows process is assembled in stages: the kernel builds an empty container and maps one image into it, then a user-mode loader inside `ntdll.dll` finishes the job by finding, mapping and initialising every DLL the program needs. This note traces that split, the structures it leaves behind, and why the loader's name-resolution rules are a recurring source of security findings.

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## A Process Is Built, Not Launched

> *When `r.okonkwo` double-clicks a spreadsheet tool on `WS-014`, which component decides where `VERSION.dll` comes from — the kernel, or code running inside the new process?*
>
> Hold your answer — the section below is the response.

Here is the first half-second of a process's life, as Process Monitor records it on `WS-014`. The filter keeps one process and three operation types:

```text
Time of Day     Process Name    PID   Operation        Path                                              Result
10:41:07.2203   explorer.exe    4412  Process Create   C:\Program Files\LedgerView\ledgerview.exe        SUCCESS
10:41:07.2211   ledgerview.exe  7836  Process Start                                                      SUCCESS
10:41:07.2212   ledgerview.exe  7836  Thread Create                                                      SUCCESS
10:41:07.2219   ledgerview.exe  7836  Load Image       C:\Program Files\LedgerView\ledgerview.exe        SUCCESS
10:41:07.2220   ledgerview.exe  7836  Load Image       C:\Windows\System32\ntdll.dll                     SUCCESS
10:41:07.2241   ledgerview.exe  7836  Load Image       C:\Windows\System32\kernel32.dll                  SUCCESS
10:41:07.2246   ledgerview.exe  7836  Load Image       C:\Windows\System32\KernelBase.dll                SUCCESS
10:41:07.2290   ledgerview.exe  7836  CreateFile       C:\Program Files\LedgerView\VERSION.dll           NAME NOT FOUND
10:41:07.2292   ledgerview.exe  7836  Load Image       C:\Windows\System32\version.dll                   SUCCESS
```

Read the order, not just the rows. The executable and `ntdll.dll` appear **before** anything else and are never searched for: both were mapped by the kernel while the process was still being built. Everything after that — `kernel32.dll`, `KernelBase.dll`, `version.dll` — is loaded by code running *inside* the new process, and the `NAME NOT FOUND` line is that code looking in the application's own folder first and moving on.

So the answer to the question: the kernel decides only two images. Every other DLL is located by the **loader**, a set of `Ldr*` routines in `ntdll.dll` that runs in user mode, with the new process's own token, reading paths the process can see. That split is the whole subject of this note.

An analogy helps here. Process creation resembles a building handover: the developer (the kernel) pours the foundation, installs the front door and hands over one key; the tenant (the loader) then furnishes every room by shopping for parts by name. The analogy breaks in one important place — a tenant who shops by name accepts whatever the first shop on their list sells under that name, and Windows has no equivalent of checking the brand on the box unless a policy explicitly demands a signature.

## The User-to-Kernel Handoff: `CreateProcessW` to `NtCreateUserProcess`

The documented API is `CreateProcessW` in `kernel32.dll`, which forwards to `CreateProcessInternalW` in `KernelBase.dll`. That routine validates parameters, builds the process parameters block (command line, current directory, environment, window settings) and then makes a single system call, `NtCreateUserProcess`, which does almost all the work in kernel mode. Older Windows versions split this into `NtCreateProcessEx` plus `NtCreateThreadEx`; since Windows Vista one call creates both the process and its first thread, which is why the Process Monitor trace shows `Process Start` and `Thread Create` back to back.

```mermaid
sequenceDiagram
    autonumber
    participant P as Parent (explorer.exe)
    participant KB as KernelBase.dll<br/>CreateProcessInternalW
    participant NT as ntoskrnl<br/>NtCreateUserProcess
    participant C as Child (ledgerview.exe)<br/>ntdll loader
    P->>KB: CreateProcessW(path, cmdline, flags)
    KB->>KB: Build RTL_USER_PROCESS_PARAMETERS
    KB->>NT: syscall NtCreateUserProcess
    NT->>NT: Open image, NtCreateSection(SEC_IMAGE)
    NT->>NT: Create EPROCESS, address space, map image + ntdll
    NT->>NT: Create PEB, first thread (ETHREAD + TEB)
    NT-->>KB: Process and thread handles (thread suspended)
    KB->>KB: Notify CSRSS / register with the subsystem
    KB->>NT: NtResumeThread (unless CREATE_SUSPENDED)
    NT->>C: Thread starts at LdrInitializeThunk
    C->>C: Load imports, run TLS callbacks and DllMain
    C->>C: Jump to the image entry point
```

Read it top to bottom as a change of ownership. Steps 1–3 run in the parent, in user mode. Steps 4–7 are kernel work: everything the new process will stand on is created before any of its code runs. Step 9 is the moment the parent stops being in control. From step 10 onward the code executing is the child's own copy of `ntdll.dll`, and the parent has no further say in which DLLs get loaded.

The `CREATE_SUSPENDED` flag stops the sequence between steps 9 and 10. It exists for legitimate reasons — debuggers and job-object setup need a process that has not run yet — and it is also the point where a fully built but unstarted process can be modified, which is why security products watch for it.

## The Image Section: How an EXE Becomes Mapped Memory

The kernel never "reads the EXE into memory". It opens the file and creates a **section object** with the `SEC_IMAGE` attribute. That attribute tells the memory manager to parse the PE headers and to build a mapping laid out the way the headers describe — each PE section placed at its `VirtualAddress`, with the page protection its characteristics demand — rather than as a flat copy of the file. The same image section is shared by every process running that EXE; only pages a process writes to get private copies.

Mapping is also where the format is validated. If the headers are malformed, mapping fails before a single instruction runs:

```text
C:\Users\r.okonkwo> .\ledgerview.exe
Program 'ledgerview.exe' failed to run: The specified executable is not a valid application for this OS platform.
```

**Why it failed:** the rejection comes from the memory manager during section creation, the stage at which `NtCreateSection` parses the PE headers. It checks the `MZ` and `PE\0\0` signatures, the machine type and the optional-header magic, and the image here was a 32-bit ARM build that the x64 image loader cannot map. `NtCreateSection` returned `STATUS_INVALID_IMAGE_FORMAT`, `NtCreateUserProcess` propagated it, and `KernelBase.dll` translated it into the message the shell prints. No process object was ever created — so there is no PID, no Process Start event and nothing for a debugger to attach to.

Once mapped, the result is visible in a kernel debugger as the image and `ntdll.dll` already present in the new address space before the loader has run:

```text
0: kd> !process 0 1 ledgerview.exe
PROCESS ffffb30a8c2d1080
    SessionId: 1  Cid: 1e9c    Peb: a3c95f6000  ParentCid: 113c
    DirBase: 1a2c5b002  ObjectTable: ffffc68d4e7b9e40  HandleCount:  27.
    Image: ledgerview.exe
    VadRoot ffffb30a8b9e5d30 Vads 21 Clone 0 Private 141. Modified 0. Locked 0.
```

`Cid: 1e9c` is the process ID 7836 in hex — the same PID Process Monitor showed. `Peb: a3c95f6000` is the user-mode address of the Process Environment Block, the subject of the next section. `Vads 21` counts the virtual address descriptors, the kernel's records of each mapped region; at this point that small number covers the image, `ntdll.dll`, the PEB, the TEB, the stack and a few shared system regions.

## The PEB and the First Thread

The **Process Environment Block (PEB)** is a user-mode structure the kernel writes into every new process. It is the process's own notebook: the address the image was mapped at, the process parameters, the default heap, and a pointer to the loader's bookkeeping. Code inside the process finds it through the **Thread Environment Block (TEB)** of the current thread, which on x64 is reachable through the `gs` segment register: `gs:[0x30]` holds the TEB's own address, and `gs:[0x60]` holds the PEB's.

The fields that matter for this note, from the public symbols for 64-bit Windows 10 and 11:

```text
0:000> dt ntdll!_PEB @$peb
   +0x000 InheritedAddressSpace : 0 ''
   +0x001 ReadImageFileExecOptions : 0 ''
   +0x002 BeingDebugged    : 0x1 ''
   +0x003 BitField         : 0x4 ''
   +0x008 Mutant           : 0xffffffff`ffffffff Void
   +0x010 ImageBaseAddress : 0x00007ff6`5a3b0000 Void
   +0x018 Ldr              : 0x00007ffc`8f53c4c0 _PEB_LDR_DATA
   +0x020 ProcessParameters : 0x000001f2`4c4a2310 _RTL_USER_PROCESS_PARAMETERS
   +0x030 ProcessHeap      : 0x000001f2`4c4a0000 Void
   +0x0bc NtGlobalFlag     : 0x70
```

| Offset | Field | What it tells you |
|:--|:--|:--|
| `+0x002` | `BeingDebugged` | Set to 1 when the process was created under a debugger, as here. Anti-debugging checks read this byte. |
| `+0x010` | `ImageBaseAddress` | Where the EXE was mapped. It differs per boot because of ASLR. |
| `+0x018` | `Ldr` | Pointer to `_PEB_LDR_DATA`, the loader's list of every loaded module. |
| `+0x020` | `ProcessParameters` | Command line, image path, current directory and environment, as the parent supplied them. |
| `+0x030` | `ProcessHeap` | The default heap created for the process. |
| `+0x0bc` | `NtGlobalFlag` | `0x70` enables the debug heap checks that a debugger-launched process gets automatically. |

**The deliberate break:** you would expect `BeingDebugged` and `NtGlobalFlag` to be trustworthy evidence of a debugger, because the kernel wrote them. They are not. The PEB lives in ordinary user-mode memory with read-write protection, so any code in the process — including the code being analysed — can rewrite both fields. They describe how the process was *started*, not whether anyone is watching *now*, which is why they are a weak signal in either direction.

The `Ldr` pointer leads to the structure the loader maintains. `_PEB_LDR_DATA` holds the heads of three doubly linked lists, and every loaded module is one `_LDR_DATA_TABLE_ENTRY` threaded onto all three:

```text
0:000> dt ntdll!_PEB_LDR_DATA 0x00007ffc`8f53c4c0
   +0x000 Length           : 0x58
   +0x004 Initialized      : 0x1 ''
   +0x010 InLoadOrderModuleList : _LIST_ENTRY [ 0x000001f2`4c4a3f20 - 0x000001f2`4c4b6a10 ]
   +0x020 InMemoryOrderModuleList : _LIST_ENTRY [ 0x000001f2`4c4a3f30 - 0x000001f2`4c4b6a20 ]
   +0x030 InInitializationOrderModuleList : _LIST_ENTRY [ 0x000001f2`4c4a3db0 - 0x000001f2`4c4b6a30 ]
```

Each list head sits 0x10 bytes after the previous one, and the three links inside each entry follow the same spacing — the first list's link at `+0x000`, the second's at `+0x010`, the third's at `+0x020`. That is why the `InMemoryOrderModuleList` head address `...3f30` is exactly 0x10 past the `InLoadOrderModuleList` head `...3f20`: they point into the same entry at different link offsets.

![[peb-ldr-chain.svg|The path from a running thread to its process's module list on x64 Windows. The gs register points at the thread's TEB; the TEB field at offset 0x60 holds the PEB address. In the PEB, offset 0x010 is ImageBaseAddress and offset 0x018 is Ldr, which points to _PEB_LDR_DATA. That structure holds three list heads at offsets 0x010, 0x020 and 0x030: load order, memory order and initialization order. Each loaded module is one _LDR_DATA_TABLE_ENTRY linked onto all three lists, with DllBase at offset 0x030 and BaseDllName at offset 0x058. In load order the first entry is the executable itself, followed by ntdll.dll, kernel32.dll and KernelBase.dll.]]

Read the drawing left to right as a pointer walk: register, TEB, PEB, loader data, then the chain of module entries. The emphasis is on the `Ldr` hop, because everything that enumerates modules — `lm` in WinDbg, `EnumProcessModules`, a security product's module inventory — ends up walking these lists, and they are writable user-mode memory like the rest of the PEB.

The load-order list, as WinDbg walks it:

```text
0:000> !peb
PEB at 000000a3c95f6000
    InheritedAddressSpace:    No
    ReadImageFileExecOptions: No
    BeingDebugged:            Yes
    ImageBaseAddress:         00007ff65a3b0000
    Ldr                       00007ffc8f53c4c0
    Ldr.Initialized:          Yes
    Ldr.InLoadOrderModuleList: 000001f24c4a3f20 . 000001f24c4b6a10
            Base TimeStamp                     Module
    7ff65a3b0000 66c1e2a4 Aug 18 14:02:12 2024 C:\Program Files\LedgerView\ledgerview.exe
    7ffc8f3d0000 a7d5b0f3 Mar 02 09:11:47 2059 C:\Windows\SYSTEM32\ntdll.dll
    7ffc8e2c0000 0c6c2ed4 Jul 12 05:30:12 1976 C:\Windows\System32\KERNEL32.DLL
    7ffc8cb10000 7ab3b2e5 Mar 14 18:21:09 2035 C:\Windows\System32\KERNELBASE.dll
    7ffc8b9e0000 4f9e1a72 Apr 30 05:47:46 2012 C:\Windows\SYSTEM32\VERSION.dll
```

The first entry is always the executable and the second is always `ntdll.dll` — the two images the kernel mapped. The nonsensical timestamps on the system DLLs (1976, 2035, 2059) are not corruption: Microsoft builds system binaries reproducibly and fills the PE `TimeDateStamp` with a content hash rather than a date, so the field has stopped being a build time.

## Inside `ntdll`: `LdrInitializeThunk` and the Loader Lock

The first thread does not start at the program's entry point. The kernel points it at `LdrInitializeThunk` in `ntdll.dll`, and the program's `main` runs only after the loader has finished. The first time through, `LdrInitializeThunk` calls `LdrpInitializeProcess`, which does the process-wide setup in a fixed order:

```mermaid
flowchart TD
    A["LdrInitializeThunk<br/>(first thread, first instruction)"] --> B["LdrpInitializeProcess"]
    B --> C["Initialise heap, PEB loader data,<br/>critical sections"]
    C --> D["Read Image File Execution Options<br/>for this image name"]
    D --> E["Map kernel32.dll / KernelBase.dll"]
    E --> F["Walk the EXE's import directory:<br/>resolve every DLL by name"]
    F --> G["For each new DLL: map it,<br/>apply relocations, resolve its imports"]
    G --> H["Run TLS callbacks and DllMain<br/>(DLL_PROCESS_ATTACH), in initialization order"]
    H --> I["NtContinue into the image entry point"]
```

Two details in that flow have security consequences.

**Image File Execution Options (IFEO)** are read before any import is resolved. A `Debugger` value under `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\<image name>` makes process creation start a different program instead, and the `GlobalFlag` value there is what set `NtGlobalFlag` above. Both are administrator-writable configuration that changes what runs, so they are a known persistence location, covered in **Windows Processes, Services & Boot**.

**`DllMain` runs under the loader lock.** The loader serialises all module loading through one lock, and it holds that lock while it calls each DLL's `DllMain`. Code inside `DllMain` that waits on another thread which itself needs to load a DLL deadlocks the process — the documented reason `DllMain` must stay minimal. It also means that any DLL the loader picks up executes its `DllMain` with the full privileges of the process, before the application's own code has run a single line.

## Resolving a DLL Name: The Search Order

Most imports name a DLL without a path: the EXE's import directory says `VERSION.dll`, not `C:\Windows\System32\version.dll`. The loader must turn that bare name into a file, and it follows a fixed sequence. For a desktop application with the default `SafeDllSearchMode` enabled (the default since Windows XP SP2):

```mermaid
flowchart TD
    N["Bare DLL name requested"] --> L{"Already loaded<br/>in this process?"}
    L -- yes --> U["Use the loaded module"]
    L -- no --> K{"On the KnownDLLs list?"}
    K -- yes --> KS["Map the pre-made section<br/>from \KnownDlls (System32 copy)"]
    K -- no --> S1["1. Application directory"]
    S1 -->|not found| S2["2. System32"]
    S2 -->|not found| S3["3. 16-bit system directory"]
    S3 -->|not found| S4["4. Windows directory"]
    S4 -->|not found| S5["5. Current directory"]
    S5 -->|not found| S6["6. Directories in PATH"]
    S6 -->|not found| F["STATUS_DLL_NOT_FOUND"]
```

| Step | Location | Who can usually write there |
|:--|:--|:--|
| — | Already-loaded module, API-set redirection, `KnownDLLs` | Nobody below `SYSTEM` (pre-built at boot) |
| 1 | Directory the EXE was loaded from | Depends entirely on the install location |
| 2 | `C:\Windows\System32` | `TrustedInstaller` only |
| 3 | `C:\Windows\System` | Administrators |
| 4 | `C:\Windows` | Administrators |
| 5 | Current working directory | Whoever chose it — often the user |
| 6 | Each `PATH` entry, in order | Varies; some installers add user-writable folders |

Read the table by its third column. The loader stops at the **first** match, so a DLL's effective trust is the trust of the most writable directory searched before the legitimate copy. `KnownDLLs` short-circuits the search for the core system DLLs — the list lives in `HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\KnownDLLs` and its sections are created by `smss.exe` at boot — which is why `kernel32.dll` was never searched for in the opening trace, while `version.dll` was.

`SafeDllSearchMode` exists because before it the current directory came second. Opening a document from a network share made that share the current directory, so any DLL name the application looked up could be satisfied from the share. Moving the current directory to step 5 removed the most common case, but did not remove the step.

**The Tell:** a `CreateFile` operation with result `NAME NOT FOUND` on a `.dll` path, immediately followed by a successful `Load Image` of the same name from a later directory, is the loader walking this list. Every such miss marks a location the loader checked before the real copy — which is exactly what a defender auditing an installation needs to look at.

## When Resolution Goes Wrong: Hijacking and Side-Loading

Both of the well-known DLL abuses are the same mistake seen from two directions. Call it **writable-path resolution**: a privileged or trusted program resolves a code dependency by name, and an earlier step in the resolution path is a location a less-trusted party can write to.

**The Twin.** Compare two cases that look unrelated:

- **Search-order hijacking.** An application installed in a directory with weak permissions — for example a folder under `C:\ProgramData` that grants `Users` write access — imports `VERSION.dll` by name. Because the application directory is searched first, a file of that name placed in the folder is loaded instead of the System32 copy. The program is legitimate; its *location* is the flaw.
- **Side-loading.** A legitimately signed executable that imports a DLL by name is copied, together with a DLL of the expected name, into a directory the copier controls. The signed program runs and loads the neighbouring DLL from its own application directory. The program and its signature are genuine; the *pairing* is the flaw.

Structurally they are one case. In both, step 1 of the search order — the application directory — is a location someone other than the software's owner can write to, and in both the loader behaves exactly as designed. Nothing is exploited in the memory-corruption sense, which is why these techniques survive patching: the fix is a configuration change, not a code fix, and the loader has no notion of "the DLL this program was shipped with".

The difference between them matters operationally. Search-order hijacking is a property of **one installation** and is found by auditing directory permissions. Side-loading is a property of **an executable** — any signed binary that loads a name-resolved DLL from its own directory is reusable anywhere it is copied — and is found by watching for trusted binaries running from unexpected paths.

How a defender sees it, in Sysmon Event ID 7 (image load) on `WS-014`:

```text
Event ID:          7 (Image loaded)
Image:             C:\Users\r.okonkwo\AppData\Local\Temp\updater\LedgerSync.exe
ImageLoaded:       C:\Users\r.okonkwo\AppData\Local\Temp\updater\VERSION.dll
Signed:            false
SignatureStatus:   Unavailable
OriginalFileName:  -
```

Three fields make this event worth a look: a module whose name matches a System32 DLL, loaded from outside System32, unsigned, into a process that itself runs from a user-writable temporary folder. None of them is proof on its own — plenty of applications legitimately ship their own copies of common DLLs — but together they describe writable-path resolution exactly.

When resolution fails entirely, the loader stops the process before the entry point:

```text
C:\Users\r.okonkwo> "C:\Program Files\LedgerView\ledgerview.exe"
The code execution cannot proceed because LVCORE.dll was not found. Reinstalling the program may fix this problem.
```

**Why it failed:** this message is not produced by the application, which never started. The loader, inside `LdrpInitializeProcess`, walked every step of the search order for an import named `LVCORE.dll` and found no file; the routine that resolves the import directory returned `STATUS_DLL_NOT_FOUND` (`0xC0000135`), and process initialisation was abandoned. The dialog is a hard-error report raised on behalf of the dying process. Because this happens during static import resolution, the failure is total — a DLL loaded later with `LoadLibrary` would instead return `NULL` to the program, which can decide for itself whether to carry on.

## Security Implications

What changes the risk is narrowing where the loader is allowed to look, and requiring that what it finds is trusted:

| Control | What it removes |
|:--|:--|
| Install software only under `C:\Program Files`, which standard users cannot write | Step 1 being user-writable |
| `SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32)` or `LOAD_LIBRARY_SEARCH_*` flags on `LoadLibraryEx` | Steps 5 and 6 for dynamically loaded DLLs |
| Fully qualified paths in the application's own `LoadLibrary` calls | Name resolution altogether |
| The `CWDIllegalInDllSearch` setting | The current directory as a search location |
| Process mitigation policy *prefer System32 images* and *block non-Microsoft binaries* | Loading a same-named DLL from outside System32 |
| Windows Defender Application Control or AppLocker DLL rules | Loading any unsigned or unapproved module |

Detection pairs with prevention: Sysmon Event ID 7 with signature fields, process creation events for signed binaries running from temporary or user-profile paths, and periodic audits of permissions on application directories and `PATH` entries. Process Monitor's `NAME NOT FOUND` results on `.dll` paths give a defender the same map an attacker would build, and running it during an install review is one of the cheapest ways to find writable-path resolution before someone else does.

Process creation itself carries signals too: a parent-child pair that does not fit the application, a process created with `CREATE_SUSPENDED` by something that is not a debugger, and IFEO `Debugger` values that redirect a known image are each covered by standard detection content.

> [!warning] Authorized use
> Load-order and module-loading behaviour should be examined only on systems you own or are explicitly permitted to assess.

## Summary

You should now be able to:

- Trace a process from `CreateProcessW` through `NtCreateUserProcess` to `LdrInitializeThunk`, and say which steps run in the parent, the kernel and the child.
- Explain why the executable and `ntdll.dll` are mapped by the kernel while every other DLL is located by the user-mode loader.
- Describe how a `SEC_IMAGE` section turns a PE file into mapped memory, and where a malformed image is rejected.
- Walk from the `gs` register through the TEB and PEB to the loader's module lists, using the x64 field offsets.
- Explain why `BeingDebugged` and `NtGlobalFlag` describe how a process started rather than whether it is being debugged now.
- Apply the DLL search order, including `KnownDLLs` and `SafeDllSearchMode`, to predict which file a bare DLL name resolves to.
- Recognise search-order hijacking and side-loading as one pattern, writable-path resolution, and name the controls and telemetry that address it.

---
> 🔼 Up: [[Windows]]
