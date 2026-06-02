# Receipt Module — Database Changes

> Agent: PostgreSQL Database Specialist + SQL Migration Auditor  
> Date: 2026-06-03

---

## Verdict

The existing SQL dump files (`societydata.sql`, `all_inserts.sql`) are **partially** sufficient.  
They create all required tables and seed essential reference data (ledgers, account_types, members).  
However, they must be followed by `receipt_backend_setup/receipts_migration.sql` to add columns that  
the ORM model references but the schema dump omits.

---

## Table: `ledgers`

**Problem:** societydata.sql creates this table with only 8 columns. The ORM `Ledger` model maps 20 columns. Any SQLAlchemy query fails with `column "account_type" does not exist`.

| Column Added | Type | Default | Reason |
|-------------|------|---------|--------|
| `account_type` | VARCHAR(20) | NULL | ORM model column; used by account module queries |
| `category` | VARCHAR(30) | NULL | ORM model column; classifies ledger (BANK/MEMBER/LOAN/etc.) |
| `entity_id` | INTEGER | NULL | ORM model column; links ledger to a specific entity |
| `branch_id` | INTEGER | NULL | ORM model column; branch scoping |
| `nature` | VARCHAR(10) | NULL | ORM model column; DEBIT or CREDIT normal balance |
| `allow_transaction` | BOOLEAN | TRUE | ORM model column; controls if ledger accepts direct postings |
| `schedule_code` | VARCHAR(5) | NULL | ORM model column; for regulatory schedules |
| `opening_balance` | NUMERIC(15,2) | 0 | ORM model column; trial balance import |
| `opening_balance_type` | VARCHAR(5) | NULL | ORM model column; DR or CR |
| `is_system` | BOOLEAN | FALSE | ORM model column; marks system-generated ledgers |
| `is_active` | BOOLEAN | TRUE | ORM model column; soft-delete flag |
| `remarks` | TEXT | NULL | ORM model column; notes |

**Migration statement:**  
```sql
ALTER TABLE public.ledgers ADD COLUMN IF NOT EXISTS account_type VARCHAR(20), ...
```
All columns use `ADD COLUMN IF NOT EXISTS` — safe to re-run.

---

## Table: `receipts`

**Problem:** The societydata.sql `receipts` table does not have `status`, `updated_by`, or `updated_at`. The ORM model now defines these (added as part of this fix).

| Column Added | Type | Default | Reason |
|-------------|------|---------|--------|
| `status` | VARCHAR(20) | `'POSTED'` | Receipt lifecycle state (POSTED/CANCELLED/LOCKED) |
| `updated_by` | INTEGER | NULL | FK → users.id; who last edited the receipt |
| `updated_at` | TIMESTAMP | NULL | Auto-updated on edit |

**Migration statement:**
```sql
ALTER TABLE public.receipts
    ADD COLUMN IF NOT EXISTS status     VARCHAR(20) DEFAULT 'POSTED',
    ADD COLUMN IF NOT EXISTS updated_by INTEGER REFERENCES users(id),
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP;
```

---

## Table: `member_ledgers`

**Problem:** ORM model has `created_at` column; some schema versions omit it.

| Column Added | Type | Default | Reason |
|-------------|------|---------|--------|
| `created_at` | TIMESTAMP | `now()` | ORM model column |

---

## Constraint: `uq_receipt_no` on `receipts`

The ORM model declares `UniqueConstraint("receipt_no", name="uq_receipt_no")`. The SQL dump does not create this constraint explicitly. The migration adds it with a guard if it doesn't already exist.

---

## Objects NOT Required (No Action Needed)

| Object | Reason |
|--------|--------|
| `journal_entries` | Schema matches ORM model exactly |
| `journal_details` | Schema matches ORM model exactly |
| `transactions` | Schema matches ORM model exactly |
| `members` | Schema matches ORM model — `ledger_id` already present |
| Sequences for all tables | Defined correctly in societydata.sql |
| Foreign keys between receipts and members/accounts/users/journal_entries | Already defined in ORM via `ForeignKey(...)` |

---

## Tables That Do NOT Exist and Were NOT Created

| Table | Action |
|-------|--------|
| `receipt_audit_log` | **Removed** from the call chain. Not required for core receipt functionality. Future enhancement. |

---

## Summary

No destructive changes were made.  
All changes use `ADD COLUMN IF NOT EXISTS` — the migration is idempotent and safe to re-run.  
The migration must be run once after restoring from societydata.sql + all_inserts.sql.
