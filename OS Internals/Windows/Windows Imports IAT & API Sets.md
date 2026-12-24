---
title: "Windows Imports, IAT & API Sets"
aliases: ["Import Address Table", "IAT", "Import Directory", "API Sets", "Delay-Load Imports", "Export Forwarders"]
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

# 🪟 Windows Imports, IAT & API Sets

> [!abstract] Note of [[Windows]]
> A Windows executable never contains the addresses of the functions it calls in other DLLs. It contains a list of names, and a table of empty slots the loader fills in at run time. This note reads that list on disk, watches the loader fill the slots, and follows the two mechanisms — export forwarders and API sets — that let the name an executable asks for differ from the module that actually provides the code.

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## A Program Lists What It Needs, Not Where It Lives

> *`ledgerview.exe` imports `WaitOnAddress` from a DLL named `api-ms-win-core-synch-l1-2-0.dll`. Which file on `WS-014` actually supplies that function's code?*
>
> Hold your answer — the section below is the response.

Here is what `ledgerview.exe` asks for, as Microsoft's `dumpbin` reads it from the file on `WS-014`:

```text
C:\Users\r.okonkwo> dumpbin /imports "C:\Program Files\LedgerView\ledgerview.exe"
Dump of file C:\Program Files\LedgerView\ledgerview.exe

File Type: EXECUTABLE IMAGE

  Section contains the following imports:

    KERNEL32.dll
             140022000 Import Address Table
             1400295E8 Import Name Table
                     0 time date stamp
                     0 Index of first forwarder reference

                          A2 CreateFileW
                         2B6 GetModuleHandleW
                         35C HeapAlloc

    api-ms-win-core-synch-l1-2-0.dll
             140022020 Import Address Table
             140029608 Import Name Table
                     0 time date stamp
                     0 Index of first forwarder reference

                          4E WaitOnAddress
                          53 WakeByAddressSingle

    VERSION.dll
             140022038 Import Address Table
             140029620 Import Name Table
                     0 time date stamp
                     0 Index of first forwarder reference

                           7 GetFileVersionInfoSizeW
                           8 GetFileVersionInfoW
                           F VerQueryValueW
```

The executable names three DLLs and eight functions, each with a small hexadecimal **hint** beside it. It names no addresses: there is nowhere in the file that says where `CreateFileW` will be.

And the answer to the question: no file named `api-ms-win-core-synch-l1-2-0.dll` supplies anything. That name is an **API set** — a contract, not a module. The loader translates it, in memory and without touching the disk, into `KernelBase.dll`, which is where `WaitOnAddress` really lives. Section **Forwarders and API Sets** shows the translation happening; first, the parts of the file that make translation possible.

A useful picture is a recipe that lists its ingredients by name and by shop: "flour, from the KERNEL32 shop". The cook (the loader) visits each shop and writes the shelf location next to each ingredient before cooking starts. The analogy breaks in two places, and both are the subject of this note. Some shops reply "we sell that, but it is on another shop's shelf" — a **forwarder**. And some names on the list are not shops at all but **categories** — "any shop that sells synchronisation" — which the cook looks up in a directory kept in its own kitchen. That second case is the API set.

## The Import Directory on Disk

Two entries in the PE optional header's data directory tell the loader where to look:

```text
C:\Users\r.okonkwo> dumpbin /headers "C:\Program Files\LedgerView\ledgerview.exe" | findstr /c:"Import"
           29590 [      50] RVA [size] of Import Directory
               0 [       0] RVA [size] of Bound Import Directory
           22000 [      58] RVA [size] of Import Address Table Directory
           29700 [      40] RVA [size] of Delay Import Directory
```

Every value here is a **relative virtual address (RVA)** — an offset from wherever the image ends up being mapped. `dumpbin /imports` added the preferred base `0x140000000` to make its addresses readable; in the running process on `WS-014` the base is `0x7ff65a3b0000` instead, and the same RVAs apply.

The **Import Directory** at RVA `0x29590` is an array of `IMAGE_IMPORT_DESCRIPTOR` structures, 20 bytes each, ending with an all-zero entry. Its size, `0x50`, is exactly four of them: three DLLs and the terminator. The first one, in the running process:

```text
0:000> dd ledgerview+0x29590 L5
00007ff6`5a3d9590  000295e8 00000000 00000000 00029a3c 00022000
0:000> da ledgerview+0x29a3c
00007ff6`5a3d9a3c  "KERNEL32.dll"
```

