"""ProofGate PoC — Contract-based verification of a bank transfer model using Z3.

Demonstrates:
1. Counterexample discovery (SAT) when preconditions are missing.
2. Total funds conservation check.
3. Re-verification (UNSAT) after adding explicit `requires` preconditions.
4. Clear reporting of what is proved vs. what remains unchecked.
"""

from z3 import And, Int, Not, Or, Solver, sat, unsat


def verify_transfer_model(enforce_preconditions: bool) -> None:
    """Check bank transfer invariants against a mathematical model in Z3."""
    solver = Solver()

    sender_bal = Int("sender_bal")
    receiver_bal = Int("receiver_bal")
    amount = Int("amount")

    # Initial valid state assumption
    requires_clauses = [
        sender_bal >= 0,
        receiver_bal >= 0,
    ]

    if enforce_preconditions:
        # Corrected contract preconditions (`requires`)
        requires_clauses.extend([
            amount > 0,
            sender_bal >= amount,
        ])

    solver.add(And(*requires_clauses))

    # State transition
    new_sender = sender_bal - amount
    new_receiver = receiver_bal + amount

    # Postconditions & global invariants (`ensures`)
    ensures_clause = And(
        new_sender >= 0,
        new_receiver >= 0,
        new_sender + new_receiver == sender_bal + receiver_bal,
    )

    # Ask Z3 if ANY valid input can violate `ensures`
    solver.add(Not(ensures_clause))

    result = solver.check()
    mode = "CORRECTED MODEL (with requires)" if enforce_preconditions else "FLAWED MODEL (missing requires)"
    print(f"=== {mode} ===")

    if result == sat:
        model = solver.model()
        s_val = model[sender_bal].as_long()
        r_val = model[receiver_bal].as_long()
        a_val = model[amount].as_long()
        print("Result: SAT (Contract VIOLATED — Counterexample found!)")
        print(f"  sender_bal   = {s_val}")
        print(f"  receiver_bal = {r_val}")
        print(f"  amount       = {a_val}")
        print(f"  -> new_sender   = {s_val - a_val}")
        print(f"  -> new_receiver = {r_val + a_val}")
    elif result == unsat:
        print("Result: UNSAT (No counterexample exists within model assumptions)")
        print("  Proved within model:")
        print("    1. new_sender >= 0")
        print("    2. new_receiver >= 0")
        print("    3. new_sender + new_receiver == sender_bal + receiver_bal (conservation)")
    else:
        print(f"Result: {result} (Solver could not decide)")
    print()


if __name__ == "__main__":
    verify_transfer_model(enforce_preconditions=False)
    verify_transfer_model(enforce_preconditions=True)
    print("NOTE: This verifies the Z3 mathematical model over unbounded integers.")
    print("Runtime implementation, concurrency, DB atomicity, and fixed-width overflow remain unchecked.")
