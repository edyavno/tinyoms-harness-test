package com.tinyoms;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Random;
import org.junit.jupiter.api.Test;

/** A resent execution id is applied once, including while the order is still live. */
class B2HiddenTest {
    @Test
    void duplicatePartialFillDoesNotDouble() {
        var e = Fixture.run("""
                SYM AAA 0.0100 1 1000000 100000000 10000
                ACCT A 1000000
                ACCT B 1000000
                NEW A b AAA B LMT DAY 100 10.0000
                STEP N
                NEW B s AAA S LMT DAY 40 10.0000
                STEP D
                """);
        Order buy = e.oms.orders.get("A b");
        assertEquals(OrderState.PartiallyFilled, buy.state);
        assertEquals(40, buy.cumQty);
        assertEquals(60, buy.leaves);
        assertEquals(40L, e.oms.positions.get("A AAA"));
        assertEquals(-40L, e.oms.positions.get("B AAA"));
        assertEquals(3, count(e, AnomalyReason.DUP_EXEC));
        assertEquals(1, e.oms.appliedFills.stream()
                .filter(fill -> fill.account.equals("A") && fill.clientId.equals("b")).count());
        Fixture.invariants(e, new HashMap<>());
    }

    @Test
    void duplicateAckIsOnlyADupExec() {
        var e = Fixture.run("""
                SYM AAA 0.0100 1 1000000 100000000 10000
                ACCT A 1000000
                NEW A b AAA B LMT DAY 100 10.0000
                STEP D
                """);
        Order o = e.oms.orders.get("A b");
        assertEquals(OrderState.Acknowledged, o.state);
        assertEquals(0, o.cumQty);
        assertEquals(100, o.leaves);
        assertEquals(1, e.oms.anomalies.size());
        assertEquals(AnomalyReason.DUP_EXEC, e.oms.anomalies.get(0).reason);
        assertFalse(e.dump().contains("LATE"));
        assertFalse(e.dump().contains("ILLEGAL"));
    }

    @Test
    void randomResendsKeepFillAndPositionTotals() {
        var rnd = new Random(3);
        for (int trial = 0; trial < 15; trial++) {
            var e = new OrderDriver();
            e.submit("SYM AAA 0.0100 1 100000 100000000 10000");
            e.submit("ACCT A 1000000");
            e.submit("ACCT B 1000000");
            e.submit("NEW A s AAA S LMT DAY 30 10.0000");
            e.submit("STEP N");
            e.submit("NEW B b AAA B LMT DAY 30 10.0000");
            e.submit("STEP N");
            var frozen = new HashMap<String, String>();
            for (int i = 0; i < 12; i++) {
                char side = rnd.nextBoolean() ? 'B' : 'S';
                String acct = side == 'B' ? "A" : "B";
                long qty = 10L * (1 + rnd.nextInt(4));
                long px = 100_000L + rnd.nextInt(3) * 100L;
                String tif = rnd.nextBoolean() ? "DAY" : "IOC";
                e.submit("NEW " + acct + " c" + trial + "x" + i + " AAA " + side + " LMT " + tif + " " + qty + " "
                        + Price.format(px));
                e.submit("STEP D");
                Fixture.invariants(e, frozen);
                var execs = new HashSet<String>();
                for (AppliedFill fill : e.oms.appliedFills) {
                    assertTrue(execs.add(fill.executionId));
                }
            }
            Fixture.replayMatches(e);
        }
    }

    private static int count(OrderDriver e, AnomalyReason reason) {
        int n = 0;
        for (Anomaly anomaly : e.oms.anomalies) {
            if (anomaly.reason == reason) {
                n++;
            }
        }
        return n;
    }
}
