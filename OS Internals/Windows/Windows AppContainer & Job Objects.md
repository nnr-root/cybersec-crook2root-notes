---
title: "Windows AppContainer & Job Objects"
aliases: ["AppContainer", "LowBox Token", "Job Objects", "Windows Sandboxing", "Capability SIDs", "Package SID"]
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

# 🪟 Windows AppContainer & Job Objects

> [!abstract] Note of [[Windows]]
> A sandbox on Windows is not one feature but several boundaries layered on one process: a **job object** that limits what the process and its children can do as a group, a **low-integrity AppContainer token** that changes how every access check is computed, and a private slice of the object namespace. This note builds one sandbox — the preview renderer of `ledgerview.exe` — reads each boundary in the debugger, and shows the different component behind each "access denied".

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## A Process That Runs as You but Cannot Read Your Files

> *`lvpreview.exe` runs under `r.okonkwo`'s own account on `WS-014`. Can it open `r.okonkwo`'s ledger file in her Documents folder?*
>
> Hold your answer — the section below is the response.

`ledgerview.exe` shows previews of e-mailed attachments. Attachment files come from outside the company and are parsed by complex code, so the application renders them in a separate process, `lvpreview.exe`, started confined. The kernel's view of that child:

```text
0: kd> !process 0 1 lvpreview.exe
PROCESS ffffb30a8e7d2080
    SessionId: 1  Cid: 23d4    Peb: 7b1e4d2000  ParentCid: 1e9c
    DirBase: 1c3e7a002  ObjectTable: ffffc68d52a17e80  HandleCount:  41.
    Image: lvpreview.exe
    Token                             ffffc68d52c4a060
    Job                               ffffb30a8e4a1060
```

`ParentCid: 1e9c` is the `ledgerview.exe` of every earlier note. Two lines matter: the process has a **token**, like every process, and it belongs to a **job**. The token:

```text
0: kd> !token ffffc68d52c4a060
_TOKEN 0xffffc68d52c4a060
TS Session ID: 0x1
User: S-1-5-21-2846716235-1197830411-3517093562-1104
User Groups:
 00 S-1-16-4096
    Attributes - GroupIntegrity GroupIntegrityEnabled
 01 S-1-1-0
    Attributes - Mandatory Default Enabled
 02 S-1-5-32-545
    Attributes - Mandatory Default Enabled
 03 S-1-5-4
    Attributes - Mandatory Default Enabled
 04 S-1-5-11
    Attributes - Mandatory Default Enabled
 05 S-1-5-15
    Attributes - Mandatory Default Enabled
 06 S-1-5-5-0-4946494
    Attributes - Mandatory Default Enabled LogonId
 07 S-1-2-0
    Attributes - Mandatory Default Enabled
 08 S-1-5-21-2846716235-1197830411-3517093562-513
    Attributes - Mandatory Default Enabled
Primary Group: S-1-5-21-2846716235-1197830411-3517093562-513
Privs:
 19 0x000000013 SeShutdownPrivilege               Attributes -
 23 0x000000017 SeChangeNotifyPrivilege           Attributes - Enabled Default
 25 0x000000019 SeUndockPrivilege                 Attributes -
 33 0x000000021 SeIncreaseWorkingSetPrivilege     Attributes -
 34 0x000000022 SeTimeZonePrivilege               Attributes -
Authentication ID:         (0,4b7a3e)
Impersonation Level:       Anonymous
TokenType:                 Primary
RestrictedSidCount: 0      RestrictedSids: 0x0000000000000000
PackageSid: S-1-15-2-648722678-2490793836-4130658777-4223969342-1198330335-2601036853-3680317855
CapabilityCount: 0      Capabilities: 0x0000000000000000
LowboxNumberEntry: 0xffffc68d52b9e7a0
```

The user is `r.okonkwo` — `MERIDIAN\r.okonkwo`, RID `1104` — and the groups are her ordinary ones: Everyone, Users, Interactive, Authenticated Users, This Organization, her logon-session SID (`S-1-5-5-0-4946494`, the logon ID `0x4b7a3e` in decimal), Local and Domain Users. The privileges are the five a standard user holds, all of which Windows permits at low integrity; a token for an administrator would have lost the rest. Two things are not ordinary. The integrity group is `S-1-16-4096`, **Low**. And the token carries a **package SID** in the `S-1-15-2` authority, with zero capabilities: this is an **AppContainer** token, which the kernel calls a *LowBox* token.

