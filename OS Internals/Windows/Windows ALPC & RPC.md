---
title: "Windows ALPC & RPC"
aliases: ["ALPC", "Advanced Local Procedure Call", "LRPC", "MS-RPC", "Windows RPC", "ncalrpc", "RPC Impersonation"]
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

# 🪟 Windows ALPC & RPC

> [!abstract] Note of [[Windows]]
> Most of what a Windows process asks of the rest of the system — services, the security subsystem, other applications — travels as a remote procedure call, and on one machine those calls ride **ALPC** ports in the kernel. This note follows one call from `ledgerview.exe` to a local service, from the port it connects to, through the marshalled bytes and the server thread that runs it, to the question that decides its security: whose rights does the server use while it works?

## Parent Learning Order
Windows Architecture & Kernel -> Windows Memory Internals & Exploit Mitigations -> Windows Loader & Process Creation Flow -> Windows Native API & System Calls -> Windows Imports, IAT & API Sets -> Windows Threads, APCs & TLS -> Windows Exception Dispatch & Unwinding -> Windows Handles & the Object Manager -> Windows Sections & Shared Memory -> Windows AppContainer & Job Objects -> Windows ALPC & RPC -> Windows Drivers I-O & Kernel Debugging -> Windows Processes, Services & Boot -> Windows File System & Registry -> Windows Networking Internals -> Windows Security & Access Control -> Windows Identity, Credentials & Authentication -> Windows Active Directory & Domains -> Windows Command Prompt & Batch -> Windows PowerShell -> Windows Logging & Auditing -> Windows Diagnostics, Crash Dumps & Performance -> Windows Sysinternals & Troubleshooting

## A Function Call That Runs as Someone Else

> *`ledgersvc.exe` runs as `SYSTEM`. When `ledgerview.exe`, running as `r.okonkwo`, calls it to write an export file to a path `ledgerview.exe` chooses, whose permissions decide whether the write is allowed?*
>
> Hold your answer — the section below is the response.

`ledgerview.exe` has an export feature that it does not perform itself. It asks the **LedgerSync** service, `ledgersvc.exe`, which also synchronises ledgers with the finance share on `FS01`. Seen from the kernel debugger on `WS-014`, the request is a connection between two processes in different sessions:

```text
0: kd> !alpc /lpp ffffb30a8c2d1080

Ports created by the process ffffb30a8c2d1080:

Ports the process ffffb30a8c2d1080 is connected to:

    ffffb30a8f6e2c90('LedgerSyncRpc') 0, 3 connections
        ffffb30a8f71d6e0 0 ->ffffb30a8f71a3c0 0 ffffb30a8e91a080('ledgersvc.exe')
```

`ffffb30a8c2d1080` is the `ledgerview.exe` (PID `0x1e9c`) of every earlier note. It is connected to a port named `LedgerSyncRpc`, owned by `ledgersvc.exe`; three clients are connected in total. The second line is this client's own channel: its communication port `ffffb30a8f71d6e0`, paired with a server communication port `ffffb30a8f71a3c0` inside the service.

In source code, the export is one line — a call to a function, `LsSyncExport(binding, L"C:\\Exports\\q3-close.lvx", 3)`. It looks like any other call, so the natural answer to the question is "`r.okonkwo`'s, as for everything else `ledgerview.exe` does".

**The deliberate break:** a remote procedure call is not a function call. The function runs on a thread **in the server's process**, under **the server's token**: by default, every file it opens is opened as `SYSTEM`. The caller's identity reaches the server only as information carried with the message, and becomes the identity of the work only if the server explicitly **impersonates** the client — and only to the degree the client allowed. The answer to the question is therefore "whichever the server decides to use", which is why the design of a service's RPC interface is a security boundary, examined in **Whose Rights the Server Uses**.

A useful picture is a request form sent to a records office. The clerk who handles it uses the office's keys, not yours. If the office wants your authority to apply, the clerk must stop and act under a signed authorisation you enclosed, and you decided when you signed it whether it lets the clerk merely confirm who you are or actually act as you. The analogy breaks in one place: "acting as you" is not a matter of the clerk's honesty. The kernel replaces the server thread's token with yours, so every access check made while it lasts is genuinely made against your identity.

