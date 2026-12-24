declare const diagram: {
    readonly key: "tcp";
    readonly name: "TCP three-way handshake";
    readonly territory: "foundations";
    readonly narrowTargets: readonly [];
    readonly styles: readonly [string];
    readonly static: {
        readonly kind: "static";
        readonly svg: string;
        readonly width: 900;
        readonly height: 400;
    };
    readonly interactive: {
        readonly kind: "interactive";
        readonly svg: string;
        readonly width: 900;
        readonly height: 380;
        readonly fields: readonly [{
            readonly key: "1";
            readonly label: "SYN";
            readonly title: "Message 1 · SYN";
            readonly meta: "TCP segment";
            readonly rows: readonly [{
                readonly key: "flags";
                readonly value: "SYN";
                readonly gloss: "the bits that drive the state machine";
                readonly highlight: true;
            }, {
                readonly key: "seq";
                readonly value: "1000";
                readonly gloss: "this end's sequence number";
                readonly highlight: false;
            }, {
                readonly key: "ack";
                readonly value: "—";
                readonly gloss: "no ack on the first SYN";
                readonly highlight: false;
            }, {
                readonly key: "window";
                readonly value: "64240";
                readonly gloss: "bytes this end will accept";
                readonly highlight: false;
            }, {
                readonly key: "state";
                readonly value: "CLOSED → SYN-SENT";
                readonly gloss: "on the client";
                readonly highlight: true;
            }];
        }, {
            readonly key: "2";
            readonly label: "SYN-ACK";
            readonly title: "Message 2 · SYN-ACK";
            readonly meta: "TCP segment";
            readonly rows: readonly [{
                readonly key: "flags";
                readonly value: "SYN ACK";
                readonly gloss: "the bits that drive the state machine";
                readonly highlight: true;
            }, {
                readonly key: "seq";
                readonly value: "5000";
                readonly gloss: "this end's sequence number";
                readonly highlight: false;
            }, {
                readonly key: "ack";
                readonly value: "1001";
                readonly gloss: "next byte expected from the peer";
                readonly highlight: true;
            }, {
                readonly key: "window";
                readonly value: "65535";
                readonly gloss: "bytes this end will accept";
                readonly highlight: false;
            }, {
                readonly key: "state";
                readonly value: "LISTEN → SYN-RCVD";
                readonly gloss: "on the server";
                readonly highlight: true;
            }];
        }, {
            readonly key: "3";
            readonly label: "ACK";
            readonly title: "Message 3 · ACK";
            readonly meta: "TCP segment";
            readonly rows: readonly [{
                readonly key: "flags";
                readonly value: "ACK";
                readonly gloss: "the bits that drive the state machine";
                readonly highlight: true;
            }, {
                readonly key: "seq";
                readonly value: "1001";
                readonly gloss: "this end's sequence number";
                readonly highlight: false;
            }, {
                readonly key: "ack";
                readonly value: "5001";
                readonly gloss: "next byte expected from the peer";
                readonly highlight: true;
            }, {
                readonly key: "window";
                readonly value: "64240";
                readonly gloss: "bytes this end will accept";
                readonly highlight: false;
            }, {
                readonly key: "state";
                readonly value: "SYN-SENT → ESTABLISHED";
                readonly gloss: "on the client";
                readonly highlight: true;
            }];
        }];
    };
    readonly animated: {
        readonly kind: "animated";
        readonly svg: string;
        readonly width: 900;
        readonly height: 380;
        readonly steps: 3;
        readonly summary: readonly [{
            readonly kind: "step";
            readonly text: "1";
        }, {
            readonly kind: "text";
            readonly text: " SYN · ";
        }, {
            readonly kind: "step";
            readonly text: "2";
        }, {
            readonly kind: "text";
            readonly text: " SYN-ACK · ";
        }, {
            readonly kind: "step";
            readonly text: "3";
        }, {
            readonly kind: "text";
            readonly text: " ACK → both ESTABLISHED";
        }];
        readonly phases: readonly [readonly [{
            readonly kind: "strong";
            readonly text: "Client → Server.";
        }, {
            readonly kind: "text";
            readonly text: " SYN, seq 1000. The client moves CLOSED → SYN-SENT.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Server → Client.";
        }, {
            readonly kind: "text";
            readonly text: " SYN ACK, seq 5000 ack 1001. The server moves LISTEN → SYN-RCVD.";
        }], readonly [{
            readonly kind: "strong";
            readonly text: "Client → Server.";
        }, {
            readonly kind: "text";
            readonly text: " ACK, ack 5001. Both ends reach ESTABLISHED.";
        }]];
    };
};
export default diagram;
