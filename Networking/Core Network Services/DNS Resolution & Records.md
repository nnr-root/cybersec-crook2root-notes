---
title: "DNS Resolution & Records"
aliases: ["DNS", "Domain Name System", "Resolver", "Zone", "DNS Records", "Authoritative Server"]
tags:
  - tree/networking
  - cyber/networking/dns
  - type/concept
  - difficulty/easy
visual-verified: 2026-09-27
Domain:
  - "[[Core Network Services]]"
thread-exempt:
  - "10.113.0.203: not an address — the reversed in-addr.arpa name for 203.0.113.10, which is edge"
Color: "#42D4F4"
verified: 2026-09-05
---

# 🔎 DNS Resolution & Records

> [!abstract] Note of [[Core Network Services]]
> Almost every network action begins with a name lookup, which makes DNS the most consequential dependency in any network and the first thing to check when "nothing works." This note builds the hierarchy, the delegation model, the record types, and the caching behaviour that explains why DNS changes take time and why stale answers cause outages.

## Parent Learning Order
DNS Resolution & Records -> DNS Security & Encrypted Transports -> Local Name Resolution & Service Discovery -> Network Time Synchronization -> Email Transport Protocols -> Network Management Protocols

## A Distributed Database of Names

> *Your resolver just answered a query. Where did it get the answer from?*
>
> Hold your answer — the section below is the response.

People use names; the network uses addresses. **DNS (Domain Name System)** is the distributed database that translates between them. "Distributed" is the essential word: no single server holds the mapping for the whole Internet. Instead, authority is **delegated** down a hierarchy, and each level knows only who to ask next.

Read a domain name **right to left**, because that is the order of delegation:

```text
www . eu . meridian . test .
 |     |      |        |    |
 |     |      |        |    root (the trailing dot, usually implied)
 |     |      |        top-level domain (TLD)
 |     |      second-level domain — where an organization's authority usually begins
 |     subdomain
 hostname
```

Three roles participate in every lookup:

- A **stub resolver** is the client library in your operating system. It knows almost nothing and asks a recursive resolver.
- A **recursive resolver** does the actual work: it walks the hierarchy, caches results, and returns a final answer. This is what your DHCP lease or configuration points you at.
- **Authoritative servers** hold the real records for a zone and answer for it definitively. They do not walk the hierarchy; they simply state what they own.

A **zone** is a portion of the namespace under one administrative control. Delegation happens when a zone's authoritative server says "I don't hold that subdomain — ask these other servers," creating a child zone.

**Prerequisites:** IP addresses and the idea of a client asking a server.

> [!tip] The analogy, and where it breaks
> Asking directory assistance for a number, where the first office does not know it but knows which regional office to ask, and so on down to the one that does. The analogy breaks in two ways: real directory assistance answers from one book, whereas DNS genuinely *delegates* — the root does not hold the answer at all; and DNS answers are cached with an expiry, so a corrected number keeps being handed out until that timer runs down.

**The deliberate break:** DNS is described as a lookup — you ask for a name, you get an address, like a phone book.

The resolver you ask almost never knows the answer. It **walks a hierarchy** on your behalf — root, then TLD, then the zone's authoritative servers — and then caches the result for as long as the TTL allows. That caching is the part with consequences: the answer you receive may have been true when it was fetched and false since, which is why a DNS change "hasn't propagated" and why cache poisoning is worth an attacker's effort at all. You are not reading a phone book, you are trusting a stranger's memory of one.

**How you'd spot which you got:** `dig` marks an authoritative answer with the `aa` flag, and a cached one counts its TTL *down* between queries. A TTL that decrements is someone else's memory.

## Walking the Hierarchy