## Ports: the Named Door and the Private Channels

ALPC — **Advanced Local Procedure Call** — is the kernel's message-passing mechanism between processes on one machine. Its object is the **ALPC port**, an object type like `File` or `Section` from **Windows Handles & the Object Manager**, reached through handles and, for the port a server listens on, through a name:

```text
0: kd> !object "\RPC Control\LedgerSyncRpc"
Object: ffffb30a8f6e2c90  Type: (ffffb30a86ef7a80) ALPC Port
    ObjectHeader: ffffb30a8f6e2c60 (new version)
    HandleCount: 1  PointerCount: 32772
    Directory Object: ffffc68d4a3b07e0  Name: LedgerSyncRpc
```

There are three kinds of port, and only the first has a name:

| Port | Created by | Owned by | Purpose |
|:--|:--|:--|:--|
| Server connection port (`\RPC Control\LedgerSyncRpc`) | `NtAlpcCreatePort` in the server | `ledgersvc.exe` | The named door clients find and knock on |
| Server communication port | `NtAlpcAcceptConnectPort` in the server | `ledgersvc.exe` | The server's end of one client's channel |
| Client communication port | `NtAlpcConnectPort` in the client | `ledgerview.exe` | The client's end of that channel |

Connecting is a three-step exchange in which the server sees who is knocking before it opens anything:

```mermaid
sequenceDiagram
    autonumber
    participant C as ledgerview.exe (client)
    participant K as Kernel (ALPC)
    participant S as ledgersvc.exe (server)
    S->>K: NtAlpcCreatePort "\RPC Control\LedgerSyncRpc"
    S->>K: NtAlpcSendWaitReceivePort (wait for messages)
    C->>K: NtAlpcConnectPort "\RPC Control\LedgerSyncRpc"
    K->>K: Look up the name, access-check the port's security descriptor
    K-->>S: Connection request, with the client's PID, TID and token
    S->>K: NtAlpcAcceptConnectPort (accept)
    K-->>C: Client communication port handle
    C->>K: NtAlpcSendWaitReceivePort (request, wait for reply)
    K-->>S: Request delivered on the server communication port
    S->>K: NtAlpcSendWaitReceivePort (reply)
    K-->>C: Reply
```

The kernel's view of the named port, with its owner and empty queues — no request is in flight:

```text
0: kd> !alpc /p ffffb30a8f6e2c90
Port ffffb30a8f6e2c90
  Type                      : ALPC_CONNECTION_PORT
  CommunicationInfo         : ffffc68d53b41c20
    ConnectionPort          : ffffb30a8f6e2c90 (LedgerSyncRpc), Connections
    ClientCommunicationPort : 0000000000000000
    ServerCommunicationPort : 0000000000000000
  OwnerProcess              : ffffb30a8e91a080 (ledgersvc.exe), Connections
  SequenceNo                : 0x00000009 (9)
  CompletionPort            : ffffb30a8f6d4e40
  CompletionList            : 0000000000000000
  ConnectionPending         : No
  ConnectionRefused         : No
  Disconnected              : No
  Closed                    : No
  FlushOnClose              : Yes
  ReturnExtendedInfo        : No
  Waitable                  : No
  Security                  : Static
  Wow64CompletionList       : No

  Main queue is empty.
  Direct message queue is empty.
  Large message queue is empty.
  Pending queue is empty.
  Canceled queue is empty.
```

`CompletionPort` is set: the server does not dedicate a thread to waiting on the port, but has the thread pool from **Windows Threads, APCs & TLS** pick up arriving messages, which is why the server-side stack in **The Call Through the Runtime** starts in a thread-pool worker.

## Messages, Views & Handles

Every ALPC message begins with a fixed header, `PORT_MESSAGE`, which the kernel fills in and the server reads:

```text
0: kd> dt nt!_PORT_MESSAGE
   +0x000 u1               : <unnamed-tag>
   +0x004 u2               : <unnamed-tag>
   +0x008 ClientId         : _CLIENT_ID
   +0x008 DoNotUseThisField : Float
   +0x018 MessageId        : Uint4B
   +0x020 ClientViewSize   : Uint8B
   +0x020 CallbackId       : Uint4B
```

