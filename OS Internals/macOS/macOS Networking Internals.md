---
title: "macOS Networking Internals"
aliases: ["macOS Network Stack", "macOS pf", "Network Extension", "Application Firewall"]
tags:
  - tree/os
  - cyber/foundations/macos
  - cyber/networking
  - type/concept
  - difficulty/medium
Domain:
  - "[[macOS]]"
Color: "#FFA500"
verified: 2026-09-05
---

# 🍎 macOS Networking Internals

> [!abstract] Note of [[macOS]]
> macOS combines the XNU BSD network stack with dynamic System Configuration, scoped DNS, `pf`, the Application Firewall, and Network Extension. This masterclass follows packets from applications to interfaces and teaches safe diagnosis, filtering architecture, VPN/proxy design, and security interpretation.

## Parent Learning Order
macOS Darwin & XNU Kernel -> macOS CLI & Unix Backend -> macOS APFS & File System -> macOS Processes & Daemons -> macOS Identity, Keychain & Credentials -> macOS Networking Internals -> macOS Security Mechanisms -> macOS Binaries & Runtime Loading -> macOS Observability, Incident Response & Forensics

## Follow One Packet

> *Your `pf` rules permit the traffic and it still does not flow. Where do you look next?*
>
> Hold your answer — the section below is the response.

### Vocabulary & First Mental Model

A **packet** is a network-layer unit, while a link-layer **frame** carries it across one local medium. An **interface** is the operating system's attachment point to a network path. A macOS **network service** is user-facing configuration associated with an interface, not the interface itself. An IP **address** identifies an endpoint in a network scope; a transport **port** identifies a service endpoint inside that host. A **socket** is the kernel object an application uses for communication. A **route** chooses the next hop and interface. A **resolver** converts a name into addresses. A stateful **firewall** remembers flows and applies policy to packets in context.

Follow one request in this order: the application asks the resolver for addresses, opens a socket, XNU selects a source address and route, policy layers inspect the flow, the neighbor cache resolves the local next hop, and the driver transmits a frame. Return traffic reverses those layers. Failures should therefore be localized—name, socket, route, policy, tunnel, link, or remote application—instead of being labeled generically as “the network.”

A socket-using application enters the BSD networking layer through `libSystem`. XNU manages socket state, protocol control blocks, TCP congestion and retransmission, UDP delivery, routing, interfaces, and packet queues. The selected route identifies an interface and next hop; neighbor discovery maps local next-hop addresses to link-layer addresses. Network drivers and the hardware transmit frames.

Configuration is dynamic. **System Configuration** tracks services, interfaces, reachability, DNS, proxies, and VPN state. A “network service” such as `Wi-Fi` is not the same object as a BSD interface such as `en0`. Interfaces can change roles across hardware generations. Never hard-code `en0` as Wi-Fi without mapping hardware ports.

```mermaid
sequenceDiagram
    participant A as Application
    participant R as Resolver and System Configuration
    participant S as BSD Socket Layer
    participant F as pf and Policy Filters
    participant RT as Routing and Neighbor Cache
    participant NE as Network Extension or VPN
    participant IF as Interface Driver
    participant N as Network
    A->>R: Resolve service.example
    R-->>A: Scoped IPv4 or IPv6 result
    A->>S: connect address:443
    S->>S: Allocate socket, choose ephemeral port, start TCP
    S->>F: Evaluate packet and state policy
    F->>RT: Route lookup and next-hop resolution
    opt Managed tunnel or content filter
        RT->>NE: Apply tunnel, proxy, DNS, or flow policy
        NE-->>RT: Allow, drop, redirect, or encapsulate
    end
    RT->>IF: Queue frame or packet
    IF->>N: Transmit
    N-->>A: Return traffic follows tracked state
```

Build a baseline:

```bash
networksetup -listallhardwareports
networksetup -listallnetworkservices
ifconfig
route -n get default
netstat -rn -f inet
netstat -rn -f inet6
scutil --dns
scutil --proxy
```

Expected mapping:

```text
Hardware Port: Wi-Fi
Device: en0
Ethernet Address: 3c:22:fb:xx:xx:xx

route to: default
destination: default
gateway: 192.0.2.1
interface: en0
```

IPv6 is enabled by default and often preferred. Link-local addresses use an interface scope, DNS may return IPv6 first, and privacy addresses can rotate. An IPv4-only investigation can miss real listeners or connections.

