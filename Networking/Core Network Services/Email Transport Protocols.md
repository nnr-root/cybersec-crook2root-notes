---
title: "Email Transport Protocols"
aliases: ["SMTP", "IMAP", "POP3", "SPF", "DKIM", "DMARC", "Email Authentication"]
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

# ✉️ Email Transport Protocols

> [!abstract] Note of [[Core Network Services]]
> Email was designed to move plain text between trusting hosts, with no authentication of who sent anything. Everything that makes email trustworthy today — sender verification, encryption in transit — was bolted on afterward through DNS records. This note explains the transport protocols and the three-record authentication stack that decides whether a message is spoofed.

## Parent Learning Order
DNS Resolution & Records -> DNS Security & Encrypted Transports -> Local Name Resolution & Service Discovery -> Network Time Synchronization -> Email Transport Protocols -> Network Management Protocols

## Two Directions, Different Protocols

> *You send a message from your laptop and it later appears on your phone. How many protocols carried it?*
>
> Hold your answer — the section below is the response.

Email uses different protocols for sending and retrieving, and confusing them is the most common beginner error.

| Protocol | Direction | Port(s) | Role |
| --- | --- | --- | --- |
| **SMTP** | Sending / relaying | 25, 587, 465 | Moves mail from client to server and server to server |
| **IMAP** | Retrieval | 143, 993 | Reads mail, leaving it on the server across devices |
| **POP3** | Retrieval | 110, 995 | Downloads mail to one device, historically deleting it from the server |

**SMTP (Simple Mail Transfer Protocol)** is the transport. It carries mail in two distinct situations: from a user's client to their mail server (**submission**), and between mail servers across the Internet (**relay**). The port distinction matters:

- **Port 25** is server-to-server relay. Clients should not use it, and providers commonly block outbound 25 from ordinary networks to limit spam.
- **Port 587** is authenticated submission — the port a mail client uses to send, with credentials and STARTTLS encryption.
- **Port 465** is submission over implicit TLS.

**IMAP** and **POP3** only retrieve; they never send. IMAP keeps mail on the server and syncs state across devices (read/unread, folders), which is why it dominates today. POP3's download-and-delete model suited a single device with intermittent connectivity and is now uncommon.

![[mail-path.svg|One message from r.okonkwo@meridian.test, sent from WS-014, to j.lind@example.net, read on a phone. Connection 1: the mail client submits it to mail.meridian.test over SMTP on port 587, with STARTTLS and then AUTH, so this hop knows which user is sending. mail.meridian.test then looks up the MX record for example.net and finds mx.example.net. Connection 2: it relays the message there over SMTP on port 25; the receiving server can check only which domain sent it, with SPF, DKIM and DMARC. Connection 3: the phone connects over IMAP on port 993 and pulls the message, authenticating the reader.]]
*Three connections, two protocols: SMTP pushes the message twice and IMAP pulls it once. Only the first hop knows who the sender is.*

**Prerequisites:** DNS records, TCP ports, and TLS.

> [!tip] The analogy, and where it breaks
> A postal system in which anyone may write any return address on the envelope. The analogy breaks in the direction that mattered historically: a postal service at least knows which physical box a letter was dropped into, whereas classic SMTP records nothing comparable. That total absence of sender verification is precisely why three separate DNS-published mechanisms had to be invented afterwards to answer 'was this really sent by them?'

## SMTP Is a Conversation in Cleartext

SMTP is a human-readable, line-based protocol. Watching an exchange reveals both how it works and how little it originally verified:

```text
S: 220 mail.meridian.test ESMTP ready
C: EHLO ws-014.meridian.test
S: 250-mail.meridian.test
S: 250-STARTTLS
S: 250 AUTH LOGIN PLAIN
C: MAIL FROM:<r.okonkwo@meridian.test>
S: 250 OK
C: RCPT TO:<d.varga@meridian.test>
S: 250 OK
C: DATA
S: 354 Start mail input; end with <CRLF>.<CRLF>
C: From: "R. Okonkwo" <r.okonkwo@meridian.test>
C: Subject: Q3 freight reconciliation
C: 
C: Message body here.
C: .
S: 250 OK queued as 8A2F1C
```

The critical observation is that **the sender addresses are just typed in**. The `MAIL FROM` (the envelope sender) and the `From:` header are asserted by the sending client and, in classic SMTP, verified by nothing. Anyone who can speak SMTP to a server can claim to be anyone. This is the original sin of email, and every authentication technology below exists to constrain it.

