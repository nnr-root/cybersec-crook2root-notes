---
title: "macOS APFS & File System"
aliases: ["APFS", "macOS File System", "plist", "App Bundles", "Library hierarchy"]
tags:
  - tree/os
  - cyber/foundations/macos
  - type/concept
  - difficulty/medium
Domain:
  - "[[macOS]]"
Color: "#FFA500"
visual-verified: 2026-09-28
verified: 2026-09-05
---

# 🍎 macOS APFS & File System

> [!abstract] Note of [[macOS]]
> APFS is a copy-on-write, snapshot-aware, encryption-capable filesystem whose volume groups make modern macOS appear simpler than it is. This masterclass connects containers, volumes, clones, snapshots, firmlinks, metadata, FileVault, and the Signed System Volume to administration, security engineering, and forensic reconstruction.

## Parent Learning Order
macOS Darwin & XNU Kernel -> macOS CLI & Unix Backend -> macOS APFS & File System -> macOS Processes & Daemons -> macOS Identity, Keychain & Credentials -> macOS Networking Internals -> macOS Security Mechanisms -> macOS Binaries & Runtime Loading -> macOS Observability, Incident Response & Forensics

## From Physical Store to Namespace

> *Two APFS volumes on one 500 GB disk each report 258.8 GB free. Between them that is more free space than the disk holds. Is one of them lying?*
>
> Hold your answer — the section below is the response.

### Vocabulary & First Mental Model

A **disk** is the storage device presented to the operating system. A **partition map** divides its address space into regions. An APFS **container** is a storage pool built on one or more physical stores; an APFS **volume** is a mountable filesystem that shares the container's free space. A **mount point** attaches a volume to the pathname tree. A file's **metadata** describes it—name, owner, permissions, timestamps, attributes, and allocation—while its **extents** identify storage ranges containing data. A **clone** shares extents through copy-on-write; a **snapshot** preserves a volume's earlier logical state.

Think in layers: hardware stores blocks, GPT identifies a physical store, an APFS container allocates shared capacity, volumes organize files, and the VFS presents those volumes as one pathname hierarchy. Finder normally hides these layers. `diskutil`, `mount`, `stat`, and snapshot tools reveal them, which is why an investigator must never equate “the path I see” with “one ordinary file on one ordinary partition.”

A physical SSD is exposed as a disk, partitioned with GPT, and typically contains an **APFS container**. The container is a shared storage pool. Multiple APFS **volumes** draw space from that pool dynamically rather than receiving fixed partitions. A normal system may contain System, Data, Preboot, Recovery, and VM volumes. The visible root filesystem is synthesized from more than one volume.

```mermaid
flowchart TB
    SSD["Physical SSD / disk0"] --> GPT["GUID partition map"]
    GPT --> STORE["APFS physical store / disk0s2"]
    STORE --> CONT["APFS container / disk3"]
    CONT --> SYS["System volume: sealed, read-only"]
    CONT --> DATA["Data volume: mutable user and app data"]
    CONT --> PRE["Preboot volume"]
    CONT --> REC["Recovery volume"]
    CONT --> VM["VM volume: swap and sleep data"]
    SYS <-->|"volume group + firmlinks"| DATA
    SYS --> ROOT["Unified namespace mounted at /"]
    DATA --> ROOT
```

Inspect the layers without changing them:

```bash
diskutil list disk3
diskutil apfs list
diskutil info / | grep -E 'Volume Name|Container Free Space'
diskutil info /System/Volumes/Data | grep -E 'Volume Name|Container Free Space'
```

The output identifies a synthesized container, its volumes, and the pool they share:

```text
/dev/disk3 (synthesized):
   #:                       TYPE NAME                    SIZE       IDENTIFIER
   0:      APFS Container Scheme -                      +494.4 GB   disk3
                                 Physical Store disk0s2
   1:                APFS Volume Macintosh HD            15.4 GB    disk3s1
   2:              APFS Snapshot com.apple.os.update-... 15.4 GB    disk3s1s1
   3:                APFS Volume Preboot                 6.2 GB     disk3s2
   4:                APFS Volume Recovery                1.0 GB     disk3s3
   5:                APFS Volume Macintosh HD - Data     210.8 GB   disk3s5
   6:                APFS Volume VM                      2.1 GB     disk3s6

+-- Container disk3 7A1F...
    APFS Container Reference:     disk3
    Size (Capacity Ceiling):      494384795648 B (494.4 GB)
    Capacity In Use By Volumes:   235553148928 B (235.6 GB) (47.6% used)
    Capacity Not Allocated:       258831646720 B (258.8 GB) (52.4% free)
    |
    +-> Volume disk3s1 5E2C...
    |   APFS Volume Disk (Role):   disk3s1 (System)
    +-> Volume disk3s5 8D4B...
        APFS Volume Disk (Role):   disk3s5 (Data)

   Volume Name:               Macintosh HD
   Container Free Space:      258.8 GB (258831646720 Bytes) (exactly 505530560 512-Byte-Units)
   Volume Name:               Macintosh HD - Data
   Container Free Space:      258.8 GB (258831646720 Bytes) (exactly 505530560 512-Byte-Units)
```

Read it as one pool. The five volumes consume 235.6 GB between them (their rounded rows sum to 235.5 GB); the snapshot row repeats the System volume's 15.4 GB because the booted system *is* that sealed snapshot, not a second copy of it. Everything else — 258.8 GB — is **Capacity Not Allocated**, and that single figure is what every volume reports as its free space. Neither volume is lying: the same 258.8 GB is offered to all five, so adding two volumes' free space counts it twice, and whichever volume writes first consumes it for all of them.

![[apfs-shared-pool.svg|The 494.4 GB APFS container drawn as one bar to scale. On the left, the System volume takes 15.4 GB; Preboot, Recovery and VM together take 9.3 GB; the Data volume takes 210.8 GB. The remaining 258.8 GB on the right is unallocated. Above the bar, both Macintosh HD and Macintosh HD - Data report 258.8 GB free, and both of their free-space brackets point at the same unallocated segment: the free space exists once and is shared by every volume in the container.]]
*APFS volumes do not own free space; they draw from the container's one unallocated pool, which is why every volume reports the same figure.*

APFS uses **copy-on-write (CoW)** metadata. Instead of overwriting an active metadata block, APFS writes a new version and atomically advances references. A transaction checkpoint represents a consistent filesystem state. This design reduces corruption risk during sudden power loss, though it is not a substitute for backup.

Files are represented by object identifiers and metadata records in B-trees. Relevant metadata includes names, object IDs, timestamps, logical size, physical allocation, extended attributes, clone relationships, and encryption state. APFS commonly uses nanosecond timestamps, but applications may rewrite or omit metadata, and user-space timestamp displays depend on locale and timezone.

> [!tip] The analogy, and where it breaks
> A shared warehouse where several departments draw from one pool of space rather than each owning a fixed room, and where a 'copy' is initially just a second label on the same crate. The analogy breaks at snapshots: the warehouse can preserve a complete picture of a past moment at almost no cost, which is why deleted data may persist and why forensic recovery differs sharply from older filesystems.

## Clones, Snapshots, Encryption & Firmlinks

### Clones & Sparse Allocation

An APFS clone initially shares physical extents with its source. Modified blocks diverge through CoW, so a large file can be duplicated instantly with little immediate space cost. Logical sizes therefore do not equal unique physical consumption.

```bash
mkdir -p ~/apfs-clones
mkfile 100m ~/apfs-clones/original.bin
cp -c ~/apfs-clones/original.bin ~/apfs-clones/clone.bin
ls -lh ~/apfs-clones
du -sh ~/apfs-clones
```

Expected behavior:

```text
-rw-r--r--  1 analyst staff 100M ... clone.bin
-rw-r--r--  1 analyst staff 100M ... original.bin
200M    /Users/analyst/apfs-clones
```

Both files report 100 MB logically, and `du` reports 200M — yet the container lost only about 100 MB. `du` sums each file's allocated blocks, and each clone honestly reports the blocks it references; nothing in that per-file view says the two sets of blocks are the same physical extents. The accurate measure is container-level: compare **Capacity Not Allocated** in `diskutil apfs list` before and after the `cp -c`. Editing `clone.bin` then allocates only the changed blocks.

### Snapshots

A snapshot preserves a point-in-time view of a volume's metadata and referenced blocks. Time Machine uses APFS snapshots; macOS updates use system snapshots; administrators may create controlled snapshots through supported workflows. A snapshot is not an independent offline backup because it remains on the same physical storage.

