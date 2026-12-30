---------------------------- MODULE Retry ----------------------------
EXTENDS Naturals
CONSTANT Atomic
VARIABLES phase, effects
Workers == 1..2

Init == /\ phase = [i \in Workers |-> "fresh"]
        /\ effects = 0

Read(i) == /\ phase[i] = "fresh"
           /\ phase' = [phase EXCEPT ![i] = IF effects = 0 THEN "pending" ELSE "done"]
           /\ UNCHANGED effects

Commit(i) == /\ phase[i] = "pending"
             /\ phase' = [phase EXCEPT ![i] = "done"]
             /\ effects' = IF Atomic /\ effects > 0 THEN effects ELSE effects + 1

Finished == \A i \in Workers : phase[i] = "done"
Next == \/ \E i \in Workers : Read(i) \/ Commit(i)
        \/ (Finished /\ UNCHANGED <<phase, effects>>)

AtMostOnce == effects <= 1
Completion == Finished => effects > 0
=====================================================================
