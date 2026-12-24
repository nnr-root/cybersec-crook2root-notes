---
title: "Windows Sections & Shared Memory"
aliases: ["Section Objects", "Memory-Mapped Files", "Shared Memory", "Mapped Views", "Copy-on-Write", "File Mapping"]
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

# 🪟 Windows Sections & Shared Memory

> [!abstract] Note of [[Windows]]
> Most of a Windows process's memory is not its own. Executables, DLLs, mapped files and shared buffers are all **section objects** — kernel objects that represent memory — and a process sees them only through **views** mapped into its address space. This note proves the sharing at the level of physical pages, watches copy-on-write split a shared page in two, and shows how mapped views are told apart in an investigation.

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## Most of a Process's Memory Belongs to Sections

> *Two copies of `ledgerview.exe` are running on `WS-014`, and both have `ntdll.dll` mapped. How many copies of `ntdll`'s code are in physical memory?*
>
> Hold your answer — the section below is the response.

Here is how `ledgerview.exe`'s committed memory divides by type:

```text
0:000> !address -summary

--- Type Summary (for busy) ------ RgnCount ----------- Total Size -------- %ofBusy %ofTotal
MEM_IMAGE                               142          0`02a6f000 (  42.434 MB)   38.23%    0.00%
MEM_MAPPED                               23          0`03e21000 (  62.129 MB)   55.98%    0.00%
MEM_PRIVATE                              71          0`0066c000 (   6.422 MB)    5.79%    0.00%
```

Only 6.4 MB — under 6% — is `MEM_PRIVATE`: heaps, stacks, the PEB and TEBs, memory the process allocated for itself. The other 94% is `MEM_IMAGE` (executables and DLLs) and `MEM_MAPPED` (data files and shared buffers). Both kinds are **views of section objects**: the process does not own those pages, it has a window onto memory the kernel manages as a separate object. (`%ofTotal` rounds to zero because the denominator is the whole 128 TiB user address space.)

The answer to the question is **one**. Both processes map the same `ntdll` image section, and their page tables point at the same physical pages — which section **Proving the Pages Are Shared** shows frame by frame.

A useful picture is a document in a shared online folder. The section is the document; each process that maps it opens its own window onto it, at whatever position on its own screen it likes. Edits made in one window appear in the other, because there is one document. The analogy breaks in two ways that are the core of this note: Windows can give a window a **private draft** that silently diverges on the first edit — copy-on-write — and an image section is not the file's bytes as stored on disk but a rearranged layout prepared for execution.

## A Section Is the Memory, a View Is the Window

A **section object** describes a body of memory and what backs it. There are three kinds:

| Kind | Created with | Backed by | Typical use |
|:--|:--|:--|:--|
| Pagefile-backed | `CreateFileMapping(INVALID_HANDLE_VALUE, ...)`, `SEC_COMMIT` | The pagefile, like private memory | Shared buffers between processes |
| Data file | `CreateFileMapping(hFile, ...)` | The file itself | Reading and writing a file as memory |
| Image | `NtCreateSection(..., SEC_IMAGE, hFile)` | The executable file, laid out by its PE headers | Every EXE and DLL, as in **Windows Loader & Process Creation Flow** |

A **view** is a range of a process's address space that maps part or all of a section, created with `MapViewOfFile` or `NtMapViewOfSection`. The view gets its own address in each process and its own protection, which may be narrower than the section's but never wider. The section is an object in the sense of **Windows Handles & the Object Manager**: it has a header, a handle count, optionally a name — and the views keep it alive. Closing every handle to a section does not unmap its views, and the section lives until the last view is unmapped as well.

`ledgerview.exe` keeps its recently-opened-files list in a 64 KB pagefile-backed section named `Local\LedgerViewRecent`, so that every running instance sees the same list. With two instances running, the object manager shows one object with two handles:

```text
0: kd> !object \Sessions\1\BaseNamedObjects\LedgerViewRecent
Object: ffffc68d51b3e8d0  Type: (ffffb30a86ef5c40) Section
    ObjectHeader: ffffc68d51b3e8a0 (new version)
    HandleCount: 2  PointerCount: 65538
    Directory Object: ffffc68d4c6e2a50  Name: LedgerViewRecent
