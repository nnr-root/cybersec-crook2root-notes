declare const diagram: {
    readonly key: "net";
    readonly name: "Pivoting to an internal target";
    readonly territory: "offensive";
    readonly narrowTargets: readonly [];
    readonly styles: readonly [string];
    readonly static: {
        readonly kind: "static";
        readonly svg: string;
        readonly width: 920;
        readonly height: 372;
    };
    readonly interactive: {
        readonly kind: "interactive";
        readonly svg: string;
        readonly width: 920;
        readonly height: 322;
        readonly fields: readonly [{
            readonly key: "attacker";
            readonly label: "attacker";
            readonly title: "Attacker";
            readonly meta: "10.10.14.5";
            readonly rows: readonly [{
                readonly key: "interface";
                readonly value: "10.10.14.5";
                readonly gloss: "external subnet only";
                readonly highlight: false;
            }, {
                readonly key: "open ports";
                readonly value: "—";
                readonly gloss: "nothing listening here";
                readonly highlight: false;
            }, {
                readonly key: "status";
                readonly value: "controlled";
                readonly gloss: "your starting foothold";
                readonly highlight: false;
            }, {
                readonly key: "reaches";
                readonly value: "the pivot";
                readonly gloss: "10.10.14.20 on SSH 22";
                readonly highlight: true;
            }];
        }, {
            readonly key: "pivot";
            readonly label: "pivot";
            readonly title: "Dual-homed pivot";
            readonly meta: "10.10.14.20 / 172.16.5.10";
            readonly rows: readonly [{
                readonly key: "interfaces";
                readonly value: "10.10.14.20 / 172.16.5.10";
                readonly gloss: "one foot in each subnet";
                readonly highlight: true;
            }, {
                readonly key: "open ports";
                readonly value: "22, 80";
                readonly gloss: "reached from the attacker";
                readonly highlight: false;
            }, {
                readonly key: "status";
                readonly value: "compromised";
                readonly gloss: "the bridge between subnets";
                readonly highlight: true;
            }, {
                readonly key: "reaches";
                readonly value: "the target";
                readonly gloss: "172.16.5.50 on SMB 445";
                readonly highlight: true;
            }];
        }, {
            readonly key: "target";
            readonly label: "target";
            readonly title: "Internal target";
            readonly meta: "172.16.5.50";
            readonly rows: readonly [{
                readonly key: "interface";
                readonly value: "172.16.5.50";
                readonly gloss: "internal subnet only";
                readonly highlight: false;
            }, {
                readonly key: "open ports";
                readonly value: "445, 3389";
                readonly gloss: "SMB, RDP";
                readonly highlight: false;
            }, {
                readonly key: "status";
                readonly value: "the goal";
                readonly gloss: "not yet reached";
                readonly highlight: false;
            }, {
                readonly key: "reachable";
                readonly value: "via the pivot";
                readonly gloss: "the firewall drops the direct path";
                readonly highlight: true;
            }];
        }];
    };
    readonly animated: {
        readonly kind: "animated";
        readonly svg: string;
        readonly width: 920;
        readonly height: 322;
        readonly steps: 3;
        readonly summary: readonly [{
            readonly kind: "step";
            readonly text: "1";
        }, {
            readonly kind: "text";
            readonly text: " reach the pivot · ";
        }, {
            readonly kind: "step";
            readonly text: "2";
        }, {
            readonly kind: "text";
            readonly text: " pivot → target · ";
        }, {
            readonly kind: "step";
            readonly text: "3";
        }, {
            readonly kind: "text";
            readonly text: " direct path dropped";
        }];
        readonly phases: readonly [readonly [{
            readonly kind: "strong";
            readonly text: "Foothold.";
        }, {
            readonly kind: "text";
            readonly text: " The attacker reaches the pivot on SSH 22 and compromises it.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Lateral.";
        }, {
            readonly kind: "text";
            readonly text: " From the pivot, 172.16.5.50 is reachable on SMB 445.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Segmented.";
        }, {
            readonly kind: "text";
            readonly text: " A direct attacker → target packet is dropped at the firewall.";
        }]];
    };
};
export default diagram;
