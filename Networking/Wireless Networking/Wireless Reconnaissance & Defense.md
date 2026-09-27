---
title: "Wireless Reconnaissance & Defense"
aliases: ["Wardriving", "Wireless Site Survey", "WIDS", "Rogue AP Detection", "Wireless Defense"]
tags:
  - tree/networking
  - cyber/networking/wireless
  - type/technique
  - difficulty/medium
visual-verified: 2026-09-27
Domain:
  - "[[Wireless Networking]]"
thread-exempt:
  - "6a:11:04: the rogue AP's BSSID — the locally-administered bit in its first octet is the lesson, and 00:00:5E has that bit clear"
Color: "#42D4F4"
verified: 2026-09-05
---

# 🛰️ Wireless Reconnaissance & Defense

> [!abstract] Note of [[Wireless Networking]]
> This leaf closes the wireless branch by turning its attacks into a defensive program: knowing what your own airspace looks like, detecting the rogue APs and attacks the earlier leaves described, and hardening the network against them. The recurring truth is that a rogue transmitter must broadcast to function, which means the defender who listens can find it.

## Parent Learning Order
Wireless Fundamentals & 802.11 -> Wi-Fi Security & WPA -> Wireless Attacks & Rogue Infrastructure -> Cellular & Long-Range Wireless -> Bluetooth & Personal-Area Networks -> Wireless Reconnaissance & Defense

## You Cannot Defend Airspace You Have Not Mapped

> *Wired security starts from a cable map. What does wireless security start from?*
>
> Hold your answer — the section below is the response.

Wired security starts from a known topology — you have the cable map. Wireless security starts from ignorance: the airspace contains your APs, your clients, your neighbours' networks, and potentially an attacker's rogue infrastructure, all mixed together on shared channels. **The first act of wireless defense is reconnaissance of your own airspace** — discovering what is actually transmitting, so that "normal" is defined and anomalies stand out.

This is the same principle as sensor placement and blind-spot mapping in the security-architecture branch: you cannot detect what deviates from normal until you know what normal is, and for wireless, normal is a map of transmitters.

**Wardriving** is the technique, named for driving an area while scanning, and it is dual-use: an attacker maps target networks and their security, and a defender maps their own airspace to know what is there. The tools and the act are identical; only the authorization and the purpose differ.

```bash
sudo iw dev wlan0 scan | grep -E "^BSS|SSID|signal|freq|WPA|RSN|Privacy" | head -20
```

Expected excerpt:

```text
BSS 00:00:5e:00:53:c0
	freq: 2437
	signal: -45.00 dBm
	SSID: MERIDIAN-CORP
	RSN:	 * Pairwise ciphers: CCMP
BSS 6a:11:04:c3:9e:22
	freq: 2412
	signal: -78.00 dBm
	SSID: MERIDIAN-CORP     <-- same SSID, different BSSID
	Privacy: (no RSN/WPA)   <-- and open
```

That excerpt is a rogue-AP hunt in miniature, and the decisive line is the one most scans are run without. `MERIDIAN-CORP` appears twice, and the SSID being identical proves nothing at all — an SSID is a string anyone may type into any access point. The **BSSID** is what separates them: `00:00:5e:00:53:c0` is on the authorized inventory and `6a:11:04:c3:9e:22` is not, which settles the question before anyone examines a single security capability.

The open `Privacy` line and the weaker signal are corroboration, not evidence. Read them the right way round: a competent evil twin would advertise RSN and CCMP exactly like the real one, and a well-placed one would be stronger rather than weaker. Every field in this output can be forged except membership of a list you maintain yourself, which is why the authorized-AP inventory is the linchpin and the rest is decoration.

One detail in the rogue's address is worth reading, though, because it is free. Expand its first octet:

```text
0x6a = 0110 1010
              |+-- bit 0 = 0  unicast
              +--- bit 1 = 1  locally administered

0x00 = 0000 0000
              |+-- bit 0 = 0  unicast
              +--- bit 1 = 0  globally unique — assigned from a vendor OUI
```

Bit 1 of the first octet says whether the address was allocated to a manufacturer or made up locally. The real AP's is globally unique; the rogue's is locally administered, which is what a software access point on a randomised address looks like. It is a hint rather than a verdict — privacy-preserving clients set the same bit for entirely good reasons, and an attacker who cares will set a plausible vendor prefix instead — but it costs one glance and it narrows the candidate list.

