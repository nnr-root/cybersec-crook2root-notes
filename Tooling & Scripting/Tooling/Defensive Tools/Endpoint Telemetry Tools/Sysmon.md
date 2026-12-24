---
title: "Sysmon"
aliases: ["sysmon", "System Monitor"]
tags: [tree/tooling, cyber/tooling/defensive/sysmon, type/tool, difficulty/medium]
Domain: "[[Endpoint Telemetry Tools]]"
Color: "#708090"
verified: 2026-09-28
visual-verified: 2026-09-28
---

# Sysmon

> [!abstract] Note of [[Endpoint Telemetry Tools]]
> Sysmon is CCTV for a Windows host — a continuous, ordered event stream of process creation, network connections, image loads and injection that underpins most Windows detection. This note covers why the config is the whole tool, and why the events it records are precisely the footprints the offensive tree leaves behind.

Sysmon (System Monitor) is the free Sysinternals driver that turns a Windows host into a rich security **event stream**. Default Windows logging is thin; Sysmon adds high-fidelity events — process creation with full command line and hashes, network connections, image loads, remote-thread injection, DNS queries — that are the raw material of nearly every Windows detection rule. It records; a SIEM/EDR detects on top of it.

> [!warning] Telemetry, not prevention
> Sysmon *observes*. Apart from two narrow file-blocking event types (IDs 27 and 28), it records what happened rather than stopping it. And it only records what its configuration tells it to; the config is the tool.

## Parent Learning Order
Sysmon -> osquery

## The event stream: CCTV for the operating system

> *A process started at 02:14 and exited at 02:15. Tomorrow you need to know it happened. What kind of visibility does that require?*
>
> Hold your answer — the section below is the response.

There are two shapes of endpoint visibility. Sysmon is the **event stream** — a continuous, ordered recording of what happened.

Think of it as CCTV for the OS: every process launch, network connection, and injection becomes a timestamped **Event ID** you can replay to reconstruct exactly what an attacker did and when. Event ID 1 (ProcessCreate, with parent and command line) alone underpins a huge fraction of detections, because "what spawned what, with what arguments" is the story of most attacks.

## Installing it with a config that records something

