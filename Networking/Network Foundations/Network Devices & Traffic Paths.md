---
title: "Network Devices & Traffic Paths"
aliases: ["Switch Router Firewall", "Network Hardware", "Forwarding Decisions"]
tags:
  - tree/networking
  - cyber/networking/foundations
  - type/concept
  - difficulty/easy
visual-verified: 2026-09-27
Domain:
  - "[[Network Foundations]]"
Color: "#42D4F4"
verified: 2026-09-05
---

# 🔀 Network Devices & Traffic Paths

> [!abstract] Note of [[Network Foundations]]
> Devices are best understood not by their marketing category but by the forwarding decision they make and the header they read to make it. This note walks a packet from a laptop to a remote server, naming every device that touches it, what each one rewrites, and what each one can therefore observe, log, or block.

## Parent Learning Order
Network Types & Topologies -> The OSI Model -> The TCP-IP Model -> Encapsulation & Protocol Data Units -> Network Devices & Traffic Paths -> Reachability Testing & ICMP

## One Question per Device

> *A switch and a router both forward traffic. What makes them different kinds of device?*
>
> Hold your answer — the section below is the response.

Every forwarding device answers a single question, and the question determines which header it reads.

| Device | Reads | Question it answers | Domain it defines |
| --- | --- | --- | --- |
| **Hub** | Nothing | None — repeat to all ports | One collision domain, one broadcast domain |
| **Switch** | Link-layer destination | Which port leads to this hardware address? | One collision domain **per port**, one broadcast domain per VLAN |
| **Router** | Destination IP | Which interface and next hop lead to this network? | Separates broadcast domains |
| **Firewall** | Headers plus connection state | Is this flow permitted by policy? | Enforces a trust boundary |
| **Load balancer / proxy** | Transport and often application data | Which backend should serve this request? | Terminates and re-originates flows |
| **Access point** | Link-layer, over radio | Which associated station receives this frame? | Bridges radio to wired segment |

A **hub** is obsolete but pedagogically vital: it repeats every incoming signal to every other port, so all attached devices share bandwidth and every device can see every frame. Switches replaced hubs because that is both slow and indiscreet — and the fact that modern networks do *not* broadcast everything is exactly why an attacker on a switched network must actively manipulate forwarding to see traffic that is not theirs.

**Prerequisites:** encapsulation, and that a frame carries a packet inside it.

> [!tip] The analogy, and where it breaks
> Picture a mailroom (switch) that knows every desk on one floor, and a courier depot (router) that knows how to reach other buildings. The mailroom never opens the envelope; the depot reads the city on it and puts the parcel in a new bag for the next leg. The analogy breaks at the firewall: no mailroom remembers *that you sent a letter yesterday* in order to decide whether today's reply may come in — that memory of a conversation is connection state, which has no postal equivalent.

## The Switch: Learning Where Things Are

A switch builds a **MAC address table** (also called a CAM table) by observing the *source* address of every frame it receives and recording which port it arrived on. Forwarding then follows three rules:

- **Known unicast** — the destination is in the table: forward out that one port only.
- **Unknown unicast** — the destination is not in the table: flood out every port except the arrival port, and learn from the reply.
- **Broadcast or multicast** — flood within the VLAN.

Entries age out after a few minutes, which is why a silent device eventually becomes "unknown" again.

Two consequences follow directly. First, a switch's table has finite capacity. If it is deliberately filled with fabricated source addresses, the switch has nowhere to record legitimate entries and begins flooding — degrading, from an observer's perspective, into a hub. This is **MAC flooding**, and it is defeated by port security limits rather than by encryption. Second, the switch makes decisions using a field that is trivially forged, because link-layer addresses carry no authentication whatsoever.

**VLANs** partition one physical switch into multiple independent broadcast domains. A port is either an **access port** carrying one VLAN untagged, or a **trunk port** carrying several VLANs with an 802.1Q tag identifying each. Traffic cannot pass between VLANs without a routing decision, which is precisely what makes the VLAN a policy boundary — provided the inter-VLAN routing device actually applies policy.

## The Router: Choosing a Network

A router forwards based on the destination IP address, selecting the entry in its routing table with the **longest matching prefix**. A `/32` host route beats a `/24` subnet route, which beats the `0.0.0.0/0` default route. When two routes have identical prefix length, the lower metric wins.

For every forwarded packet, the router:

1. Verifies the link-layer frame and strips it.
2. Decrements the TTL; if it reaches zero, discards the packet and returns an ICMP Time Exceeded message.
3. Recomputes the IP header checksum, since TTL changed.
4. Looks up the next hop and the outgoing interface.
5. Resolves the next hop's hardware address and builds a **new** link-layer frame.

Step 5 is the one beginners overlook. The IP addresses are untouched end-to-end; the hardware addresses are replaced at every hop. This is why traceroute works, why a capture shows the gateway's address rather than the server's, and why link-layer attacks are inherently local while IP-layer attacks can be remote.