The answer to the question is **no**. In an AppContainer, being `r.okonkwo` is necessary but not sufficient: every access check is made twice, once for the user and once for the package, and the Documents folder grants nothing to the package. Section **The Second Access Check** shows the refusal and the component that makes it.

A useful picture is a contractor badge issued to a member of staff. It carries the employee's name, so doors that check names still recognise her, but it also says "contractor", and every door now asks a second question — *is this door open to contractors?* — before it unlocks. The analogy breaks in one place: the second question is not asked by the doors' owners case by case. It is built into the one routine that decides every access in Windows, so a door that never heard of contractors refuses them by default.

## The Job: Limits on the Process as a Group

A **job object** is a kernel object that groups processes and applies limits to the group. Processes started inside a job stay in it, and so do their children, so whatever the limits forbid, no descendant can do either. `ledgerview.exe` created the job, set its limits, and created `lvpreview.exe` inside it:

```text
0: kd> !job ffffb30a8e4a1060 7
Job at ffffb30a8e4a1060
  Basic Accounting Information
    TotalProcesses:            0x1
    ActiveProcesses:           0x1
    TotalTerminatedProcesses:  0x0
  Limit Information (LimitFlags: 0x2508)
  Limit Information (EffectiveLimitFlags: 0x2508)
    JOB_OBJECT_LIMIT_ACTIVE_PROCESS
        ActiveProcessLimit:     1
    JOB_OBJECT_LIMIT_PROCESS_MEMORY
        ProcessMemoryLimit:     0x10000000
    JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
  Processes assigned to this job:
    PROCESS ffffb30a8e7d2080
    SessionId: 1  Cid: 23d4    Peb: 7b1e4d2000  ParentCid: 1e9c
    Image: lvpreview.exe
```

`LimitFlags 0x2508` is four flags: `0x8`, at most one active process; `0x100`, a 256 MB memory ceiling per process; `0x400`, terminate on an unhandled exception instead of showing an error dialog; and `0x2000`, kill every process in the job when the last handle to the job closes. The last one means that if `ledgerview.exe` exits or crashes, the kernel closes its job handle and `lvpreview.exe` dies with it — a sandboxed process can never outlive its broker.

The process limit is easy to see working. When a crafted attachment makes the renderer try to start a command shell:

```text
0:000> !gle
LastErrorValue: (Win32) 0x718 (1816) - Not enough quota is available to process this command.
LastStatusValue: (NTSTATUS) 0xc0000044 - Insufficient quota exists to complete the operation.
```

**Why it failed:** the refusal came from the kernel's process-creation path, at the stage inside `NtCreateUserProcess` where a new process is added to its creator's job. Adding it would raise the active-process count to 2 against an `ActiveProcessLimit` of 1, so the kernel tore the half-built process down before its first thread ran and returned `STATUS_QUOTA_EXCEEDED` (`0xC0000044`), which Win32 reports as `ERROR_NOT_ENOUGH_QUOTA` (1816). No token, no access check and no file was involved: a job limit is a count, enforced regardless of who asks.

Jobs also carry **UI restrictions** (`JOB_OBJECT_UILIMIT_*`) that stop members reading the clipboard, changing desktop settings or touching windows owned by processes outside the job, and **notification limits** that report rather than enforce. Browsers, Windows services and containers all use jobs for this group-level containment.

## The AppContainer Token

The token is the second boundary, and it is built from three ingredients.

**Low integrity.** `S-1-16-4096` places the process at the Low mandatory level. Under **Mandatory Integrity Control**, covered in **Windows Security & Access Control**, a Low process cannot write to objects labelled Medium or above — which is every object without an explicit label — whatever their DACL says.

**A package SID.** The `S-1-15-2-...` SID identifies this particular AppContainer. It is not random: Windows derives it from the AppContainer's profile name, `LedgerView.Preview`, so the same name always produces the same SID on every machine. The derivation is a hash:

![[appcontainer-sid-derivation.svg|How the package SID of the LedgerView.Preview AppContainer is derived. The profile name is lowercased to ledgerview.preview and encoded as UTF-16LE, 36 bytes. Its SHA-256 digest is 32 bytes beginning f6 b8 aa 26. The first 28 bytes become seven little-endian 32-bit sub-authorities: 648722678, 2490793836, 4130658777, 4223969342, 1198330335, 2601036853 and 3680317855; the last 4 bytes are unused. The binary SID is 40 bytes: revision 1, sub-authority count 8, identifier authority 15 as six big-endian bytes, sub-authority 2 marking an AppContainer SID, then the seven hash-derived sub-authorities. Written as text it is S-1-15-2- followed by the seven numbers.]]

Read the drawing top to bottom. The name is lowercased and hashed with SHA-256; the first 28 bytes of the digest, read as seven little-endian 32-bit numbers, become the SID's last seven sub-authorities. The binary SID that ends up in tokens and ACLs is 40 bytes: a revision, a count, the identifier authority `15` (`APPLICATION_PACKAGE_AUTHORITY`) stored big-endian, then the sub-authorities stored little-endian — `2` first, meaning "AppContainer", followed by the hash. The four leftover digest bytes are discarded.

**Capabilities.** A capability is another SID, in the `S-1-15-3` space, that grants the container one specific class of access: `S-1-15-3-1` is `internetClient`, `S-1-15-3-3` is `privateNetworkClientServer`, `S-1-15-3-4` is `picturesLibrary`, and named capabilities hash their names much as package SIDs do. `lvpreview.exe` has `CapabilityCount: 0` — the most restrictive container possible.

A LowBox token also gets a **LowboxNumberEntry**, a per-container number the kernel uses to give the container its own slice of the object namespace, examined in **A Private Namespace**.

## The Second Access Check

An ordinary access check, as **Windows Security & Access Control** describes it, compares an object's DACL with the caller's user SID, group SIDs and privileges. For an AppContainer token, the security reference monitor runs it twice and grants only what **both** passes allow:

```mermaid
flowchart TD
    R["Open request<br/>desired access"] --> M{"Mandatory integrity:<br/>Low may not write up"}
    M -- "violates" --> D["Denied"]
    M --> P1{"Pass 1: DACL vs user and groups<br/>(r.okonkwo, Users, Everyone...)"}
    P1 -- "not granted" --> D
    P1 --> P2{"Pass 2: DACL vs package SID,<br/>capability SIDs, ALL APPLICATION PACKAGES"}
    P2 -- "not granted" --> D
    P2 --> G["Granted = pass 1 ∩ pass 2"]
```

Pass 2 replaces the user's identity with the container's: the package SID, each capability SID, and the group `ALL APPLICATION PACKAGES` (`S-1-15-2-1`). An object is reachable from inside the container only if its DACL grants something to one of those. Compare two objects on `WS-014`:

```text
C:\Users\r.okonkwo> icacls C:\Users\r.okonkwo\Documents
C:\Users\r.okonkwo\Documents NT AUTHORITY\SYSTEM:(I)(OI)(CI)(F)
                             BUILTIN\Administrators:(I)(OI)(CI)(F)
                             MERIDIAN\r.okonkwo:(I)(OI)(CI)(F)

Successfully processed 1 files; Failed processing 0 files
C:\Users\r.okonkwo> icacls C:\Windows\System32\version.dll
C:\Windows\System32\version.dll NT SERVICE\TrustedInstaller:(F)
                                BUILTIN\Administrators:(RX)
                                NT AUTHORITY\SYSTEM:(RX)
                                BUILTIN\Users:(RX)
                                APPLICATION PACKAGE AUTHORITY\ALL APPLICATION PACKAGES:(RX)
                                APPLICATION PACKAGE AUTHORITY\ALL RESTRICTED APPLICATION PACKAGES:(RX)

Successfully processed 1 files; Failed processing 0 files
```