Sysmon is nothing without a **config** — install it with a curated one (SwiftOnSecurity or Olaf Hartong's are the standards):

```console
C:\> sysmon64 -accepteula -i sysmonconfig.xml
Configuration file validated.
Sysmon64 installed.
SysmonDrv installed.
Starting SysmonDrv.
SysmonDrv started.
Starting Sysmon64..
Sysmon64 started.
```

Events land in `Applications and Services Logs → Microsoft → Windows → Sysmon → Operational`, ready to forward to a SIEM. The high-value IDs:

| ID | Event | Catches |
|---|---|---|
| 1 | ProcessCreate | LOLBins, suspicious parent→child (`winword.exe`→`powershell.exe`) |
| 3 | NetworkConnect | C2 callbacks, tool downloads |
| 7 | ImageLoad | DLL side-loading, unsigned modules |
| 8 | CreateRemoteThread | process injection |
| 10 | ProcessAccess | one process opening another — reads of `lsass.exe` memory |
| 11 | FileCreate | dropped payloads |
| 22 | DNSQuery | DGA/exfil, beacon domains |

A detection is then just a query: *ProcessCreate where ParentImage ends in `winword.exe` and Image ends in `powershell.exe`*.

Installed with no config at all, Sysmon falls back to a default that records process creation and termination, driver loads and file-time changes, hashing each image with SHA1. Event ID 1 is there, which is useful — but none of the network, image-load, injection, process-access or file-create rows above. Network connections and image loads are off unless a config (or the `-n` and `-l` switches) turns them on.

## The config is both the power and the blind spot

Sysmon's power and its blind spot are the same thing — the **config**. Each event type gets a filter, and the filter's `onmatch` attribute decides which way it leans:

```xml
<Sysmon schemaversion="4.90">
  <EventFiltering>
    <RuleGroup name="" groupRelation="or">
      <ProcessCreate onmatch="exclude">
        <Image condition="is">C:\Program Files (x86)\Google\Update\GoogleUpdate.exe</Image>
      </ProcessCreate>
    </RuleGroup>
    <RuleGroup name="" groupRelation="or">
      <NetworkConnect onmatch="include">
        <Image condition="end with">\powershell.exe</Image>
        <Image condition="end with">\certutil.exe</Image>
      </NetworkConnect>
    </RuleGroup>
  </EventFiltering>
</Sysmon>
```

An `exclude` filter logs **everything except** what matches: the process-creation rule drops one trusted updater and keeps every other launch. An `include` filter logs **only** what matches: the network rule keeps PowerShell and certutil connections and drops everything else. When an event matches both an include and an exclude rule, exclude wins. Six events arriving at that config:

| # | Event | Image | Detail |
|:--|:--|:--|:--|
| 1 | ProcessCreate | `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe` | parent `winword.exe` |
| 2 | ProcessCreate | `C:\Program Files (x86)\Google\Update\GoogleUpdate.exe` | scheduled update |
| 3 | ProcessCreate | `C:\Windows\System32\notepad.exe` | parent `explorer.exe` |
| 4 | NetworkConnect | `C:\Program Files\Google\Chrome\Application\chrome.exe` | to port 443 |
| 5 | NetworkConnect | `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe` | to port 443 |
| 6 | NetworkConnect | `C:\Windows\System32\certutil.exe` | to port 80 |

![[sysmon-onmatch-filter.svg|The six events run through the example config. ProcessCreate uses an exclude filter, so it logs everything except a match: the PowerShell launch from Word and the Notepad launch are logged, and the Google updater, which matches the rule, is dropped. NetworkConnect uses an include filter, so it logs only a match: the PowerShell and certutil connections are logged, and the Chrome connection, which matches no rule, is dropped. Four of six events reach the log, and which four is decided entirely by the direction each filter leans.]]
*The same "no match" means opposite things under the two filters: logged under `exclude`, dropped under `include`.*

**The deliberate break:** the two leans fail in opposite directions. An `include` list records only what its author thought to name, so a connection from any binary missing from the list is dropped without a trace. An `exclude` list with too few exclusions floods the SIEM (and the endpoint) into uselessness. The entire value of Sysmon lives in a tuned configuration that captures attacker-relevant events (IDs 1/3/7/8/10/22) while excluding the mountain of benign activity — which is why "deploy Sysmon" really means "deploy and maintain a good Sysmon config."

**How you'd spot it:** count events per host per hour. Near zero means the include lists are too narrow; hundreds of thousands means the exclude lists are too short and the storage bill is about to say so. Then check which IDs actually arrive — a deployment producing only Event ID 1 is not giving you the network, image-load or injection visibility the rest of this note assumes.

## Security Implications

**Sysmon is where the offensive tree becomes visible, if the config is right.** The Event IDs map directly onto tools from Offensive Tools: **ID 10** (process access to `lsass.exe`) catches [[Mimikatz]] regardless of how it was delivered; **ID 8** (CreateRemoteThread) catches Meterpreter migration; **ID 1 + ID 3** together catch a [[LOLBAS]] binary that both runs and reaches the network (`certutil` downloading an executable); **ID 1**'s parent-child pairs catch `winword.exe → powershell.exe`. The detections those notes describe are queries over this stream — which is why "deploy Sysmon" means "deploy and maintain a config that records IDs 1/3/7/8/10/22."

**A gap in the stream is itself a signal.** An attacker who knows Sysmon is present avoids the watched IDs or tries to unload the driver, so detection engineers alarm on **Sysmon stopping** — an event source going silent is as suspicious as a bad event. The config is readable, so an attacker on the host can learn what is watched; the durable answer is defence in depth, not a secret config.

**It records; it does not stop the attack.** Sysmon tells you the injection happened; preventing it is the EDR's job layered on this data. Treating telemetry as a control is the mistake — it is the evidence a control acts on.

## Summary

You should now be able to:

- Describe what Sysmon adds over default Windows logging, and why Event ID 1 is central.
- Map three Event IDs to the attacker behaviour each catches.
- Predict which events an `include` and an `exclude` filter each keep, and explain why "the config is the tool."
- Explain how an attacker or a stopped driver creates a blind spot, and why a silent event source is itself a signal.

---
> 🔼 Up: [[Endpoint Telemetry Tools]]