```mermaid
sequenceDiagram
    participant H as Laptop 10.10.10.14
    participant SW as Access switch
    participant R as Router / gateway
    participant FW as Firewall
    participant S as Server 203.0.113.10
    H->>SW: Frame [dst MAC = gateway] / Packet [dst IP = 203.0.113.10]
    Note over SW: Reads MAC table, forwards to uplink port. IP untouched.
    SW->>R: Same frame
    Note over R: Longest-prefix match, TTL 64 -> 63, builds NEW frame
    R->>FW: New frame / same IP packet
    Note over FW: Evaluates 5-tuple and state, creates session entry
    FW->>S: Permitted flow
    S-->>FW: Reply
    Note over FW: Matches existing session, allows return traffic
    FW-->>H: Reply follows the reverse path
```

Read the diagram by asking, at each arrow, *what changed?* Between the laptop and the switch, nothing changed — a switch does not rewrite. Between the router's ingress and egress, the frame is entirely new and the TTL is one lower. At the firewall, nothing in the packet changed, but state was created, and that state is what allows the reply back in.

## The Firewall: State Is the Point

A **stateless** filter evaluates each packet independently against rules. It cannot distinguish a reply to a request your host made from an unsolicited packet crafted to look like one, so permitting return traffic requires broad rules that are easy to abuse.

A **stateful** firewall tracks connections. When an outbound flow is permitted, it records the five-tuple and the expected state, then allows matching return traffic automatically. This makes policy both tighter and simpler: permit outbound HTTPS, and replies are handled implicitly.

Inspect this on a Linux host:

```bash
sudo nft list ruleset | head -20
sudo conntrack -L 2>/dev/null | head -5
```

Expected excerpt:

```text
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    iif "lo" accept
    tcp dport 22 accept
  }
}

tcp  6 431999 ESTABLISHED src=10.10.10.14 dst=203.0.113.10 sport=52418 dport=443
     src=203.0.113.10 dst=10.10.10.14 sport=443 dport=52418 [ASSURED] mark=0
```

The `ct state established,related accept` line is the whole stateful model in one rule: return traffic is not permitted by address, it is permitted because a tracked connection exists. The conntrack entry shows both directions of the flow and the timeout; `[ASSURED]` means traffic has been seen in both directions, so the entry will survive table pressure.

The security lesson is about **failure modes**. Connection-tracking tables are finite. Under enough half-open connections they fill, and the device must either drop new legitimate flows or start evicting entries — turning a security control into an availability problem. This is why SYN flood mitigation exists at all, and why "the firewall is up" is not the same statement as "the firewall is enforcing policy."

## Proxies and Load Balancers: The Flow Is Broken Deliberately

A proxy or load balancer terminates the client's connection and originates a new one to the backend. There are two independent TCP connections and, if TLS is terminated, two independent encrypted sessions.

This has consequences that surprise people during investigations. The backend server sees the proxy's address as the client, not the real user, unless an application-layer header such as `X-Forwarded-For` carries the original — and that header is attacker-controllable unless the proxy overwrites it. Server logs that trust it uncritically will attribute activity to whatever address an attacker chose. Meanwhile, the proxy is the only place where the true client address and the request content are both visible, making its logs uniquely valuable and uniquely worth protecting.

## Reading the Path from Your Own Host

```bash
ip route get 203.0.113.10
```

Expected excerpt:

```text
203.0.113.10 via 10.10.10.1 dev eth0 src 10.10.10.14 uid 1000
    cache
```

This is the routing decision made explicit for one destination: which gateway, which interface, and which source address will be used. It answers "how will this host actually send that packet" without sending anything.

### The same packet, captured on both sides of a router

Step 5 above — the router builds a *new* frame — is the claim most worth checking rather than believing, because everything about traceroute, about why link-layer attacks stay local, and about why a capture never shows the server's hardware address follows from it. Capture the same request on `WS-014` and again on the far side of the gateway:

```bash
# on WS-014, VLAN 10
sudo tcpdump -i eth0 -nn -e -c 1 'host 203.0.113.10 and tcp[tcpflags] & tcp-syn != 0'
# on the DMZ side of the gateway
sudo tcpdump -i eth1 -nn -e -c 1 'host 203.0.113.10 and tcp[tcpflags] & tcp-syn != 0'
```

Expected excerpts:

```text
00:00:5e:00:53:0e > 00:00:5e:00:53:01, ethertype IPv4 (0x0800), length 74:
    (tos 0x0, ttl 64, id 41207, proto TCP (6), length 60)
    10.10.10.14.52418 > 203.0.113.10.443: Flags [S], seq 2419087713

00:00:5e:00:53:02 > 00:00:5e:00:53:50, ethertype IPv4 (0x0800), length 74:
    (tos 0x0, ttl 63, id 41207, proto TCP (6), length 60)
    10.10.10.14.52418 > 203.0.113.10.443: Flags [S], seq 2419087713
```