| Offset | Field | Value | Meaning |
|:--|:--|:--|:--|
| `+0x00` | `OriginalFirstThunk` | `0x295e8` | RVA of the **Import Name Table (INT)**: what to import |
| `+0x04` | `TimeDateStamp` | `0` | Not bound in advance (see **Bound Imports**) |
| `+0x08` | `ForwarderChain` | `0` | Used only by bound imports |
| `+0x0c` | `Name` | `0x29a3c` | RVA of the DLL name, `KERNEL32.dll` |
| `+0x10` | `FirstThunk` | `0x22000` | RVA of the **Import Address Table (IAT)**: where the answers go |

The INT is an array of 64-bit entries, one per imported function, ending in zero. Each entry is the RVA of a small `IMAGE_IMPORT_BY_NAME` record: a 2-byte hint followed by the function's name.

```text
0:000> dq ledgerview+0x295e8 L4
00007ff6`5a3d95e8  00000000`00029a4a 00000000`00029a58
00007ff6`5a3d95f8  00000000`00029a6c 00000000`00000000
```

The spacing between those records is the strings themselves. `KERNEL32.dll` plus its terminating zero ends at `0x29a49`, so the first record starts at the next even address, `0x29a4a`. That record is 2 bytes of hint plus `CreateFileW` and its zero — 14 bytes — so the next starts at `0x29a58`. `GetModuleHandleW` makes a 19-byte record, padded to 20, so the third starts at `0x29a6c`. An entry whose top bit is set would mean something else entirely: import by **ordinal**, with the low 16 bits holding the export number and no name at all.

![[pe-import-binding.svg|The KERNEL32.dll import descriptor of ledgerview.exe and the two tables it points to. The 20-byte IMAGE_IMPORT_DESCRIPTOR at RVA 0x29590 holds five little-endian 32-bit fields: OriginalFirstThunk 0x295e8, TimeDateStamp 0, ForwarderChain 0, Name 0x29a3c pointing at the string KERNEL32.dll, and FirstThunk 0x22000. OriginalFirstThunk leads to the Import Name Table, whose entries 0x29a4a, 0x29a58 and 0x29a6c name CreateFileW, GetModuleHandleW and HeapAlloc, followed by a zero. FirstThunk leads to the Import Address Table, which on disk holds the same three RVAs and after loading holds the resolved addresses 0x7ffc8e2d4f70 KERNEL32!CreateFileW, 0x7ffc8e2db1a0 KERNEL32!GetModuleHandleW and 0x7ffc8f42c1b0 ntdll!RtlAllocateHeap. The third slot points into ntdll, not KERNEL32, because KERNEL32 forwards HeapAlloc.]]

Read the drawing top to bottom. The descriptor is one 20-byte object; two of its fields lead to two parallel arrays. On disk those arrays hold **the same values** — both point at the names. The loader leaves the INT alone and overwrites the IAT, slot by slot, with real addresses. Keeping an untouched copy is the reason the INT exists at all: the names must survive somewhere after the IAT has been overwritten.

**The deliberate break:** you would expect the hint printed beside each name — `35C` for `HeapAlloc` — to be the function's position in `KERNEL32.dll`'s export table, and a wrong hint to break the import. On this machine `KERNEL32.dll` lists `HeapAlloc` at hint `364`, not `35C`:

```text
C:\Users\r.okonkwo> dumpbin /exports C:\Windows\System32\kernel32.dll | findstr /c:" HeapAlloc"
        869  364          HeapAlloc (forwarded to NTDLL.RtlAllocateHeap)
```

The import works anyway. The hint was recorded from the import library when `ledgerview.exe` was linked, against whichever `KERNEL32.dll` that library described. The loader checks the export-name table at the hinted index first; when the name there does not match, it falls back to a binary search of the sorted export names. A stale hint costs a few comparisons, never a failure — it is an optimisation, and the name is what is authoritative. The same output line also shows the second surprise in this note: `HeapAlloc` is not implemented in `KERNEL32.dll` at all.

## Binding: How the Loader Fills the IAT

For each descriptor, the loader in `ntdll` (the routines traced in **Windows Loader & Process Creation Flow**) resolves the DLL name, maps the module if it is not already loaded, then walks the INT. For each name it looks up the export, computes the function's address, and writes that address into the matching IAT slot. The program's code never refers to the INT: every call to an imported function is compiled as an indirect call through its IAT slot — `call qword ptr [__imp_CreateFileW]` — so whatever the slot holds is where the call goes.

After `ledgerview.exe` has started, the IAT holds the answers:

```text
0:000> dps ledgerview+0x22000 L0n11
00007ff6`5a3d2000  00007ffc`8e2d4f70 KERNEL32!CreateFileW
00007ff6`5a3d2008  00007ffc`8e2db1a0 KERNEL32!GetModuleHandleW
00007ff6`5a3d2010  00007ffc`8f42c1b0 ntdll!RtlAllocateHeap
00007ff6`5a3d2018  00000000`00000000
00007ff6`5a3d2020  00007ffc`8cb5e2d0 KERNELBASE!WaitOnAddress
00007ff6`5a3d2028  00007ffc`8cb5e410 KERNELBASE!WakeByAddressSingle
00007ff6`5a3d2030  00000000`00000000
00007ff6`5a3d2038  00007ffc`8b9e1a40 VERSION!GetFileVersionInfoSizeW
00007ff6`5a3d2040  00007ffc`8b9e1c60 VERSION!GetFileVersionInfoW
00007ff6`5a3d2048  00007ffc`8b9e2e80 VERSION!VerQueryValueW
00007ff6`5a3d2050  00000000`00000000
```

`dps` prints each 64-bit value and, when it falls inside a known module, the symbol at that address. Three blocks are visible, each ending in a zero slot, and together they are exactly the `0x58` bytes the **Import Address Table Directory** declared: eleven 8-byte slots. Check every pointer against the module ranges:

```text
0:000> lm
start             end                 module name
00007ff6`5a3b0000 00007ff6`5a3e4000   ledgerview   (deferred)
00007ffc`8b9e0000 00007ffc`8b9eb000   VERSION    (deferred)
00007ffc`8cb10000 00007ffc`8ce8f000   KERNELBASE   (deferred)
00007ffc`8e2c0000 00007ffc`8e386000   KERNEL32   (deferred)
00007ffc`8f3d0000 00007ffc`8f5c8000   ntdll      (pdb symbols)          C:\ProgramData\dbg\sym\ntdll.pdb\4C1A9E27D1B0F3A6C2E5D8B7A9F04E621\ntdll.pdb
```

Each pointer lies inside the module its symbol names. Two of them lie in modules the executable never named: the `KERNEL32.dll` block's third slot points into `ntdll`, and the whole `api-ms-win-core-synch-l1-2-0.dll` block points into `KERNELBASE`.

Why is the IAT a separate data directory when the descriptors already say where each IAT is? Because of where the linker puts it. The Microsoft linker places the IAT at the start of the read-only `.rdata` section. The loader uses the **Import Address Table Directory** to find the whole IAT in one range, makes those pages writable, fills every slot, and restores the read-only protection before the program's code runs. A running program's IAT is therefore normally read-only, and anything that later changes a slot must first change the page protection — an operation that is itself visible to memory-protection telemetry.

## Forwarders and API Sets: When the Name Is Not the Host

Both surprising slots come from mechanisms that separate the **name a program imports** from the **module that implements it**. Call the two roles **contract and host**: the contract is the name in the import table, and the host is the module whose code ends up in the IAT.

**The Twin.** The two mechanisms look unrelated, and they live in different places:

- **Export forwarding.** `KERNEL32.dll`'s export table contains an entry for `HeapAlloc`, but instead of an RVA of code it holds the string `NTDLL.RtlAllocateHeap`. When the loader finds a forwarder, it resolves that second name instead — loading the target DLL if needed — and writes the final address into the importer's IAT. The redirection is recorded **on disk, in the exporting DLL**.
- **API set redirection.** `api-ms-win-core-synch-l1-2-0.dll` exists in no export table and usually in no directory. When the loader meets a DLL name beginning `api-` or `ext-`, it looks the name up in the **API set schema**, a table the kernel maps into every process at creation, and substitutes the host the schema names — here `kernelbase.dll`. The redirection is recorded **in memory, in a system-wide schema**.

Structurally they are the same move: a lookup turns the contract into a host before the IAT is written, and the program cannot tell the difference — its IAT slot simply holds an address in the host. That is why both exist. Forwarders let Microsoft move `HeapAlloc`'s implementation into `ntdll` without breaking a single program linked against `KERNEL32.dll`. API sets go further and let the same contract map to different hosts on different editions of Windows — a desktop, a server and an embedded device can each implement `api-ms-win-core-synch-l1-2-0` in whichever module they ship.

The API set schema hangs off the PEB, next to the fields met in **Windows Loader & Process Creation Flow**:

```text
0:000> dt ntdll!_PEB @$peb ApiSetMap
   +0x068 ApiSetMap : 0x000001f2`4c2a0000 Void