| Offset | Field | Meaning |
|:--|:--|:--|
| `0x00` | `u1.s1.DataLength`, `u1.s1.TotalLength` | Two 16-bit lengths: the payload, and payload plus this header |
| `0x04` | `u2.s2.Type`, `u2.s2.DataInfoOffset` | Message kind — request, reply, datagram, connection request, port closed — and flags |
| `0x08` | `ClientId` | The sender's process and thread IDs, **written by the kernel**, not the sender |
| `0x18` | `MessageId` | Pairs a reply with its request |
| `0x20` | `ClientViewSize` / `CallbackId` | Size of a mapped view, or a callback identifier |

Two details carry the security of the mechanism. The `ClientId` comes from the kernel, so a server can trust which process and thread sent a message — though not what the message says. And the lengths are 16-bit, so a single message is bounded at 64 KB; anything larger travels separately.

That "separately" is ALPC's set of **message attributes**, optional blocks passed beside the message:

- A **view** attribute maps a view of a shared section into the receiver, the mechanism from **Windows Sections & Shared Memory**; the RPC runtime uses it for large arguments instead of copying them through the kernel.
- A **handle** attribute duplicates a handle into the receiver, one of the transports named in **Windows Handles & the Object Manager**.
- A **security** attribute carries the client's security quality of service, which governs impersonation.
- A **context** attribute lets the server attach its own per-connection or per-message data and find it again on the next message.

## RPC on Top: Interfaces, Opnums & Endpoints

Almost no application calls `NtAlpcSendWaitReceivePort` itself. It uses **RPC**, the Microsoft implementation of DCE/RPC, through which a call to a function in a stub becomes a message to a server. An RPC service declares its functions in **IDL**, an interface definition:

```c
[
    uuid(1c58803c-ee16-4573-a4c9-a5670e75d190),
    version(1.0)
]
interface LedgerSync
{
    long LsGetStatus([in] handle_t h, [out] unsigned long *State);
    long LsSyncNow([in] handle_t h);
    long LsSyncExport([in] handle_t h, [in, string] const wchar_t *DestPath, [in] unsigned long Flags);
}
```

The **interface UUID and version** name the interface. Each function is identified by its position, its **operation number** or **opnum**: `LsGetStatus` is 0, `LsSyncNow` 1, `LsSyncExport` 2. The MIDL compiler turns the IDL into client and server stubs; the server registers the interface with the runtime, and listens on one or more **endpoints** chosen by a **protocol sequence**:

| Protocol sequence | Transport | Endpoint | Reaches |
|:--|:--|:--|:--|
| `ncalrpc` | ALPC | A port name under `\RPC Control` | The same machine only |
| `ncacn_np` | SMB named pipe | `\pipe\<name>` on port 445 | Local and remote |
| `ncacn_ip_tcp` | TCP | A port, usually dynamic, found through the endpoint mapper on 135 | Local and remote |

LedgerSync listens on `ncalrpc:[LedgerSyncRpc]` only, which is why its port appeared in `\RPC Control`. That directory holds every local RPC endpoint on the machine, named ones and the dynamic ones the runtime generates:

```text
0: kd> !object "\RPC Control"
Object: ffffc68d4a3b07e0  Type: (ffffb30a86ef2f20) Directory
    ObjectHeader: ffffc68d4a3b07b0 (new version)
    HandleCount: 1  PointerCount: 32772
    Directory Object: ffffc68d4a00b8f0  Name: RPC Control

    Hash Address          Type                      Name
    ---- -------          ----                      ----
     03  ffffb30a8b2c15d0 ALPC Port                 epmapper
     11  ffffb30a8b3e4a90 ALPC Port                 lsasspirpc
     17  ffffb30a8f6e2c90 ALPC Port                 LedgerSyncRpc
     22  ffffb30a8b41d2f0 ALPC Port                 ntsvcs
     29  ffffb30a8e2f6b10 ALPC Port                 LRPC-3c8f1a2b9d0e7f6a54
```

