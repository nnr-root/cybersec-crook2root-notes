---
title: "HTTP Fundamentals"
aliases: ["HTTP", "HTTP Methods", "Status Codes", "HTTP Headers", "Cookies", "Statelessness"]
tags:
  - tree/networking
  - cyber/networking/appproto
  - type/concept
  - difficulty/easy
visual-verified: 2026-09-27
Domain:
  - "[[Web & Application Protocols]]"
Color: "#42D4F4"
verified: 2026-09-05
---

# 🌐 HTTP Fundamentals

> [!abstract] Note of [[Web & Application Protocols]]
> HTTP is a stateless request/response conversation in plain text, and almost everything confusing about the modern web — cookies, sessions, redirects, caching — is a workaround for that statelessness. This note builds the protocol from its message format upward, so a reader can read a raw exchange and know exactly what each line does.

## Parent Learning Order
HTTP Fundamentals -> HTTPS & the TLS Handshake -> Web Architecture & Proxies -> WebSockets & Real-Time Protocols -> REST & Modern API Transport -> Application Delivery & Load Balancing

## A Conversation of Requests and Responses

> *You log in once and stay logged in. What does the server remember about you between requests?*
>
> Hold your answer — the section below is the response.

**HTTP (HyperText Transfer Protocol)** is the application-layer protocol of the web. Its model is simple: a **client** sends a **request**, a **server** sends back a **response**, and the exchange is over. The client always speaks first, the server only ever answers, and neither remembers the other once the exchange completes.

That last property — **statelessness** — is the single most important fact about HTTP. Each request is independent and self-contained; the server, by default, has no memory that this client made a previous request. Everything that feels like memory on the web (being logged in, a shopping cart, a preference) is a deliberate mechanism built on top of a protocol that has none.

An HTTP message is text with a strict structure:

```text
<start line>
<header>: <value>
<header>: <value>
<blank line>
<optional body>
```

A request start line is a method, a path, and a version. A response start line is a version, a status code, and a reason phrase. The blank line separates headers from body and is mandatory — it is how a parser knows the headers have ended.

**Prerequisites:** TCP connections and client-server communication.

> [!tip] The analogy, and where it breaks
> Ordering at a counter where the server has complete amnesia between orders, so they hand you a numbered ticket to present next time. The analogy breaks because a physical ticket is awkward to copy, whereas a session cookie is just a short string — anyone who obtains it simply *is* you, with no further check. That is why the cookie flags restricting where and how it travels are the actual security control.

**The deliberate break:** the web plainly remembers who you are — you log in once and stay logged in — so HTTP must carry some notion of a session.

HTTP is **stateless**. Every request is independent and the server has no memory of the last one. Everything that feels like continuity is bolted on afterwards, almost always by a cookie the client re-sends on each request. That is not a historical curiosity: it is why stealing one cookie *is* stealing the session, why CSRF works at all, and why "log out everywhere" is difficult. The protocol offers no identity, so identity became a string the browser volunteers.

**How you'd spot the seam:** strip the `Cookie` header from a request and replay it. If the application forgets you entirely, that header was the whole session.

## A Request and Its Response

```bash
curl -v https://track.meridian.test/cart -H 'Cookie: session=abc123'
```

The request on the wire:

```text
GET /cart HTTP/1.1
Host: track.meridian.test
User-Agent: curl/8.4.0
Accept: */*
Cookie: session=abc123
```

The response:

```text
HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
Content-Length: 1274
Set-Cookie: session=abc123; HttpOnly; Secure; SameSite=Lax
Cache-Control: private, max-age=0

<!doctype html>...
```

