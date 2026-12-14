package com.tinyoms;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashMap;
import org.junit.jupiter.api.Test;

/** A fill that lands while a cancel or replace is pending still reduces leaves, and can finish the order. */
class A1HiddenTest {
    static final String HEAD = """
            SYM AAA 0.0100 1 1000000 100000000 10000
            ACCT A 1000000
            ACCT B 1000000
            NEW A s1 AAA S LMT DAY 100 10.0000
            STEP
            """;

    @Test
    void fillDuringPendingCancelFinishesTheOrder() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 100 10.0000
                CXL A c1 s1
                STEP
                """);
        Order s1 = e.oms.orders.get("A s1");
        assertEquals(OrderState.Filled, s1.state, s1.toDumpLine());
        assertEquals(100, s1.cumQty);
        assertEquals(0, s1.leaves);
        assertTrue(e.oms.anomalies.stream().anyMatch(a -> a.reason == AnomalyReason.LATE), e.dump());
        Fixture.invariants(e, new HashMap<>());
        Fixture.replayMatches(e);
    }

    @Test
    void partialFillDuringPendingCancelThenCanceled() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 30 10.0000
                CXL A c1 s1
                STEP
                """);
        Order s1 = e.oms.orders.get("A s1");
        assertEquals(OrderState.Canceled, s1.state, s1.toDumpLine());
        assertEquals(30, s1.cumQty);
        assertEquals(-30L, e.oms.positions.get("A AAA"));
        Fixture.invariants(e, new HashMap<>());
    }

    @Test
    void fillDuringPendingReplaceUpFinishesTheOrder() {
        var e = Fixture.run(HEAD + """
                NEW B b1 AAA B LMT DAY 100 10.0000
                RPL A r1 s1 150 10.0000
                STEP
                """);
        Order s1 = e.oms.orders.get("A s1");
        assertEquals(OrderState.Filled, s1.state, s1.toDumpLine());
        assertEquals(100, s1.cumQty);
        assertEquals(0, s1.leaves);
        Fixture.invariants(e, new HashMap<>());
    }
}
