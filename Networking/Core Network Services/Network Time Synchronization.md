---
title: "Network Time Synchronization"
aliases: ["NTP", "Network Time Protocol", "Time Skew", "NTP Amplification", "Stratum"]
tags:
  - tree/networking
  - cyber/networking/services
  - type/concept
  - difficulty/medium
visual-verified: 2026-09-27
Domain:
  - "[[Core Network Services]]"
Color: "#42D4F4"
verified: 2026-09-05
---

# ⏰ Network Time Synchronization

> [!abstract] Note of [[Core Network Services]]
> Accurate time is invisible until it is wrong, at which point authentication fails, logs become uncorrelatable, and certificates are rejected. This note explains how networks agree on time, why the protocol became a favourite amplification weapon, and why time is a genuine security dependency rather than a convenience.

## Parent Learning Order
DNS Resolution & Records -> DNS Security & Encrypted Transports -> Local Name Resolution & Service Discovery -> Network Time Synchronization -> Email Transport Protocols -> Network Management Protocols

## Why Clocks Drift and Why It Matters

> *Two servers disagree about the time by four minutes. What breaks?*
>
> Hold your answer — the section below is the response.

Every computer has a clock, and every clock drifts. The oscillators that keep time are imperfect and temperature-sensitive, so an unsynchronized machine gains or loses seconds per day. Independently drifting clocks across a network make it impossible to say which of two events happened first — and a surprising amount of security infrastructure depends on exactly that ability.

**NTP (Network Time Protocol)** keeps clocks synchronized across a network to within milliseconds. It is not merely setting the clock; it continuously *disciplines* it, adjusting the rate to compensate for measured drift so time advances smoothly rather than jumping.

Time sources are organized by **stratum**, a distance-from-truth measure:

| Stratum | What it is | On Meridian |
|:--|:--|:--|
| **0** | A reference clock itself — atomic clock, GPS receiver. Never on the network directly | — |
| **1** | A server directly attached to a stratum 0 source | upstream, outside the estate |
| **2** | Synchronized to a stratum 1 server | `DC01`, the domain's authoritative source |
| **3** | Synchronized to a stratum 2 server, and so on down | every domain member |
| **16** | Conventionally, "unsynchronized" | a host with a problem |

Each level is one step further from the authoritative source, and the number increases with distance. A stratum of 16 conventionally means "unsynchronized." The hierarchy exists so that a small number of high-quality reference clocks can serve time to the entire Internet through layers of redundancy.

The opening question was chosen carefully, and the answer is: at four minutes, nothing. Kerberos allows a default skew of five minutes, so two servers four minutes apart authenticate normally, issue tickets normally, and give no indication that anything is unusual. At five minutes and one second, every Kerberos authentication between them fails — not slowly, not partially, and not with a message that mentions time.

Hold that shape, because it is what makes clock drift such a distinctive class of incident. There is no degradation phase. A gradually drifting clock produces perfect service right up to a threshold and then total failure, which means the symptom appears with no recent change to blame it on and the cause has been developing for weeks. Almost everything else in this domain fails gradually enough to notice.

> [!tip] The analogy, and where it breaks
> Everyone setting their watch from a chain of clocks traceable back to one atomic reference, while allowing for how long the phone call announcing the time took. The analogy breaks on consequence: a wrong watch merely makes you late, whereas a host whose clock drifts past the tolerance cannot authenticate at all — not 'less securely', but not at all — and its logs can no longer be ordered against anyone else's.

## How Synchronization Actually Works

NTP's cleverness is measuring and removing network delay. A simple "what time is it?" would be wrong by however long the reply took to arrive. NTP exchanges **four timestamps** to solve this:

![[ntp-offset.svg|WS-014, a stratum-3 client, synchronises to DC01, 10.10.20.10, stratum 2, using four timestamps. T1: the client sends the request at 12 ms on its own clock. T2: the server receives it at 23.4 ms on the server clock. T3: the server replies at 28.4 ms. T4: the client receives the reply at 23 ms on its own clock. The client works out offset = ((T2 − T1) + (T3 − T4)) / 2 = 8.4 ms and delay = (T4 − T1) − (T3 − T2) = 6 ms. Its clock is really 8 ms behind. The 0.4 ms error is half the path's 0.8 ms asymmetry, which the formula cannot see.]]
*The network delay cancels out of the offset. Only the asymmetry between the outbound and return legs does not, and that is the error an attacker who delays packets in one direction can introduce.*

From the four timestamps the client computes two values: the **offset** (how far its clock differs from the server's) and the **round-trip delay**. The formula assumes the network delay is roughly symmetric — that the request and reply took about the same time. This assumption is usually fine and is the one thing an attacker manipulating path delay can exploit to skew a target's clock even without forging any packet contents.

Inspect synchronization state:

```bash
chronyc tracking
```

Expected excerpt:

```text
Reference ID    : 0A0A140A (DC01)
Stratum         : 3
System time     : 0.000034 seconds fast of NTP time
Last offset     : +0.000012 seconds
RMS offset      : 0.000089 seconds
Root delay      : 0.004120 seconds
```

`Stratum : 3` places this host three hops from a reference clock, and the Reference ID is worth decoding rather than skipping: `0A0A140A` is not an identifier, it is an IPv4 address in hexadecimal, one byte per pair — `0A`, `0A`, `14`, `0A` is `10.10.20.10`, which is `DC01`. That decoding is a small habit with real payoff, because the Reference ID is often the only place a client records *who* it is actually taking time from, and a client synchronised to something you did not configure is a finding you would otherwise never see.

`DC01` being the source is the normal arrangement rather than a lab shortcut: in a Windows domain the PDC emulator is the authoritative time source for every member, so the domain's time hierarchy and its authentication hierarchy are the same tree. That is convenient and it concentrates risk — the host that decides whether a Kerberos ticket is within tolerance is also the host that decides what the time is.

The offset in microseconds indicates healthy synchronization; an offset growing into seconds is the warning sign that synchronization is failing. Check the sources feeding it:

```bash
chronyc sources -v
```

Expected excerpt:

```text
MS Name/IP address     Stratum Poll Reach LastRx Last sample
^* 10.10.20.10                2   10   377    412   +14us[+18us] +/- 2.1ms
^+ 10.10.20.11                2   10   377    408   -9us[-9us]   +/- 2.4ms
```

The `^*` marks the currently selected source; `^+` marks acceptable alternates. `Reach 377` is an octal reachability register — all-ones means the last eight polls all succeeded. Multiple sources exist so that one lying or failing server can be outvoted rather than believed.

**The deliberate break:** time synchronisation reads as housekeeping — useful for tidy logs, pleasant for correlation, and clearly not a security control in its own right.

It is a **hard authentication dependency**. Kerberos rejects tickets whose timestamps fall outside a tolerance, so a host with a drifted clock does not authenticate less securely, it does not authenticate at all; certificate validation fails the same way, declaring valid certificates expired or not yet valid. The dependency also runs backwards as an attack: control a target's time source and expired certificates and credentials become valid again, while time-based one-time codes can be replayed inside a window you chose.

**How you'd spot it:** a domain-wide inability to log in with no other explanation is a clock problem far more often than a credential one — compare `chronyc tracking` or `w32tm /query /status` against a known-good source before touching anything else. For manipulation, look for a clock that **stepped rather than slewed**: a single large adjustment in the time daemon's log, or certificates that quietly became valid again, are the shape of a pushed clock rather than of ordinary drift.

## Security Implications

**Time is a hard authentication dependency, and Kerberos is the sharpest example.** Kerberos tickets carry timestamps and are rejected if the client and server clocks differ by more than a tolerance (commonly five minutes). A host whose clock has drifted past that window cannot authenticate at all — not "less securely," but not at all. In practice, a mysterious inability to log in across a domain is frequently a time problem, and it is one of the most common real-world consequences of NTP failure. Certificate validation is similar: a wrong clock makes valid certificates appear expired or not-yet-valid, breaking TLS.

**Log correlation collapses without synchronized time.** Incident investigation reconstructs a sequence of events from logs across many systems. If those systems disagree about the time, the sequence cannot be reliably ordered — an event on one host cannot be placed before or after an event on another. This directly undermines forensics, and it means an attacker who can skew clocks degrades the defender's ability to reconstruct what happened. Consistent, synchronized, and ideally UTC time across an estate is a prerequisite for meaningful security monitoring, not a nicety.

**NTP was a premier amplification weapon.** Older NTP servers supported a `monlist` command that returned a long list of recent clients in response to a tiny request — an amplification factor in the hundreds. Combined with UDP's spoofable source (port 123), attackers used open NTP servers to direct massive reflected floods at victims. The response was to disable the offending commands by default, and modern servers do not expose them. It remains a canonical example of why any UDP service must consider amplification, and why running old server software is dangerous beyond its own vulnerabilities.

Checking your own server means asking for the command that caused the problem. `monlist` is a mode 7 query, made with `ntpdc`; it is not the mode 6 variables that `ntpq` reads:

```bash
ntpdc -n -c monlist 10.10.20.10
```

Expected output from a correctly configured server:

```text
10.10.20.10: timed out, nothing received
***Request timed out
```

A timeout here is the good result: the server refuses mode 7 entirely, as chrony and modern ntpd do by default. A server that replies with a list of recent client addresses still has the command enabled and can be used to amplify traffic at third parties.

**Time manipulation is an attack in itself.** An attacker who can control or spoof a target's time source can push its clock forward or backward. Backward, and expired certificates or credentials become valid again, and time-based one-time passwords can be replayed. Forward, and valid material expires prematurely, causing denial of service. Because classic NTP is unauthenticated, an on-path attacker can manipulate it; **NTS (Network Time Security)** adds cryptographic authentication to NTP to prevent forged time, and authenticated time sources matter most for the systems whose security depends on time — domain controllers, certificate authorities, logging infrastructure.

**Redundancy and sanity limits are the practical defenses.** Configuring multiple independent sources lets a client detect and reject an outlier rather than believe a single manipulated server. A maximum-adjustment limit (a "panic" threshold) refuses to accept a time change so large it is implausible, preventing a single bad answer from wrenching the clock. Both are standard configuration on a well-run time client.

All testing described here must be confined to systems within an authorized scope. Manipulating a time source affects authentication and logging for every system that trusts it, and amplification testing directs traffic at third parties.

## Summary

You should now be able to:

- Explain why clocks drift, what NTP does beyond setting the clock, and what stratum measures.
- Read `chronyc` output to confirm synchronization, identify the selected source and its stratum, and recognize a growing offset as impending failure; explain the four-timestamp offset calculation and its symmetry assumption.
- Explain why time is a hard dependency for Kerberos, certificates, and log correlation; describe how NTP amplification worked and why old software is dangerous, and how time manipulation enables replay or denial of service — and why NTS, multiple sources, and sanity limits are the defenses.

---
> 🔼 Up: [[Core Network Services]]