> [!tip] The analogy, and where it breaks
> A building where each department may have its own preferred courier and address book, rather than one central mailroom. The analogy breaks in the confusion it creates: name resolution can legitimately return *different answers* depending on which interface or VPN the request is scoped to, so 'DNS is broken' often means 'a different resolver answered than you assumed'.

**The deliberate break:** macOS is Unix, the shell is familiar, and `ifconfig` and `netstat` are right there — so it is reasonable to assume Linux networking knowledge transfers directly.

The userland is BSD-derived, but the parts that decide what actually happens are Apple's and have no Linux equivalent. Filtering is `pf`, not iptables or nftables. Network Extensions and content filters can intercept traffic above the packet layer entirely, so a rule set that looks permissive may still be blocked by a system extension. And several familiar tools report a *stale or partial* view: `netstat -rn` on macOS does not show you everything routing decisions consult.

**How you'd spot it:** if the firewall rules say allow and the traffic does not flow, look for a Network Extension or the Application Firewall before you re-read the `pf` rules — they are enforced somewhere the packet filter cannot see.

## DNS, Sockets, Routes & Packet Evidence

### Scoped DNS & Proxies

macOS uses a multi-client resolver. DNS configurations can be scoped to an interface, VPN, or domain. `/etc/resolv.conf` is generated compatibility data and may not describe split DNS. `scutil --dns` is the primary diagnostic view.

```bash
scutil --dns | sed -n '1,140p'
dscacheutil -q host -a name example.com
dig example.com A
dig example.com AAAA
networksetup -getdnsservers Wi-Fi
scutil --proxy
```

Typical scoped resolver:

```text
resolver #1
  search domain[0] : corp.example
  nameserver[0] : 10.20.0.53
  if_index : 15 (utun4)
  flags    : Scoped, Request A records, Request AAAA records
```

That output explains why a corporate name resolves only while the tunnel is active. Proxy settings can be global, per-service, automatic through PAC, or application-specific. Record all layers before concluding that traffic bypassed a proxy.

### Sockets & State

```bash
lsof -nP -iTCP -sTCP:LISTEN
lsof -nP -iUDP
netstat -anv -p tcp | sed -n '1,40p'
nettop -m tcp -L 1 -P -n -J bytes_in,bytes_out,state 2>/dev/null | sed -n '1,30p'
```

Expected listener:

```text
COMMAND PID USER   FD   TYPE             DEVICE SIZE/OFF NODE NAME
launchd   1 root   11u  IPv6 0x3f1c2a7e0b5d9a11      0t0  TCP *:22 (LISTEN)
launchd   1 root   13u  IPv4 0x8a0d5e3c7b2f4c61      0t0  TCP *:22 (LISTEN)
```

The SSH listener belongs to `launchd`, PID 1, not to `sshd`. Remote Login is socket-activated: `launchd` owns the listening sockets on port 22 and starts an `sshd` for each incoming connection, so between connections no `sshd` exists at all. A listener attributed to `launchd` is therefore expected rather than suspicious — attribute the service through `launchctl print system/com.openssh.sshd`, not through the socket's owner. The two rows also show separate IPv6 and IPv4 wildcard sockets; elsewhere, an IPv6 wildcard listener may accept IPv4 as well, depending on socket options. A listening socket does not prove external reachability; host policy, interface binding, upstream filtering, NAT, and service authentication still apply.

### Packet Capture

`tcpdump` uses BPF capture interfaces. Capture only authorized traffic and minimize sensitive payload collection:

```bash
sudo tcpdump -D
sudo tcpdump -ni en0 -c 20 'arp or icmp or icmp6'
sudo tcpdump -ni en0 -c 30 'tcp port 443' -w ~/macos-net-capture.pcap
tcpdump -nn -tttt -r ~/macos-net-capture.pcap | sed -n '1,30p'
```

Expected TCP metadata:

```text
2026-07-31 14:10:21.123456 IP 192.0.2.25.53144 > 198.51.100.20.443: Flags [S], seq 1832064491, win 65535, options [mss 1460,nop,wscale 6,nop,nop,TS val 3187404112 ecr 0,sackOK,eol], length 0
2026-07-31 14:10:21.143991 IP 198.51.100.20.443 > 192.0.2.25.53144: Flags [S.], seq 991207735, ack 1832064492, win 65535, options [mss 1460,sackOK,TS val 2449120 ecr 3187404112,nop,wscale 7], length 0
```