```

`Local\` placed it in session 1's `BaseNamedObjects`, as the handles note described. `HandleCount: 2` is the two instances; `PointerCount: 65538` is two handles' worth of pre-charged references plus one reference held by each mapped view. Each instance maps it at a different address:

```text
0:000> !address 000001f2`4c7a0000

Usage:                  <unknown>
Base Address:           000001f2`4c7a0000
End Address:            000001f2`4c7b0000
Region Size:            00000000`00010000 (  64.000 kB)
State:                  00001000          MEM_COMMIT
Protect:                00000004          PAGE_READWRITE
Type:                   00040000          MEM_MAPPED
Allocation Base:        000001f2`4c7a0000
Allocation Protect:     00000004          PAGE_READWRITE
```

```text
1:001> !address 0000023a`8c1d0000

Usage:                  <unknown>
Base Address:           0000023a`8c1d0000
End Address:            0000023a`8c1e0000
Region Size:            00000000`00010000 (  64.000 kB)
State:                  00001000          MEM_COMMIT
Protect:                00000004          PAGE_READWRITE
Type:                   00040000          MEM_MAPPED
Allocation Base:        0000023a`8c1d0000
Allocation Protect:     00000004          PAGE_READWRITE
```

Same size, same protection, same type, different addresses. Nothing in the two outputs says they are the same memory — that relationship lives in the kernel, in the section object both views reference. A pointer stored inside the shared buffer is therefore meaningless to the other process; shared memory must hold offsets, not addresses.

## Proving the Pages Are Shared

The pre-question's answer can be checked directly. `ntdll.dll` is at `0x7ffc8f3d0000` in both instances — system DLLs are randomised once per boot, not once per process, so every process gets the same base. A kernel debugger can walk the page tables for one `ntdll` code page in each process:

```text
0: kd> .process /p /r ffffb30a8c2d1080
Implicit process is now ffffb30a`8c2d1080
.cache forcedecodeuser done
Loading User Symbols
0: kd> !pte 7ffc`8f3d1000
                                           VA 00007ffc8f3d1000
PXE at FFFFD1E8F47A37F8    PPE at FFFFD1E8F46FFF90    PDE at FFFFD1E8DFFF23C8    PTE at FFFFD1BFFE479E88
contains 0A0000010E2A0867  contains 0A0000010E2A1867  contains 0A0000010E2A5867  contains 01000001B4C11025
pfn 10e2a0    ---DA--UWEV  pfn 10e2a1    ---DA--UWEV  pfn 10e2a5    ---DA--UWEV  pfn 1b4c11    ----A--UREV
0: kd> .process /p /r ffffb30a8d7c4080
Implicit process is now ffffb30a`8d7c4080
.cache forcedecodeuser done
Loading User Symbols
0: kd> !pte 7ffc`8f3d1000
                                           VA 00007ffc8f3d1000