`ntsvcs` is the Service Control Manager's endpoint, `lsasspirpc` the Local Security Authority's, `epmapper` the endpoint mapper's local face. A name of the `LRPC-` form is a dynamic endpoint, created when a server did not ask for a specific one.

## The Call Through the Runtime

When `ledgerview.exe` calls `LsSyncExport`, its client stub hands the arguments to the RPC runtime in `rpcrt4.dll`, which **marshals** them into a flat buffer, sends it as an ALPC request and waits for the reply. In `ledgersvc.exe`, a thread-pool worker picks the message up, and the runtime finds the interface, checks it, unmarshals the arguments and calls the server's implementation. Stopped at that implementation:

```text
0:004> kc
 # Call Site
00 ledgersvc!LsSyncExport
01 RPCRT4!Invoke
02 RPCRT4!NdrStubCall2
03 RPCRT4!NdrServerCall2
04 RPCRT4!DispatchToStubInCNoAvrf
05 RPCRT4!RPC_INTERFACE::DispatchToStubWorker
06 RPCRT4!RPC_INTERFACE::DispatchToStub
07 RPCRT4!LRPC_SCALL::DispatchRequest
08 RPCRT4!LRPC_SCALL::HandleRequest
09 RPCRT4!LRPC_ADDRESS::HandleRequest
0a RPCRT4!LRPC_ADDRESS::ProcessIO
0b RPCRT4!LrpcIoComplete
0c ntdll!TppAlpcpExecuteCallback
0d ntdll!TppWorkerThread
0e KERNEL32!BaseThreadInitThunk
0f ntdll!RtlUserThreadStart
```

Read it from the bottom. A thread-pool worker (`0d`) received an ALPC completion (`0c`, `0b`); the **LRPC** layer — RPC over ALPC — matched it to an endpoint and a call (`0a`–`07`); the interface layer found `LedgerSync` 1.0 and the opnum (`06`–`04`); the **NDR engine** (`03`–`01`) unmarshalled the arguments and called the function (`00`). The routine's arguments are ordinary C values by now; what crossed the process boundary is visible one frame earlier, in the `RPC_MESSAGE` that `NdrServerCall2` received:

```text
0:004> dt ledgersvc!_RPC_MESSAGE 000000a1`c3f7e8a0
   +0x000 Handle           : 0x000001c8`4e1b7d60 Void
   +0x008 DataRepresentation : 0x10
   +0x010 Buffer           : 0x000001c8`4e2a1f30 Void
   +0x018 BufferLength     : 0x40
   +0x01c ProcNum          : 2
   +0x020 TransferSyntax   : 0x00007ff6`1b8c2a90 _RPC_SYNTAX_IDENTIFIER
   +0x028 RpcInterfaceInformation : 0x00007ff6`1b8c2b10 Void
   +0x030 ReservedForRuntime : 0x000001c8`4e1c03a8 Void
   +0x038 ManagerEpv       : (null)
   +0x040 ImportContext    : (null)
   +0x048 RpcFlags         : 0x1000
0:004> dt ledgersvc!_RPC_SYNTAX_IDENTIFIER 00007ff6`1b8c2a90
   +0x000 SyntaxGUID       : _GUID {8a885d04-1ceb-11c9-9fe8-08002b104860}
   +0x010 SyntaxVersion    : _RPC_VERSION
0:004> db 000001c8`4e2a1f30 L40
000001c8`4e2a1f30  18 00 00 00 00 00 00 00-18 00 00 00 43 00 3a 00  ............C.:.
000001c8`4e2a1f40  5c 00 45 00 78 00 70 00-6f 00 72 00 74 00 73 00  \.E.x.p.o.r.t.s.
000001c8`4e2a1f50  5c 00 71 00 33 00 2d 00-63 00 6c 00 6f 00 73 00  \.q.3.-.c.l.o.s.
000001c8`4e2a1f60  65 00 2e 00 6c 00 76 00-78 00 00 00 03 00 00 00  e...l.v.x.......
```

