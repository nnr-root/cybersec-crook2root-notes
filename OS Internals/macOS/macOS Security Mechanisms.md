---
title: "macOS Security Mechanisms"
aliases: ["Gatekeeper", "XProtect", "SIP", "TCC", "FileVault", "Notarization"]
tags:
  - tree/os
  - cyber/foundations/macos
  - cyber/defense
  - type/concept
  - difficulty/medium
Domain:
  - "[[macOS]]"
Color: "#FFA500"
visual-verified: 2026-09-28
verified: 2026-09-05
---

# 🍎 macOS Security Mechanisms

> [!abstract] Note of [[macOS]]
> macOS security is a chain of independent controls rather than one shield. This masterclass explains where Gatekeeper, notarization, XProtect, AMFI, Hardened Runtime, SIP, TCC, Seatbelt, FileVault, Endpoint Security, and Apple Silicon hardware trust act—and how to validate each layer without weakening it.

## Parent Learning Order
macOS Darwin & XNU Kernel -> macOS CLI & Unix Backend -> macOS APFS & File System -> macOS Processes & Daemons -> macOS Identity, Keychain & Credentials -> macOS Networking Internals -> macOS Security Mechanisms -> macOS Binaries & Runtime Loading -> macOS Observability, Incident Response & Forensics

## Layered Trust From Download to Data

> *You `curl` a signed, notarised app onto a Mac and run it. What did Gatekeeper check?*
>
> Hold your answer — the section below is the response.

### Vocabulary & First Mental Model

**Provenance** describes where an artifact came from. **Identity** describes who signed or is running it. **Integrity** asks whether protected bytes changed. **Authorization** decides whether a particular actor may perform an operation. **Containment** limits what already-running code can reach. **Confidentiality** keeps data unreadable to unauthorized actors. **Attestation** is evidence about software or device state supplied to another decision-maker. A **policy decision point** evaluates evidence; an **enforcement point** allows, denies, prompts, or constrains the operation.

Use a layered mental model: secure boot establishes the operating system, quarantine and Gatekeeper assess acquired software, AMFI and code signing police executable code, Hardened Runtime limits mutation, Seatbelt limits application reach, TCC guards privacy classes, SIP and the Signed System Volume protect platform integrity, FileVault protects powered-off storage, and XProtect or security products inspect activity. The same action can pass one layer and fail another because each control answers a different question.

Security questions become clearer when mapped to execution stages. Quarantine records provenance. Gatekeeper evaluates first launch of quarantined content. Notarization provides Apple-issued evidence that submitted software passed automated checks at a point in time. Code signing identifies sealed code and entitlements. **AMFI** (Apple Mobile File Integrity) enforces code-signing policy. Hardened Runtime constrains dynamic modification. Seatbelt limits sandboxed operations. **TCC** controls access to privacy-sensitive resources. SIP protects platform files and processes even from root. FileVault protects offline data. XProtect and its remediation components detect known threats. Endpoint Security exposes security events to approved products.

```mermaid
sequenceDiagram
    participant B as Browser or Mail Client
    participant F as Downloaded File
    participant GK as Gatekeeper and syspolicyd
    participant AMFI as AMFI and Code Signing
    participant HR as Hardened Runtime
    participant SB as Seatbelt Sandbox
    participant TCC as TCC and tccd
    participant OS as Protected Resource
    B->>F: Write file plus quarantine metadata
    F->>GK: First launch assessment
    GK->>GK: Check signature, notarization, policy, revocation
    alt Assessment denied
        GK-->>F: Block and present user decision
    else Assessment accepted
        GK->>AMFI: Map executable pages
        AMFI->>AMFI: Validate signature and entitlements
        AMFI->>HR: Apply runtime and library policy
        HR->>SB: Start with sandbox profile if applicable
        SB->>TCC: Request camera, files, screen, or other protected data
        TCC->>TCC: Match responsible code identity and policy
        TCC-->>OS: Allow, deny, or prompt
    end
```