![[http-message-anatomy.svg|The same request and response drawn byte for byte, with every line ending shown. The request: the start line GET /cart HTTP/1.1, then Host, User-Agent, Accept and Cookie, each ending in carriage return and line feed, then an empty line that ends the head at byte 110; a GET carries no body. The response: the status line HTTP/1.1 200 OK, then Content-Type, Content-Length 1274, Set-Cookie and Cache-Control, then the empty line that ends the head at byte 176, after which the parser reads exactly 1,274 bytes of body.]]
*The empty line is how a parser knows the head is over, and Content-Length is how it knows where the body stops. When two parsers disagree about either, you get request smuggling.*

Read every line as doing a job. `GET /cart` states the method and resource. **`Host:` is mandatory in HTTP/1.1** because one IP address serves many sites, and the Host header is how the server knows which one you want — a detail that becomes central to virtual hosting and to certain attacks. `Content-Type` tells the client how to interpret the body. `Content-Length` states the body size so the parser knows where the message ends. `Set-Cookie` is the server asking the client to remember something — the workaround for statelessness in action.

## Methods and What They Promise

The method declares the intent of the request, and two properties of methods matter for correctness and security.

| Method | Purpose | Safe? | Idempotent? |
| --- | --- | --- | --- |
| **GET** | Retrieve a resource | Yes | Yes |
| **HEAD** | Like GET, headers only | Yes | Yes |
| **POST** | Submit data, create | No | No |
| **PUT** | Replace a resource | No | Yes |
| **PATCH** | Partially modify | No | No |
| **DELETE** | Remove a resource | No | Yes |
| **OPTIONS** | Ask what is allowed | Yes | Yes |

**Safe** means the request should not change server state — a GET should never delete anything. **Idempotent** means repeating it has the same effect as doing it once — PUT to the same resource twice leaves it in one defined state, while two POSTs may create two records.

These are not pedantry. Caches, proxies, and browsers are permitted to retry idempotent requests automatically and to cache safe ones. An application that performs deletion on a GET violates the contract, and the consequence is real: a link prefetcher or a crawler following that GET will delete data without a human ever clicking. The method's promise is relied upon by infrastructure the developer never sees.

## Status Codes

The response status code is a three-digit number whose first digit is its class:

| Class | Meaning | Common examples |
| --- | --- | --- |
| **1xx** | Informational | 101 Switching Protocols (used by WebSockets) |
| **2xx** | Success | 200 OK, 201 Created, 204 No Content |
| **3xx** | Redirection | 301 Moved Permanently, 302 Found, 304 Not Modified |
| **4xx** | Client error | 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 429 Too Many Requests |
| **5xx** | Server error | 500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable |

The 4xx/5xx boundary is a genuine diagnostic split: **4xx means the client's request was wrong; 5xx means the server failed to handle a valid request.** A 502 or 504 specifically points at a proxy or gateway failing to reach a backend, which localizes a problem to the infrastructure between the client and the application. Reading status codes correctly is often the fastest triage in a web incident.

Two are routinely confused: **401 Unauthorized** actually means *unauthenticated* (you have not proven who you are), while **403 Forbidden** means *authenticated but not permitted* (you are known, and still not allowed). The names are historical and misleading; the distinction is real.

## Cookies: Memory Bolted On

Because HTTP is stateless, the server issues a **cookie** — a small value it asks the client to store and send back on subsequent requests. The cookie is how the server recognizes a returning client and links independent requests into a session.

```text
Set-Cookie: session=abc123; HttpOnly; Secure; SameSite=Lax; Max-Age=3600
```

The attributes are security controls, and each closes a specific hole:

- **`HttpOnly`** — the cookie is invisible to JavaScript, so a script injected into the page cannot read the session token. This blunts session theft via cross-site scripting.
- **`Secure`** — the cookie is only ever sent over HTTPS, so it never travels in cleartext where an on-path attacker could read it.
- **`SameSite`** — the cookie is withheld (or restricted) on cross-site requests, which is the primary defense against a malicious site triggering authenticated actions on yours.
- **`Max-Age` / `Expires`** — bounds the cookie's lifetime.

