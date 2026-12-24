---
title: "Windows"
aliases: ["Windows"]
tags:
  - tree/os
  - cyber/moc
Domain:
  - "[[OS Internals]]"
Color: "#FFA500"
---

# 🪟 Windows

> [!abstract] Sub-index of [[OS Internals]]
> A complete Windows curriculum from NT first principles through memory, drivers, identity, enterprise domains, telemetry, debugging, and evidence-driven operations.

## 🗺️ Zero-to-Mastery Learning Path

1. [[Windows Architecture and Kernel|Windows Architecture & Kernel]] — establish the NT Kernel, HAL, Executive, objects, syscalls, scheduling, and IPC model.
2. [[Windows Memory Internals & Exploit Mitigations]] — master virtual memory, VADs, sections, heaps, pools, page faults, and exploit resistance.
3. [[Windows Loader & Process Creation Flow]] — follow `NtCreateUserProcess`, `SEC_IMAGE` mapping, the PEB, the `ntdll` loader and DLL search order, and why name resolution creates hijacking and side-loading risk.
4. [[Windows Native API & System Calls]] — read the `ntdll` stub, follow the service number through `KiSystemCall64` and `KiServiceTable`, and see why enforcement lives in the kernel while hooks live in user mode.
5. [[Windows Imports IAT & API Sets|Windows Imports, IAT & API Sets]] — decode the import directory, watch the loader bind the IAT, and separate forwarders, API sets and delay-loads from IAT and EAT hooks.
6. [[Windows Threads APCs & TLS|Windows Threads, APCs & TLS]] — follow a thread from `NtCreateThreadEx` through `RtlUserThreadStart`, read the TEB and its stack, and compare TLS callbacks and APCs as code that runs on a thread without being called by it.
7. [[Windows Exception Dispatch & Unwinding]] — follow a fault from the CPU to `KiUserExceptionDispatcher`, decode x64 `.pdata` and unwind codes, and read first- and second-chance exceptions, VEH and crash evidence.
8. [[Windows Handles & Object Manager|Windows Handles & the Object Manager]] — turn a handle value into a table entry and object header, trace names through the object namespace, and see why access is decided once, at open time.
9. [[Windows Sections & Shared Memory]] — separate sections from views, prove page sharing with `!pte`, watch copy-on-write split a page, and classify mapped memory in an investigation.
10. [[Windows AppContainer & Job Objects]] — read a LowBox token and a job's limits, derive a package SID, follow the two-pass access check, and tell apart the components behind each sandbox refusal.
11. [[Windows ALPC & RPC]] — follow a call over an ALPC port into a service, decode its NDR buffer, and see why the server's impersonation decides whose rights the work uses.
12. [[Windows Drivers I-O & Kernel Debugging]] — follow IRPs through device stacks, frameworks, minifilters, interrupts, and kernel debugging.
13. [[Windows Processes Services and Boot|Windows Processes, Services & Boot]] — trace firmware through BCD, Trusted Boot, SMSS, sessions, services, tasks, and DLL loading.
14. [[Windows File System and Registry|Windows File System & Registry]] — understand NTFS metadata, ReFS, journals, hives, control sets, and forensic limits.
15. [[Windows Networking Internals]] — trace Winsock, AFD, WFP, TCP/IP, NDIS, firewall, enterprise protocols, IPv6, IPsec, and virtual networks.
16. [[Windows Security and Access Control|Windows Security & Access Control]] — calculate authorization from SIDs, tokens, privileges, integrity, SDDL, ACLs, and handles.
17. [[Windows Identity Credentials & Authentication]] — follow LSA, LSASS, SAM, DPAPI, Kerberos, NTLM, Windows Hello, and Credential Guard.
18. [[Windows Active Directory and Domains|Windows Active Directory & Domains]] — scale identity into forests, replication, trusts, DNS, LDAP, SMB, delegation, GPO, and tiering.
19. [[Windows Command Prompt & Batch]] — master `cmd.exe` parsing, expansion, batch control flow, native utilities, and the injection classes they create.
20. [[Windows PowerShell]] — automate with the object pipeline, advanced functions, CIM, WinRM remoting, JEA, and the real trust and telemetry stack.
21. [[Windows Logging and Auditing|Windows Logging & Auditing]] — engineer Event Log, ETW, audit policy, Sysmon, forwarding, retention, and correlation.
22. [[Windows Diagnostics Crash Dumps & Performance]] — diagnose crashes, hangs, memory pressure, latency, and performance with dumps, symbols, PerfMon, WPR, and WPA.
23. [[Windows Sysinternals and Troubleshooting|Windows Sysinternals & Troubleshooting]] — combine live process, file, Registry, persistence, network, memory, and signature evidence.

## Curriculum Outcome

Completion means being able to trace one Windows action from a user or network request through identity, object authorization, system-call transition, Executive manager, driver or service, storage/network effect, telemetry, and debugger evidence—then explain both the cybersecurity consequence and the root-cause correction.

---
> 🔼 Up: [[OS Internals]]
