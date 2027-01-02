----------------------------- MODULE Delivery -----------------------------
EXTENDS Naturals

VARIABLES sent, outcome, deliveries

Init ==
    /\ sent = FALSE
    /\ outcome = "ready"
    /\ deliveries = 0

Fail ==
    /\ ~sent
    /\ outcome' = "retry"
    /\ UNCHANGED <<sent, deliveries>>

Send ==
    /\ sent' = TRUE
    /\ outcome' = IF sent THEN "duplicate" ELSE "delivered"
    /\ deliveries' = IF outcome' = "delivered" THEN deliveries + 1 ELSE deliveries

Next == Fail \/ Send

single_delivery == /\ deliveries <= 1
                   /\ sent = (deliveries = 1)
=============================================================================