Note also `250-STARTTLS`: the server offers to upgrade the plaintext connection to TLS. **STARTTLS is opportunistic** — if the upgrade is stripped by an on-path attacker, many servers silently fall back to cleartext rather than fail, which is a real weakness in server-to-server mail confidentiality.

## The Three-Record Authentication Stack

Because SMTP verifies no sender, three DNS-published mechanisms were layered on to answer "is this message really from who it claims?" They work together, and understanding what each one checks is the core of email security.

```mermaid
flowchart TB
    M["Incoming message claims to be from meridian.test"] --> SPF{"SPF: did it come from an IP meridian.test authorizes?"}
    M --> DKIM{"DKIM: is the signature valid for meridian.test's key?"}
    SPF --> ALIGN["DMARC checks ALIGNMENT: does the visible From: domain match what SPF/DKIM authenticated?"]
    DKIM --> ALIGN
    ALIGN --> POL{"DMARC policy for meridian.test?"}
    POL -->|"pass"| DELIVER["Deliver"]
    POL -->|"fail + p=reject"| REJECT["Reject or quarantine"]
```

**SPF (Sender Policy Framework)** is a DNS TXT record listing which mail servers are authorized to send for a domain. The receiving server checks whether the connecting IP is on that list.

```bash
dig meridian.test TXT +short | grep spf
```

Expected excerpt:

```text
"v=spf1 include:_spf.provider.example ip4:203.0.113.0/24 -all"
```

`-all` means "reject anything not listed." SPF's limitation: it checks the *envelope* sender, not the `From:` header the user sees, and it breaks when mail is forwarded, because the forwarding server's IP is not in the original domain's SPF record.

**DKIM (DomainKeys Identified Mail)** cryptographically signs the message with a private key; the public key is published in DNS. The receiver verifies the signature, proving the message was authorized by the domain and not altered in transit. Unlike SPF, DKIM survives forwarding, because the signature travels with the message.

**DMARC (Domain-based Message Authentication, Reporting and Conformance)** ties the two together and adds the piece both lack: **alignment**. It requires that the domain authenticated by SPF or DKIM matches the domain in the visible `From:` header — closing the gap where a message could pass SPF for one domain while displaying a different domain to the user. DMARC also publishes a **policy** (what to do on failure) and a **reporting** address (where to send authentication statistics).

```bash
dig _dmarc.meridian.test TXT +short
```

Expected excerpt:

```text
"v=DMARC1; p=reject; rua=mailto:dmarc@meridian.test; adkim=s; aspf=s"
```

`p=reject` instructs receivers to reject failing mail; `p=none` only monitors. The three build on each other: SPF and DKIM authenticate, DMARC enforces alignment and policy. A domain with all three at enforcement is hard to spoof; a domain with none can be impersonated by anyone.

### Where the verdicts are actually written down

All three mechanisms are evaluated by the *receiving* server, which records what it found in an `Authentication-Results` header before delivering the message. That header, not the `From:` line, is what an investigation reads. Here is one from a message that reached `WS-014`:

```text
Received: from mx.meridian-freight.test (198.51.100.9)
        by mail.meridian.test with ESMTPS id 4C71B9; Wed, 2 Sep 2026 09:14:22 +0000
Authentication-Results: mail.meridian.test;
        spf=pass (sender IP is 198.51.100.9) smtp.mailfrom=meridian-freight.test;
        dkim=pass header.d=meridian-freight.test header.s=sel1;
        dmarc=pass (p=reject sp=reject) header.from=meridian-freight.test
From: "Meridian Freight Billing" <billing@meridian-freight.test>
To: <r.okonkwo@meridian.test>
Subject: Updated remittance details for September
```

Every verdict on that message is `pass`. Not a partial pass, not a soft fail — SPF authorised the IP, DKIM verified, and DMARC found the authenticated domain perfectly aligned with the visible `From:`. A filter tuned to reject authentication failures delivers this message, correctly.

It is also a phish, and the reason is one character wide. Read the domain in all four places it appears: `meridian-freight.test`, not `meridian.test`. The attacker did not spoof anything — they registered a domain, published proper SPF and DKIM for it, and sent authentic mail from it. Every check the stack performs was answered honestly.

This is the case **Phishing & Spear-Phishing Methodology** contrasts with the misaligned one, and the pair is worth holding together. There, `From:` said `meridian.test` while the authenticated domain said otherwise, and DMARC alignment is exactly the control that catches it. Here nothing is misaligned, so alignment has nothing to object to. The two examples mark the boundary of what the record stack can do: it can prove which domain sent a message, and it can never tell you whether that domain should be trusted.