Capture points matter. A tunnel interface such as `utun4` may show inner traffic while a physical interface shows encrypted outer transport. `lo0` shows local IPC over IP. `pktap` can include process metadata when supported. Document interface, filter, snap length, timestamps, and system clock source.

## pf, Application Firewall & Network Extension

### Packet Filter

macOS includes **pf**, a stateful packet filter inherited from the BSD family and adapted by Apple. Rules can filter, translate, normalize, redirect, tag, anchor, and maintain state. Apple services manage anchors dynamically, so replacing the whole active ruleset with a generic BSD example can break system features.

Read-only inspection:

```bash
sudo pfctl -s info
sudo pfctl -sr
sudo pfctl -sn
sudo pfctl -sa | sed -n '1,160p'
sudo pfctl -a '*' -sr 2>/dev/null | sed -n '1,120p'
```

Typical state:

```text
Status: Enabled for 4 days 02:11:17          Debug: Urgent
State Table                          Total             Rate
  current entries                     128
  searches                        1458291            4.1/s
```

`pf` evaluates network tuples and state; it is not principally an application-identity firewall. Rule order, `quick`, interface direction, address family, fragments, state, and anchors determine behavior. Validate custom rules with `pfctl -vnf` against a candidate rules file before loading anything.

### Application Firewall

The Application Firewall controls inbound connections based largely on signed application identity and service policy. It is configured through system settings and the `socketfilterfw` utility.

```bash
/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
/usr/libexec/ApplicationFirewall/socketfilterfw --getstealthmode
/usr/libexec/ApplicationFirewall/socketfilterfw --listapps
```

Expected output:

```text
Firewall is enabled. (State = 1)
Firewall stealth mode is on
Total number of apps = 4
```

It complements rather than replaces `pf`. Application Firewall addresses inbound app/service policy; `pf` addresses packet/state policy; external controls address network segmentation.

### Network Extension

Network Extension is the supported user-space framework for VPNs, DNS proxies, app proxies, content filters, packet tunnels, and transparent proxies. Major provider models include:

- packet tunnel providers that process IP packets through virtual `utun` interfaces;
- app proxy providers that mediate TCP/UDP flows;
- DNS proxy/settings providers that control name-resolution paths;
- content filters that evaluate flow metadata and, where permitted, data;
- transparent proxies that redirect selected traffic without app modification.

Extensions require signed entitlements, user or MDM approval, and System Extension lifecycle management where applicable. Architecture should define fail-open/fail-closed behavior, event backpressure, privacy minimization, update safety, and health telemetry. A filter crash or stale policy must not silently create an unknown security state.

```bash
systemextensionsctl list
scutil --nc list
ifconfig | grep -E '^[a-z].*:|utun'
profiles show -type configuration | grep -A12 -Ei 'VPN|DNS|Filter|Proxy'
```

### Troubleshooting Decision Tree

1. **Name resolution:** inspect scoped resolvers and query A/AAAA.
2. **Route:** inspect selected route, interface, and VPN state.
3. **Listener:** prove local bind address and process.
4. **Packet path:** capture at loopback, tunnel, and physical interfaces as applicable.
5. **Policy:** inspect Application Firewall, `pf`, Network Extension, proxy, and upstream controls.
6. **Protocol:** distinguish timeout, reset, ICMP rejection, TLS failure, and application error.

A timeout does not prove firewall filtering. It can result from unresolved neighbor discovery, black-holed route, remote service loss, packet loss, proxy failure, or deliberate drop. A reset proves an active endpoint or middlebox responded but does not identify which one without capture context.

## Cybersecurity Implications

- Service names, BSD interfaces, tunnel interfaces, and physical ports are distinct objects.
- Scoped DNS and proxies can create paths invisible to `/etc/resolv.conf` or basic route checks.
- `pf`, Application Firewall, Network Extension, and upstream controls enforce different layers.
- Packet capture location determines whether analysts see inner, outer, loopback, or no traffic.
- A listener proves local state, not remote reachability or secure authentication.
- Network extensions are privileged policy components requiring identity, health, privacy, and fail-state engineering.

## Summary

You should now be able to:

- Map an application socket to DNS, route, interface, and remote endpoint.
- Diagnose listeners, scoped DNS, IPv4/IPv6 routes, proxies, VPNs, and packet captures using native tools.
- Explain an end-to-end flow through XNU state, `pf`, Application Firewall, Network Extension, tunnel encapsulation, and physical transmission—then identify the exact control responsible for an allow, drop, reset, redirect, or leak.

---
> 🔼 Up: [[macOS]]
