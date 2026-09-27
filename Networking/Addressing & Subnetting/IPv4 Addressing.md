---
title: "IPv4 Addressing"
aliases: ["IPv4", "IP Address", "RFC 1918", "Private Address Ranges", "APIPA"]
tags:
  - tree/networking
  - cyber/networking/addressing
  - type/concept
  - difficulty/easy
visual-verified: 2026-09-27
Domain:
  - "[[Addressing & Subnetting]]"
thread-exempt:
  - "10.0.0.0: the RFC 1918 range itself — this note defines the private ranges, so the block is the lesson"
  - "172.16.0.0: same, the second RFC 1918 range"
  - "192.168.0.0: same, the third RFC 1918 range"
  - "100.64.0.0: the RFC 6598 carrier-grade NAT block, named as such"
Color: "#42D4F4"
verified: 2026-09-05
---

# 🏷️ IPv4 Addressing

> [!abstract] Note of [[Addressing & Subnetting]]
> An IPv4 address is 32 bits with an internal split that the dotted-decimal notation actively hides. This note rebuilds the address from its binary form, explains which ranges are special and why, and shows how to read an address configuration as a statement about scope, reachability, and trust.

## Parent Learning Order
IPv4 Addressing -> Subnetting & CIDR -> VLSM & Route Summarization -> IPv6 Addressing -> Address Assignment & DHCP -> NAT & Address Translation

## Thirty-Two Bits Wearing a Disguise

> *You block an IP address. How many people have you just blocked?*
>
> Hold your answer — the section below is the response.

An **IPv4 address** is a 32-bit number. It identifies a network *interface*, not a device — a host with three interfaces has three addresses, and a single interface can hold several.

For human convenience the 32 bits are split into four 8-bit groups called **octets**, each written in decimal from 0 to 255 and separated by dots.

```text
192      .168      .10       .24
11000000 .10101000 .00001010 .00011000
```

The dotted notation is a display convention, nothing more. Every meaningful operation — determining which network an address belongs to, calculating a range, deciding whether two hosts are neighbours — happens on the binary form. Learners who never look at the bits end up memorizing tables they cannot generalize; learners who do can derive every table on demand.

An address alone is incomplete. It must be paired with a **subnet mask**, which declares how many leading bits identify the *network* and how many trailing bits identify the *host within it*. `10.10.10.14` tells you almost nothing; `10.10.10.14/24` tells you the host lives on the network `10.10.10.0` alongside up to 253 neighbours.

This pairing is the foundation of every forwarding decision a host makes. When your host wants to send to a destination, it applies its own mask to both its address and the destination's. If the network portions match, the destination is a neighbour and is reached directly at the link layer. If they differ, the packet goes to the default gateway. That single comparison is why a wrong mask produces the classic symptom of "some things work and some do not" — the host is misclassifying which destinations are local.

```mermaid
flowchart TD
    S["Host wants to send to destination D"] --> M["Apply own mask to own IP and to D"]
    M --> C{"Network portions equal?"}
    C -->|"Yes"| L["D is on my segment -> resolve its MAC, deliver directly"]
    C -->|"No"| G["D is remote -> send to the default gateway"]
    L --> W["A wrong mask misclassifies this branch: silent partial connectivity"]
    G --> W
```

The diagram shows why the mask is not cosmetic: it is the input to the local-versus-remote decision made for every single packet. Change the mask and you change which destinations the host believes it can reach without a router.

> [!tip] The analogy, and where it breaks
> An address is often compared to a postal address, with the network as the street and the host as the house number. It works for the hierarchy. The analogy breaks because a street has a fixed length while a network prefix can be any number of bits, and because a house cannot silently move to another street while keeping its number — an interface can be re-addressed instantly.

**The deliberate break:** an IP address feels like it identifies a machine, the way a phone number identifies a phone. It does neither of those things reliably.

It identifies an **interface**, not a host: a server with four NICs has four addresses, and the same machine reached over VPN answers to a different one. And behind NAT, thousands of devices share a single public address, which is why "we blocked that IP" and "we blocked that attacker" are different sentences. An address is a routing label with a lease on it, not an identity.