No single layer guarantees benign behavior. A validly signed and notarized application can later become vulnerable or malicious. An unsigned local development binary may be legitimate but carry more risk. A TCC grant authorizes a category of access; it does not validate what the application does with the data.

> [!tip] The analogy, and where it breaks
> Layered checks on a new arrival: a reference check before entry, an identity check at the door, a supervisor watching behaviour inside, and locked rooms even staff cannot enter. The analogy breaks because one of those locks binds the *owner* too — System Integrity Protection restricts even the administrator, which no ordinary building would impose on its landlord.

**The deliberate break:** "macOS checks apps before they run, so a signed app has been vetted." Signing and notarisation prove **provenance**, not safety — they establish who shipped the code and that it has not been altered since, which is a different claim from whether it is benign.

And the check is conditional. Gatekeeper evaluates a file because it carries the `com.apple.quarantine` attribute, which the *downloading application* attaches. A file that arrives by a route that does not set it — a `curl` in a terminal, an archive extracted by a tool that drops attributes, a mounted share — is not quarantined, and Gatekeeper never looks at it. The gate is real; it just is not on every door.

**How you'd spot it:** `xattr -p com.apple.quarantine <file>` tells you whether the file will be evaluated at all. No attribute, no Gatekeeper.

## Mechanisms & Validation

### Quarantine, Gatekeeper & Notarization

Applications that download files through quarantine-aware APIs attach `com.apple.quarantine`. LaunchServices and Gatekeeper use this provenance during first execution:

```bash
xattr -p com.apple.quarantine ~/Downloads/Example.dmg
```

```text
0083;6a6c8de2;Safari;5A7D1C2E-9B40-4E51-A3C6-2F8D7E91B044
```

The value is four semicolon-separated fields. `0083` is a hexadecimal flag word that LaunchServices and Gatekeeper update as the file is assessed and approved, so compare it against a known download rather than decoding bits from memory. `6a6c8de2` is the download time in hexadecimal Unix seconds: `0x6a6c8de2` is 1785499106, 2026-07-31 11:58:26 UTC. `Safari` is the agent that wrote the attribute. The UUID is the event's key in the per-user LaunchServices quarantine database, which holds what the attribute has no room for — the source URL among it:

```bash
sqlite3 ~/Library/Preferences/com.apple.LaunchServices.QuarantineEventsV2 \
  "SELECT LSQuarantineEventIdentifier, LSQuarantineTimeStamp, LSQuarantineAgentName, LSQuarantineDataURLString
   FROM LSQuarantineEvent WHERE LSQuarantineEventIdentifier = '5A7D1C2E-9B40-4E51-A3C6-2F8D7E91B044';"
```

```text
5A7D1C2E-9B40-4E51-A3C6-2F8D7E91B044|807191906.41874|Safari|https://downloads.example.invalid/Example.dmg
```

The database stores the same instant in **Cocoa seconds**, counted from 2001-01-01 rather than 1970: 807191906 + 978307200 = 1785499106, the attribute's timestamp exactly. Two artifacts, two epochs, one event. The pairing also shows what survives a copy: the attribute travels with the file to another Mac, while the database row stays on the machine that performed the download.