System DLLs grant read and execute to `ALL APPLICATION PACKAGES`, which is why a container can load them at all. The Documents folder grants nothing to any package SID. So when the renderer tries to open the ledger file itself:

```text
0:000> !gle
LastErrorValue: (Win32) 0x5 (5) - Access is denied.
LastStatusValue: (NTSTATUS) 0xc0000022 - {Access Denied}  A process has requested access to an object, but has not been granted those access rights.
```

**Why it failed:** the security reference monitor refused it during the open, in the access check the file system requested for `NtCreateFile`. Pass 1 succeeded — `MERIDIAN\r.okonkwo` has full control of the folder. Pass 2 then evaluated the same DACL against the package SID and `ALL APPLICATION PACKAGES`, found no entry for either, and granted nothing; the intersection of "everything" and "nothing" is nothing, so the result was `STATUS_ACCESS_DENIED`. No handle was created.

**The deliberate break:** you would expect a process running as `r.okonkwo` to be able to open anything `r.okonkwo` can. An AppContainer breaks the link between *who the user is* and *what the process may touch*. The user still matters — pass 1 can still deny — but it is no longer enough. That is precisely the property a sandbox needs: code processing an untrusted attachment runs with the user's identity for accounting and auditing, and with almost none of the user's reach.

## A Private Namespace

Named objects follow the same idea. When `ledgerview.exe` created `Local\LedgerViewRecent` in **Windows Sections & Shared Memory**, `Local\` meant `\Sessions\1\BaseNamedObjects`. When `lvpreview.exe` asks for the same name, the object manager redirects `Local\` for a LowBox token to a directory of the container's own:

```text
0: kd> !object \Sessions\1\AppContainerNamedObjects\S-1-15-2-648722678-2490793836-4130658777-4223969342-1198330335-2601036853-3680317855
Object: ffffc68d52d1f6c0  Type: (ffffb30a86ef2f20) Directory
    ObjectHeader: ffffc68d52d1f690 (new version)
    HandleCount: 1  PointerCount: 32770
    Directory Object: ffffc68d4c6e3b10  Name: S-1-15-2-648722678-2490793836-4130658777-4223969342-1198330335-2601036853-3680317855

    Hash Address          Type                      Name
    ---- -------          ----                      ----
     14  ffffc68d52e0a3f0 Section                   LedgerViewRecent
```

The directory is named after the package SID, and the `LedgerViewRecent` inside it is a **different** section object (`ffffc68d52e0a3f0`) from the parent's (`ffffc68d51b3e8d0`): the renderer created a new, empty one. It cannot see the parent's recent-files list by name, and — the security half — it cannot squat a name that unsandboxed processes will later trust, the risk described in **Windows Handles & the Object Manager**. The same per-container redirection applies to the registry and to a container-specific profile folder under `AppData\Local\Packages`.

## The Network Boundary

The third refusal comes from a different component again. An attachment refers to an image hosted at `192.0.2.10`, and the renderer tries to fetch it:

```text
0:000> !gle
LastErrorValue: (Win32) 0x271d (10013) - An attempt was made to access a socket in a way forbidden by its access permissions.
LastStatusValue: (NTSTATUS) 0xc0000022 - {Access Denied}  A process has requested access to an object, but has not been granted those access rights.
```

**Why it failed:** the connect was rejected in the kernel's network stack by the **Windows Filtering Platform**, at its application-layer-enforcement connect stage, not by any file or object ACL. Windows installs WFP filters that block network access for every AppContainer unless its token carries a network capability — `internetClient` for outbound internet connections, `privateNetworkClientServer` for the local network. `lvpreview.exe` has no capabilities, so the filter matched, the socket layer returned `STATUS_ACCESS_DENIED`, and Winsock reported `WSAEACCES` (10013). Loopback is blocked for AppContainers by default as well, so a container cannot reach a service on its own machine through `127.0.0.1` either.

**The Tell.** Three refusals in one sandbox, three different components — and only the error codes and the stage tell them apart:

| Symptom | Code | Component | What it checked |
|:--|:--|:--|:--|
| Creating a child process fails | 1816 / `0xC0000044` | Process creation, job limits | Active-process count against the job's limit |
| Opening a file fails | 5 / `0xC0000022` | Security reference monitor | Second access-check pass against the package SID |
| A connect fails | 10013 / `WSAEACCES` | Windows Filtering Platform | Network capability SIDs in the token |
| An operation through an existing handle fails | 5 / `0xC0000022` | Object manager, at handle use | The handle's granted mask (**Windows Handles & the Object Manager**) |

The two "access denied" rows look identical in `!gle` and are not the same failure: one never produced a handle, the other had one with too little access. Telling them apart is a matter of asking whether the open succeeded.

## How a Broker Works With Its Sandbox

A process that can read no user files and reach no network is only useful if something passes it work. That something is the **broker** — here `ledgerview.exe`, running unsandboxed at medium integrity:

```mermaid
sequenceDiagram
    autonumber
    participant B as ledgerview.exe (broker, Medium)
    participant K as Kernel
    participant S as lvpreview.exe (sandbox, Low, AppContainer, job)
    B->>K: CreateJobObject + SetInformationJobObject (limits 0x2508)
    B->>K: CreateProcess with SECURITY_CAPABILITIES<br/>(package SID, no capabilities), inside the job
    K-->>S: Process starts with a LowBox token
    B->>B: Open the attachment itself (its own access)
    B->>K: DuplicateHandle into S: read-only file handle
    S->>S: Parse and render the attachment
    S->>B: Rendered pixels through a shared section
    B->>B: Validate size and format before displaying