PXE at FFFFD1E8F47A37F8    PPE at FFFFD1E8F46FFF90    PDE at FFFFD1E8DFFF23C8    PTE at FFFFD1BFFE479E88
contains 0A0000011C4D2867  contains 0A0000011C4D3867  contains 0A0000011C4D7867  contains 01000001B4C11025
pfn 11c4d2    ---DA--UWEV  pfn 11c4d3    ---DA--UWEV  pfn 11c4d7    ---DA--UWEV  pfn 1b4c11    ----A--UREV
```

The first command switches to `ledgerview.exe` PID `0x1e9c` — the same `EPROCESS` as in the earlier notes — and the second to the second instance. The `PXE at` / `PTE at` addresses are identical in both because they are positions within the **page-table self-map**, a window where the current process's own page tables appear at fixed addresses (randomised once per boot); the same virtual address always has its entries at the same place. What those entries **contain** is not identical: the top three levels hold different frame numbers (`10e2a0` vs `11c4d2`, and so on), because each process has its own page tables. Only the last line agrees — **pfn `1b4c11`** in both. Two private sets of page tables lead to one physical page of `ntdll` code.

The attribute string decodes each entry: `V` valid, `U` user-accessible, `R` read-only, `E` executable, `A` accessed. The code page is `----A--UREV`: valid, user, read-only, executable — and never written, so not dirty.

![[section-views-map.svg|Two ledgerview.exe processes on WS-014, PID 0x1e9c and PID 0x2310, side by side, with what each region of their address spaces maps to in between. The ntdll code page at 0x7ffc8f3d1000 is at the same address in both; each process's own page tables, with different frame numbers at every upper level, end at the same physical frame, pfn 1b4c11, read-only and executable. The 64 KB view of the named section LedgerViewRecent is at 0x1f24c7a0000 in the first process and 0x23a8c1d0000 in the second; both lead to one pagefile-backed section object with a handle count of 2. The ledgerview.exe .data page at 0x7ff65a3dc000 is PAGE_WRITECOPY in the second process, still sharing the image section's page, and PAGE_READWRITE in the first, which wrote to it and received a private copy.]]

Read the drawing row by row. The top two rows are sharing: one physical page and one section object, each reached from two address spaces, at the same address in the first row and different addresses in the second. The bottom row is the exception — the moment sharing stops.

## Copy-on-Write: The Private Draft

An image's writable `.data` section poses a problem: every process running `ledgerview.exe` starts with the same initial globals, which argues for sharing, but each process will change its own, which argues against. Windows maps those pages **copy-on-write**: shared and read-only in the page tables, but marked so that the first write by a process gives that process its own copy.

The two instances show both states of the same page, `ledgerview.exe`'s first `.data` page at RVA `0x2c000` — the page that holds `_tls_index` from **Windows Threads, APCs & TLS**:

```text
0:000> !address 7ff6`5a3dc000

Usage:                  Image
Base Address:           00007ff6`5a3dc000
End Address:            00007ff6`5a3dd000
Region Size:            00000000`00001000 (   4.000 kB)
State:                  00001000          MEM_COMMIT
Protect:                00000004          PAGE_READWRITE
Type:                   01000000          MEM_IMAGE
Allocation Base:        00007ff6`5a3b0000
Allocation Protect:     00000080          PAGE_EXECUTE_WRITECOPY
Image Path:             C:\Program Files\LedgerView\ledgerview.exe
Module Name:            ledgerview
```

```text
1:001> !address 7ff6`5a3dc000

