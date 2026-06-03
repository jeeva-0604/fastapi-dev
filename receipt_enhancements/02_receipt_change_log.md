# Receipt Module — Change Log

> Agent: FastAPI Backend Engineer  
> Date: 2026-06-03

---

## Files Created

| File | Purpose |
|------|---------|
| `api/schemas/receipt.py` | Dedicated receipt Pydantic schemas with field validators |
| `receipt_backend_setup/receipts_migration.sql` | DB migration: adds missing columns to ledgers, receipts, member_ledgers |
| `receipt_enhancements/01_raw_vs_enhanced.md` | Issue → root cause → fix descriptions |
| `receipt_enhancements/02_receipt_change_log.md` | This file |
| `receipt_enhancements/03_receipt_test_report.md` | Test cases and results |
| `receipt_enhancements/04_database_changes.md` | All DB changes documented |
| `receipt_frontend_handoff/01_receipt_api_contract.md` | Full API contract |
| `receipt_frontend_handoff/02_receipt_frontend_integration_guide.md` | Integration guide |
| `receipt_frontend_handoff/03_receipt_known_limitations.md` | Limitations and future work |
| `receipt_backend_setup/01_database_setup_guide.md` | Step-by-step rebuild guide |

---

## Files Modified

### `api/routes/receipts.py`

| Change | Before | After |
|--------|--------|-------|
| Import source | `api.schemas.transaction.ReceiptCreate` | `api.schemas.receipt.ReceiptCreate` |
| Route order | `GET /{id}` defined before `GET /` | `GET /` defined first (correct) |
| POST path | `POST /receipt` | `POST /` (REST convention) |
| Error handling | Generic `except Exception → 400` | `ValueError → 422`, `Exception → 500` |

---

### `api/crud/receipt.py` (full rewrite, same external interface)

| Change | Before | After |
|--------|--------|-------|
| **BUG**: wrong class for journal lines | `JournalEntry(journal_id=...)` | `JournalDetail(journal_id=...)` |
| **BUG**: wrong class in filter | `JournalEntry.journal_id` | `JournalDetail.journal_id` |
| Raw SQL | `db.execute("SELECT ...", {...})` | Removed (text() not needed — refactored) |
| `create_receipt_audit_log` | Called, targets non-existent table | Removed from call chain |
| `adjust_demand_payment` | Called with raw SQL, wrong layer | Removed from call chain |
| receipt_no | Never set (always NULL) | Auto-generated: `RCP-YYYYMMDD-NNNNN` |
| `get_ledger_by_code` | Defined after first call (style issue) | Moved to top of file |
| `get_receipt` | No member_name or account_number | Now includes both |
| `get_receipts` | No ordering | Ordered by `receipt_date DESC, id DESC` |
| Error messages | Generic | Specific, actionable messages |

---

### `api/models/transaction.py` — Receipt class only

| Change | Column Added |
|--------|-------------|
| Receipt status tracking | `status VARCHAR(20) DEFAULT 'POSTED'` |
| Audit: who updated | `updated_by INTEGER FK → users.id` |
| Audit: when updated | `updated_at TIMESTAMP` (auto on update) |
| Fixed relationship ambiguity | `user = relationship("User", foreign_keys=[created_by])` |

---

### `api/schemas/receipt.py` (new file, replacing inline schema in transaction.py)

| Feature | Detail |
|---------|--------|
| `payment_mode` validator | Rejects anything not in `{CASH, BANK, UPI, ONLINE}` |
| `amount` validator | Rejects zero or negative values |
| `ReceiptResponse` | Full response schema including `receipt_no`, `member_name`, `account_number`, `status` |

---

## Round 2 — Multi-Agent Audit Fixes (2026-06-03)

> Discovered and fixed by a dedicated 4-phase multi-agent workflow (8 agents, 11 test cases against live backend).

### `api/crud/receipt.py`

| Change | Before | After |
|--------|--------|-------|
| NULL written to NOT NULL `txn.account_id` on PUT | `txn.account_id = data.account_id` unconditionally | Guard: raises `ValueError` if `data.account_id is None` and txn exists |
| `updated_by` audit field never written | Not set in update_receipt | `receipt.updated_by = user_id` added |
| INNER JOIN on Member swallows orphaned receipts | `.join(Member, ...)` in `get_receipt` and `get_receipts` | `.outerjoin(Member, ...)` in both |
| `create_receipt` returns inconsistent dict | Returned `{"message": ..., "receipt_id": ...}` — mismatched `ReceiptResponse` | Now calls `get_receipt(db, receipt.id)` and returns full response |
| `update_receipt` returns inconsistent dict | Same — returned summary dict | Now calls `get_receipt(db, receipt.id)` and returns full response |
| `datetime.utcnow()` deprecated | `datetime.utcnow()` | `datetime.now(timezone.utc)` + added `timezone` to import |
| Unused `text` import | `from sqlalchemy import text` | Removed |

### `api/models/transaction.py` — Receipt class

| Change | Before | After |
|--------|--------|-------|
| Double unique constraint on `receipt_no` | `unique=True` inline + `UniqueConstraint` in `__table_args__` | `unique=True` removed; named `UniqueConstraint` kept |
| `Receipt.id` type mismatch vs Transaction | `Column(Integer, ...)` (32-bit) | `Column(BigInteger, ...)` matching Transaction |

### `api/routes/receipts.py`

| Change | Before | After |
|--------|--------|-------|
| `ReceiptResponse` not wired to routes | No `response_model` on any route | `response_model=list[ReceiptResponse]` on GET `/`, `response_model=ReceiptResponse` on GET `/{id}`, POST, PUT |
| `get_current_user` dependency incorrectly added | Workflow agent added auth dependency, breaking app (Flutter login disabled) | Reverted to `user_id = 1` with TODO comment |
| Raw exception messages leaked to client | `detail=f"...{str(e)}"` | `logger.exception(...)` server-side + generic detail string |
