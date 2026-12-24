declare const diagram: {
    readonly key: "xor";
    readonly name: "Four-byte XOR cipher";
    readonly territory: "deep";
    readonly narrowTargets: readonly [];
    readonly styles: readonly [string];
    readonly static: {
        readonly kind: "static";
        readonly svg: string;
        readonly width: 900;
        readonly height: 380;
    };
    readonly interactive: {
        readonly kind: "interactive";
        readonly svg: string;
        readonly width: 900;
        readonly height: 352;
        readonly fields: readonly [{
            readonly key: "0";
            readonly label: "byte 1";
            readonly title: "Byte 1";
            readonly meta: "0x31 = 0x72 ⊕ 0x43";
            readonly rows: readonly [{
                readonly key: "plaintext";
                readonly value: "0111 0010";
                readonly gloss: "0x72  'r'";
                readonly highlight: false;
            }, {
                readonly key: "key";
                readonly value: "0100 0011";
                readonly gloss: "0x43  'C'";
                readonly highlight: false;
            }, {
                readonly key: "ciphertext";
                readonly value: "0011 0001";
                readonly gloss: "0x31  '1'";
                readonly highlight: true;
            }];
        }, {
            readonly key: "1";
            readonly label: "byte 2";
            readonly title: "Byte 2";
            readonly meta: "0x5d = 0x6f ⊕ 0x32";
            readonly rows: readonly [{
                readonly key: "plaintext";
                readonly value: "0110 1111";
                readonly gloss: "0x6f  'o'";
                readonly highlight: false;
            }, {
                readonly key: "key";
                readonly value: "0011 0010";
                readonly gloss: "0x32  '2'";
                readonly highlight: false;
            }, {
                readonly key: "ciphertext";
                readonly value: "0101 1101";
                readonly gloss: "0x5d  ']'";
                readonly highlight: true;
            }];
        }, {
            readonly key: "2";
            readonly label: "byte 3";
            readonly title: "Byte 3";
            readonly meta: "0x3d = 0x6f ⊕ 0x52";
            readonly rows: readonly [{
                readonly key: "plaintext";
                readonly value: "0110 1111";
                readonly gloss: "0x6f  'o'";
                readonly highlight: false;
            }, {
                readonly key: "key";
                readonly value: "0101 0010";
                readonly gloss: "0x52  'R'";
                readonly highlight: false;
            }, {
                readonly key: "ciphertext";
                readonly value: "0011 1101";
                readonly gloss: "0x3d  '='";
                readonly highlight: true;
            }];
        }, {
            readonly key: "3";
            readonly label: "byte 4";
            readonly title: "Byte 4";
            readonly meta: "0x55 = 0x74 ⊕ 0x21";
            readonly rows: readonly [{
                readonly key: "plaintext";
                readonly value: "0111 0100";
                readonly gloss: "0x74  't'";
                readonly highlight: false;
            }, {
                readonly key: "key";
                readonly value: "0010 0001";
                readonly gloss: "0x21  '!'";
                readonly highlight: false;
            }, {
                readonly key: "ciphertext";
                readonly value: "0101 0101";
                readonly gloss: "0x55  'U'";
                readonly highlight: true;
            }];
        }];
    };
    readonly animated: {
        readonly kind: "animated";
        readonly svg: string;
        readonly width: 900;
        readonly height: 354;
        readonly steps: 3;
        readonly summary: readonly [{
            readonly kind: "step";
            readonly text: "1";
        }, {
            readonly kind: "text";
            readonly text: " load bytes · ";
        }, {
            readonly kind: "step";
            readonly text: "2";
        }, {
            readonly kind: "text";
            readonly text: " XOR each column · ";
        }, {
            readonly kind: "step";
            readonly text: "3";
        }, {
            readonly kind: "text";
            readonly text: " emit ciphertext";
        }];
        readonly phases: readonly [readonly [{
            readonly kind: "strong";
            readonly text: "Load.";
        }, {
            readonly kind: "text";
            readonly text: " Plaintext \"root\" and repeating key \"C2R!\" line up column by column.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Combine.";
        }, {
            readonly kind: "text";
            readonly text: " Each column XORs to 1 exactly where its plaintext and key bits differ.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Emit.";
        }, {
            readonly kind: "text";
            readonly text: " The ciphertext 0x31 0x5d 0x3d 0x55 falls out; the same key reverses it.";
        }]];
    };
};
export default diagram;