So the header answers a narrow question precisely. `dmarc=pass` reads as reassurance and means only "the sender controls the domain they claimed" — which is worth knowing, and is not the question the recipient was actually asking.

**The deliberate break:** SPF, DKIM and DMARC read as "the anti-phishing controls" — publish the records, reach `p=reject`, and spoofed mail stops arriving.

They authenticate **the domain in the `From` header and nothing else**. A lookalike domain, a display name reading "CEO" attached to an unrelated address, and a genuinely compromised mailbox all pass DMARC cleanly — each is authentic mail from a domain that authorised the sender. The stack closes exactly one gap, impersonation of your own exact domain, and it is a gap worth closing; every phishing message that never claimed your domain in the first place is entirely unaffected by it.

**How you'd spot it:** read the headers and check *which* domain passed. A DMARC pass on `example-support.com` is a genuine pass — it proves the sender controls that domain, not that they are who the message says they are. During a rollout the diagnostic combination is a report showing near-total pass rates alongside users still reporting impersonation: that pairing is not a misconfiguration, it means the attacks were never using your domain and the control was never going to see them.

## Security Implications

**Spoofing is trivial without the authentication stack, and these records are the defense.** An attacker sends mail claiming `From: d.varga@meridian.test`. If `meridian.test` publishes no SPF, DKIM, or DMARC, receiving servers have no basis to reject it, and it lands looking authentic — and unlike the lookalike-domain case above, this one names the real domain, so nothing in the message gives a careful reader anything to notice. Publishing DMARC at `p=reject` with aligned SPF and DKIM is what prevents direct domain impersonation. This is a configuration control living entirely in DNS, and its absence is a common, high-impact finding.

**The authentication stack does not stop all phishing.** It prevents spoofing of *your exact domain*. It does nothing about **lookalike domains** (`example-support.com`), display-name spoofing (a friendly name of "CEO" from an unrelated address), or compromised legitimate accounts sending real authenticated mail. DMARC is necessary and insufficient — it closes one specific, important gap and must be paired with user awareness and content filtering.

**Cleartext transport exposes mail.** SMTP, IMAP, and POP3 all began as plaintext, leaking message contents and, worse, credentials to anyone on the path. The encrypted variants (587/465 with TLS, 993, 995) are mandatory for client connections. Server-to-server STARTTLS remains opportunistic and downgradable, which is why standards like MTA-STS exist to require TLS for mail to a domain and prevent silent fallback.

**Open relays are a legacy catastrophe.** A misconfigured SMTP server that relays mail for anyone becomes a spam and phishing cannon attributed to your infrastructure. Servers must relay only for authenticated users or known internal networks. Testing your own server for open relay is basic hygiene:

```bash
swaks --to test@external.example --from spoofed@other.example --server mail.meridian.test
```

Expected excerpt from a correctly configured server:

```text
 -> RCPT TO:<test@external.example>
<** 554 5.7.1 <test@external.example>: Relay access denied
 -> QUIT
<-  221 2.0.0 Bye
```

`->` marks what `swaks` sent, `<-` a normal reply, and `<**` an error reply. The server refused at the `RCPT TO` stage because neither the sender nor the recipient belongs to it, and that refusal is the correct result. An open relay would answer `250` there and accept the message for onward delivery.

**Email headers are forensic evidence.** The `Received:` chain records each server that handled a message, and the authentication results record how SPF, DKIM, and DMARC evaluated. Reading full headers is how phishing is investigated — the visible `From:` is the least trustworthy line in the message, and the headers reveal the true path and authentication verdicts.

All testing described here must target mail infrastructure within an authorized scope. Sending spoofed mail, relay testing, or probing servers you do not own can constitute abuse and is out of bounds without explicit authorization.

## Summary

You should now be able to:

- Distinguish SMTP from IMAP/POP3 by direction, explain the port 25 versus 587 distinction, and state why classic SMTP lets anyone claim any sender.
- Read SPF, DKIM, and DMARC records from DNS and explain what each verifies; read message headers to determine how a message authenticated and test a server for open relay.
- Explain how SPF, DKIM, and DMARC compose, why alignment is the piece SPF and DKIM individually lack, and precisely which impersonation techniques the stack stops versus leaves open; describe why opportunistic STARTTLS is downgradable and what requires TLS for server-to-server mail.

---
> 🔼 Up: [[Core Network Services]]
