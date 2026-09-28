---
title: "Hexadecimal & Binary"
aliases: ["Hexadecimal", "Hex", "Binary", "Hex and Binary"]
tags:
  - tree/crypto
  - cyber/crypto/encoding
  - type/technique
  - difficulty/easy
Domain:
  - "[[Encoding & Obfuscation]]"
Color: "#FFE119"
visual-verified: 2026-09-28
verified: 2026-09-05
---

# 🔢 Hexadecimal & Binary

> [!abstract] Note of [[Encoding & Obfuscation]]
> Under every abstraction, data is bits. Hexadecimal is the human-readable shorthand for those bits — two hex digits per byte — and it is the notation security work is conducted in: hash digests, memory dumps, packet captures, file signatures and shellcode are all read as hex. This note builds the fluency to move between text, bytes and hex at sight, and to read a raw dump byte by byte.

## Parent Learning Order
Hexadecimal & Binary -> Base64 and the Base Family -> XOR and Classical Ciphers

## Everything Is Bits, Hex Is How We Read Them

> *Why does every hex dump you have ever seen group its digits in pairs?*
>
> Hold your answer — the section below is the response.

A computer stores everything as bits. Eight bits make a **byte**, which holds a value from 0 to 255. Writing a byte as eight ones and zeros is accurate but unreadable, and writing it as a decimal number (0–255) hides the bit structure. **Hexadecimal** — base 16 — is the compromise everyone settled on, because it maps to bits with no arithmetic: each hex digit is exactly four bits, so **two hex digits are exactly one byte**.

| Form | The letter `H` |
|:--|:--|
| Binary | `01001000` |
| Decimal | `72` |
| Hex | `48` |
| ASCII | `H` |

The mappings worth committing to memory, because you will read them constantly: `0x41` = `A`, `0x61` = `a`, `0x20` = space, `0x0A` = newline (`\n`), `0x00` = the null byte. The relationship between upper and lower case is a single bit — `A` is `0x41`, `a` is `0x61`, a difference of `0x20` — which is why case-flipping tricks work at the bit level.

Python shows all four views of one byte at once:

```shell-session
analyst@lab:~$ python3 -c "b=0x48; print(f'{b} = {b:#x} = {b:08b} = {chr(b)!r}')"
72 = 0x48 = 01001000 = 'H'
```

You will also meet three written forms of the same hex byte and should not be thrown by them: `41` (raw hex, as in a dump), `0x41` (a literal, in code), and `\x41` (an escape, in C and Python strings). All three are the byte whose value is 65, the letter `A`.

## Reading a Hex Dump

The tool for looking at raw bytes is `xxd` (or `hexdump`). It prints three columns: the offset, the bytes in hex, and the same bytes rendered as ASCII with non-printable bytes shown as `.`.

```shell-session
analyst@lab:~$ printf 'HMT\x00\x41\x42' > sample.bin
analyst@lab:~$ xxd sample.bin
00000000: 484d 5400 4142                           HMT.AB
```

Read it left to right against **Everything Is Bits, Hex Is How We Read Them**. `48 4d 54` is `H M T`. Then `00` — the null byte, which the ASCII column cannot print so it shows as `.`. Then `41 42` is `A B`. The left column `00000000` is the byte offset into the file, in hex; it matters the moment a file is larger than one line, because it is how you say "the interesting bytes start at offset `0x1F`."

The conversion runs both ways, which is how you craft or extract raw bytes from a shell:

```shell-session
analyst@lab:~$ echo -n "HMT" | xxd -p
484d54
analyst@lab:~$ echo "484d54" | xxd -r -p
HMT
```

`-p` gives plain hex with no offsets or ASCII column; `-r` reverses a dump back into bytes. That pair — text to hex, hex to text — is the everyday workflow for pasting a payload into a report and getting it back out intact.

## Magic Bytes: Identifying a File by Its First Bytes

A file's type is not its extension — it is the bytes at the start, the **magic number**. Renaming `malware.exe` to `photo.jpg` changes nothing about what the file is, and the first few bytes give it away:

```shell-session
analyst@lab:~$ printf 'PK\x03\x04' > mystery.file
analyst@lab:~$ xxd -l4 mystery.file
00000000: 504b 0304                                PK..
analyst@lab:~$ head -c4 /bin/ls | xxd
00000000: 7f45 4c46                                .ELF
```

