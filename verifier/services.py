"""Z3 verification service layer for ProofGate."""

from typing import Any

from z3 import And, Int, Not, Solver, sat, unsat


ASSUMPTIONS_NOTE = (
    "Verifies the Z3 mathematical model over unbounded integers. "
    "Runtime implementation, concurrency, DB atomicity, and fixed-width overflow remain unchecked."
)


def verify_bank_transfer(
    enforce_preconditions: bool = True,
    sender_bal_val: int | None = None,
    receiver_bal_val: int | None = None,
    amount_val: int | None = None,
) -> dict[str, Any]:
    """Verify the bank transfer contract in Z3 and return a structured result."""
    solver = Solver()

    sender_bal = Int("sender_bal")
    receiver_bal = Int("receiver_bal")
    amount = Int("amount")

    requires_clauses = [
        sender_bal >= 0,
        receiver_bal >= 0,
    ]

    if enforce_preconditions:
        requires_clauses.extend([
            amount > 0,
            sender_bal >= amount,
        ])

    new_sender = sender_bal - amount
    new_receiver = receiver_bal + amount

    ensures_clause = And(
        new_sender >= 0,
        new_receiver >= 0,
        new_sender + new_receiver == sender_bal + receiver_bal,
    )

    # Custom concrete input check mode
    if sender_bal_val is not None and receiver_bal_val is not None and amount_val is not None:
        solver.add(
            sender_bal == sender_bal_val,
            receiver_bal == receiver_bal_val,
            amount == amount_val,
            And(*requires_clauses),
            ensures_clause,
        )
        is_valid = solver.check() == sat
        computed = {
            "sender_bal": sender_bal_val,
            "receiver_bal": receiver_bal_val,
            "amount": amount_val,
            "new_sender": sender_bal_val - amount_val,
            "new_receiver": receiver_bal_val + amount_val,
        }
        return {
            "contract_name": "bank_transfer",
            "enforce_preconditions": enforce_preconditions,
            "status": "UNSAT" if is_valid else "SAT",
            "verified": is_valid,
            "counterexample": None if is_valid else computed,
            "proved_invariants": [
                f"new_sender = {computed['new_sender']} (>= 0)",
                f"new_receiver = {computed['new_receiver']} (>= 0)",
                "total funds conserved",
            ] if is_valid else [],
            "assumptions_note": ASSUMPTIONS_NOTE,
        }

    # Universal Z3 verification mode (checks all possible integers)
    solver.add(And(*requires_clauses))
    solver.add(Not(ensures_clause))
    result = solver.check()

    if result == sat:
        model = solver.model()
        s_val = model[sender_bal].as_long()
        r_val = model[receiver_bal].as_long()
        a_val = model[amount].as_long()
        return {
            "contract_name": "bank_transfer",
            "enforce_preconditions": enforce_preconditions,
            "status": "SAT",
            "verified": False,
            "counterexample": {
                "sender_bal": s_val,
                "receiver_bal": r_val,
                "amount": a_val,
                "new_sender": s_val - a_val,
                "new_receiver": r_val + a_val,
            },
            "proved_invariants": [],
            "assumptions_note": ASSUMPTIONS_NOTE,
        }

    if result == unsat:
        return {
            "contract_name": "bank_transfer",
            "enforce_preconditions": enforce_preconditions,
            "status": "UNSAT",
            "verified": True,
            "counterexample": None,
            "proved_invariants": [
                "new_sender >= 0",
                "new_receiver >= 0",
                "new_sender + new_receiver == sender_bal + receiver_bal",
            ],
            "assumptions_note": ASSUMPTIONS_NOTE,
        }

    return {
        "contract_name": "bank_transfer",
        "enforce_preconditions": enforce_preconditions,
        "status": "UNKNOWN",
        "verified": False,
        "counterexample": None,
        "proved_invariants": [],
        "assumptions_note": ASSUMPTIONS_NOTE,
    }


CONTRACTS = {
    "bank_transfer": verify_bank_transfer,
}


def run_contract_verification(
    contract_name: str = "bank_transfer",
    enforce_preconditions: bool = True,
    sender_bal: int | None = None,
    receiver_bal: int | None = None,
    amount: int | None = None,
) -> dict[str, Any]:
    """Dispatch contract verification by name."""
    verifier_fn = CONTRACTS.get(contract_name)
    if verifier_fn is None:
        raise ValueError(f"Unsupported contract: {contract_name}")
    return verifier_fn(
        enforce_preconditions=enforce_preconditions,
        sender_bal_val=sender_bal,
        receiver_bal_val=receiver_bal,
        amount_val=amount,
    )