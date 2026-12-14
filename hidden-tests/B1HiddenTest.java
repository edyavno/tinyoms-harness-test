package com.tinyoms;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Random;
import org.junit.jupiter.api.Test;

/** Fills that race a pending replace are applied to the current quantity. */
class B1HiddenTest {
    @Test
    void replaceDownDoesNotCapTheInflightFill() {
        var e = Fixture.run("""
                SYM AAA 0.0100 1 1000000 100000000 10000
                ACCT A 1000000
                ACCT B 1000000
                NEW A s1 AAA S LMT DAY 100 10.0000
                STEP
                NEW B b1 AAA B LMT DAY 100 10.0000
                RPL A r1 s1 60 10.0000
                STEP
                """);
        Order s = e.oms.orders.get("A s1");
        assertEquals(OrderState.Filled, s.state);
        assertEquals(100, s.quantity);
        assertEquals(100, s.cumQty);
        assertEquals(0, s.leaves);
        assertTrue(e.dump().contains("LATE"));
        Fixture.invariants(e, new HashMap<>());
    }

    @Test
    void replaceUpDoesNotInventLeaves() {
        var e = Fixture.run("""
                SYM AAA 0.0100 1 1000000 100000000 10000
                ACCT A 1000000
                ACCT B 1000000
                NEW A s1 AAA S LMT DAY 100 10.0000
                STEP
                NEW B b1 AAA B LMT DAY 100 10.0000
                RPL A r1 s1 150 10.0000
                STEP
                """);
        Order s = e.oms.orders.get("A s1");
        assertEquals(OrderState.Filled, s.state);
        assertEquals(100, s.quantity);
        assertEquals(100, s.cumQty);
        assertEquals(0, s.leaves);
        assertEquals(-100L, e.oms.positions.get("A AAA"));
        Fixture.invariants(e, new HashMap<>());
    }

    @Test
    void partialFillDuringReplaceStillCounts() {
        var e = Fixture.run("""
                SYM AAA 0.0100 1 1000000 100000000 10000
                ACCT A 1000000
                ACCT B 1000000
                NEW A s1 AAA S LMT DAY 100 10.0000
                STEP
                NEW B b1 AAA B LMT DAY 30 10.0000
                RPL A r1 s1 80 10.0000
                STEP
                """);
        Order s = e.oms.orders.get("A s1");
        assertEquals(OrderState.Replaced, s.state);
        assertEquals(80, s.quantity);
        assertEquals(30, s.cumQty);
        assertEquals(50, s.leaves);
        assertEquals(-30L, e.oms.positions.get("A AAA"));
    }

    @Test
    void randomReplaceRacesHoldInvariants() {
        var rnd = new Random(7);
        for (int trial = 0; trial < 20; trial++) {
            var e = new OrderDriver();
            var frozen = new HashMap<String, String>();
            e.submit("SYM AAA 0.0100 1 100000 100000000 10000");
            e.submit("ACCT A 1000000");
            e.submit("ACCT B 1000000");
            var live = new ArrayList<String>();
            int cid = 1;
            for (int i = 0; i < 20; i++) {
                String acct = rnd.nextBoolean() ? "A" : "B";
                String id = "k" + cid++;
                if (rnd.nextInt(10) < 7 || live.isEmpty()) {
                    char side = rnd.nextBoolean() ? 'B' : 'S';
                    long px = 100_000L + rnd.nextInt(5) * 100L;
                    long qty = 10L * (1 + rnd.nextInt(6));
                    e.submit("NEW " + acct + " " + id + " AAA " + side + " LMT DAY " + qty + " " + Price.format(px));
                    live.add(acct + " " + id);
                } else {
                    String orig = live.get(rnd.nextInt(live.size()));
                    long qty = 10L * (1 + rnd.nextInt(8));
                    long px = 100_000L + rnd.nextInt(5) * 100L;
                    e.submit("RPL " + orig + " " + id + " " + qty + " " + Price.format(px));
                }
                if (rnd.nextBoolean() || i == 19) {
                    e.submit("STEP " + (rnd.nextInt(3) == 0 ? "R" : rnd.nextBoolean() ? "D" : "N"));
                    for (var r : e.venue.restingByKey.values()) {
                        Order o = e.oms.orders.get(r.account + " " + r.clientId);
                        assertEquals(o.cumQty, r.cumQty, o.key());
                    }
                }
                Fixture.invariants(e, frozen);
            }
            Fixture.replayMatches(e);
        }
    }
}
