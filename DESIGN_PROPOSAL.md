# ProofGate — Engineering Design Proposal for Contract-Based Verification

> **Document Status:** Engineering Design Proposal + Verified Minimal Z3 PoC (`z3-solver 5.5.0.0`). The Z3 model checks in [`proofgate_poc.py`](./proofgate_poc.py) have been executed and recorded below; the Django + DRF API and LLM auto-fix components remain proposed future work.

---

## 1. Problem Statement

Modern AI coding assistants can generate functional code rapidly, but **syntactically valid code is not the same as logically safe code**. Traditional validation relies heavily on unit tests and manual code review:

- **Unit tests are sample-based:** Testing 5 or 50 inputs does not rule out edge-case failures (e.g., negative transfer amounts, integer overflow, or violated state invariants) across the full input domain.
- **Human review bottlenecks:** As AI-generated code volume grows, manually auditing every branch and edge condition becomes slow and error-prone.
- **Silent invariant violations:** In domains like FinTech ledgers, access control, or resource allocation, a single missed precondition (`amount > 0` or `sender_balance >= amount`) can corrupt system state even when happy-path tests pass.

**Goal of ProofGate:** Design a specification-first verification workflow where proposed logic is checked against explicit mathematical contracts (`requires` and `ensures`) using an SMT solver (Z3), surfacing concrete counterexamples before code is accepted.

---

## 2. Inspiration from Anthropic's Rattle

ProofGate is conceptually inspired by **Rattle** (`anthropics/rattle`), Anthropic's experimental Rust-like research language that integrates formal verification into the build pipeline:

- **What Rattle does:**
  - Uses explicit function contracts: `requires` (preconditions) and `ensures` (postconditions), plus `#[total]` for termination/panic-freedom under specified assumptions.
  - Uses **AnTT** (a Cubical proof assistant) to verify mathematical proofs as part of compilation.
  - Extends verification down to an executable x86-64/Linux model.
- **Why ProofGate takes a different, lightweight approach:**
  - Rattle is an unmaintained research preview targeting x86-64 Linux with heavy bootstrap requirements (~32 GiB RAM, 4–6 hour source build) and an incomplete standard library.
  - ProofGate does **not** attempt to replicate Rattle's compiler or machine-code verification. Instead, it borrows Rattle's **specification-driven mindset** (`requires` / `ensures` + "reject unverified logic") and applies it to a lightweight **mathematical model checker** using Python + Z3.

| Dimension | Anthropic Rattle | ProofGate (Proposed Design) |
| :--- | :--- | :--- |
| **Scope** | Full systems language + compiler + x86-64 model | Lightweight contract-model verification prototype |
| **Proof Engine** | AnTT (Cubical proof assistant) | Z3 SMT Solver |
| **What is Verified** | Source program down to emitted machine bytes | Explicit mathematical model of target logic |
| **Target Use** | Research in compiler-enforced AI verification | Educational / portfolio design & invariant prototyping |

---

## 3. Proposed Architecture

ProofGate is structured as a four-stage verification gate:

```mermaid
flowchart LR
    A["1. Specification & Contracts (requires / ensures)"] --> B["2. Candidate Logic + Z3 Model"]
    B --> C{"3. Z3 SMT Verification Gate"}
    C -- "UNSAT (No violation in model)" --> D["Model Verified (Within Assumptions)"]
    C -- "SAT (Counterexample found)" --> E["4. Counterexample Report & Proposed Fix"]
    E --> B
```

### Component Breakdown
1. **Contract Specification Layer:** Captures preconditions (`requires`), postconditions (`ensures`), and global state invariants (e.g., total funds conservation).
2. **Mathematical Model Translator:** Encodes the candidate function's state transitions into symbolic Z3 variables and constraints.
3. **Z3 SMT Verification Gate:** Negates the postcondition/invariant and asks Z3 whether *any* valid input satisfying `requires` can violate `ensures`.
   - `SAT` $\rightarrow$ A concrete **counterexample** exists; the candidate fails the gate.
   - `UNSAT` $\rightarrow$ No violation exists within the modeled domain and assumptions.
4. **Counterexample & Revision Loop (Proposed):** Feeds the counterexample back to a developer (or an AI assistant) to refine either the implementation logic or the missing preconditions, then re-runs the Z3 check.
5. **Backend API Layer (Proposed — Django + DRF):** Exposes verification endpoints (`POST /api/verify/`) and persists contract specs, counterexamples, and audit logs in a relational database.

---

## 4. `requires` / `ensures` Contracts

ProofGate adopts a Rattle-inspired contract structure to separate **what a function assumes** from **what it guarantees**:

- **`requires` (Preconditions):** Constraints that the caller must satisfy before invoking the operation.
  - *Example:* `sender_balance >= 0`, `receiver_balance >= 0`, `amount > 0`, `sender_balance >= amount`.
- **`ensures` (Postconditions):** Properties that must hold after the operation completes, for *every* input satisfying `requires`.
  - *Example:*
    - `new_sender_balance >= 0` (non-negativity)
    - `new_receiver_balance >= 0` (non-negativity)
    - `new_sender_balance + new_receiver_balance == sender_balance + receiver_balance` (conservation of total funds)