```bash
tmutil listlocalsnapshots /
diskutil apfs listSnapshots /
```

Output resembles:

```text
Snapshots for volume group containing disk /:
com.apple.TimeMachine.2026-07-31-104501.local
Name:        com.apple.os.update-7E3D...
XID:         9821441
Purgeable:   No
```

Forensics can compare current state with an earlier snapshot to recover configuration or persistence evidence that was later removed. Preservation must account for snapshot purging under storage pressure. Record snapshot UUID/name, transaction identifier, volume UUID, and acquisition time before analysis.

### Native Encryption & FileVault

APFS supports per-volume and per-file cryptographic key hierarchy. FileVault protects the Data volume using keys released after authorized preboot authentication; on Apple Silicon, hardware-backed key handling and Secure Enclave policy strengthen the chain. Encryption protects powered-off storage, not data already unlocked for a logged-in user or process with access.

```bash
fdesetup status
diskutil apfs listCryptoUsers /
```

Do not print or store personal recovery keys during routine audit. A safe output is:

```text
FileVault is On.
FileVault master keychain appears to be installed: No
```

### Signed System Volume & Firmlinks

The System volume is read-only and cryptographically sealed. Its root hash authenticates a tree of filesystem content, and the boot chain verifies the expected seal. The paired Data volume contains mutable state. **Firmlinks** join selected Data locations into the System namespace, producing a single apparent root. They are not ordinary symbolic links; they operate at the filesystem namespace level.

```bash
mount | egrep 'Macintosh HD|/System/Volumes/Data'
ls -lO /
csrutil authenticated-root status
```

This architecture means `/System` and most of `/usr` are poor persistence targets. Writable surfaces such as `/Library`, `/Applications`, `/Users`, and `/usr/local` deserve more attention. A root account cannot silently replace a sealed system binary while authenticated root remains enforced.

## Hierarchy, Bundles, Metadata & DFIR

### Security-Relevant Paths

| Path | Purpose | Investigation value |
| --- | --- | --- |
| `/System/Library` | Apple platform content on sealed volume | establish trusted baseline |
| `/Library` | machine-wide settings, extensions, agents, daemons | persistence, security tooling, logs |
| `~/Library` | per-user preferences, containers, caches, agents | user-scoped execution and application evidence |
| `/Applications` | system-wide app bundles | provenance, signatures, update state |
| `~/Applications` | per-user applications | unsigned or user-installed software |
| `/private/var/db` | system databases and durable state | TCC, configuration, security state |
| `/private/var/log` | selected traditional logs and audit data | event reconstruction |
| `/System/Volumes/Preboot` | boot support files per system volume | boot configuration and FileVault context |

An application bundle is a directory with a conventional structure:

```text
Example.app/
└── Contents/
    ├── Info.plist
    ├── MacOS/Example
    ├── Frameworks/
    ├── PlugIns/
    ├── Resources/
    ├── XPCServices/
    └── _CodeSignature/CodeResources
```

Inspect rather than execute unknown bundles:

```bash
target='/Applications/TextEdit.app'
plutil -p "$target/Contents/Info.plist" | sed -n '1,40p'
find "$target/Contents" -maxdepth 2 -type f -print | sed -n '1,40p'
codesign --verify --deep --strict --verbose=2 "$target"
codesign -d --entitlements :- "$target" 2>/dev/null
spctl --assess --type execute -vv "$target"
```

Extended attributes can record quarantine provenance, Finder metadata, and application-specific information:

```bash
ls -leO@ ~/Downloads/example.dmg
xattr -l ~/Downloads/example.dmg
mdls ~/Downloads/example.dmg | sed -n '1,40p'
```

Expected quarantine evidence resembles:

```text
com.apple.quarantine: 0083;6a6c8de2;Safari;5A7D1C2E-9B40-4E51-A3C6-2F8D7E91B044
kMDItemWhereFroms = (
    "https://downloads.example.invalid/example.dmg"
)
```

Treat metadata as evidence requiring corroboration, not unquestionable truth. A privileged process can alter many timestamps and attributes. Correlate filesystem metadata with Unified Logs, FSEvents, quarantine databases, browser history, code signatures, and snapshots.

