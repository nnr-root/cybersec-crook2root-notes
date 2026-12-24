declare const diagram: {
    readonly key: "eth";
    readonly name: "Ethernet II frame & ARP request";
    readonly territory: "foundations";
    readonly narrowTargets: readonly [];
    readonly styles: readonly [string];
    readonly static: {
        readonly kind: "static";
        readonly svg: string;
        readonly width: 1000;
        readonly height: 262;
    };
    readonly interactive: {
        readonly kind: "interactive";
        readonly svg: string;
        readonly width: 1042;
        readonly height: 196.5;
        readonly fields: readonly [{
            readonly key: "preamble";
            readonly label: "preamble";
            readonly title: "Preamble";
            readonly meta: "on the wire, before byte 0 · 7 bytes";
            readonly rows: readonly [{
                readonly key: "value";
                readonly value: "55 55 55 55 55 55 55";
                readonly gloss: "";
                readonly highlight: false;
            }, {
                readonly key: "bits on the wire";
                readonly value: "10101010 × 7";
                readonly gloss: "alternating: the receiver's clock locks on to it";
                readonly highlight: false;
            }, {
                readonly key: "seen by";
                readonly value: "the NIC only";
                readonly gloss: "stripped before software ever sees the frame";
                readonly highlight: true;
            }];
        }, {
            readonly key: "sfd";
            readonly label: "SFD";
            readonly title: "Start frame delimiter";
            readonly meta: "on the wire · 1 byte";
            readonly rows: readonly [{
                readonly key: "value";
                readonly value: "d5";
                readonly gloss: "";
                readonly highlight: false;
            }, {
                readonly key: "bits on the wire";
                readonly value: "10101011";
                readonly gloss: "the closing 11 says: the frame starts with the next bit";
                readonly highlight: true;
            }, {
                readonly key: "seen by";
                readonly value: "the NIC only";
                readonly gloss: "stripped together with the preamble";
                readonly highlight: false;
            }];
        }, {
            readonly key: "dst";
            readonly label: "destination";
            readonly title: "Destination MAC";
            readonly meta: "bytes 0–5 · 6 bytes";
            readonly rows: readonly [{
                readonly key: "value";
                readonly value: "ff:ff:ff:ff:ff:ff";
                readonly gloss: "broadcast";
                readonly highlight: true;
            }, {
                readonly key: "I/G bit";
                readonly value: "1";
                readonly gloss: "a group address: many receivers";
                readonly highlight: false;
            }, {
                readonly key: "accepted by";
                readonly value: "every station";
                readonly gloss: "which is how ARP can ask before it knows whom to ask";
                readonly highlight: false;
            }];
        }, {
            readonly key: "src";
            readonly label: "source";
            readonly title: "Source MAC";
            readonly meta: "bytes 6–11 · 6 bytes";
            readonly rows: readonly [{
                readonly key: "value";
                readonly value: "6e:9a:0b:1c:2d:3e";
                readonly gloss: "the sender, 10.99.0.2";
                readonly highlight: false;
            }, {
                readonly key: "I/G bit";
                readonly value: "0";
                readonly gloss: "an individual address: one station";
                readonly highlight: false;
            }, {
                readonly key: "U/L bit";
                readonly value: "1";
                readonly gloss: "locally administered, not assigned by a vendor";
                readonly highlight: false;
            }, {
                readonly key: "checked by";
                readonly value: "nobody";
                readonly gloss: "any host can write any source address here";
                readonly highlight: true;
            }];
        }, {
            readonly key: "type";
            readonly label: "type";
            readonly title: "EtherType";
            readonly meta: "bytes 12–13 · 2 bytes";
            readonly rows: readonly [{
                readonly key: "value";
                readonly value: "08 06";
                readonly gloss: "ARP";
                readonly highlight: true;
            }, {
                readonly key: "rule";
                readonly value: "≥ 06 00";
                readonly gloss: "a protocol type; 1500 or less would be a length (802.3)";
                readonly highlight: false;
            }, {
                readonly key: "common";
                readonly value: "08 00 · 86 dd";
                readonly gloss: "IPv4 · IPv6";
                readonly highlight: false;
            }, {
                readonly key: "effect";
                readonly value: "→ ARP";
                readonly gloss: "the receiver hands the payload to its ARP code";
                readonly highlight: false;
            }];
        }, {
            readonly key: "arp";
            readonly label: "ARP";
            readonly title: "ARP request, parsed";
            readonly meta: "bytes 14–41 · 28 bytes · RFC 826";
            readonly rows: readonly [{
                readonly key: "sender MAC";
                readonly value: "6e:9a:0b:1c:2d:3e";
                readonly gloss: "the asker";
                readonly highlight: false;
            }, {
                readonly key: "sender IP";
                readonly value: "0a 63 00 02";
                readonly gloss: "10.99.0.2";
                readonly highlight: false;
            }, {
                readonly key: "target MAC";
                readonly value: "00:00:00:00:00:00";
                readonly gloss: "unknown: the question";
                readonly highlight: true;
            }, {
                readonly key: "target IP";
                readonly value: "0a 63 00 01";
                readonly gloss: "10.99.0.1";
                readonly highlight: false;
            }];
        }, {
            readonly key: "pad";
            readonly label: "padding";
            readonly title: "Padding";
            readonly meta: "bytes 42–59 · 18 bytes";
            readonly rows: readonly [{
                readonly key: "value";
                readonly value: "00 × 18";
                readonly gloss: "zeros";
                readonly highlight: false;
            }, {
                readonly key: "why";
                readonly value: "28 + 18 = 46";
                readonly gloss: "a payload may not be shorter than 46 bytes";
                readonly highlight: true;
            }, {
                readonly key: "added by";
                readonly value: "the sender";
                readonly gloss: "the NIC or driver, not ARP";
                readonly highlight: false;
            }, {
                readonly key: "ignored by";
                readonly value: "ARP";
                readonly gloss: "it knows its own message is 28 bytes";
                readonly highlight: false;
            }];
        }, {
            readonly key: "fcs";
            readonly label: "FCS";
            readonly title: "Frame check sequence";
            readonly meta: "bytes 60–63 · 4 bytes";
            readonly rows: readonly [{
                readonly key: "value";
                readonly value: "44 d3 ca 95";
                readonly gloss: "CRC-32 0x95cad344, low byte first";
                readonly highlight: false;
            }, {
                readonly key: "covers";
                readonly value: "bytes 0–59";
                readonly gloss: "destination through padding";
                readonly highlight: true;
            }, {
                readonly key: "on mismatch";
                readonly value: "dropped";
                readonly gloss: "silently, and counted as a receive error";
                readonly highlight: false;
            }, {
                readonly key: "total";
                readonly value: "60 + 4 = 64";
                readonly gloss: "the smallest frame Ethernet allows";
                readonly highlight: false;
            }];
        }];
    };
    readonly animated: {
        readonly kind: "animated";
        readonly svg: string;
        readonly width: 1080;
        readonly height: 327;
        readonly steps: 3;
        readonly summary: readonly [{
            readonly kind: "step";
            readonly text: "1";
        }, {
            readonly kind: "text";
            readonly text: " 72 bytes arrive · ";
        }, {
            readonly kind: "step";
            readonly text: "2";
        }, {
            readonly kind: "text";
            readonly text: " the NIC strips preamble + SFD, checks the CRC, drops the FCS · ";
        }, {
            readonly kind: "step";
            readonly text: "3";
        }, {
            readonly kind: "text";
            readonly text: " 60 bytes reach the kernel";
        }];
        readonly phases: readonly [readonly [{
            readonly kind: "strong";
            readonly text: "Physical.";
        }, {
            readonly kind: "text";
            readonly text: " 72 bytes arrive as bits. The preamble and SFD are a clock and a start signal, not data.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Data link.";
        }, {
            readonly kind: "text";
            readonly text: " The NIC strips preamble and SFD, recomputes the CRC-32, finds 44 d3 ca 95 matches, drops the FCS.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Kernel.";
        }, {
            readonly kind: "text";
            readonly text: " 60 bytes reach the socket: header, ARP request, padding. That is the length tcpdump reports.";
        }]];
    };
};
export default diagram;