`ProcNum: 2` is the opnum of `LsSyncExport`. `DataRepresentation 0x10` declares little-endian integers and ASCII characters. The transfer syntax GUID `8a885d04-…` is **NDR 2.0**, the original DCE encoding, because `LedgerSync`'s IDL is compiled with MIDL's `/protocol dce`.

## Reading the Marshalled Arguments

The 64-byte buffer at `Buffer` is the arguments themselves, laid out by the NDR 2.0 rules:

![[rpc-ndr-request.svg|The 64-byte NDR request buffer of an LsSyncExport call, opnum 2, drawn as four rows of sixteen bytes. Bytes 0 to 3 are the maximum count, 24; bytes 4 to 7 the offset, 0; bytes 8 to 11 the actual count, 24. Bytes 12 to 59 are the 24 UTF-16LE characters of C:\Exports\q3-close.lvx, two bytes each, the last two being the terminating zero. Bytes 60 to 63 are the Flags argument, 3. The binding handle is not in the buffer: it selects the connection instead of travelling in it.]]

A `[string]` argument travels as a **conformant varying string**: a maximum count, an offset and an actual count, each a 32-bit integer, followed by the characters, including the terminating zero. The string is 23 characters and its terminator, so both counts are `0x18`, 24; 48 bytes of characters bring the buffer to byte 60, already 4-aligned, where the next argument, `Flags`, sits as a 32-bit 3. The `handle_t` binding handle does not appear: it selects the connection the call goes over and is never marshalled.

The server's stub **trusts none of these numbers**. Before the routine runs, the NDR engine checks that the actual count does not exceed the maximum, that the characters fit in the 64 bytes received, and that the string really ends in a zero. A request built by hand with an actual count of `0x400` in the same 64-byte buffer never reaches `LsSyncExport`:

```text
0:000> !gle
LastErrorValue: (Win32) 0x6f7 (1783) - The stub received bad data.
LastStatusValue: (NTSTATUS) 0 - STATUS_SUCCESS
```

**Why it failed:** the refusal came from the NDR unmarshalling engine in the **server's** `rpcrt4.dll`, at the stage between receiving the message and calling the routine. Unmarshalling the string, it found an actual count claiming 2,048 bytes of characters in a buffer with 52 left, raised `RPC_X_BAD_STUB_DATA`, and the runtime returned that to the client as the call's result. `LastStatusValue` is zero because no NT system call failed: the ALPC exchange itself worked, and the error is an RPC-layer verdict carried back in the reply.

> [!note] NDR64
> With MIDL's default `/protocol all`, two 64-bit peers negotiate the **NDR64** transfer syntax (`71710533-beba-4937-8319-b5dbef9ccc36`) instead. Its counts are 64-bit and its alignment rules differ, so the same call produces a different buffer, and a dump read with NDR 2.0 rules goes wrong from the first field. Check `TransferSyntax` before decoding any buffer.

## Whose Rights the Server Uses

At the breakpoint above, the server thread runs as `SYSTEM`. Before it creates the export file, `LsSyncExport` calls `RpcImpersonateClient`, and the thread changes:

```text
0: kd> !thread ffffb30a8f4c2080 1
THREAD ffffb30a8f4c2080  Cid 0b6c.1a50  Teb: 000000a1c3e5b000 Win32Thread: 0000000000000000 RUNNING on processor 2
Impersonation token:  ffffc68d53a1e060 (Level Impersonation)
Owning Process            ffffb30a8e91a080       Image:         ledgersvc.exe
0: kd> !token ffffc68d53a1e060 -n
_TOKEN 0xffffc68d53a1e060
TS Session ID: 0x1
User: S-1-5-21-2846716235-1197830411-3517093562-1104 (User: MERIDIAN\r.okonkwo)
Impersonation Level:       Impersonation
TokenType:                 Impersonation
```

The process `ledgersvc.exe` is still `SYSTEM`, but thread `0x1a50` now carries an **impersonation token** for `r.okonkwo`, and access checks for anything this thread opens use it. `CreateFileW` on `C:\Exports\q3-close.lvx` is checked against her rights, exactly as if `ledgerview.exe` had opened it; `RpcRevertToSelf` removes the token afterwards. The kernel built that token from the client's security context, which ALPC captured at connection time, and the **client** decided how far it could be used. Its security quality of service names one of four levels:

| Level | The server may |
|:--|:--|
| Anonymous | Learn nothing about the client |
| Identification | Read the client's identity and groups, and perform its own checks against them — but not open objects as the client |
| Impersonation | Act as the client on this machine |
| Delegation | Act as the client on other machines as well |

A later build of `ledgerview.exe` tightened its binding to Identification for every service it talks to, and exports stopped working:

```text
0:004> !gle
LastErrorValue: (Win32) 0x542 (1346) - Either a required impersonation level was not provided, or the provided impersonation level is invalid.
LastStatusValue: (NTSTATUS) 0xc00000a5 - A specified impersonation level is invalid.
```

**Why it failed:** the refusal came from the kernel, in the server, at the moment `CreateFileW` asked the security reference monitor to check access with the thread's token. `RpcImpersonateClient` had succeeded — it attached an **Identification**-level token — but an identification token may be inspected, not used to open objects, so the open failed with `STATUS_BAD_IMPERSONATION_LEVEL` before the file's DACL was ever consulted. The client's choice, made in its own process, was enforced in the server's.

A server can only impersonate at a useful level if it holds `SeImpersonatePrivilege` or is running as the same user; otherwise the token it receives is downgraded to Identification. Services hold that privilege by default, which is what makes impersonation available to them — and what makes a service account a high-value position: whoever controls code in a process with `SeImpersonatePrivilege` can act as any client that connects to it at Impersonation level.

**The Tell.** The opposite mistake is the classic one. The first release of `LedgerSync` never called `RpcImpersonateClient`, so `LsSyncExport` created files **as `SYSTEM`** at whatever path the client sent. Any local user could have the service write an export into a directory she cannot write herself, such as `C:\Windows\System32` — a **confused deputy**, a privileged component using its authority on an unprivileged caller's behalf. In a process trace, the difference is visible on every file event: the open is made by `ledgersvc.exe`, and either the thread was impersonating `MERIDIAN\r.okonkwo` or it was not.

## Who May Connect

Impersonation governs what the server does once a call has arrived. Three earlier checks govern whether it arrives at all:

1. **The port's security descriptor.** `NtAlpcConnectPort` is an open of a named object, access-checked against the connection port's DACL with the client's token.
2. **The interface registration.** `RpcServerRegisterIf3` can attach a security descriptor and flags to the interface, such as `RPC_IF_ALLOW_LOCAL_ONLY` and `RPC_IF_ALLOW_SECURE_ONLY`.
3. **A security callback.** The server can register a function the runtime calls on each new client before any opnum is dispatched, typically using `RpcServerInqCallAttributes` to inspect the caller.

The sandboxed renderer from **Windows AppContainer & Job Objects** illustrates the first. It tries to reach the same service:

```text
0:000> !gle
LastErrorValue: (Win32) 0x5 (5) - Access is denied.
LastStatusValue: (NTSTATUS) 0xc0000022 - {Access Denied}  A process has requested access to an object, but has not been granted those access rights.
```

**Why it failed:** the refusal came from the security reference monitor during `NtAlpcConnectPort`, when the object manager opened `\RPC Control\LedgerSyncRpc` for the client. `lvpreview.exe` has a LowBox token, so the check had a second pass against its package SID and `ALL APPLICATION PACKAGES`, and the port's DACL grants neither; the connection was refused before `ledgersvc.exe` heard about it, and the RPC runtime reported `RPC_S_ACCESS_DENIED`, which is 5. A server that wants AppContainer clients must grant them access to its port explicitly.

The same "the call failed" hides several stages, and each code points at one:

| Code | Stage | Component | What happened |
|:--|:--|:--|:--|
| 1722 `RPC_S_SERVER_UNAVAILABLE` | Connect | Object manager | No port by that name: the service is not running, or the endpoint is wrong |
| 5 `RPC_S_ACCESS_DENIED` | Connect | Security reference monitor | The port's DACL refused the client's token |
| 1717 `RPC_S_UNKNOWN_IF` | Bind | Server's RPC runtime | No interface with that UUID and version is registered |
| 5 `RPC_S_ACCESS_DENIED` | First call | Server's RPC runtime | The interface's security descriptor, flags or security callback rejected the caller |
| 1783 `RPC_X_BAD_STUB_DATA` | Unmarshal | Server's NDR engine | The request buffer was inconsistent |
| 1346, or the routine's own error | Execution | The server's code and its token | The work itself failed, under whichever identity the server used |

## Remote RPC & the Wider Surface

The same interface model runs across the network. Over `ncacn_np`, the RPC request rides an SMB named pipe on port 445; over `ncacn_ip_tcp`, a client first asks the endpoint mapper on TCP 135 of, say, `DC01` (`10.10.20.10`) which dynamic port serves an interface UUID, then connects there — the reachability problem **Windows Networking Internals** describes. Remote calls add an **authentication level**, from none to `RPC_C_AUTHN_LEVEL_PKT_PRIVACY`, which signs and encrypts each packet; a server that accepts a low level accepts unauthenticated or tamperable calls.

LedgerSync has none of this exposure: it listens only on `ncalrpc` and registers with `RPC_IF_ALLOW_LOCAL_ONLY`, so a call from `WS-030` has no endpoint to reach. Many system services are not so narrow, and the Windows RPC surface — hundreds of interfaces, many reachable remotely — is one of the most examined attack surfaces in the platform.

## Security Implications

| Weakness | Mechanism | What to audit |
|:--|:--|:--|
| Confused deputy | The server acts on client-supplied names under its own token | Every opnum that opens, creates or deletes something named by the client: does it impersonate first? |
| Over-broad port or interface | The port DACL, interface descriptor or callback admits callers it should not | Port security descriptors in `\RPC Control`; `RpcServerRegisterIf3` flags and callbacks |
| Trusting message contents | Kernel-supplied `ClientId` is reliable; arguments are not | Validation of every argument after unmarshalling — NDR checks shape, not meaning |
| Impersonation abuse | A process with `SeImpersonatePrivilege` acts as any client that connects at Impersonation level | Which accounts hold the privilege; which privileged clients can be induced to connect to an endpoint of the attacker's choosing |
| Authentication coercion | Remote interfaces that make a machine authenticate to an attacker-named host | Remote reachability of such interfaces; SMB signing and EPA, as **Windows Identity, Credentials & Authentication** describes |
| Weak authentication level | Remote calls accepted without packet integrity or privacy | Minimum authentication level enforced by each remote interface |

Defenders have two native levers. **RPC filters** (`netsh rpc filter`), enforced by the Windows Filtering Platform's RPC layer, can block or audit an interface by UUID, optionally only for some callers. And the `Microsoft-Windows-RPC` ETW provider records client and server call starts with the interface UUID, opnum, protocol sequence and endpoint, which turns "process A talked to service B" into "process A called opnum 2 of interface `1c58803c-…`".

> [!warning] Authorized use
> Enumerating and calling RPC interfaces, and debugging services, should be done only on systems you own or are explicitly permitted to examine.

## Summary

You should now be able to:

- Explain why an RPC call runs under the server's token unless the server impersonates the client, and identify a confused-deputy design.
- Name the three ALPC port kinds, read `!alpc` and `!object "\RPC Control"` output, and follow a connection from `NtAlpcConnectPort` to `NtAlpcAcceptConnectPort`.
- Read the `PORT_MESSAGE` header and explain what the kernel guarantees in it, and how views, handles and security travel as message attributes.
- Relate IDL, interface UUIDs, opnums, protocol sequences and endpoints, and read a server-side RPC call stack from thread-pool worker to manager routine.
- Decode an NDR 2.0 request buffer from `RPC_MESSAGE`, including a conformant varying string, and check its transfer syntax first.
- Read a thread's impersonation token and level, and explain what each impersonation level permits and why `SeImpersonatePrivilege` matters.
- Locate a failed RPC call at its stage — connect, bind, first call, unmarshal or execution — from its error code.

---
> 🔼 Up: [[Windows]]
