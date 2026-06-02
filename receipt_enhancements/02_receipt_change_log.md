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