**How you'd spot it:** when an address turns up in a log, the useful question is not whose it is but what it was *at that moment*. Three checks answer it: whether the address sits inside a translation boundary, in which case it names a boundary rather than a host; whether the lease was held by the same machine for the whole interval, which needs the lease log and not the current table; and whether that machine has other interfaces, since an investigation scoped to one address will miss the same host arriving on another. A finding that names an address without naming the interval it was bound to is not attribution, and it will not survive being checked.

## Classes: History You Still Need to Read

Original IPv4 divided the space into **classes**, with the leading bits determining a fixed network/host split.

| Class | Leading bits | First octet | Default mask | Networks | Hosts each |
| --- | --- | --- | --- | --- | --- |
| A | `0` | 1–126 | `/8` | 126 | 16,777,214 |
| B | `10` | 128–191 | `/16` | 16,384 | 65,534 |
| C | `110` | 192–223 | `/24` | 2,097,152 | 254 |
| D | `1110` | 224–239 | — | Multicast | — |
| E | `1111` | 240–255 | — | Reserved | — |

Classful addressing was abandoned in the 1990s because the granularity was catastrophic: an organization needing 300 addresses had to choose between two Class C blocks or one Class B block wasting 65,000 addresses. **CIDR** replaced it with arbitrary prefix lengths.

You still need the table for two reasons. First, defaults in older equipment and some tooling still reflect classful assumptions, producing surprising behaviour when a mask is omitted. Second, the terminology persists in conversation — someone saying "a class C" almost always means "a /24," and understanding the shorthand prevents miscommunication. What you must *not* do is reason about modern networks classfully; the class of an address tells you nothing about its actual prefix length today.

## Special Ranges and What They Signal

Certain blocks carry meaning beyond being addresses. Recognizing them on sight is a practical skill during any investigation.

| Range | Name | Meaning |
| --- | --- | --- |
| `0.0.0.0/8` | This network | `0.0.0.0` as a source means "unconfigured"; as a bind address means "all interfaces" |
| `10.0.0.0/8` | Private (RFC 1918) | Large enterprise internal space |
| `127.0.0.0/8` | Loopback | Never leaves the host; `127.0.0.1` is localhost |
| `169.254.0.0/16` | Link-local (APIPA) | Self-assigned; **DHCP failed** |
| `172.16.0.0/12` | Private (RFC 1918) | `172.16` through `172.31` — container defaults |
| `192.168.0.0/16` | Private (RFC 1918) | Home and small office |
| `100.64.0.0/10` | Carrier-grade NAT | Provider-side shared space, not customer-assignable |
| `224.0.0.0/4` | Multicast | One-to-many group delivery |
| `255.255.255.255` | Limited broadcast | This segment only; never routed |

Three of these are diagnostic gold.

An interface holding a `169.254.x.x` address is telling you, unambiguously, that it asked for a lease and received no answer. That is a DHCP or link problem, not a routing problem, and it is a complete diagnosis on its own.

An address in `100.64.0.0/10` means you are behind carrier-grade NAT and share a public address with other customers — inbound connections are impossible without provider cooperation, and any address-based reputation applies to strangers as well as you.

A service bound to `0.0.0.0` is listening on **every** interface, which is very different from `127.0.0.1`. Confusing the two is one of the most common ways a service intended for local use becomes network-reachable.

## Reading a Real Configuration

```bash
ip -4 addr show
ip route
```

Expected excerpt:

```text
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536
    inet 127.0.0.1/8 scope host lo
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500
    inet 10.10.10.14/24 brd 10.10.10.255 scope global dynamic eth0
       valid_lft 84213sec preferred_lft 84213sec

default via 10.10.10.1 dev eth0 proto dhcp metric 100
10.10.10.0/24 dev eth0 proto kernel scope link src 10.10.10.14
```

Every field here is a claim you can verify:

- `10.10.10.14/24` — the address and prefix. Network is `10.10.10.0`, broadcast `10.10.10.255`, usable hosts `.1` through `.254`.
- `scope global` — routable beyond this host, unlike `scope host` on loopback.
- `dynamic` with `valid_lft` — this address came from DHCP and expires. A lease that is about to expire and cannot be renewed is a future outage you can see coming.
- `proto kernel scope link` on the second route — the kernel added this automatically when the address was configured. It is what tells the host that `10.10.10.0/24` is directly reachable without the gateway.

