---
title: "TCP Connections & State"
aliases: ["TCP", "Three-Way Handshake", "TCP State Machine", "TIME-WAIT", "SYN"]
tags:
  - tree/networking
  - cyber/networking/transport
  - type/concept
  - difficulty/medium
visual-verified: 2026-09-27
Domain:
  - "[[Transport Layer & Sockets]]"
Color: "#42D4F4"
verified: 2026-09-05
---

# 🤝 TCP Connections & State

> [!abstract] Note of [[Transport Layer & Sockets]]
> TCP invents the idea of a connection on top of a network that has none. This note traces the handshake that creates that shared fiction, the state machine both ends maintain, the teardown that is messier than the setup, and why every scanning technique and every exhaustion attack is really a statement about this state machine.

## Parent Learning Order
Ports & Sockets -> TCP Connections & State -> TCP Reliability & Congestion Control -> UDP & Connectionless Transport -> QUIC & Modern Transport -> Transport Layer Threats & Controls

## A Connection Is an Agreement, Not a Wire

> *Where does a TCP connection physically exist?*
>
> Hold your answer — the section below is the response.

IP delivers individual packets independently, with no memory that one packet has anything to do with the next. **TCP (Transmission Control Protocol)** builds on that a **connection**: an agreement between two endpoints that they are engaged in one ordered, reliable conversation.

Nothing physical is created. A "connection" is simply matching state held at both ends — sequence numbers, buffers, and a current state value — plus the discipline to maintain it. If one side loses that state, the connection is broken even though nothing on the network changed.

The header fields that carry the agreement:

| Field | Purpose |
| --- | --- |
| Source / destination port | Which programs are talking |
| **Sequence number** | Position of this segment's first byte in the stream |
| **Acknowledgment number** | Next byte expected from the peer |
| **Flags** | SYN, ACK, FIN, RST, PSH, URG — control the state machine |
| Window | How much more data the sender may send unacknowledged |
| Checksum | Error detection over header and payload |

The flags that matter for state are four: **SYN** (synchronize — open), **ACK** (acknowledge), **FIN** (finish — graceful close), and **RST** (reset — abrupt abort).

**Prerequisites:** ports and sockets, and the five-tuple.

> [!tip] The analogy, and where it breaks
> A phone call: you dial, they pick up, and you both say hello before real conversation starts. The analogy breaks in the most important way — no wire is reserved for you. The 'connection' is nothing but matching notes kept at each end, so if one side loses its notes the call is dead even though every cable between you is perfectly fine.

**The deliberate break:** a TCP connection sounds like a thing that exists — a pipe, a circuit, something laid between two machines that you could point at.

Nothing is created anywhere. A "connection" is **matching state held independently at both ends**: sequence numbers, buffers, and a state value, agreed by exchanging three packets. That is why a connection can be half-open with one side convinced it is live, why a SYN flood costs the attacker almost nothing and the server a real table entry, and why an on-path RST can tear down a session neither endpoint wanted to end. There is no pipe to cut, only two opinions to desynchronise.

**How you'd spot it:** `ss -tan` shows each end's opinion. `SYN-RECV` piling up is a server holding state for handshakes nobody completed; `CLOSE-WAIT` piling up is an application that never called close.

## The Three-Way Handshake

Opening a connection takes three segments, and each has a specific job beyond "saying hello."

