# ProofGate

**ProofGate** is an Engineering Design Proposal, Z3 SMT prototype, and Django REST Framework (DRF) web application for **contract-based mathematical verification**, inspired by Anthropic's experimental [Rattle](https://github.com/anthropics/rattle) language.

> **Honest Scope:** ProofGate does **not** replicate Rattle's compiler or x86-64 machine-code verification. It demonstrates how explicit `requires` / `ensures` contracts can be checked against a **mathematical model** using the Z3 SMT solver, surfacing concrete counterexamples before code is accepted.

---

## What's Included

- [`DESIGN_PROPOSAL.md`](./DESIGN_PROPOSAL.md) — Engineering Design Proposal (Problem Statement, Rattle Inspiration, Architecture, Contracts, Bank Transfer Model, Observed Z3 Output, Assumptions & Limitations).
- [`proofgate_poc.py`](./proofgate_poc.py) — Standalone Python + Z3 proof-of-concept demonstrating counterexample discovery (`SAT`) and invariant verification (`UNSAT`).
- **Django + DRF Backend (`config/`, `verifier/`):**
  - `GET /` — Interactive ProofGate Web Dashboard ([`verifier/templates/verifier/index.html`](./verifier/templates/verifier/index.html)) to run Z3 checks and inspect recent verification runs.
  - `POST /api/verify/` — Runs Z3 contract verification (`bank_transfer`), persists the result in `VerificationRun`, and returns `SAT` counterexamples or `UNSAT` proved invariants.
  - `GET /api/runs/` — Lists persisted verification runs.
  - `/admin/` — Django Admin interface for inspecting `VerificationRun` audit logs.
- [`requirements.txt`](./requirements.txt) — Python dependencies (`z3-solver`, `django`, `djangorestframework`).

---

## Quick Start

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply database migrations
python manage.py migrate

# 4. Run automated API tests
python manage.py test

# 5. Start the web server
python manage.py runserver
```

Open **`http://127.0.0.1:8000/`** in your browser to use the ProofGate dashboard, or run the standalone PoC:

```powershell
python proofgate_poc.py
```

---

## API Usage

### `POST /api/verify/`

Request (flawed model without preconditions):
```json
{
  "contract_name": "bank_transfer",
  "enforce_preconditions": false
}
```

Response (`201 Created`, `SAT` counterexample):
```json
{
  "id": 1,
  "contract_name": "bank_transfer",
  "enforce_preconditions": false,
  "status": "SAT",
  "verified": false,
  "counterexample": {
    "sender_bal": 0,
    "receiver_bal": 0,
    "amount": 1,
    "new_sender": -1,
    "new_receiver": 1
  },
  "proved_invariants": [],
  "created_at": "2026-12-22T06:18:47.504025Z",
  "assumptions_note": "Verifies the Z3 mathematical model over unbounded integers. Runtime implementation, concurrency, DB atomicity, and fixed-width overflow remain unchecked."
}
```

Request (corrected model with preconditions):
```json
{
  "contract_name": "bank_transfer",
  "enforce_preconditions": true
}
```
Returns `"status": "UNSAT"`, `"verified": true`, and `"proved_invariants"`.

### `GET /api/runs/`
Returns the list of persisted `VerificationRun` records ordered by most recent first.