### The failure this output diagnoses

Compare with a broken host:

```text
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500
    inet 10.10.10.14/16 brd 10.10.255.255 scope global eth0

default via 10.10.10.1 dev eth0
10.10.0.0/16 dev eth0 proto kernel scope link src 10.10.10.14
```

The mask is `/16` where the network is genuinely `/24`, and the kernel has done exactly what it was told: the connected route now covers `10.10.0.0/16` rather than `10.10.10.0/24`.

Work out what that does before reading on, because the failure it produces is specific rather than general. Neighbours on `10.10.10.x` still work perfectly — they are local under either mask. Anything outside `10.10.x.x` still works too, because it falls to the default route either way. What breaks is exactly the range in between: `10.10.20.20` is `FS01` on the server segment, genuinely on the far side of the router, and this host now believes it is a neighbour.

```bash
ip route get 10.10.20.20
```

Expected excerpt on the broken host:

```text
10.10.20.20 dev eth0 src 10.10.10.14 uid 1000
```

The absence of `via 10.10.10.1` is the finding. The host intends to deliver directly, so it broadcasts an address resolution request onto its own segment for a host that is not on it, and waits:

```bash
ip neigh show 10.10.20.20
```

```text
10.10.20.20 dev eth0  FAILED
```

`FAILED` is the neighbour table admitting it asked and nobody answered. That is the whole diagnosis in one line, and it is why a mask error presents as partial connectivity with no error message: the segment is fine, the gateway is fine, the host is simply asking the wrong question about one specific slice of the address space.

![[mask-local-remote.svg|WS-014, 10.10.10.14, compared bit by bit with three destinations, with the /24 network bits shaded and the /16 boundary marked. WS-030, 10.10.10.30, differs only in host bits: local under either mask. FS01, 10.10.20.20, differs in bits 20 to 23, inside the third octet: via the gateway under /24, but local under /16. track, 203.0.113.20, differs in the first octet: via the gateway under either mask. Only FS01's answer changes.]]
*The whole bug in one picture. FS01 differs from WS-014 only in the bits between the /16 and /24 boundaries — exactly the bits the wrong mask stops comparing.*

Note which destinations do *not* reveal the bug. A test against `203.0.113.20` succeeds on the broken host, because that address is remote under both masks and takes the default route regardless. Choosing a diagnostic destination that behaves identically either way is the most common reason a mask error survives an afternoon of troubleshooting.

## Security Implications

Addressing decisions are security decisions, in three specific ways.

**Address ranges imply trust that they should not.** Many controls are written as "allow from the internal range," which treats RFC 1918 space as trustworthy. It is not — private addresses are equally available to a compromised endpoint, a guest device, or a container. Source address is an identifier, not an authentication, because nothing in IPv4 verifies it. Any control whose entire basis is a source range is one spoofed or relocated host away from failing.

**Address size determines blast radius.** A `/16` handed out where a `/24` would do puts 65,000 potential neighbours in one broadcast domain. Every link-layer attack — address resolution poisoning, rogue lease servers, name-resolution spoofing — operates within that domain. Sizing a network is therefore a containment decision made years before the incident.

**Address assignment is attribution.** Investigating an event means mapping an address to a host to a user at a specific time. Dynamic assignment without retained lease logs makes that mapping impossible after the lease expires, and translation at a boundary destroys it entirely unless both sides are logged. Deciding to keep those records is what makes later attribution feasible.

Any address enumeration or scanning must remain within an authorized scope; sweeping ranges you have not been permitted to test is out of bounds regardless of whether the addresses are private.

## Summary

You should now be able to:

- Convert an address between dotted-decimal and binary, explain why an address is meaningless without a mask, and identify loopback, link-local, and private ranges on sight.
- Read `ip addr` and `ip route` output to state a host's network, broadcast, usable range, and lease status; diagnose a mask error from partial connectivity and a `FAILED` neighbour entry.
- Explain why classful reasoning is obsolete but its vocabulary persists; justify why source-address-based trust is not authentication, and describe how address sizing and lease retention decided in advance determine both blast radius and post-incident attribution.

---
> 🔼 Up: [[Addressing & Subnetting]]