![[tcp-handshake-isn.svg|WS-014, 10.10.10.14 port 52630, opens a connection to APP01, 10.10.20.30 port 443, with the real numbers from the tcpdump -S capture below. SYN: WS-014 proposes seq 2419087713 and enters SYN-SENT. SYN, ACK: APP01 moves from LISTEN to SYN-RECEIVED and holds half-open state, acknowledges 2419087714 — x plus 1 — and proposes its own seq 3872140556. ACK: WS-014 acknowledges 3872140557 — y plus 1 — and enters ESTABLISHED; APP01 follows when it arrives. Afterwards each side will send next exactly what the other expects next; tcpdump's default output shows the same exchange as seq 0 and ack 1.]]
*Two numbers, chosen independently and each confirmed once with + 1. Those numbers, held at both ends, are the connection.*

Read it as an exchange of **initial sequence numbers**. The client proposes `x`; the server acknowledges `x+1` and proposes its own `y`; the client acknowledges `y+1`. Each direction of the stream is numbered independently, and both sides must confirm the other's starting point before data can be tracked reliably.

Two consequences follow immediately.

**Half-open state is allocated on the second step.** When the server sends SYN+ACK, it has committed memory to a connection that is not yet complete, and it waits for the final ACK. That waiting state, held for a client who may never respond, is a finite resource — and deliberately creating many such states is the SYN flood attack.

**Initial sequence numbers must be unpredictable.** If an attacker can guess the server's initial sequence number, they can forge segments that the server accepts as part of an existing connection, injecting data or resetting it without being on the path. Early implementations used predictable increments and were exploitable; modern stacks randomize initial sequence numbers specifically to make off-path injection impractical. This is one of the clearest examples of a security property retrofitted into a protocol's core mechanics.

### Watching it happen, and the flag that hides it

Capture a handshake from `WS-014` to `APP01`:

```bash
sudo tcpdump -i eth0 -nn 'host 10.10.20.30 and port 443' -c 3
```

```text
09:31:02.418  10.10.10.14.52418 > 10.10.20.30.443: Flags [S],  seq 0, win 64240
09:31:02.420  10.10.20.30.443 > 10.10.10.14.52418: Flags [S.], seq 0, ack 1, win 65160
09:31:02.420  10.10.10.14.52418 > 10.10.20.30.443: Flags [.],  ack 1, win 502
```

Three segments, exactly as the diagram promised — and the sequence numbers are both zero, which contradicts everything the paragraph above just said about randomization.

They are not zero. `tcpdump` prints **relative** sequence numbers by default: it records each direction's initial value and subtracts it, so every flow starts at 0 and the arithmetic stays readable. That is a genuine convenience and it happens to conceal the exact field the security property lives in. Ask for the real numbers:

```bash
sudo tcpdump -i eth0 -nn -S 'host 10.10.20.30 and port 443' -c 3
```

```text
09:33:47.101  10.10.10.14.52630 > 10.10.20.30.443: Flags [S],  seq 2419087713, win 64240
09:33:47.103  10.10.20.30.443 > 10.10.10.14.52630: Flags [S.], seq 3872140556, ack 2419087714, win 65160
09:33:47.103  10.10.10.14.52630 > 10.10.20.30.443: Flags [.],  ack 3872140557, win 502
```

Now the mechanism is legible. The client proposed `2419087713`; the server acknowledged `2419087714`, which is `x+1`, and proposed its own unrelated `3872140556`; the client acknowledged `3872140557`. Two independently chosen 32-bit numbers, each confirmed once, and an off-path attacker who wants to inject into this connection has to guess one of them within the receive window.

The habit worth taking from this is not about `-S`. It is that a tool's default output is a *presentation choice* made for the common case, and the common case is reading data flow rather than auditing entropy. Any time an analysis depends on a specific field, check whether the tool is showing you that field or a friendlier derivative of it — because nothing in the first capture announced that a subtraction had taken place.

## The State Machine

Both endpoints track a state, and transitions are driven by flags sent and received.

```mermaid
stateDiagram-v2
    [*] --> CLOSED
    CLOSED --> LISTEN: passive open (server)
    CLOSED --> SYN_SENT: active open (client)
    LISTEN --> SYN_RECEIVED: receive SYN, send SYN+ACK
    SYN_SENT --> ESTABLISHED: receive SYN+ACK, send ACK
    SYN_RECEIVED --> ESTABLISHED: receive ACK
    ESTABLISHED --> FIN_WAIT_1: send FIN (we close first)
    ESTABLISHED --> CLOSE_WAIT: receive FIN (peer closed first)
    FIN_WAIT_1 --> FIN_WAIT_2: receive ACK
    FIN_WAIT_2 --> TIME_WAIT: receive FIN, send ACK
    CLOSE_WAIT --> LAST_ACK: send FIN
    LAST_ACK --> CLOSED: receive ACK
    TIME_WAIT --> CLOSED: timer expires (2*MSL)
```

Observe the state distribution on a live host:

```bash
ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c | sort -rn
```

Expected excerpt:

```text
    412 ESTAB
     87 TIME-WAIT
     14 LISTEN
      3 CLOSE-WAIT
```

This one command is a fast health check, because each state means something specific when it accumulates.

## Teardown, and the Two States That Worry Operators

Closing is a **four-way** exchange, not three, because TCP connections are full-duplex and each direction closes independently. One side sends FIN meaning "I have no more data," the peer acknowledges, and later the peer sends its own FIN, which is acknowledged in turn. A connection can therefore be half-closed — one direction finished while the other still transmits.

**TIME-WAIT** is normal and widely misunderstood. The side that closes *first* enters TIME-WAIT and remains there for twice the maximum segment lifetime. It exists for two reasons: to absorb any delayed duplicate segments from the connection just closed, so they cannot be misinterpreted as belonging to a new connection reusing the same five-tuple; and to ensure the final ACK can be retransmitted if lost. Thousands of TIME-WAIT entries on a busy server or proxy are expected, not a fault. They consume some memory and can, in extreme cases, contribute to ephemeral port exhaustion on a client making very many short outbound connections — but the reflex to "get rid of TIME-WAIT" usually trades a correctness guarantee for a marginal resource gain.

**CLOSE-WAIT** is the one that indicates a bug. It means the peer sent FIN, the kernel acknowledged it, and the connection is waiting for the **local application** to close its socket. Accumulating CLOSE-WAIT entries mean an application is not closing sockets it should — a file-descriptor leak that ends in the process being unable to accept new connections. Unlike TIME-WAIT, this state does not clear on a timer; it clears when the application acts, or when it dies.

```text
Many TIME-WAIT  -> usually normal for a busy client or proxy
Many CLOSE-WAIT -> application bug: sockets not being closed
Many SYN-RECV   -> half-open connections: load spike or SYN flood
```

## What Scanning Really Measures

Port scanning is entirely an exercise in provoking state-machine responses and reading the reply. This is why scan results carry the meanings they do:

| Probe result | Reply | Interpretation |
| --- | --- | --- |
| SYN → SYN+ACK | A listener accepted the opening | **open** |
| SYN → RST | Nothing is listening; the stack rejects immediately | **closed** |
| SYN → nothing | A device dropped the probe silently | **filtered** |

A **SYN scan** sends SYN and, on receiving SYN+ACK, sends RST rather than completing the handshake — learning the port is open without ever reaching ESTABLISHED. A **connect scan** completes the handshake fully, which is more visible in application logs because the service actually accepts a connection.

```bash
nmap -sS -p 22,80,3306 10.10.20.30
```

Expected excerpt:

```text
PORT     STATE    SERVICE
22/tcp   open     ssh
80/tcp   closed   http
3306/tcp filtered mysql
```

The three states are three different facts. `closed` proves a host is alive and reachable while nothing listens on that port — genuinely useful information. `filtered` means a policy device consumed the probe, so the port's true state is unknown. Reporting `filtered` as "closed" conflates "there is a control" with "there is no service," and they demand different responses.

## Security Implications

**Half-open state is a finite, attackable resource.** A SYN flood sends many SYNs with no final ACK, filling the server's queue of half-open connections until legitimate clients cannot connect. The defense, **SYN cookies**, is elegant: instead of allocating state on receiving SYN, the server encodes the necessary state into the sequence number it sends in the SYN+ACK, and reconstructs it from the client's final ACK. State is allocated only when the handshake completes, so an attacker who never completes it consumes nothing.

**RST injection terminates connections.** A forged RST that matches an existing connection's five-tuple and falls within the expected sequence window causes the endpoint to tear down the connection immediately. An on-path attacker can do this trivially; an off-path attacker must guess the sequence window, which sequence randomization and window checks make substantially harder. This mechanism has been used both for censorship and for disruption.

**Connection state is high-value telemetry.** Because TCP state is explicit, it is observable. Correlating established connections with owning processes, destinations, and timing distinguishes routine traffic from unexpected outbound sessions. Connection-state monitoring is one of the few network signals that directly implicates a specific local process.

**Stateful middleboxes inherit the resource limit.** Firewalls, load balancers, and NAT devices track the same state, so their tables are also finite and also exhaustible. A device that runs out of connection-tracking capacity drops new legitimate flows, converting a security control into an outage.

Scanning and flood testing described here must be confined to systems within an authorized scope. SYN flooding in particular affects availability for every user of the target and is destructive outside a controlled lab.

## Summary

You should now be able to:

- Explain that a connection is matching state rather than a physical path; describe the three-way handshake and what each segment accomplishes.
- Read connection-state distributions and correctly diagnose accumulating TIME-WAIT versus CLOSE-WAIT versus SYN-RECV; explain the difference between `closed` and `filtered` scan results and why conflating them misleads.
- Explain why half-open state is exhaustible and how SYN cookies remove the resource without breaking the protocol; describe why initial sequence number randomization defeats off-path injection and RST attacks, and why stateful middleboxes inherit the same exhaustion risk.

---
> 🔼 Up: [[Transport Layer & Sockets]]
