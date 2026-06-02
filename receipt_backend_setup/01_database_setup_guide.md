# Receipt Module — Database Setup Guide

> Agent: Documentation Engineer + PostgreSQL Database Specialist  
> Date: 2026-06-03

---

## Prerequisites

| Tool | Version |
|------|---------|
| PostgreSQL | 18.x |
| Python | 3.11+ |
| pip packages | See `requirements.txt` |
| psql | Available in PATH |

---

## Option A — Fresh Database (Recommended)

Use this when rebuilding from scratch.

### Step 1 — Create the database

```sql
-- Connect as postgres superuser
CREATE DATABASE credit_society
    WITH ENCODING = 'UTF8'
    LOCALE_PROVIDER = libc
    LOCALE = 'English_India.1252';
```

### Step 2 — Restore schema (tables, sequences, constraints)

```bash
psql -U postgres -d credit_society -f societydata.sql
```

This creates all tables including: `receipts`, `journal_entries`, `journal_details`, `members`, `ledgers`, `accounts`, `transactions`, etc.

### Step 3 — Load seed / reference data

```bash
psql -U postgres -d credit_society -f all_inserts.sql
```

This inserts:
- Ledger chart of accounts (codes 1000–5203)
- Account types (Thrift, Loan, FD, RD)
- Sample members

### Step 4 — Run the receipt module migration

```bash
psql -U postgres -d credit_society -f receipt_backend_setup/receipts_migration.sql
```

**What this does:**
- Adds 12 missing columns to `ledgers` table (required for ORM queries to work)
- Adds `status`, `updated_by`, `updated_at` to `receipts` table
- Adds `created_at` to `member_ledgers`
- Adds `uq_receipt_no` unique constraint
- Backfills `status = 'POSTED'` on any pre-existing receipts

**Expected output:**
```
ALTER TABLE
ALTER TABLE
DO
ALTER TABLE
UPDATE
UPDATE
            result
------------------------------------------
 Receipt module migration completed successfully.
(1 row)
```

---

## Option B — Existing Database (Schema Already Loaded)

Use this when the DB exists but needs the schema aligned.

Just run step 4 only:

```bash
psql -U postgres -d credit_society -f receipt_backend_setup/receipts_migration.sql
```

The migration uses `ADD COLUMN IF NOT EXISTS` everywhere — it is safe to run multiple times.

---

## Step 5 — Verify tables

```sql
-- Connect to the DB
\c credit_society

-- Verify receipts has all required columns
\d receipts
-- Expected columns: id, receipt_no, receipt_date, member_id, account_id,
--                   amount, payment_mode, reference_no, narration, journal_id,
--                   created_by, created_at, status, updated_by, updated_at

-- Verify ledgers has the new columns
\d ledgers
-- Expected: account_type, category, entity_id, branch_id, nature,
--           allow_transaction, schedule_code, opening_balance, etc.

-- Verify seed ledgers exist
SELECT id, name, code FROM ledgers WHERE code IN ('1101','1102','1103') ORDER BY code;
-- Expected:
--  13 | Cash in Hand         | 1101
--  14 | Bank Account - Main  | 1102
--  15 | Bank Account - Savings| 1103

-- Verify member 1 has a ledger
SELECT id, member_name, ledger_id FROM members WHERE id = 1;
-- Expected: ledger_id should NOT be null
```

---

## Step 6 — Start the backend

```bash
cd fastapi-dev
# Activate virtual environment
.\myenv\Scripts\activate          # Windows
# source myenv/bin/activate       # Linux/Mac

# Start the server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Step 7 — Validate APIs via Swagger

Open: `http://localhost:8000/docs`

### Test sequence

**A. Check GET /receipts/ (should return empty list)**

```
GET /credit_society/api/v1/receipts/
Expected: HTTP 200, []
```

**B. Create a receipt**

```
POST /credit_society/api/v1/receipts/
Body:
{
  "receipt_date": "2026-06-03",
  "member_id": 1,
  "account_id": null,
  "amount": "1000.00",
  "payment_mode": "CASH",
  "narration": "Test receipt"
}
Expected: HTTP 200, receipt_no like "RCP-20260603-00001"
```

**C. Retrieve the receipt**

```
GET /credit_society/api/v1/receipts/1
Expected: HTTP 200, member_name populated, journal_id not null
```

**D. Verify journal entry**

```sql
-- Run in psql
SELECT je.id, je.entry_date, je.description, je.reference_type
FROM journal_entries je
WHERE je.reference_type = 'RECEIPT' AND je.reference_id = 1;

SELECT jd.ledger_id, jd.debit, jd.credit
FROM journal_details jd
JOIN journal_entries je ON je.id = jd.journal_id
WHERE je.reference_type = 'RECEIPT' AND je.reference_id = 1;
-- Expected: 2 rows, one DR (ledger 1101), one CR (member ledger), each 1000.00
-- Sum(debit) - Sum(credit) = 0  (balanced)
```

**E. Update the receipt**

```
PUT /credit_society/api/v1/receipts/1
Body: same as B but "amount": "1500.00"
Expected: HTTP 200
```

**F. Verify journal updated**

```sql
SELECT jd.ledger_id, jd.debit, jd.credit
FROM journal_details jd
JOIN journal_entries je ON je.id = jd.journal_id
WHERE je.reference_type = 'RECEIPT' AND je.reference_id = 1;
-- Expected: 2 rows with 1500.00 (old 1000.00 rows are gone)
```

---

## Troubleshooting

### Error: `column "account_type" of relation "ledgers" does not exist`

**Cause:** societydata.sql was restored but receipts_migration.sql was NOT run.  
**Fix:** Run `receipt_backend_setup/receipts_migration.sql`

---

### Error: `Member ID X not found` on POST

**Cause:** The member does not exist in the DB.  
**Fix:** Ensure `all_inserts.sql` was loaded, or create the member via `POST /members/`.

---

### Error: `Member 'X' has no ledger configured`

**Cause:** Member record has `ledger_id = NULL`.  
**Fix:** Assign a ledger to the member in the `members` table, or create one via the member API.

---

### Error: `Ledger with code '1101' not found`

**Cause:** `all_inserts.sql` was not loaded — ledger seed data is missing.  
**Fix:** Run `all_inserts.sql` against the database.

---

### Error: `Journal not balanced (Debit != Credit)`

**Cause:** Code bug — should not occur with the fixed CRUD.  
**Fix:** Check `api/crud/journal.py:create_journal` — both entries must be passed correctly.

---

## DB Config (api/core/config.py)

```python
DB_USER = "postgres"
DB_PASS = "postgres123"
DB_HOST = "127.0.0.1"
DB_PORT = "5432"
DB_NAME = "credit_society"
```

Change these values or use environment variables before deploying.