0:000> lm m api*
start             end                 module name
```

`ApiSetMap` at PEB offset `+0x068` points at the schema, which the kernel maps from `apisetschema.dll` at process creation. The empty `lm m api*` result confirms that no module with an API set name was ever loaded: the contract was resolved to `KERNELBASE.dll`, which was already present.

The contract names are structured. In `api-ms-win-core-synch-l1-2-0`, `core-synch` is the functional area, `l1` is the layer, and `2-0` is the major and minor version of the contract. Adding functions produces a new minor version; a program that imports `l1-2-0` gets at least that set. The `ext-ms-` prefix marks **extension** contracts, which may have no host at all on a given edition — a program that uses them is expected to check with `IsApiSetImplemented` rather than assume.

One consequence matters for the search-order discussion in **Windows Loader & Process Creation Flow**. A contract that the schema resolves is never looked up on disk: placing a file named `api-ms-win-core-synch-l1-2-0.dll` in the application directory changes nothing, because the name is translated before any directory is searched — in the same way that a `KnownDLLs` entry is.

## Delay-Load Imports: Resolution at First Call

The fourth directory entry, the **Delay Import Directory** at RVA `0x29700`, describes imports the loader does **not** resolve at startup:

```text
C:\Users\r.okonkwo> dumpbin /imports "C:\Program Files\LedgerView\ledgerview.exe"
...
  Section contains the following delay load imports:

    LVREPORT.dll
              00000001 Characteristics
      000000014002E0F8 Address of HMODULE
      000000014002E100 Import Address Table
      0000000140029640 Import Name Table
      00000001400296B0 Bound Import Name Table
      0000000000000000 Unload Import Name Table
                     0 time date stamp

          0000000140001B2C               0 ExportLedgerPdf
```

A delay-load import is the linker's work, not the loader's. The `/DELAYLOAD:LVREPORT.dll` option makes the linker emit a separate set of tables (`IMAGE_DELAYLOAD_DESCRIPTOR`, 32 bytes each — `0x40` covers one DLL and the terminator) and a small helper, `__delayLoadHelper2`, linked into the executable. Each delay IAT slot initially points at a thunk — the `0x140001B2C` above — that calls the helper. On the first call to `ExportLedgerPdf`, the helper loads `LVREPORT.dll` with `LoadLibraryExA`, resolves the function with `GetProcAddress`, writes the result into the slot, and jumps to it. Every later call goes straight through the slot. The design keeps rarely used DLLs out of the startup path: `LVREPORT.dll` loads only when someone exports a PDF.

The cost is that failure moves too. On a machine where `LVREPORT.dll` is missing, `ledgerview.exe` starts normally, and fails only when `r.okonkwo` clicks **Export PDF**:

```text
0:000> g
(1e9c.2a40): Unknown exception - code c06d007e (first chance)
```

**Why it failed:** this exception was raised not by the Windows loader but by `__delayLoadHelper2`, the helper code inside `ledgerview.exe` itself, at the moment of the first call. Its `LoadLibraryExA` for `LVREPORT.dll` searched the normal DLL search order, found nothing and returned `NULL`, and the helper reported that by raising a software exception whose code encodes the cause: severity `0xC` (error), facility `0x6D` (the letter `m`, reserved for the Visual C++ delay-load helper), and code `0x7E` — 126, `ERROR_MOD_NOT_FOUND`. A missing function inside a DLL that does load produces `0xC06D007F` instead: 127, `ERROR_PROC_NOT_FOUND`. If nothing handles the exception, the process terminates mid-session.

Compare that with the `LVCORE.dll` failure in **Windows Loader & Process Creation Flow**. Same cause — a missing DLL — but a different component reports it at a different time: the loader at startup, before the entry point, for a static import; the program's own helper at first use, as an exception the program could catch, for a delay-load import. Which of the two you see tells you how the dependency was linked.

## Bound Imports: An Optimisation ASLR Retired

The **Bound Import Directory** in the header output was empty, and on modern binaries it nearly always is. Binding was a pre-calculation: a tool resolved every import against the DLLs installed on the build machine and wrote the resulting addresses straight into the IAT on disk, recording each DLL's timestamp. At load time, if the timestamps matched and the DLL loaded at its preferred base, the loader could skip resolution entirely.

Address Space Layout Randomization made the precondition false: system DLLs no longer load at their preferred base, so every precomputed address would be wrong. With binding obsolete, the descriptor fields `TimeDateStamp` and `ForwarderChain` stay zero, as they were in the `dd` output above.

## Recognising a Modified IAT

Because every call to an imported function goes through its IAT slot, overwriting a slot redirects that module's calls without touching any code. This is an **IAT hook**. Its sibling, the **EAT hook**, edits the *exporting* DLL's export table instead, so that later lookups by name — including `GetProcAddress` and the binding of DLLs loaded afterwards — resolve to the new address. Both techniques are used legitimately by application-compatibility shims, Application Verifier and some security products, and by malware to intercept or conceal calls; the offensive context is covered in **Process Injection & Direct Syscalls**, and the inline-hook alternative in **Windows Native API & System Calls**.

What a modified slot looks like in the same process:

```text
0:000> dps ledgerview+0x22000 L3
00007ff6`5a3d2000  000001f2`4d8a0040
00007ff6`5a3d2008  00007ffc`8e2db1a0 KERNEL32!GetModuleHandleW
00007ff6`5a3d2010  00007ffc`8f42c1b0 ntdll!RtlAllocateHeap
0:000> !address 000001f2`4d8a0040

Usage:                  <unknown>
Base Address:           000001f2`4d8a0000
End Address:            000001f2`4d8a1000
Region Size:            00000000`00001000 (   4.000 kB)
State:                  00001000          MEM_COMMIT
Protect:                00000020          PAGE_EXECUTE_READ
Type:                   00020000          MEM_PRIVATE
Allocation Base:        000001f2`4d8a0000
Allocation Protect:     00000004          PAGE_READWRITE
```

