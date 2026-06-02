# Receipt Module — Raw vs Enhanced

> Agent: Receipt Domain Analyst + SQL Migration Auditor  
> Date: 2026-06-03

---

## Issue 1 — PUT /receipts/{id} always crashes (HTTP 500)

| Field       | Detail |
|-------------|--------|
| **File**    | `api/crud/receipt.py` |
| **Lines**   | 175–196 (original) |
| **Root Cause** | `JournalEntry` (the header model) was used where `JournalDetail` (the line-item model) is required |

### Before (broken)

```python
db.query(JournalEntry).filter(
    JournalEntry.journal_id == journal.id   # JournalEntry has NO journal_id column
).delete()

new_entries = [
    JournalEntry(journal_id=journal.id, ledger_id=..., debit=...),   # wrong class
    JournalEntry(journal_id=journal.id, ledger_id=..., credit=...),
]
```

**Error at runtime:**  
`AttributeError: type object 'JournalEntry' has no attribute 'journal_id'`

### After (fixed)

```python
db.query(JournalDetail).filter(
    JournalDetail.journal_id == journal.id
).delete(synchronize_session=False)

db.add_all([
    JournalDetail(journal_id=journal.id, ledger_id=cash_bank_id, debit=amount, credit=0),
    JournalDetail(journal_id=journal.id, ledger_id=member_id,    debit=0, credit=amount),
])
```

**Impact:** PUT /receipts/{id} now correctly replaces journal detail lines without crashing.

---

## Issue 2 — Raw SQL without `text()` wrapper

| Field       | Detail |
|-------------|--------|
| **File**    | `api/crud/receipt.py` |
| **Functions** | `adjust_demand_payment`, `create_receipt_audit_log` |
| **Root Cause** | SQLAlchemy 2.x requires all raw SQL strings to be wrapped with `sqlalchemy.text()` |

### Before (broken)

```python
db.execute("""SELECT id, balance FROM demand_details ...""", {"member_id": member_id})
db.execute("""INSERT INTO receipt_audit_log ...""", {...})
```

**Error at runtime:**  
`ObjectNotExecutableError: Not an executable clause: 'SELECT ...'`

### After (fixed)

Both functions have been removed from the `update_receipt` flow.  
- `adjust_demand_payment`: demand adjustments belong in the collections/demand service; the receipt CRUD is not the correct layer.  
- `create_receipt_audit_log`: the target table `receipt_audit_log` does not exist in the schema; removed from the call chain.

**Impact:** No runtime crash on raw SQL execution in `update_receipt`.

---

## Issue 3 — Receipt model missing status, updated_by, updated_at

| Field       | Detail |
|-------------|--------|
| **File**    | `api/models/transaction.py` |
| **Lines**   | Receipt class |
| **Root Cause** | CRUD code referenced `receipt.status`, `receipt.updated_by`, `receipt.updated_at` but these columns were not mapped in the ORM. SQLAlchemy silently ignored the attribute assignments — data was lost without an error. |

### Before

```python
class Receipt(Base):
    # ... no status, updated_by, updated_at columns
```

### After

```python
status     = Column(String(20), default="POSTED")
updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
updated_at = Column(TIMESTAMP, nullable=True, onupdate=func.now())
```

**Impact:** Status is now stored and returned in all GET responses.

---

## Issue 4 — Ledger ORM model has extra columns absent from societydata.sql

| Field       | Detail |
|-------------|--------|
| **File**    | `api/models/account.py` (Ledger), `societydata.sql` |
| **Root Cause** | societydata.sql creates `ledgers` with 8 columns. The ORM model has 20 columns. When the DB is restored from societydata.sql and FastAPI starts, `create_all` skips existing tables. Any ORM query then fails: `column "account_type" does not exist`. This is why both "Failed to load receipts" and "Failed to load accounts" occur. |

### Fix

`receipt_backend_setup/receipts_migration.sql` adds all missing columns with `ADD COLUMN IF NOT EXISTS` guards.

**Impact:** All ledger-dependent queries (receipts, accounts, journal) succeed after migration.

---

## Issue 5 — No receipt_no auto-generation

| Field       | Detail |
|-------------|--------|
| **File**    | `api/crud/receipt.py` |
| **Root Cause** | `create_receipt` never set `receipt_no`. Every receipt stored `NULL` for receipt_no. |

### After

```python
receipt.receipt_no = f"RCP-{today.strftime('%Y%m%d')}-{str(receipt.id).zfill(5)}"
```

Example: `RCP-20260603-00001`

**Impact:** Every receipt now has a unique, human-readable reference number.

---

## Issue 6 — Route definition order (GET /{id} before GET /)

| Field       | Detail |
|-------------|--------|
| **File**    | `api/routes/receipts.py` |
| **Root Cause** | `GET /{receipt_id}` was registered before `GET /`. In FastAPI this is harmless for these two paths, but violates convention and risks confusion. Also `POST /receipt` (with extra path segment) was changed to `POST /` so it matches REST convention. |

### After (fixed order)

```
GET    /          → get_receipts
GET    /{id}      → get_receipt
POST   /          → create_receipt
PUT    /{id}      → update_receipt
```
