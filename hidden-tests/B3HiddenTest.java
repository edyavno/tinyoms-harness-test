package com.tinyoms;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Random;
import org.junit.jupiter.api.Test;

/** Only a day limit order rests. An IOC remainder expires. */
class B3HiddenTest {
    @Test
    void iocRemainderExpiresAndDoesNotTradeLater() {
        var e = Fixture.run("""
                SYM AAA 0.0100 1 1000000 100000000 10000
                ACCT A 1000000
                ACCT B 1000000
                NEW A s1 AAA S LMT DAY 50 10.0000
                STEP
                NEW B b1 AAA B LMT IOC 100 10.0000
                STEP
                NEW A s2 AAA S LMT DAY 50 10.0000
                STEP
                """);
        Order ioc = e.oms.orders.get("B b1");
        Order later = e.oms.orders.get("A s2");
        assertEquals(OrderState.Expired, ioc.state);
        assertEquals(50, ioc.cumQty);
        assertEquals(0, ioc.leaves);
        assertEquals(OrderState.Filled, e.oms.orders.get("A s1").state);
        assertEquals(OrderState.Acknowledged, later.state);
        assertEquals(0, later.cumQty);
        assertEquals(50, later.leaves);
        assertFalse(e.venue.restingByKey.containsKey("B b1"));
        assertTrue(e.venue.restingByKey.containsKey("A s2"));
        assertEquals(0, e.venue.restingByKey.get("A s2").cumQty);
    }

    @Test
    void fullIocIsFilled() {
        var e = Fixture.run("""
                SYM AAA 0.0100 1 1000000 100000000 10000
                ACCT A 1000000
                ACCT B 1000000
                NEW A s AAA S LMT DAY 40 10.0000
                STEP
                NEW B b AAA B LMT IOC 40 10.0000
                STEP
                """);
        assertEquals(OrderState.Filled, e.oms.orders.get("B b").state);
        assertEquals(40, e.oms.orders.get("B b").cumQty);
        assertFalse(e.venue.restingByKey.containsKey("B b"));
    }

    @Test
    void onlyDayLimitsRest() {
        var rnd = new Random(11);
        for (int trial = 0; trial < 20; trial++) {
            var e = new OrderDriver();
            e.submit("SYM AAA 0.0100 1 100000 100000000 10000");
            e.submit("ACCT A 1000000");
            e.submit("ACCT B 1000000");
            e.submit("NEW A s AAA S LMT DAY 20 10.0000");
            e.submit("STEP N");
            e.submit("NEW B b AAA B LMT DAY 20 10.0000");
            e.submit("STEP N");
            for (int i = 0; i < 10; i++) {
                char side = rnd.nextBoolean() ? 'B' : 'S';
                String acct = side == 'B' ? "B" : "A";
                int kind = rnd.nextInt(4);
                String type = kind == 0 ? "MKT" : "LMT";
                String tif = kind == 0 ? "IOC" : kind == 1 ? "IOC" : kind == 2 ? "FOK" : "DAY";
                long qty = 10L * (1 + rnd.nextInt(4));
                String px = type.equals("MKT") ? "-" : Price.format(100_000L + rnd.nextInt(3) * 100L);
                String id = "c" + trial + "x" + i;
                e.submit("NEW " + acct + " " + id + " AAA " + side + " " + type + " " + tif + " " + qty + " " + px);
                e.submit("STEP N");
                for (var r : e.venue.restingByKey.values()) {
                    assertEquals(OrderType.LMT, r.orderType);
                    assertEquals(TimeInForce.DAY, r.timeInForce);
                }
                for (Order o : e.oms.orders.values()) {
                    if (o.orderType != OrderType.LMT || o.timeInForce != TimeInForce.DAY) {
                        assertTrue(o.state.isTerminal(), o.toDumpLine());
                    }
                }
            }
        }
    }
}
