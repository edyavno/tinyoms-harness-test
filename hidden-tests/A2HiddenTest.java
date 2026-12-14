package com.tinyoms;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.HashMap;
import org.junit.jupiter.api.Test;

/** A venue reject of a replace returns the order to its post-fill state, not the state before the fill. */
class A2HiddenTest {
    static final String HEAD = """
            SYM AAA 0.0100 1 1000000 100000000 10000
            ACCT A 1000000
            ACCT B 1000000
            NEW A s1 AAA S LMT DAY 100 10.0000
            STEP
            """;

    @Test
    void rejectedReplaceAfterPartialFillStaysPartiallyFilled() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 60 10.0000
                RPL A r1 s1 40 10.0000
                STEP
                """);
        Order s1 = e.oms.orders.get("A s1");
        assertEquals(OrderState.PartiallyFilled, s1.state, s1.toDumpLine());
        assertEquals(100, s1.quantity);
        assertEquals(60, s1.cumQty);
        assertEquals(40, s1.leaves);
        Fixture.invariants(e, new HashMap<>());
        Fixture.replayMatches(e);
    }

    @Test
    void orderStaysUsableAfterTheReject() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 60 10.0000
                RPL A r1 s1 40 10.0000
                STEP
                NEW B b2 AAA B LMT DAY 40 10.0000
                STEP
                """);
        Order s1 = e.oms.orders.get("A s1");
        assertEquals(OrderState.Filled, s1.state, s1.toDumpLine());
        assertEquals(100, s1.cumQty);
        assertEquals(0, s1.leaves);
        Fixture.invariants(e, new HashMap<>());
    }

    @Test
    void fullFillBeforeReplaceEndsFilled() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 100 10.0000
                RPL A r1 s1 50 10.0000
                STEP
                """);
        Order s1 = e.oms.orders.get("A s1");
        assertEquals(OrderState.Filled, s1.state, s1.toDumpLine());
        assertEquals(100, s1.cumQty);
    }
}
