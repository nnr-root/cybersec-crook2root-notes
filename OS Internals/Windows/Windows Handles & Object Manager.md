---
title: "Windows Handles & the Object Manager"
aliases: ["Object Manager", "Windows Handles", "Handle Table", "Object Namespace", "Granted Access", "OBJECT_HEADER"]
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

# 🪟 Windows Handles & the Object Manager

> [!abstract] Note of [[Windows]]
> Every file, thread, event, registry key and process a program touches is a kernel object, and the program touches it only through a handle — a small number valid in one process. This note follows a handle value to the table entry it indexes, the object header that entry points to and the namespace the object was found in, and shows why the access a handle grants is decided once, at open time, and how defenders watch it.

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## A Number That Means Nothing Outside Its Process

> *`ledgerview.exe` holds handle `0x1a4` to the ledger file it has open. If another process passes the number `0x1a4` to `ReadFile`, does it read the same file?*
>
> Hold your answer — the section below is the response.

Here is everything `ledgerview.exe` on `WS-014` currently has open, summarised by type:

```text
0:000> !handle 0 0
134 Handles
Type            	Count
None            	4
Event           	38
WaitCompletionPacket	12
IoCompletion    	6
TpWorkerFactory 	2
IRTimer         	4
Directory       	3
File            	11
Key             	9
Thread          	5
Mutant          	2
Semaphore       	4
Section         	3
ALPC Port       	2
Process         	1
EtwRegistration 	28
```

A spreadsheet application holds 134 kernel objects. Most were never opened by its own code: the 28 `EtwRegistration` handles belong to system DLLs reporting telemetry, the `TpWorkerFactory` and `WaitCompletionPacket` handles to the thread pool from **Windows Threads, APCs & TLS**, the `Directory` and `Section` handles to the loader. Each line is a different **object type**, but every one is reached the same way: through a handle.

The answer to the question is **no**. A handle is an index into **the calling process's own handle table**. In another process, `0x1a4` indexes that process's table, where it may name a completely different object — an event, a registry key — or nothing at all, in which case the call fails with `STATUS_INVALID_HANDLE`. There is no global handle number for anything.

A useful picture is a cloakroom ticket. The number on it is meaningful only at the cloakroom that issued it; take it to another venue and it either matches a stranger's coat or nothing. The analogy breaks in one important place: a handle also records **what you may do** with the object. The cloakroom attendant decided, when you handed the coat over, whether your ticket lets you only collect it or also go through its pockets — and checks only the ticket afterwards, never the coat.

## From a Handle Value to the Object

A kernel debugger can resolve the handle inside `ledgerview.exe`, PID `0x1e9c`:

```text
0: kd> !handle 1a4 3 1e9c
PROCESS ffffb30a8c2d1080
    SessionId: 1  Cid: 1e9c    Peb: a3c95f6000  ParentCid: 113c
    DirBase: 1a2c5b002  ObjectTable: ffffc68d4e7b9e40  HandleCount: 134.
    Image: ledgerview.exe

Handle table at ffffc68d4e7b9e40 with 134 entries in use

01a4: Object: ffffb30a8f2d3a10  GrantedAccess: 00120089 Entry: ffffc68d4f1e2690
Object: ffffb30a8f2d3a10  Type: (ffffb30a86ef6d20) File
    ObjectHeader: ffffb30a8f2d39e0 (new version)
        HandleCount: 1  PointerCount: 32769
        Directory Object: 00000000  Name: \Users\r.okonkwo\Documents\Q3-ledger.lvd {HarddiskVolume3}
```

The `PROCESS` header is the same `EPROCESS` and `ObjectTable` pointer that **Windows Loader & Process Creation Flow** showed seconds after the process was created, when it held 27 handles; it now holds 134. The handle line carries three facts: the **object** (a file object at `ffffb30a8f2d3a10`), the **granted access** (`0x120089`), and the **entry** in the handle table where both are stored.

Turning `0x1a4` into that entry is arithmetic. The low two bits of a handle value are not part of the index — handles are multiples of 4 — so the index is `0x1a4 >> 2 = 0x69`, entry 105. Each entry is 16 bytes, so entry 105 sits at offset `0x69 × 16 = 0x690` in the table page: the `Entry` address ends `...2690`. One 4 KB page holds 256 entries; a process with more handles than that gets a second level of table pages, and beyond 256 × 512 handles a third.