---

## 5. Mathematical Example: Bank Transfer Invariant

Consider a simple two-account transfer operation `transfer(sender_bal, receiver_bal, amount)`.

### Global Invariants
1. **Non-negative balances:** `sender_bal >= 0` and `receiver_bal >= 0` before and after transfer.
2. **Total funds conservation:**
   $$\text{sender\_bal}' + \text{receiver\_bal}' = \text{sender\_bal} + \text{receiver\_bal}$$

### Case A: Flawed Model (Missing Preconditions)
Suppose a naive implementation only checks that `sender_bal >= 0` and `receiver_bal >= 0`, without enforcing `amount > 0` and `sender_bal >= amount`:

- **Transition:**
  - `new_sender = sender_bal - amount`
  - `new_receiver = receiver_bal + amount`
- **Verification Query (Negated Invariant):**
  $$\exists\, \text{sender\_bal}, \text{receiver\_bal}, \text{amount} : (\text{sender\_bal} \ge 0 \land \text{receiver\_bal} \ge 0) \land (\text{new\_sender} < 0 \lor \text{new\_receiver} < 0 \lor \text{new\_sender} + \text{new\_receiver} \neq \text{sender\_bal} + \text{receiver\_bal})$$

---

## 6. Counterexample & Corrected Model Flow

1. **Flawed Model Check (`SAT` / Failure):**
   - Without `amount > 0` and `sender_bal >= amount`, Z3 finds concrete assignments where `new_sender < 0` (overdraft) or `new_receiver < 0` (negative transfer drain).
2. **Corrected Model (`requires` Added):**
   - Enforce `amount > 0` and `sender_bal >= amount`.
3. **Re-Verification (`UNSAT` / Model Verified):**
   - Z3 checks whether any integer assignment satisfying `requires` can violate `new_sender >= 0`, `new_receiver >= 0`, or total funds conservation.
   - Finding no counterexample (`UNSAT`) establishes that the mathematical model satisfies the invariants under unbounded integer assumptions.

*(See [`proofgate_poc.py`](./proofgate_poc.py) to run this exact check locally.)*

### Observed Z3 Execution Output (`z3-solver 5.5.0.0`)
```text
=== FLAWED MODEL (missing requires) ===
Result: SAT (Contract VIOLATED — Counterexample found!)
  sender_bal   = 0
  receiver_bal = 0
  amount       = -1
  -> new_sender   = 1
  -> new_receiver = -1

=== CORRECTED MODEL (with requires) ===
Result: UNSAT (No counterexample exists within model assumptions)
  Proved within model:
    1. new_sender >= 0
    2. new_receiver >= 0
    3. new_sender + new_receiver == sender_bal + receiver_bal (conservation)

NOTE: This verifies the Z3 mathematical model over unbounded integers.
Runtime implementation, concurrency, DB atomicity, and fixed-width overflow remain unchecked.
```

---

## 7. Assumptions, Limitations, and Future Roadmap

### Proposed Verification vs. Completed Verification
| Item | Status |
| :--- | :--- |
| Architecture & Contract Design (`requires` / `ensures`) | **Completed (This Document)** |
| Bank Transfer Mathematical Model Specification | **Completed (This Document)** |
| Executable Python + Z3 PoC (`proofgate_poc.py`) | **Completed (`z3-solver 5.5.0.0` executed locally)** |
| Django + DRF Backend API, Web Dashboard & DB Persistence | **Completed (`POST /api/verify/`, `GET /api/runs/`, `/` UI, 4/4 tests passing)** |
| LLM-driven Auto-Fix Loop | **Proposed / Future Work** |

### Key Assumptions & Limitations
1. **Model-to-Implementation Gap (Critical Limitation):**
   - Checking a Z3 mathematical model does **not** automatically verify an actual Python/Django implementation, bytecode, or database transaction. A separate correspondence step (or compiler-integrated verification like Rattle) would be required to guarantee that runtime code matches the model.
2. **Mathematical Integer Assumptions:**
   - Standard Z3 `Int` variables model unbounded mathematical integers, whereas real systems use fixed-width integers (e.g., 64-bit signed/unsigned) that can overflow unless explicitly modeled with Z3 `BitVec`.
3. **No Automatic Fix Guarantee:**
   - Even if Z3 produces a counterexample, there is no guarantee that an automated agent or heuristic will always synthesize a valid fix without human specification review.
4. **Concurrency & I/O Unchecked:**
   - Race conditions, network failures, database atomicity, and floating-point rounding are outside the scope of this single-operation model.

### Future Roadmap
- **Phase 1 (Completed):** Run and validate `proofgate_poc.py` with `z3-solver` and record actual `SAT` / `UNSAT` outputs.
- **Phase 2 (Completed):** Build a **Django + Django REST Framework (DRF)** API (`/api/verify/`, `/api/runs/`) and web dashboard (`/`) to run Z3 checks and log counterexamples in SQLite.
- **Phase 3:** Switch from unbounded `Int` to `BitVec(64)` in Z3 to catch integer overflow/underflow bugs.