```

The broker opens the attachment with its own rights and hands the renderer a **duplicated, read-only handle** — open-time authorization from the handles note, used on purpose: the sandbox receives exactly one capability, to read one file, without being able to open anything by name. Results come back through a shared section, the mechanism from the sections note, and the broker treats everything in it as untrusted input.

This is the whole security model of a sandbox: the confined process is assumed compromised, and the boundary is everything that process can reach. That is a short list here — one read-only handle, one shared buffer, the system DLLs, its own namespace directory — and each item on it is somewhere a defender can look.

## Security Implications

| Boundary | What it removes | How it fails | What to audit |
|:--|:--|:--|:--|
| Job object | Child processes, unbounded memory, outliving the broker | Limits set too loosely; a job that does not use `KILL_ON_JOB_CLOSE` | Job limit flags of sandboxed processes |
| Low integrity | Writing to anything not explicitly labelled low | Objects deliberately labelled low for convenience | Mandatory labels in SACLs |
| Package SID (pass 2) | Reach into the user's files, registry and objects | Objects whose DACL grants `ALL APPLICATION PACKAGES` write or full access | Searching for `S-1-15-2-1` and package SIDs in DACLs with write rights |
| Capabilities | Network, libraries, devices | Over-broad capability sets | Capability SIDs in the token |
| Private namespace | Seeing and squatting other processes' named objects | — | `AppContainerNamedObjects` contents |
| Broker IPC | — (this is the intended path in) | Trusting what the sandbox sends; handing it handles with too much access | Every handle duplicated into the sandbox and every message parsed from it |

Reasoning about a sandbox boundary starts from the last row. A confined process can only affect the world through what it is given and what the system grants to every container; a weakness in either — an object that grants write access to all application packages, a broker that parses a message without validating it, a kernel bug reachable from Low — is what sandbox assessments look for, and what defenders audit first.

> [!warning] Authorized use
> Inspecting other processes' tokens and jobs, and testing sandbox boundaries, should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Read a LowBox token and identify its low integrity level, package SID, capabilities and removed privileges.
- Derive an AppContainer package SID from its profile name, and lay out the 40-byte binary SID.
- Read a job's limit flags and explain how a job confines a process and its descendants, including `KILL_ON_JOB_CLOSE`.
- Explain the two-pass access check, and why a process running as a user cannot open that user's files from an AppContainer.
- Explain how `Local\` names are redirected to a per-container namespace directory, and what that prevents.
- Tell apart job-limit, access-check, network-filter and handle-mask refusals from their codes and stages.
- Describe the broker pattern and list the reachable surface that bounds a sandbox.

---
> 🔼 Up: [[Windows]]
