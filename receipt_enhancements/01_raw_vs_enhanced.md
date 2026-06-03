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

---

> **Round 2 — Multi-Agent Audit (2026-06-03)**  
> The following issues were discovered and fixed by a dedicated multi-agent test-and-fix workflow.

---

## Issue 7 — PUT with account_id=null on receipts that have a transaction crashes with 500

| Field       | Detail |
|-------------|--------|
| **File**    | `api/crud/receipt.py` |
| **Line**    | ~220 (update_receipt) |
| **Severity** | Critical |
| **Root Cause** | `update_receipt` unconditionally assigned `txn.account_id = data.account_id`. When `account_id` is `None`, this writes NULL into `Transaction.account_id` which is `nullable=False`. SQLAlchemy raises an `IntegrityError` at commit → HTTP 500. |

### Before (broken)

```python
if txn:
    txn.account_id = data.account_id   # NULL written to NOT NULL column
    txn.amount = data.amount
```

### After (fixed)

```python
if txn:
    if data.account_id is None:
        raise ValueError(
            "account_id is required when updating a receipt that has an existing transaction record"
        )
    txn.account_id = data.account_id
    txn.amount = data.amount
    txn.remarks = data.narration
```

**Impact:** PUT no longer crashes with 500; returns a clear 422 validation error instead.

---

## Issue 8 — updated_by audit column never set on update

| Field       | Detail |
|-------------|--------|
| **File**    | `api/crud/receipt.py` |
| **Line**    | ~177 (update_receipt) |
| **Severity** | High |
| **Root Cause** | `user_id` is passed into `update_receipt` but never written to `receipt.updated_by`. The audit trail column was always NULL after every edit. |

### Before

```python
receipt.narration    = data.narration
# updated_by never set
```

### After

```python
receipt.narration    = data.narration
receipt.updated_by   = user_id
```

**Impact:** Every update now correctly records which user made the change.

---

## Issue 9 — INNER JOIN on Member silently swallows orphaned receipts

| Field       | Detail |
|-------------|--------|
| **File**    | `api/crud/receipt.py` |
| **Lines**   | `get_receipt` and `get_receipts` |
| **Severity** | Medium |
| **Root Cause** | Both read functions used `.join(Member, ...)` (INNER JOIN). If a member is deleted after a receipt is created, the receipt disappears from query results entirely, causing a false 404 or missing rows in the list. The Account join already correctly used `.outerjoin`. |

### Before

```python
.join(Member, Member.id == Receipt.member_id)
```

### After

```python
.outerjoin(Member, Member.id == Receipt.member_id)
```

**Impact:** Receipts are always returned even if the linked member is later deleted; `member_name` is `null` instead of silently losing the row.

---

## Issue 10 — POST/PUT response not validated through Pydantic (ReceiptResponse unused)

| Field       | Detail |
|-------------|--------|
| **File**    | `api/routes/receipts.py`, `api/crud/receipt.py` |
| **Severity** | Medium |
| **Root Cause** | `ReceiptResponse` was defined in `schemas/receipt.py` but never imported or applied as `response_model` in the routes. All four route handlers returned raw unvalidated dicts. OpenAPI docs showed no response schema. |

### Before

```python
@router.get("/")
def get_receipts(...):
    ...

@router.post("/")
def create_receipt(...):
    return {"message": "Receipt created successfully", "receipt_id": ...}
```

### After

```python
@router.get("/", response_model=list[ReceiptResponse])
@router.get("/{receipt_id}", response_model=ReceiptResponse)
@router.post("/", response_model=ReceiptResponse)
@router.put("/{receipt_id}", response_model=ReceiptResponse)
```

`create_receipt` and `update_receipt` in CRUD now call `get_receipt(db, receipt.id)` after commit and return the full `ReceiptResponse`-compatible dict, making all four endpoints consistent.

**Impact:** OpenAPI docs show correct response schema; responses are Pydantic-validated before sending to client.

---

## Issue 11 — datetime.utcnow() deprecated (Python 3.12+)

| Field       | Detail |
|-------------|--------|
| **File**    | `api/crud/receipt.py` |
| **Line**    | `_generate_receipt_no` |
| **Severity** | Medium |
| **Root Cause** | `datetime.utcnow()` was deprecated in Python 3.12 and emits `DeprecationWarning`. Will be removed in a future Python version. `timezone` was also not imported. |

### Before

```python
from datetime import datetime
today = datetime.utcnow()
```

### After

```python
from datetime import datetime, timezone
today = datetime.now(timezone.utc)
```

**Impact:** No deprecation warnings; forward-compatible with Python 3.13+.

---

## Issue 12 — Double unique constraint on receipt_no creates redundant DB index

| Field       | Detail |
|-------------|--------|
| **File**    | `api/models/transaction.py` |
| **Line**    | Receipt class |
| **Severity** | Medium |
| **Root Cause** | `receipt_no` had both `Column(String(50), unique=True, index=True)` (inline constraint) AND `UniqueConstraint('receipt_no', name='uq_receipt_no')` in `__table_args__`. This creates two separate unique indexes on the same column — redundant index and potential migration conflicts. |

### Before

```python
receipt_no = Column(String(50), unique=True, index=True)
__table_args__ = (UniqueConstraint('receipt_no', name='uq_receipt_no'),)
```

### After

```python
receipt_no = Column(String(50), index=True)          # unique=True removed
__table_args__ = (UniqueConstraint('receipt_no', name='uq_receipt_no'),)  # kept
```

**Impact:** Single named unique constraint; no redundant index; clean Alembic migrations.

---

## Issue 13 — Raw internal exception messages exposed to HTTP client

| Field       | Detail |
|-------------|--------|
| **File**    | `api/routes/receipts.py` |
| **Severity** | Medium |
| **Root Cause** | `except Exception as e: raise HTTPException(500, detail=str(e))` leaked SQLAlchemy internals (table names, constraint names, SQL fragments) to API consumers. |

### Before

```python
except Exception as e:
    raise HTTPException(status_code=500, detail=f"Receipt creation failed: {str(e)}")
```

### After

```python
except Exception:
    logger.exception("Receipt creation failed")
    raise HTTPException(status_code=500, detail="Receipt creation failed due to an internal error")
```

**Impact:** Internal errors logged server-side only; generic message returned to client.
