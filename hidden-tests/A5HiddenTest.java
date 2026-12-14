package com.tinyoms;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.HashMap;
import org.junit.jupiter.api.Test;

/** A fill delivered before its ack (STEP R) is applied; the late ack is absorbed. */
class A5HiddenTest {
    static final String HEAD = """
            SYM AAA 0.0100 1 1000000 100000000 10000
            ACCT A 1000000
            ACCT B 1000000
            NEW A s1 AAA S LMT DAY 100 10.0000
            STEP
            """;

    @Test
    void fillBeforeAckFillsTheOrder() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 100 10.0000
                STEP R
                """);
        Order b1 = e.oms.orders.get("B b1");
        assertEquals(OrderState.Filled, b1.state, b1.toDumpLine());
        assertEquals(100, b1.cumQty);
        assertEquals(0, b1.leaves);
        assertEquals(100L, e.oms.positions.get("B AAA"));
        assertEquals(-100L, e.oms.positions.get("A AAA"));
        assertEquals(0, e.oms.anomalies.size(), e.dump());
        Fixture.invariants(e, new HashMap<>());
        Fixture.replayMatches(e);
    }

    @Test
    void partialFillBeforeAck() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 150 10.0000
                STEP R
                """);
        Order b1 = e.oms.orders.get("B b1");
        assertEquals(OrderState.PartiallyFilled, b1.state, b1.toDumpLine());
        assertEquals(100, b1.cumQty);
        assertEquals(50, b1.leaves);
        assertEquals(100L, e.oms.positions.get("B AAA"));
        Fixture.invariants(e, new HashMap<>());
    }
}