Usage:                  Image
Base Address:           00007ff6`5a3dc000
End Address:            00007ff6`5a3dd000
Region Size:            00000000`00001000 (   4.000 kB)
State:                  00001000          MEM_COMMIT
Protect:                00000008          PAGE_WRITECOPY
Type:                   01000000          MEM_IMAGE
Allocation Base:        00007ff6`5a3b0000
Allocation Protect:     00000080          PAGE_EXECUTE_WRITECOPY
Image Path:             C:\Program Files\LedgerView\ledgerview.exe
Module Name:            ledgerview
```

**The deliberate break:** you would expect a page that a process can write to be marked writable. In the second instance it is marked `PAGE_WRITECOPY` — the process may write, but the page is not writable in the hardware sense. When the first instance wrote to a global on this page, the CPU raised a protection fault; the memory manager recognised the copy-on-write marking, allocated a new physical page, copied the shared contents into it, pointed only that process's page-table entry at the copy, and re-ran the instruction. Its protection became `PAGE_READWRITE` and the page became private. The type still says `MEM_IMAGE`, because the region is still part of the image view — `!address` reports what the range *is*, not whether a page in it has diverged.

Copy-on-write is also why a debugger's software breakpoint affects one process only. Writing an `int 3` byte into `ntdll`'s code in a debuggee breaks sharing for that one page in that one process; every other process keeps executing the original shared page.

## Data Files as Memory, and Why They Cannot Shrink

A data-file section lets a program read and write a file through pointers instead of `ReadFile` calls: the memory manager pages the file's contents in on first touch and writes modified pages back. `ledgerview.exe` maps the open ledger file this way to scan it quickly — the 23 `MEM_MAPPED` regions in the summary include it. A mapped view, however, pins the file's size. When a clean-up tool on `WS-014` tries to truncate the ledger while `ledgerview.exe` has it mapped:

```text
PS C:\Users\r.okonkwo> $fs = [IO.File]::Open("C:\Users\r.okonkwo\Documents\Q3-ledger.lvd", 'Open', 'ReadWrite', 'ReadWrite'); $fs.SetLength(0)
Exception calling "SetLength" with "1" argument(s): "The requested operation cannot be performed on a file with a user-mapped section open."
```

**Why it failed:** the open itself succeeded — `ledgerview.exe` shares the file for reading and writing — but setting the new length did not. `SetLength` became `NtSetInformationFile` with end-of-file information, and before shrinking a file the file system asks the memory manager whether it can be truncated (`MmCanFileBeTruncated`). The memory manager found a data section for the file with a view still mapped in `ledgerview.exe` covering the bytes that would disappear, so the file system returned `STATUS_USER_MAPPED_FILE` (`0xC0000243`), which Win32 reports as `ERROR_USER_MAPPED_FILE` (1224). Pages that a process can touch through a pointer cannot be removed from under it; the check is made at truncation time, by the memory manager, not by any lock the application took.

## Recognising Mapped Memory in an Investigation

Because views can be created in another process — `NtMapViewOfSection` accepts a process handle, and a section created in one process can be mapped into a second — sections are also a route for placing code in a process without writing to its memory directly, an injection method examined from the attacker's side in **Process Injection & Direct Syscalls**. What makes such a view stand out is its combination of type and protection.

**The Tell:**

| Type | Protection | Usual meaning |
|:--|:--|:--|
| `MEM_IMAGE` | Executable code, write-copy data | An EXE or DLL mapped from a file on disk — compare its path and signature |
| `MEM_MAPPED` | Read-only or read-write | Data files, shared buffers, fonts, locale tables — normal |
| `MEM_MAPPED` | Executable | Unusual: data mappings rarely need execution — explain it |
| `MEM_PRIVATE` | Executable, allocated read-write | Run-time code, as in the IAT-hook example in **Windows Imports, IAT & API Sets** — explain it |

A legitimate image view always has a file behind it (`Image Path` in `!address`), and that file's on-disk contents match the view's read-only pages. An executable view with no backing image file, or an image view whose path is a deleted or modified file, deserves the same scrutiny as executable private memory. Telemetry for the cross-process case comes from the kernel: the `Microsoft-Windows-Threat-Intelligence` ETW provider reports views mapped into another process, alongside the remote-APC and memory-allocation events covered in the earlier notes.

## Security Implications

| Mechanism | Risk | Control | Evidence |
|:--|:--|:--|:--|
| Named shared sections | Squatting a name another process trusts; reading or tampering with shared state | Explicit security descriptors, private namespaces | `!object` owner and descriptor; `ERROR_ALREADY_EXISTS` at creation |
| Shared buffers | A less-trusted process writing data a more-trusted one parses | Validate everything read from shared memory; prefer read-only views for the consumer | Which processes hold views and handles |
| Copy-on-write images | — (a protection: one process cannot change another's code by writing its own) | Built in | `PAGE_WRITECOPY` vs `PAGE_READWRITE` on image pages |
| Cross-process views | Code placed in a process without a write to its memory | Kernel telemetry, handle-access restrictions on processes | Threat-Intelligence ETW; executable `MEM_MAPPED` regions |
| Mapped data files | File cannot be truncated or replaced while mapped | Understood behaviour; unmap before modifying | `ERROR_USER_MAPPED_FILE` |

The idea that ties them together is the one this note opened with: a view is a window, not a copy. Whatever is reachable through a section — its contents, its name, its security descriptor — is shared by every process that holds a view, until copy-on-write gives one of them a private page.

> [!warning] Authorized use
> Attaching kernel debuggers and inspecting other processes' memory should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Read `!address -summary` and explain why most of a process's memory is `MEM_IMAGE` or `MEM_MAPPED` rather than private.
- Distinguish pagefile-backed, data-file and image sections, and explain the relationship between a section and its views.
- Show with `!pte` that two processes' page tables reach the same physical frame for a shared page, and explain why the upper levels differ.
- Explain copy-on-write, and interpret `PAGE_WRITECOPY` versus `PAGE_READWRITE` on image pages.
- Explain why a mapped file cannot be truncated, which component refuses it, and decode `ERROR_USER_MAPPED_FILE`.
- Classify memory regions by type and protection, and recognise the combinations that call for an explanation.

---
> 🔼 Up: [[Windows]]