### Property Lists

Property lists can be XML, binary, or JSON-compatible representations. `plutil` validates structure and converts formats; `defaults` interacts with preference domains. Launch jobs, application preferences, helper configuration, and managed profiles frequently use plist data.

```bash
plutil -lint ~/Library/Preferences/com.apple.finder.plist
plutil -p ~/Library/Preferences/com.apple.finder.plist
plutil -convert xml1 -o - ~/Library/Preferences/com.apple.finder.plist | sed -n '1,40p'
```

Never infer execution merely because a plist exists. Verify whether its label is loaded, whether the referenced executable exists, its signature, ownership, timestamps, quarantine origin, and process evidence.

### Space Accounting, TRIM & Recovery Limits

APFS reports several different notions of space: a file's logical length, blocks allocated to that file, unique physical blocks after clone sharing, purgeable container space, and capacity shared among volumes. Sparse files, compression, clones, snapshots, and delayed deletion make a single `du` or `df` value incomplete. Investigations should preserve both file-level and container-level accounting.

```bash
stat -f 'logical=%z bytes blocks=%b block_size=%k' ~/apfs-clones/original.bin
du -A -h ~/apfs-clones/original.bin
diskutil apfs list | grep -E 'Capacity|Purgeable|Free Space'
```

SSD **TRIM** tells storage that deleted blocks are no longer needed. Copy-on-write, snapshots, encryption, and TRIM mean classic undelete expectations from older filesystems are unreliable. A deleted file may remain referenced by a snapshot, may have clone-shared extents, or may become cryptographically and physically unrecoverable. Do not promise recovery from filename deletion alone. Preserve the powered state, snapshot inventory, encryption context, and source device before deciding on acquisition strategy.

APFS also supports quotas and reserve sizes per volume. A reserve guarantees minimum space; a quota limits maximum growth. These settings can explain application failures even when the container appears to have free capacity:

```bash
diskutil apfs listVolumeGroups
diskutil info /System/Volumes/Data | egrep 'Volume Free|Allocation Block|File System Personality'
```

## Troubleshooting Workflow

When an APFS symptom is ambiguous, identify the physical store, container, volume role, mount point, encryption state, and snapshot state before changing anything. Compare `diskutil apfs list`, `mount`, `df -h`, `tmutil listlocalsnapshots /`, and a read-only `fsck_apfs -n` result from an appropriate recovery context. A path that appears missing may be hidden behind a firmlink, another Data/System volume relationship, or an unmounted encrypted volume rather than deleted. Preserve timestamps and snapshot identifiers before repair, and never run destructive filesystem repair against the only evidence copy.

**The deliberate break:** a snapshot reads as a backup — a copy of the volume you could restore from if something went wrong.

APFS snapshots are **copy-on-write references inside the same container**. They share that container's free space and its fate, so they protect against deletion, modification and a bad upgrade, and not at all against the loss of the device, the corruption of the container, or an attacker with the authority to delete them. Treating a snapshot as a backup is how an estate discovers it had no off-device copy at the moment it needed one.

**How you'd spot it:** check where the snapshot physically lives: same container means rollback mechanism, separate device means backup, and only one of the two survives the disk. In an investigation the same property is an opportunity rather than a warning — enumerate snapshots before anything writes to the volume, because one taken before the incident may hold pre-incident state that nothing else on the machine still has.

## Cybersecurity Implications

- CoW clones and snapshots complicate secure deletion and storage accounting.
- FileVault protects data at rest but not an unlocked session.
- The Signed System Volume shifts persistence hunting toward mutable Data-volume paths.
- Firmlinks explain why apparent root paths may physically reside on another volume.
- APFS snapshots can preserve deleted evidence, but retention is not guaranteed.
- Bundle structure, signatures, entitlements, quarantine, and plist configuration must be interpreted together.

## Summary

You should now be able to:

- Distinguish disks, containers, volumes, volume groups, files, and snapshots.
- Inspect APFS layout, clone behavior, FileVault, firmlinks, bundles, plists, and metadata without changing evidence.
- Reconstruct how a file reached the host, where its blocks and metadata live, whether the boot chain trusts it, how snapshots preserve it, and which independent artifacts corroborate the timeline.

---
> 🔼 Up: [[macOS]]