![[bssid-admin-bit.svg|The two scan entries side by side, weighed as evidence. Both advertise MERIDIAN-CORP, which proves nothing. The inventory decides: 00:00:5e:00:53:c0 is on the authorized list and 6a:11:04:c3:9e:22 is not. The first octet is a free hint: 0x00 has bit 1 clear, vendor-assigned, while 0x6a has bit 1 set, locally administered. Open security and a weaker signal only corroborate.]]
*Rank the fields by what an impostor cannot copy: the inventory decides, the address bit narrows, the rest only agrees.*

> [!tip] The analogy, and where it breaks
> Surveying your own building's radio footprint the way you would survey where its lights are visible from — you cannot secure a boundary you have never measured. The analogy breaks in the defender's favour: an intruder's radio equipment must *transmit* to work, so unlike a silent trespasser it announces its own presence, and enough listening posts can even triangulate where it is standing.

## The Site Survey: Defining Normal

A **wireless site survey** systematically maps an organization's airspace: which APs exist, their SSIDs and hardware addresses, their channels, their coverage, and their signal reach. It produces the baseline against which anomalies are detected and answers defensive questions the earlier leaves raised:

- **Signal reach** — does usable signal extend into the parking lot or street? That is attack surface to reduce with power and placement.
- **Channel usage** — are APs on non-overlapping channels, or interfering?
- **Coverage gaps** — where is signal weak enough that users might connect to a rogue AP offering better signal?
- **The authorized-AP inventory** — the definitive list of hardware addresses that *should* be broadcasting your SSIDs, so anything else claiming them is rogue.

That last item is the linchpin of rogue detection. Once you have an authoritative list of your legitimate APs' hardware addresses, any AP broadcasting your SSID with a different address is, by definition, not yours.

## Detecting the Attacks

Each attack from the earlier leaves has a detectable signature, and a **WIDS (Wireless Intrusion Detection System)** watches for them continuously.

```mermaid
flowchart TB
    W["WIDS / continuous monitoring"] --> R{"What to watch for"}
    R --> A1["Unknown AP broadcasting our SSID -> rogue / evil twin"]
    R --> A2["Deauthentication flood -> disconnect attack"]
    R --> A3["Same SSID, unexpected hardware address -> impersonation"]
    R --> A4["Unusual signal from a new location -> possible rogue"]
    R --> A5["Client probing for many networks -> possible karma target"]
    A1 --> ALERT["Alert & locate by signal triangulation"]
    A2 --> ALERT
    A3 --> ALERT
    A4 --> ALERT
```

The defender's structural advantage is decisive: **a rogue AP or an active attack must transmit to function, and transmitting is detectable.** An evil twin has to broadcast the SSID to lure clients; a deauth attack has to send deauth frames; a karma AP has to answer probes. None can operate silently, so continuous monitoring of the airspace catches them — and signal strength from multiple sensors can even triangulate the rogue's physical location. Unlike many attacks, wireless attacks announce themselves by their nature.

Deauthentication floods are especially clear, and worth quantifying so "far exceeding normal" means something. Count them per second rather than reading them:

```bash
sudo tcpdump -i wlan0mon -nn 'wlan type mgt subtype deauth' \
  | awk '{print $1}' | cut -d. -f1 | uniq -c
```

```text
      2 15:06:19
      1 15:06:20
    218 15:06:21
    241 15:06:22
    237 15:06:23
      3 15:06:26
```

A healthy network emits deauthentication frames continuously and legitimately — clients leave, roam, and time out — so their presence is not the signal and a rule that alerts on one is a rule that alerts constantly. The rate is the signal. Two per second is a building going about its day; two hundred is one radio disconnecting everything it can reach, and the burst lasting three seconds and stopping is the shape of a tool being run rather than a fault occurring.

Note also what this costs the attacker: nothing, and it leaves the rest of the airspace untouched, which is why the deauth flood is usually a means rather than an end. Those three seconds are how an evil twin collects a reconnection, and how a WPA2 handshake is forced into the air for capture.

## Hardening the Wireless Network

Reconnaissance and detection feed a hardening program that applies the earlier leaves' lessons:

- **Use WPA3, or WPA2 with strong configuration** — the encryption is the foundation; deprecate WEP and WPA absolutely, and prefer WPA3-only over transition mode.
- **Enable Protected Management Frames** — this closes the unauthenticated-management-frame hole, defeating deauthentication attacks at their root rather than merely detecting them.
- **Use WPA-Enterprise with enforced server-certificate validation** — per-user credentials for revocation and attribution, and the client-side certificate check that defeats Enterprise evil twins.
- **Deploy a WIDS** — continuous detection of rogue APs and attacks, with alerting and ideally location.
- **Manage signal reach** — tune power and AP placement to contain usable signal within the intended area.
- **Maintain the authorized-AP inventory** — the baseline that makes rogue detection possible.
- **Segment wireless from sensitive systems** — treat wireless as an untrusted entry point, placing it behind the same segmentation and zero-trust controls as any other access, so that even a compromised wireless client reaches little.

That last point ties the wireless branch back to the security-architecture branch: wireless is just another access method, and it should be subject to the same identity verification, least privilege, and segmentation as everything else. A guest wireless network with a route into internal systems is the wireless version of a flat network.

**The deliberate break:** securing wireless reads as securing your access points — configure them properly, choose strong authentication, and the wireless problem has been addressed.

Your APs are the part you control and the smaller part of the exposure. The same airspace carries rogue infrastructure, neighbouring networks, and your own clients broadcasting the names of every network they remember, and none of that is visible from an access point's configuration page. The defender's real advantage sits in the part most organisations never use: **an attack has to transmit in order to work**, so continuous listening turns the openness of the medium from a pure liability into a detection channel that the attacker cannot opt out of.

**How you'd spot it:** ask whether anyone is listening at all — most organisations secure their access points and never monitor their airspace, so the honest test is whether you would know today if a second radio began advertising your SSID. Two APs claiming one network under different BSSIDs, unexpected signal characteristics and deauthentication floods are all detectable signatures, but only to something that is watching. A site survey that is never repeated stops being a baseline the moment the airspace changes.

## Security Implications

**Airspace awareness is the prerequisite for every wireless control.** Without a baseline of what should be transmitting, rogue detection is impossible and anomalies are invisible. The site survey and authorized-AP inventory are not one-time setup; airspace changes, so periodic re-survey is what keeps the baseline valid — exactly as blind-spot mapping is ongoing.

**Prevention beats detection where a root fix exists.** Protected Management Frames *prevent* deauthentication attacks; a WIDS only *detects* them. Where a protocol-level fix exists, deploying it is stronger than monitoring for the attack it prevents. Detection covers what prevention cannot — rogue APs, novel attacks — and the two layer, but the root fix comes first.

**The defender's listening advantage is real and should be used.** Because attacks must transmit, the defender who continuously monitors the airspace has a genuine structural edge. Many organizations do not use it — they secure their APs but never watch their airspace — leaving rogue APs and active attacks undetected. Continuous monitoring converts the physics of wireless from a pure liability into a detection opportunity.

**Wireless is an access method, not a separate security domain.** The strongest posture treats wireless connectivity as just another way onto the network, subject to the same authentication, segmentation, and monitoring as wired and remote access. Isolating wireless behind identity verification and least privilege means the uncontainable medium grants no more than any other untrusted entry point.

**The encryption backstop closes the branch.** Every wireless attack that achieves an on-path position — evil twin, IMSI catcher, Bluetooth MITM — is defeated at the content level by properly validated end-to-end encryption. Wireless defense reduces the likelihood and scope of interception; encryption removes its payoff. This is the domain's unifying thesis, and it holds from ARP spoofing on a wired segment to a rogue cell tower: secure the endpoints and the payload, because you cannot always secure the path.

All reconnaissance and monitoring described here must target only airspace and networks you own or are explicitly authorized to assess. Wardriving that captures others' networks, and any active testing, require authorization.

## Summary

You should now be able to:

- Explain why mapping your own airspace is the first act of wireless defense, and what wardriving and a site survey produce.
- Build an authorized-AP inventory, detect a rogue AP by SSID and hardware-address mismatch, and recognize a deauthentication attack by its management-frame signature.
- Explain the defender's listening advantage and why a rogue transmitter cannot hide; argue why Protected Management Frames (prevention) beats WIDS (detection) for deauthentication, why wireless should be treated as an access method under the same segmentation and zero-trust controls, and how the encryption backstop closes the wireless threat exactly as it does the rest of the domain.

---
> 🔼 Up: [[Wireless Networking]]