![[quarantine-xattr-fields.svg|The com.apple.quarantine value 0083;6a6c8de2;Safari;5A7D1C2E-9B40-4E51-A3C6-2F8D7E91B044 split into its four fields. 0083 is a hexadecimal flag word updated as Gatekeeper assesses the file. 6a6c8de2 is hexadecimal Unix seconds, 1785499106, 2026-07-31 11:58:26 UTC. Safari is the agent that wrote it. The UUID leads down to the matching row of the LaunchServices QuarantineEventsV2 database, which holds the same identifier, the timestamp 807191906.41874 in Cocoa seconds since 2001, the agent Safari, and the download URL. Adding 978307200 to the Cocoa value gives the attribute's Unix timestamp exactly.]]
*The attribute is the file's half of the provenance record and the database is the machine's half; the UUID joins them, and the two timestamps agree only once each is converted from its own epoch.*

```bash
mdls -name kMDItemWhereFroms -name kMDItemDownloadedDate ~/Downloads/Example.dmg
spctl --assess --type open --context context:primary-signature -vv ~/Downloads/Example.dmg
spctl --assess --type execute -vv /Applications/Example.app
stapler validate /Applications/Example.app
```

Expected assessment styles:

```text
/Applications/Example.app: accepted
source=Notarized Developer ID
origin=Developer ID Application: Example Corp (TEAMID1234)
```

`spctl` acceptance is one observation, not blanket trust. Record signature chain, team identifier, notarization status, quarantine provenance, hash, version, and distribution source. Do not clear quarantine during validation; that destroys useful context and changes policy behavior.

### Code Signing, AMFI & Hardened Runtime

Mach-O code signatures cover executable pages and selected bundle resources. The designated requirement expresses code identity. Entitlements are signed claims consumed by system services. AMFI validates code before execution and constrains dynamic code. Hardened Runtime opts software into stronger protections such as library validation, debugger restrictions, and limits on unsigned executable memory, with narrowly scoped entitlements for legitimate exceptions.

```bash
codesign --verify --deep --strict --verbose=4 /Applications/Safari.app
codesign -dv --verbose=4 /Applications/Safari.app 2>&1
codesign -d --entitlements :- /Applications/Safari.app 2>/dev/null
csreq -r- -t < <(codesign -d -r- /Applications/Safari.app 2>&1 | sed 's/^designated => //')
```

Expected details include:

```text
Identifier=com.apple.Safari
Format=app bundle with Mach-O universal (x86_64 arm64e)
CodeDirectory v=20500 size=... flags=0x12000(library-validation,runtime)
TeamIdentifier=not set
Runtime Version=...
```

Apple platform binaries use Apple trust semantics and may not show a third-party TeamIdentifier. Dangerous entitlements—debugging, unsigned executable memory, disabled library validation, broad device access—require context rather than automatic condemnation.

### SIP & Authenticated Root

SIP restricts writes to protected filesystem locations, attachment to protected processes, loading of untrusted kernel code, and selected system modifications even for UID 0. Authenticated root extends integrity to the sealed System volume. Both are configured from Recovery, which creates a meaningful administrative boundary.

```bash
csrutil status
csrutil authenticated-root status
ls -ldO /System /usr /usr/local
```

Expected secure state:

```text
System Integrity Protection status: enabled.
Authenticated Root status: enabled.
drwxr-xr-x  restricted ... /System
```

Do not disable these controls for routine troubleshooting. If a vendor demands reduced security, record the exact business requirement, scope, compensating controls, and rollback plan.

### TCC

Transparency, Consent & Control governs privacy-sensitive services such as camera, microphone, contacts, calendars, screen capture, accessibility, automation, developer tools, and protected file locations. `tccd` evaluates the responsible code identity, service, user, MDM policy, and prior decision. User and system TCC databases record decisions, but direct modification is unsupported and protected.

```bash
# Read only within authorized forensic scope; access may require Full Disk Access.
sqlite3 "$HOME/Library/Application Support/com.apple.TCC/TCC.db" \
  'SELECT service,client,auth_value,auth_reason,last_modified FROM access ORDER BY last_modified DESC LIMIT 20;'
log show --last 30m --predicate 'subsystem == "com.apple.TCC"' --style compact
```

```text
kTCCServiceMicrophone|com.example.meetings|2|2|1785497611
kTCCServiceSystemPolicyDownloadsFolder|com.example.app|2|2|1785410022
kTCCServiceCamera|com.example.app|0|3|1785302200
```

`auth_value` 2 is allowed and 0 denied. `auth_reason` 2 means the user answered a consent prompt; 3 means the user changed the setting in System Settings. `last_modified` is Unix seconds — 1785497611 is 2026-07-31 11:33:31 UTC — unlike the Cocoa seconds of the quarantine database above, so the two cannot be compared until both are converted. Schema changes across OS versions, so queries must be validated against a forensic copy. MDM Privacy Preferences Policy Control profiles can pre-authorize or deny selected enterprise software. A grant to Accessibility or Full Disk Access deserves stronger review because it can expose broad interaction or data surfaces.

### Seatbelt, App Sandbox & Profiles

Seatbelt is the sandbox enforcement technology. Sandboxed applications carry `com.apple.security.app-sandbox` and related entitlements. Container directories isolate application data; extension and temporary entitlements mediate specific resources. A sandbox rule is independent of Unix permissions and TCC. Access succeeds only when every applicable control allows it.

```bash
codesign -d --entitlements :- /Applications/App.app 2>/dev/null
ps -axo pid,user,command | grep -i sandbox
sandbox-exec -p '(version 1)(deny default)(allow process*)' /usr/bin/true
```

`sandbox-exec` is deprecated as an application design interface but remains useful for understanding policy in an isolated test environment. Never infer an active profile solely from a bundle location; inspect signed entitlements and runtime behavior.

### XProtect & Endpoint Security

XProtect applies Apple-managed detection rules and remediation. Security content updates independently from major OS releases. Endpoint Security clients receive structured AUTH and NOTIFY events for process and filesystem activity, subject to entitlement and user approval. AUTH events can permit or deny before completion; NOTIFY events report completed actions. Muting and caching improve performance but can create visibility tradeoffs.

```bash
system_profiler SPInstallHistoryDataType | grep -A3 -E 'XProtect|Gatekeeper'
systemextensionsctl list
log show --last 24h --predicate 'process CONTAINS[c] "XProtect"' --style compact
```

Endpoint Security is not itself an antivirus. It is a controlled telemetry and enforcement API used by security products. Product quality depends on event selection, policy, cache behavior, health monitoring, and protected data pipeline.

## FileVault, Secure Enclave & Control Composition

FileVault protects the APFS Data volume at rest. On Apple Silicon, key release integrates with Secure Enclave and boot policy. Recovery mechanisms must be escrowed and governed; a lost recovery key can become an availability incident, while an exposed institutional key undermines confidentiality.

```bash
fdesetup status
profiles status -type enrollment
system_profiler SPHardwareDataType | egrep 'Chip|Activation Lock|Hardware UUID'
```

Controls compose as an intersection. For an application to read a protected file, it may need valid code, successful Gatekeeper assessment, allowed runtime behavior, sandbox permission, Unix permission, and a TCC grant. For a kernel modification, code-signing, SIP, boot policy, and hardware trust all matter. Modeling the failed layer prevents counterproductive “fixes” such as granting Full Disk Access when the actual problem is a sandbox entitlement.

| Objective | Primary gates | Evidence |
| --- | --- | --- |
| launch downloaded app | quarantine, Gatekeeper, notarization, signing | xattrs, `spctl`, policy logs |
| load library into app | AMFI, Hardened Runtime, library validation | signature flags, entitlements, crash logs |
| read protected user data | sandbox, Unix ACL, TCC | entitlements, TCC decisions, access events |
| alter platform files | SIP, SSV, authenticated root | `csrutil`, mount flags, seal state |
| protect powered-off data | FileVault, Secure Enclave, recovery policy | `fdesetup`, escrow records, boot policy |

## Cybersecurity Implications

- Valid signing and notarization establish identity and distribution checks, not permanent innocence.
- Root does not bypass SIP, authenticated root, Hardened Runtime, or every TCC decision.
- TCC, Seatbelt, Unix permissions, and code-signing policy are separate gates that must be diagnosed separately.
- Quarantine and policy logs are evidence; removing metadata before collection damages the investigation.
- Hardware-backed boot and storage protections raise attacker cost but depend on secure recovery and fleet configuration.

## Summary

You should now be able to:

- Name each security layer and the stage where it acts.
- Validate signing, notarization, quarantine, SIP, TCC, FileVault, and extension state with native commands and interpret expected output.
- Model a complete access decision across provenance, code identity, runtime, sandbox, privacy, filesystem, boot, and hardware controls—then identify the minimum safe remediation without disabling unrelated protections.

---
> 🔼 Up: [[macOS]]