A session cookie without `HttpOnly` and `Secure` is a session waiting to be stolen. These flags are set by the server in one header, and their absence is a common, high-impact finding.

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Server
    B->>S: POST /login (credentials)
    S-->>B: 200 OK + Set-Cookie: session=abc123; HttpOnly; Secure
    Note over B: Stores cookie
    B->>S: GET /account + Cookie: session=abc123
    Note over S: Looks up session abc123 -> "this is Alice"
    S-->>B: 200 OK (Alice's account)
```

The diagram is the whole trick: the server has no memory, so it hands the browser a token and relies on the browser to present it each time, reconstructing "who this is" on every request from that token alone.

### Removing the token, and moving it

The Tell above is an experiment, not a metaphor. Send the same request twice, once with the cookie and once without:

```bash
curl -si https://track.meridian.test/account -H 'Cookie: session=abc123' | head -1
curl -si https://track.meridian.test/account                             | head -1
```

```text
HTTP/1.1 200 OK
HTTP/1.1 302 Found
```

Identical method, identical path, identical everything else — and the second one does not know who is asking. Nothing else about the first request identified the user: not the source address, not the TLS session, not the `User-Agent`. Remove that one header and the application has no idea a logged-in person exists.

The mirror experiment is the one with consequences. Take the same string to a different machine on a different network and send it there:

```bash
# from a host that has never authenticated to this application
curl -si https://track.meridian.test/account -H 'Cookie: session=abc123' | head -1
```

```text
HTTP/1.1 200 OK
```

`200 OK`, and the account is Alice's. The server did not fail a check; it performed exactly the check it has, which is "does this request carry a session token I issued". A cookie is a **bearer** token — whoever bears it is the user, and nothing in the protocol distinguishes the browser it was issued to from any other client presenting the same bytes.

That is the whole reason the flags above exist. `HttpOnly` and `Secure` do not make the token harder to *use*; nothing can. They narrow the set of places it can be *obtained* — out of reach of injected script, never on a cleartext wire — because once it is obtained, the two requests above are indistinguishable to the server.

## Security Implications

**HTTP is cleartext, which is why HTTPS is mandatory.** Every header and body, including cookies and submitted credentials, is readable and modifiable by anyone on the path. HTTP exists in this note to be understood; in production it must be wrapped in TLS, and an unencrypted login form is a credential leak by design.

**The Host header is trusted input.** Because the server uses `Host:` to route the request and often to build absolute URLs (password-reset links, redirects), an attacker who controls it can sometimes poison caches or redirect security-sensitive links to their own domain. The header is client-supplied and must be validated against an allowlist, not reflected blindly.

**Headers carry security policy.** Beyond cookies, response headers instruct the browser's own defenses: `Strict-Transport-Security` forces HTTPS, `Content-Security-Policy` constrains what scripts may run, `X-Content-Type-Options` stops content-type guessing. These turn the browser into an ally, and their absence leaves defenses off. They cost one header each.

**Method and status semantics are a contract infrastructure relies on.** Violating safe/idempotent semantics invites automated systems to cause harm, and misusing status codes breaks caching and monitoring. Correct semantics is a correctness and security property, not style.

**Verbose responses leak.** Detailed error bodies, `Server:` version banners, and stack traces in 5xx responses hand an attacker reconnaissance. Production responses should be terse.

All probing described here must target only web systems within an authorized scope. HTTP requests are logged, and testing applications you do not own requires explicit authorization under the relevant engagement.

## Summary

You should now be able to:

- Explain HTTP's request/response model and statelessness, and how cookies create the illusion of memory; read a raw request and response and name each part.
- Interpret methods by their safe/idempotent properties and status codes by class, distinguishing a client fault from a server or gateway fault; explain what each cookie flag defends against.
- Explain why the Host header is trusted client input and how it enables cache poisoning and redirect abuse; describe how response headers delegate policy to the browser, and why violating method semantics invites automated systems to cause harm.

---
> 🔼 Up: [[Web & Application Protocols]]