`50 4b` is `PK` — the initials of Phil Katz, who wrote the ZIP format — so any file beginning `50 4b 03 04` is a ZIP archive (and therefore also a `.docx`, `.jar` or `.apk`, all of which are ZIP underneath). `7f 45 4c 46` is `\x7f` followed by `ELF`, the signature of a Linux executable. Recognising these on sight is a core triage skill: it tells you what a suspicious file really is before you open it, and `file` uses exactly this table of signatures to name a type regardless of extension.

**The deliberate break:** a hex dump reads left to right, so the bytes appear in the order they belong and the value can simply be read off.

On little-endian hardware — which is almost everything you will touch — a **multi-byte integer is stored with its least significant byte first**, so the bytes appear in memory reversed relative to how the number is written. The address `0x08048ab0` sits in a dump as `b0 8a 04 08`. Reading it in order gives a plausible-looking value that is simply wrong, and the error is invisible because nothing about the dump announces which fields are integers and which are bytes. Single-byte data is unaffected, which is exactly why magic bytes and ASCII read correctly and reinforce the wrong habit.

**How you'd spot it:** when a value read from a dump is close to what you expected but not equal, reverse the byte order before concluding anything else — a plausible number with its bytes in the wrong sequence is the signature. The rule that makes it predictable: anything the machine treats as a number is subject to byte order, and anything it treats as a sequence of bytes is not, so addresses and lengths flip while strings and magic numbers do not.

## Endianness: The Byte-Order Trap

A single byte has no ordering question. A multi-byte value does: when the four bytes of `0x41424344` are written to memory or a file, which byte comes first? Two conventions disagree, and the disagreement has cost more debugging hours than almost anything else in low-level work.

```shell-session
analyst@lab:~$ python3 -c "import struct; v=0x41424344; print('BE', struct.pack('>I',v).hex()); print('LE', struct.pack('<I',v).hex())"
BE 41424344
LE 44434241
```

**Big-endian** stores the most significant byte first — the order humans write numbers in — so `0x41424344` becomes `41 42 43 44`. **Little-endian**, which x86 uses and ARM runs in on every mainstream operating system, stores the least significant byte first, so the same value becomes `44 43 42 41`, apparently backwards. An address or length of `0x41424344` in a little-endian memory dump therefore appears as `44 43 42 41` — and because those four bytes happen to be ASCII letters, the dump's text column even reads `DCBA`, which makes the reversal look like data rather than byte order. A hash digest is different: it is a string of bytes rather than one number, so it is never reordered and reads the same on every machine. Network protocols standardised on big-endian ("network byte order") precisely so machines of different conventions could agree on the wire.

![[endianness-byte-order.svg|The 32-bit value 0x41424344 at the top, its four bytes ordered from most significant, 41, to least significant, 44. Lines carry each byte down into two four-byte memory layouts at offsets +0 to +3. Big-endian stores them in written order, 41 42 43 44, which xxd's text column shows as ABCD. Little-endian stores them reversed, 44 43 42 41, and the lines cross; the same text column now reads DCBA. Beneath, the address 0x08048ab0 from the note sits in a little-endian dump as b0 8a 04 08.]]
*Byte order applies to numbers, not to byte strings: the integer's bytes reverse in memory, while a string, a magic number or a hash digest does not.*

## Where This Shows Up in Security

Hex is the working notation for most of security, and fluency in it is assumed rather than taught in the material that follows:

- **Hash digests** are printed as hex — a SHA-256 is 32 bytes shown as 64 hex characters. Comparing two digests is comparing two hex strings.
- **Packet captures** show every field as hex; reading a protocol header (see the sibling **Networking** material) means reading its bytes.
- **Shellcode and exploit payloads** are written and injected as hex or `\x` escapes, and endianness decides whether an address lands correctly.
- **File carving and forensics** rely on magic bytes to recover files from raw disk images with no filesystem to name them.

None of these is a separate skill. They are all the same act — reading bytes as hex — which is why this is the first note in the branch.

## Summary

You should now be able to:

- Convert between text, decimal, binary and hexadecimal for a byte at sight, and recognise the common ASCII mappings (`0x41`=`A`, `0x20`=space, `0x0A`=newline, `0x00`=null).
- Read an `xxd` hex dump column by column, and round-trip data between text and hex with `xxd -p` / `xxd -r -p`.
- Identify a file by its magic bytes regardless of its extension, and explain why the extension is not the type.
- Explain big- versus little-endian byte order and why misreading it corrupts addresses and multi-byte values.

---
> 🔼 Up: [[Encoding & Obfuscation]]