The entry itself is two packed 64-bit words:

```text
0: kd> dt nt!_HANDLE_TABLE_ENTRY ffffc68d4f1e2690 Attributes ObjectPointerBits GrantedAccessBits
   +0x000 Attributes        : 0y000
   +0x000 ObjectPointerBits : 0y10110011000010101000111100101101001110011110
   +0x008 GrantedAccessBits : 0y0000100100000000010001001
```

| Field | Bits | Value | Meaning |
|:--|:--|:--|:--|
| `Unlocked` | 0 of word 0 | — | Lock bit for concurrent table access |
| `RefCnt` | 1–16 | — | Per-entry reference count |
| `Attributes` | 17–19 | `0` | Inherit, protect-from-close and audit-on-close flags; none set |
| `ObjectPointerBits` | 20–63 | `0xb30a8f2d39e` | The **object header** address shifted right 4; shift back and sign-extend to get `0xffffb30a8f2d39e0` |
| `GrantedAccessBits` | 0–24 of word 1 | `0x120089` | The access this handle was granted when opened |

![[handle-to-object.svg|How handle 0x1a4 in ledgerview.exe reaches its object. The handle value 0x1a4 shifted right two bits is index 0x69; at 16 bytes per entry, the entry is at offset 0x690 of the handle table page, 0xffffc68d4f1e2690. The entry's first 64-bit word packs Unlocked in bit 0, RefCnt in bits 1 to 16, Attributes in bits 17 to 19 and ObjectPointerBits in bits 20 to 63, holding 0xb30a8f2d39e; shifted left four bits and sign-extended that is the object header at 0xffffb30a8f2d39e0. The second word holds GrantedAccessBits 0x120089 in its low 25 bits: READ_CONTROL, SYNCHRONIZE, FILE_READ_DATA, FILE_READ_EA and FILE_READ_ATTRIBUTES. The object header is 0x30 bytes: PointerCount 32769 at offset 0, HandleCount 1 at 0x8, Lock at 0x10, TypeIndex, TraceFlags, InfoMask and Flags at 0x18 to 0x1b, ObjectCreateInfo at 0x20 and SecurityDescriptor at 0x28, which is null for a file object. The file object body begins at offset 0x30, address 0xffffb30a8f2d3a10, the address !handle reports as the object.]]

Read the drawing top to bottom: a 32-bit number becomes an index, the index selects 16 bytes, those 16 bytes hold a compressed pointer and an access mask, and the pointer leads to an object header with the object's body directly after it. Note where each fact lives. **What the handle may do** is stored in the handle entry, per handle. **What the object is** — its type, its counts, its security descriptor — is stored in the object header, once per object, shared by every handle to it.

## The Object Header: Counts, Type and Security

Every kernel object, whatever its type, starts with the same 0x30-byte header:

```text
0: kd> dt nt!_OBJECT_HEADER ffffb30a8f2d39e0
   +0x000 PointerCount     : 0n32769
   +0x008 HandleCount      : 0n1
   +0x008 NextToFree       : 0x00000000`00000001 Void
   +0x010 Lock             : _EX_PUSH_LOCK
   +0x018 TypeIndex        : 0x5c '\'
   +0x019 TraceFlags       : 0 ''
   +0x01a InfoMask         : 0x8 ''
   +0x01b Flags            : 0 ''
   +0x01c Reserved         : 0
   +0x020 ObjectCreateInfo : 0xffffb30a`8b6e2c80 _OBJECT_CREATE_INFORMATION
   +0x020 QuotaBlockCharged : 0xffffb30a`8b6e2c80 Void
   +0x028 SecurityDescriptor : (null)
   +0x030 Body             : _QUAD
```

**Two counts.** `HandleCount` is the number of open handles to the object across all processes. `PointerCount` counts every reference, including kernel code that holds the object without any handle. The object is deleted only when both reach zero. The `32769` is not 32,769 users: on current Windows, creating a handle also charges the object a batch of 32,768 references that code using the handle can consume without touching the shared counter, and the count shown is that batch plus one ordinary reference. When the handle closes, the unused part of the batch is returned.

**The type.** `TypeIndex` selects the object type — `File`, `Process`, `Event` — in the kernel's type table, which defines the type's generic-access mapping, its parse and delete procedures, and its name in `\ObjectTypes`. Since Windows 10 the stored byte is encoded with a per-boot cookie and a byte of the header's own address, so a header overwritten by a memory-corruption bug cannot simply name a different type; debugger extensions decode it, which is how `!handle` printed `File`.

**Optional headers.** Each bit set in `InfoMask` announces an extra structure placed immediately **before** the header — name information for named objects, quota information, per-process handle information and others. Here `0x8` announces the quota block.

**Security.** `SecurityDescriptor` is null because a file object is not where a file's security lives: the descriptor is stored on the volume and checked by the file system when the file is opened. Objects that exist only in memory — events, sections, processes — carry their descriptor here. How the descriptor and the caller's token produce an access decision is the subject of **Windows Security & Access Control**.

## The Object Namespace: How a Name Becomes an Object

Objects with names live in a single tree, the **object namespace**, rooted at `\`. Win32 names are translations into it. `C:\Users\r.okonkwo\Documents\Q3-ledger.lvd` reaches the kernel as `\??\C:\Users\...`, and `\??` means "this logon session's device map, then the global one, `\GLOBAL??`". The drive letter is a symbolic link:

```text
0: kd> !object \GLOBAL??\C:
Object: ffffc68d4b2a4e30  Type: (ffffb30a86ef2e80) SymbolicLink
    ObjectHeader: ffffc68d4b2a4e00 (new version)
    HandleCount: 0  PointerCount: 1
    Directory Object: ffffc68d4a00e0c0  Name: C:
    Flags: 00000000 ( Local )
    Target String is '\Device\HarddiskVolume3'
    Drive Letter Index is 3 (C:)
```

The object manager walks the path one component at a time, following `C:` to `\Device\HarddiskVolume3`. That device object's type has a **parse procedure**, so the object manager stops walking and hands the rest of the path — `\Users\r.okonkwo\Documents\Q3-ledger.lvd` — to the I/O manager and the file system, which open the file and create the file object. That split is visible in the handle output above: the name is shown relative to the volume, with the device in braces. The registry works the same way: `\REGISTRY` is a key object whose parse procedure belongs to the configuration manager.

The namespace also explains a mechanism from the loader note. `\KnownDlls` is a directory of section objects created by `smss.exe` at boot:

```text
0: kd> !object \KnownDlls
Object: ffffc68d4a2e1b20  Type: (ffffb30a86ef2f20) Directory
    ObjectHeader: ffffc68d4a2e1af0 (new version)
    HandleCount: 0  PointerCount: 41
    Directory Object: ffffc68d4a00b8f0  Name: KnownDlls

    Hash Address          Type                      Name
    ---- -------          ----                      ----
     01  ffffc68d4a3e5a60 Section                   kernel32.dll
     07  ffffc68d4a3e6f10 Section                   advapi32.dll
     19  ffffc68d4a3e7b80 Section                   user32.dll
     22  ffffc68d4a3e5c20 SymbolicLink              KnownDllPath
```

When the loader resolves `kernel32.dll` it opens `\KnownDlls\kernel32.dll` by name and maps that ready-made section — which is why, in **Windows Loader & Process Creation Flow**, `kernel32.dll` was never searched for on disk.

Named objects that applications create — mutexes, events, shared-memory sections — land in `\Sessions\<n>\BaseNamedObjects` when created with a `Local\` prefix or none, and in `\BaseNamedObjects` with `Global\`. Separate sessions therefore do not collide. Within one namespace, though, the first creator of a name owns the object, and a later caller who asks to create the same name silently receives a handle to the existing one, with `ERROR_ALREADY_EXISTS` as the only hint. A program that trusts a well-known name it did not create can be handed an object someone else controls — **name squatting**. The defences are unpredictable names, explicit security descriptors, and **private namespaces** created with `CreatePrivateNamespace`, whose boundary descriptor limits who can create objects in them.

## Access Is Decided When the Handle Is Opened

Everything that matters for security happens during the open:

```mermaid
sequenceDiagram
    autonumber
    participant P as ledgerview.exe
    participant OB as Object manager
    participant FS as File system
    participant SRM as Security reference monitor
    P->>OB: NtCreateFile(\??\C:\Users\...\Q3-ledger.lvd, GENERIC_READ)
    OB->>OB: Walk namespace, follow C: to \Device\HarddiskVolume3
    OB->>FS: Parse procedure: rest of the path
    FS->>SRM: Access check: file's descriptor + caller's token,<br/>GENERIC_READ mapped to 0x120089
    SRM-->>FS: Granted 0x120089
    FS-->>OB: File object
    OB->>OB: Insert entry 0x69: object pointer + granted 0x120089
    OB-->>P: Handle 0x1a4
    Note over P,OB: Later, every use of 0x1a4 compares the requested<br/>access with the stored 0x120089 — nothing else
    P->>OB: NtWriteFile(0x1a4, ...): needs FILE_WRITE_DATA
    OB-->>P: STATUS_ACCESS_DENIED
```

`GENERIC_READ` is translated, through the file type's generic mapping, into specific rights: `READ_CONTROL | SYNCHRONIZE | FILE_READ_DATA | FILE_READ_EA | FILE_READ_ATTRIBUTES` — exactly `0x120089`. That mask is what was stored in the entry.

**The deliberate break:** you would expect that the file's permissions are checked every time the program reads or writes, so that removing a user's access stops a program that already has the file open. They are not, and it does not. The descriptor is evaluated once, in step 4. From then on, every operation through the handle is checked only against the stored mask. Revoking access in the file's DACL affects the *next* open; existing handles keep exactly what they were granted until they are closed.

The other direction is just as strict. `r.okonkwo` owns `Q3-ledger.lvd` and has full control over it, yet when `ledgerview.exe` tries to save through handle `0x1a4`:

```text
0:000> r rax
rax=0000000000000000
0:000> !gle
LastErrorValue: (Win32) 0x5 (5) - Access is denied.
LastStatusValue: (NTSTATUS) 0xc0000022 - {Access Denied}  A process has requested access to an object, but has not been granted those access rights.
```

**Why it failed:** `WriteFile` returned zero because `NtWriteFile` was refused by the object manager, at the stage where it turns the caller's handle into an object pointer (`ObReferenceObjectByHandle`) — before the request ever reached the file system. That routine compared the access the operation requires, `FILE_WRITE_DATA` (`0x2`), with the handle's `GrantedAccessBits`, `0x120089`, found the bit missing, and returned `STATUS_ACCESS_DENIED`. The file's descriptor, which would have allowed the write, was never consulted: the program opened the file for reading, and the handle remembers only that. The fix is to open a handle with write access, not to change the file's permissions.

**The Twin.** This is the same failure as the rejected `QueueUserAPC` in **Windows Threads, APCs & TLS** — a file write and an APC queued to a thread look unrelated, but both were refused by one comparison between the access an operation needs and the access a handle was granted. Call the pattern **open-time authorization**: a security decision made once, stored in a handle, and trusted for that handle's lifetime. It is fast — a bit test instead of an access check on every read — and it is why a handle with more access than its holder needs is a liability for as long as it stays open.

## Handle Lifetime: Closing, Inheriting and Duplicating

A handle lives until `CloseHandle`, or until its process exits and the kernel closes every entry in its table. Handle counts are therefore a useful health signal. After a long session of imports:

```text
PS C:\Users\r.okonkwo> Get-Process ledgerview | Select-Object Id, HandleCount
   Id HandleCount
   -- -----------
 7836        2914
```

From 134 to 2,914 while the user's work did not grow is a **handle leak**: some code path opens objects and never closes them. Each leaked handle pins its object, and the process eventually exhausts its quota or a resource behind the objects.

Handles cross process boundaries through two general mechanisms — a few transports such as ALPC can also carry them — and both preserve open-time authorization:

- **Inheritance.** A handle created with the inherit attribute (`bInheritHandle` in `SECURITY_ATTRIBUTES`) is copied, with its granted access, into a child process created with `bInheritHandles = TRUE`, at the same handle value. A privileged process that starts a less-privileged child while holding inheritable handles hands the child those handles — a recurring cause of privilege-boundary bugs.
- **Duplication.** `DuplicateHandle` copies a handle from one process's table into another's, with the same or **reduced** access. It requires a handle to the source process with `PROCESS_DUP_HANDLE`. Holding that right over another process means being able to take copies of any handle it owns, so it should be treated as nearly as sensitive as full control of the process.

## Watching Handle Access

Because authorization happens at the open, the open is where defenders look. Sysmon Event ID 10 records a process opening another process and the access it was granted:

```text
Event ID:       10 (ProcessAccess)
SourceImage:    C:\Users\r.okonkwo\AppData\Local\Temp\upd.exe
TargetImage:    C:\Windows\system32\lsass.exe
GrantedAccess:  0x1010
CallTrace:      C:\Windows\SYSTEM32\ntdll.dll+9d2d4|C:\Windows\System32\KERNELBASE.dll+4a8f1|C:\Users\r.okonkwo\AppData\Local\Temp\upd.exe+1c27
```

`0x1010` is `PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ` — permission to read another process's memory. Opening the credential-handling process `lsass.exe` with that mask, from an unsigned binary in a temporary folder, is the access pattern of credential-theft tools, covered from the identity side in **Windows Identity, Credentials & Authentication**. The first `CallTrace` frame, `ntdll.dll+9d2d4`, is the return address inside `NtOpenProcess` — the instruction after the `syscall` in the stub layout of **Windows Native API & System Calls**.

**The Tell:**

| GrantedAccess to another process | Means | Typical reading |
|:--|:--|:--|
| `0x1000` | `PROCESS_QUERY_LIMITED_INFORMATION` | Routine — task managers and security tools do this constantly |
| `0x1010` | `+ PROCESS_VM_READ` | Memory reading; sensitive against `lsass.exe` |
| `0x1410` | `+ PROCESS_QUERY_INFORMATION` | Same, older API pattern |
| `0x0040` | `PROCESS_DUP_HANDLE` | Handle theft potential |
| `0x1fffff` | `PROCESS_ALL_ACCESS` | Full control; rare outside debuggers and installers |

Prevention works at the same moment. **Object callbacks**, registered by drivers with `ObRegisterCallbacks`, run inside the object manager on every process and thread handle open and can strip bits from the granted access before the handle exists — security products use them to protect their own processes. **Protected processes**, including `lsass.exe` when it runs as a protected process light (PPL), make the object manager refuse memory-access rights to unprotected callers, even administrators.

## Security Implications

| Mechanism | Risk | Control | Evidence |
|:--|:--|:--|:--|
| Open-time authorization | Over-broad handles keep their rights after permissions change | Open with least access; close promptly | Granted masks in handle listings |
| Process and thread handles | Memory reading, injection, handle theft | PPL, object callbacks, restricted `SeDebugPrivilege` | Sysmon Event ID 10 with `GrantedAccess` |
| Inheritance | Privileged handles leaking into children | Inherit only what is needed; explicit handle lists (`PROC_THREAD_ATTRIBUTE_HANDLE_LIST`) | Unexpected handles in a child's table |
| Named objects | Squatting a name another program trusts | Private namespaces, explicit descriptors | `ERROR_ALREADY_EXISTS` on create; unexpected owners |
| Handle leaks | Resource exhaustion | Code review, leak tracing | Rising `HandleCount` |

The design principle running through all of them is open-time authorization: Windows makes the access decision once, stores it in a handle, and trusts it from then on. Every control above either narrows that decision while it is being made or watches the moment it is made.

> [!warning] Authorized use
> Inspecting other processes' handles and opening protected processes should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Explain why a handle value is meaningful only in its own process.
- Turn a handle value into a handle-table index and entry offset, and decode an entry's object pointer and granted access.
- Read an object header's counts, type, optional headers and security descriptor, and explain why a file object's descriptor is null.
- Trace a Win32 path through the object namespace, symbolic links and a parse procedure, and connect `\KnownDlls` to DLL resolution.
- Explain open-time authorization, show why a write through a read-only handle fails, and why revoking permissions does not affect open handles.
- Describe how handles are inherited and duplicated, and why `PROCESS_DUP_HANDLE` is sensitive.
- Read Sysmon Event ID 10 access masks and name the controls — object callbacks, protected processes — that act at handle-open time.

---
> 🔼 Up: [[Windows]]