![[dns-resolution-walk.svg|WS-014 asks its recursive resolver, DC01 at 10.10.20.10, for track.meridian.test. With nothing cached, DC01 walks the tree. The root refers it to the test. servers; in the lab those are served by ns1.meridian.test. The test. zone refers it to meridian.test.'s server, ns1.meridian.test, which owns the zone and answers authoritatively: A 203.0.113.20, TTL 300, with the aa flag. DC01 passes the answer to WS-014 and keeps a copy. Thirteen seconds later WS-014 asks again, and DC01 answers from memory without asking anyone; the TTL now reads 287.]]
*Two referrals and one real answer, then a remembered copy counting down. Only the last server in the walk owns the record.*

Two properties of this walk matter enormously.

**Referrals, not answers.** The root and TLD servers never know the final address. They only know who is authoritative one level down. This is what makes the system scale — the root does not need to know about every hostname on the Internet, only about TLDs.

**Caching collapses the work.** The recursive resolver caches every answer and every referral for the duration of its **TTL (Time To Live)**. The full walk happens rarely; most queries are answered from cache in microseconds. This is why DNS can serve enormous query volumes with modest infrastructure.

### Telling a memory from a fact

The Tell above claims two things you can check in under a minute. Ask `DC01` twice, thirteen seconds apart, and then ask the zone's own server:

```bash
dig @10.10.20.10 track.meridian.test +noall +answer +comments
sleep 13
dig @10.10.20.10 track.meridian.test +noall +answer +comments
dig @ns1.meridian.test track.meridian.test +noall +answer +comments +norecurse
```

Expected excerpts:

```text
;; flags: qr rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1
track.meridian.test.    300    IN    A    203.0.113.20

;; flags: qr rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1
track.meridian.test.    287    IN    A    203.0.113.20

;; flags: qr aa; QUERY: 1, ANSWER: 1, AUTHORITY: 1, ADDITIONAL: 1
track.meridian.test.    300    IN    A    203.0.113.20
```

Three answers, all giving the same address, and only one of them is a fact.

**300 became 287.** Nothing was reconfigured in those thirteen seconds. That number is a countdown on a copy `DC01` is holding, and it will keep falling to zero, at which point the next query causes a real walk. A TTL that decrements between two queries is proof you are being handed someone's memory rather than an answer.

**The third response carries `aa` and the first two do not.** `aa` is the authoritative-answer flag: the server setting it is claiming to own the zone, not to have heard about it. Notice what else changed with it — `ra` (recursion available) disappeared, because an authoritative server has no interest in walking the tree for you, and its TTL is the full 300 every single time, because it is not counting down a copy, it is stating the record's configured lifetime.

That is the whole diagnostic. Two flags and a number distinguish "this is what the zone says" from "this is what my resolver remembers the zone saying", and almost every confusing DNS incident is one of those two being mistaken for the other.

## Record Types

A DNS record maps a name to data of a specific type.

| Type | Purpose | Example value |
| --- | --- | --- |
| **A** | Name → IPv4 address | `203.0.113.10` |
| **AAAA** | Name → IPv6 address | `2001:db8::10` |
| **CNAME** | Alias to another name | `www.meridian.test. → edge.meridian.test.` |
| **MX** | Mail servers for a domain, with priority | `10 mail.meridian.test.` |
| **NS** | Delegates a zone to authoritative servers | `ns1.meridian.test.` |
| **TXT** | Arbitrary text; carries SPF, DKIM, DMARC, verification | `"v=spf1 include:..."` |
| **PTR** | Address → name (reverse lookup) | `10.113.0.203.in-addr.arpa. → edge.meridian.test.` |
| **SRV** | Service location: host, port, priority, weight | `_ldap._tcp` → host and port |
| **SOA** | Zone authority and timing parameters | Serial, refresh, expiry |
| **CAA** | Which certificate authorities may issue for this domain | `0 issue "letsencrypt.org"` |

Two of these carry frequent misunderstandings.

**CNAME has strict rules.** A name with a CNAME cannot have other record types alongside it, which is why a CNAME cannot exist at the apex of a zone (the apex must carry SOA and NS records). Providers offer non-standard workarounds; understanding the underlying constraint explains why they exist.

**PTR records are not automatic.** Reverse lookups live in a separate delegated tree (`in-addr.arpa`), controlled by whoever holds the address block — usually your provider, not you. A forward record does not create a reverse record, which is why reverse lookups so often fail or return provider-generated names.

## Querying Directly

```bash
dig track.meridian.test A +noall +answer
```

Expected excerpt:

```text
track.meridian.test.    300    IN    A    203.0.113.20
```

The five columns are name, **TTL in seconds**, class, type, and value. Trace the full delegation path:

```bash
dig +trace track.meridian.test
```

Expected excerpt:

```text
.                       518400 IN NS a.root-servers.net.
test.                   172800 IN NS ns1.meridian.test.
meridian.test.          172800 IN NS ns1.meridian.test.
track.meridian.test.    300    IN A  203.0.113.20
```

Each block is one referral step — this is the sequence diagram made concrete, and it is the definitive tool for diagnosing where a delegation breaks.

> [!note] Why that trace could not happen on the real Internet
> `.test` is reserved by RFC 6761 and is never delegated from the actual root, so a lab that resolves `meridian.test` is running its own root and its own `test.` zone — which is exactly why the second line above names Meridian's own server where the public hierarchy would name a TLD operator's. The *shape* is identical and everything this note says about delegation, referrals and TTLs holds unchanged; only who runs the top of the tree differs. It is worth knowing which one you are looking at, because a `+trace` that terminates early against a lab root and a `+trace` that terminates early against a broken public delegation are the same output with completely different causes.

Query a specific server to bypass caching:

```bash
dig @ns1.meridian.test track.meridian.test A +norecurse
```

Asking the authoritative server directly with `+norecurse` gets the truth, unmediated by any cache. Comparing that against what your resolver returns is how you determine whether a problem is a stale cache or a genuinely wrong record.

### The failure TTL explains

You change a record's address, and some users reach the new server while others still hit the old one for hours. Nothing is broken. The old answer was cached with a TTL, and every resolver holding it will keep serving it until that TTL expires. The professional practice is to **lower the TTL well in advance** of a planned change — to 60 seconds a day beforehand — make the change, confirm propagation, then raise it again. Lowering the TTL *after* the change is too late, because caches already hold the old value with the old, long TTL.

Distinguish the two cases directly:

```bash
dig @10.10.20.10 track.meridian.test A +noall +answer          # what clients see
dig @ns1.meridian.test track.meridian.test A +noall +answer    # what is actually configured
```

Different answers mean caching. Identical wrong answers mean the record itself is wrong. `10.10.20.10` is `DC01`, the resolver every workstation on the LAN is pointed at, so the first line is the answer a real user gets and the second is the answer the zone actually holds.

## Security Implications

**DNS is a universal dependency, so DNS failure looks like total failure.** When resolution breaks, users report that "the Internet is down" even though routing and connectivity are perfect. Conversely, controlling DNS answers means controlling where a victim connects, without touching routing or the network path. The layered diagnostic habit — confirm connectivity, then confirm resolution separately — resolves this class of confusion quickly.

**Cache poisoning targets the resolver.** If an attacker can get a forged answer accepted into a recursive resolver's cache, every client using that resolver is directed to the attacker's address until the TTL expires. Classic attacks exploited predictable query identifiers and source ports; source-port randomization and query-ID entropy made off-path poisoning much harder, and cryptographic validation addresses it properly.

**Zone transfers leak the map.** A zone transfer returns every record in a zone. If an authoritative server permits transfers to arbitrary clients, it hands over a complete inventory of hostnames — internal systems, development environments, infrastructure naming conventions. Transfers should be restricted to designated secondary servers.

```bash
dig @ns1.meridian.test meridian.test AXFR
```

Expected excerpt when correctly restricted:

```text
; Transfer failed.
```

That failure is the correct, secure result.

**Records are reconnaissance.** MX records name mail infrastructure, TXT records reveal which third-party services a domain uses, SRV records expose service locations and ports, and CNAMEs pointing at decommissioned cloud resources enable subdomain takeover. Record hygiene — removing entries for services no longer in use — is a genuine security control, not housekeeping.

**DNS logs are among the highest-value telemetry available.** Nearly every network action begins with a lookup, so resolver logs capture intent even when the subsequent traffic is encrypted. They reveal connections to newly registered domains, algorithmically generated names, and tunnelling patterns.

All enumeration described here must target only domains and servers within an authorized scope. DNS queries are logged by resolvers and authoritative operators, and zone-transfer attempts against systems you do not own are unauthorized access attempts.

## Summary

You should now be able to:

- Explain the delegation hierarchy right to left, the three resolver roles, and what a TTL controls.
- Use `dig` with `+trace` and `+norecurse` to distinguish a stale cache from a wrong record; plan a record change around TTL so it propagates predictably, and isolate a resolution failure from a connectivity failure.
- Explain why referral-based delegation is what makes DNS scale; describe cache poisoning and the entropy defenses that made off-path attacks impractical, and argue why zone-transfer restriction, record hygiene, and resolver logging are each security controls rather than operational chores.

---
> 🔼 Up: [[Core Network Services]]
