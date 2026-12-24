declare const diagram: {
    readonly key: "mem";
    readonly name: "Stack frame & buffer overflow";
    readonly territory: "offensive";
    readonly narrowTargets: readonly [];
    readonly styles: readonly [string];
    readonly static: {
        readonly kind: "static";
        readonly svg: string;
        readonly width: 900;
        readonly height: 420;
    };
    readonly interactive: {
        readonly kind: "interactive";
        readonly svg: string;
        readonly width: 900;
        readonly height: 355.5;
        readonly fields: readonly [{
            readonly key: "rip";
            readonly label: "return address";
            readonly title: "return address";
            readonly meta: "8 B · 0x7fffffffe048";
            readonly rows: readonly [{
                readonly key: "address";
                readonly value: "0x7fffffffe048";
                readonly gloss: "highest of the three";
                readonly highlight: false;
            }, {
                readonly key: "size";
                readonly value: "8 bytes";
                readonly gloss: "one 64-bit pointer";
                readonly highlight: false;
            }, {
                readonly key: "holds";
                readonly value: "0x40117d";
                readonly gloss: "where the CPU resumes after ret";
                readonly highlight: false;
            }, {
                readonly key: "if overwritten";
                readonly value: "control flow";
                readonly gloss: "the attacker chooses the next instruction";
                readonly highlight: true;
            }];
        }, {
            readonly key: "rbp";
            readonly label: "saved RBP";
            readonly title: "saved RBP";
            readonly meta: "8 B · 0x7fffffffe040";
            readonly rows: readonly [{
                readonly key: "address";
                readonly value: "0x7fffffffe040";
                readonly gloss: "just below the return address";
                readonly highlight: false;
            }, {
                readonly key: "size";
                readonly value: "8 bytes";
                readonly gloss: "the caller's frame pointer";
                readonly highlight: false;
            }, {
                readonly key: "holds";
                readonly value: "0x7fffffffe070";
                readonly gloss: "restored into RBP on leave";
                readonly highlight: false;
            }, {
                readonly key: "if overwritten";
                readonly value: "frame confusion";
                readonly gloss: "locals resolve against a bad base";
                readonly highlight: true;
            }];
        }, {
            readonly key: "buf";
            readonly label: "buf";
            readonly title: "char buf[64]";
            readonly meta: "64 B · 0x7fffffffe000";
            readonly rows: readonly [{
                readonly key: "address";
                readonly value: "0x7fffffffe000";
                readonly gloss: "lowest of the three";
                readonly highlight: false;
            }, {
                readonly key: "size";
                readonly value: "64 bytes";
                readonly gloss: "char buf[64]";
                readonly highlight: false;
            }, {
                readonly key: "holds";
                readonly value: "user input";
                readonly gloss: "filled by e.g. gets(buf)";
                readonly highlight: false;
            }, {
                readonly key: "danger";
                readonly value: "no bounds check";
                readonly gloss: "byte 65 lands in saved RBP";
                readonly highlight: true;
            }];
        }];
    };
    readonly animated: {
        readonly kind: "animated";
        readonly svg: string;
        readonly width: 900;
        readonly height: 351.5;
        readonly steps: 3;
        readonly summary: readonly [{
            readonly kind: "step";
            readonly text: "1";
        }, {
            readonly kind: "text";
            readonly text: " buf fills · ";
        }, {
            readonly kind: "step";
            readonly text: "2";
        }, {
            readonly kind: "text";
            readonly text: " overruns saved RBP · ";
        }, {
            readonly kind: "step";
            readonly text: "3";
        }, {
            readonly kind: "text";
            readonly text: " return address → 0x41414141";
        }];
        readonly phases: readonly [readonly [{
            readonly kind: "strong";
            readonly text: "Normal write.";
        }, {
            readonly kind: "text";
            readonly text: " Input fills char buf[64] from the bottom up.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Overflow.";
        }, {
            readonly kind: "text";
            readonly text: " Past 64 bytes, the write overruns the saved RBP: no bounds check.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Takeover.";
        }, {
            readonly kind: "text";
            readonly text: " The return address becomes 0x41414141; ret jumps into attacker memory.";
        }]];
    };
};
export default diagram;