The first slot, which held `KERNEL32!CreateFileW`, now holds a value `dps` cannot name — it lies in no loaded module. `!address` describes the memory there: a single private 4 KB page, committed, currently executable, that was **allocated read-write** and later changed to read-execute. Code that a DLL loaded from disk contains is `MEM_IMAGE`, never `MEM_PRIVATE`; executable private memory whose protection was changed after allocation is the footprint of code written at run time. Every call `ledgerview.exe` makes to `CreateFileW` now runs that page first.

**The Tell:** classify each IAT slot by where it points.

| Slot points to | Interpretation |
|:--|:--|
| The module the import names | Normal |
| Another system module, consistent with a known forwarder or API set | Normal — check the exporting DLL's forwarders or the schema |
| A module the program did not import and that is not a forwarder target | Possible hook by a loaded DLL — identify who owns it |
| No module (`MEM_PRIVATE`), especially executable with allocation protection read-write | Run-time code; treat as suspicious until explained |

Walking every module's IAT this way, and comparing each slot with what the named export resolves to, is the method memory-forensics tools use to report "API hooks". The read-only protection described in **Binding** adds a second signal: changing a slot required changing the protection of IAT pages first.

## Security Implications

| Mechanism | What can redirect it | Where the evidence is |
|:--|:--|:--|
| Static imports | DLL search order (for non-`KnownDLLs`, non-API-set names) | Process Monitor `NAME NOT FOUND`, Sysmon image loads |
| Export forwarders | The exporting DLL's own export table | `dumpbin /exports`; signed system DLLs on disk |
| API sets | The system schema only | `PEB.ApiSetMap`; not reachable from an application directory |
| Delay-load imports | Search order, at first use rather than startup | A late image load long after process start |
| IAT and EAT contents | Any code in the process after a protection change | Slot targets outside the named module; `MEM_PRIVATE` executable memory |

The thread running through the table is **contract and host**: the import table names a contract, and every attack on imports — search-order hijacking, side-loading, IAT and EAT hooks — changes which host answers it. Defenders who know the legitimate redirections (forwarders, API sets) can separate them from the illegitimate ones; analysts who do not will flag `ntdll!RtlAllocateHeap` in a `KERNEL32` block as a hook.

> [!warning] Authorized use
> Inspecting the import tables of other processes and examining hooked memory should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Read `dumpbin /imports` and `/headers` output and locate the Import Directory, the IAT directory and the Delay Import Directory by RVA.
- Decode an `IMAGE_IMPORT_DESCRIPTOR` and follow its `OriginalFirstThunk`, `Name` and `FirstThunk` fields to the INT, the DLL name and the IAT.
- Explain why the INT and IAT are identical on disk and different in memory, why the hint is only an optimisation, and why the IAT has its own data directory.
- Trace an IAT slot to its host module, and explain export forwarders and API sets as two forms of contract-and-host redirection.
- Distinguish a static-import failure at startup from a delay-load failure at first call, and decode `0xC06D007E` and `0xC06D007F`.
- Explain why bound imports disappeared after ASLR.
- Recognise a modified IAT slot from its target and from `!address` output, and separate legitimate redirection from a hook.

---
> 🔼 Up: [[Windows]]