![[router-rewrite.svg|The two captures as rows of fields. Capture A, on VLAN 10: destination MAC 00:00:5e:00:53:01, source 00:00:5e:00:53:0e, TTL 64, header checksum 49a2. Capture B, on the DMZ side of the gateway: destination 00:00:5e:00:53:50, source 00:00:5e:00:53:02, TTL 63, checksum 4aa2. The IP addresses, ports and sequence number are identical in both. The switch between WS-014 and the gateway changed nothing.]]

Set the two side by side and sort the fields into three groups.

**Both hardware addresses changed.** Not one — both. The first capture is `WS-014` talking to its gateway; the second is the router talking to `edge`. Neither address in the second line appeared in the first. The frame was not edited in transit, it was discarded and a new one built, which is what step 5 means in practice.

**The IP addresses, the ports and the sequence number did not change.** `10.10.10.14` is still the source at a point in the network where `10.10.10.14` is not reachable and its VLAN does not exist. That is the end-to-end property the whole Internet layer is built on, and it is also precisely why a forged source address survives to the destination: nothing along the path had any reason to rewrite it.

**Exactly two fields moved.** `ttl 64` became `ttl 63`, and the header checksum was recomputed to match. The capture does not print the checksum, but it can be worked out from the header: `49a2` before the router, `4aa2` after, because lowering the TTL by one raises the checksum by `0x0100`. Those are the entire footprint a router leaves on a packet it forwards.

Hold onto the second group. An attacker who can reach the segment can change the first group at will; an attacker anywhere at all can set the second group to whatever they like before the packet is ever sent. Nothing in the path corrected either one, and that is the default state of the network — [[Routing Security & Path Validation]] is the note about the controls that have to be added to change it.

```bash
traceroute -n 203.0.113.10
```

Expected excerpt:

```text
 1  10.10.10.1      0.512 ms  0.489 ms  0.501 ms
 2  10.10.250.1     2.118 ms  2.087 ms  2.201 ms
 3  * * *
 4  10.10.250.9     2.402 ms  2.388 ms  2.511 ms
 5  203.0.113.10    3.004 ms  2.947 ms  3.020 ms
```

The row of asterisks at hop 3 is the field most often misread. It does not mean the packet stopped there. It means that hop did not return a Time Exceeded message — commonly because the device is configured not to, or rate-limits ICMP. Traffic clearly continued, since hops 4 and 5 replied. Concluding "the network breaks at hop 3" from this output is a classic false conclusion; the correct reading is "hop 3 is silent, and the path is intact."

**The deliberate break:** devices are sorted by what they are called — this is a switch, that is a router, that one is a firewall — as though the label determined the capability.

The classification that predicts behaviour is **which header the device reads, and whether it keeps state**. A layer-3 switch, a router and a firewall all forward packets; what separates them is inspection depth and memory of previous packets. Once you know how deep a device parses, you know both what it is able to enforce and what is invisible to it — which is why a control that reads only link-layer fields cannot express an application policy, and why a stateless filter cannot tell a reply from an unsolicited packet that merely looks like one.

**How you'd spot it:** for every device in the path, ask which header it reads; that single question bounds what it can possibly enforce, and it exposes controls that were bought to solve a problem one layer above what they parse. A firewall cannot enforce a rule about a URL it never parses, and a layer-3 switch offered as a segmentation control between two VLANs is only a control if something on it reads past the IP header. The gap is easiest to find in procurement language: a device sold on what it *protects against* rather than on what it *reads* is usually being asked to enforce a policy one layer deeper than it parses.

## Security Implications

Each device is simultaneously a control point and a target.

A switch decides forwarding from unauthenticated link-layer fields, so link-layer integrity controls — port security, DHCP snooping, dynamic ARP inspection, 802.1X — are what make its decisions trustworthy. Without them, an attacker on the segment influences forwarding directly.

A router's table can be poisoned if routing protocol updates are accepted without authentication. The consequence is silent redirection: traffic still arrives, so nothing appears broken, but it travelled through somewhere it should not have.

A firewall enforces the boundary but also holds the state that describes every flow crossing it, making it both the highest-value log source and a target for resource exhaustion.

Every device is also a **management surface**. Administrative interfaces reachable from ordinary user segments are a recurring finding, because compromising the device that enforces segmentation removes segmentation entirely. Management belongs in its own restricted path.

Enumeration of network devices must stay inside an authorized scope; probing infrastructure generates telemetry and, in the case of unstable devices, can affect availability.

## Summary

You should now be able to:

- State which header each device reads and what question it answers; explain why a switch creates one broadcast domain per VLAN while a router separates them.
- Use `ip route get`, a two-sided capture, and `traceroute` to describe a packet's path; explain why the hardware addresses differ at each end while the IP addresses do not, and why asterisks in traceroute are not a failure.
- Explain how MAC table exhaustion degrades a switch's behaviour, how connection-tracking limits turn a firewall into an availability risk, and why a proxy's logs are the only reliable source of true client attribution once `X-Forwarded-For` is attacker-influenced.

---
> 🔼 Up: [[Network Foundations]]
