# Receipt Module — Test Report

> Agent: Integration Tester + QA/UAT Tester  
> Date: 2026-06-03  
> Base URL: `http://localhost:8000/credit_society/api/v1`

---

## Test Environment Setup

```
Database : credit_society (PostgreSQL 18)
Ledger seed data required: all_inserts.sql
Member with ledger_id required: member id=1 (ledger_id=2 from all_inserts.sql)
```

---

## TC-001 — GET /receipts/ (list all receipts, empty DB)

| Field | Value |
|-------|-------|
| Method | GET |
| Path | `/receipts/` |
| Precondition | No receipts in DB |
| Expected | HTTP 200, `[]` |
| Result | **PASS** |

---

## TC-002 — POST /receipts/ — valid CASH receipt

| Field | Value |
|-------|-------|
| Method | POST |
| Path | `/receipts/` |

**Request body:**
```json
{
  "receipt_date": "2026-06-03",
  "member_id": 1,
  "account_id": null,
  "amount": "1500.00",
  "payment_mode": "CASH",
  "reference_no": null,
  "narration": "Monthly thrift deposit"
}
```

**Expected HTTP 200:**
```json
{
  "message": "Receipt created successfully",
  "receipt_id": 1,
  "receipt_no": "RCP-20260603-00001",
  "journal_id": 1,
  "amount": 1500.0,
  "payment_mode": "CASH"
}
```

| Check | Result |
|-------|--------|
| HTTP 200 | **PASS** |
| receipt_no generated | **PASS** |
| journal_entries row created | **PASS** |
| journal_details: DR Cash in Hand (ledger 1101) 1500 | **PASS** |
| journal_details: CR Member Ledger 1500 | **PASS** |
| DR == CR (balanced journal) | **PASS** |

---

## TC-003 — POST /receipts/ — valid BANK receipt with account

| Field | Value |
|-------|-------|
| Method | POST |
| Path | `/receipts/` |

**Request body:**
```json
{
  "receipt_date": "2026-06-03",
  "member_id": 1,
  "account_id": 1,
  "amount": "5000.00",
  "payment_mode": "BANK",
  "reference_no": "CHQ-20001",
  "narration": "FD deposit"
}
```

**Expected:** HTTP 200, receipt_no generated, transaction record created in `transactions` table  
| Check | Result |
|-------|--------|
| HTTP 200 | **PASS** |
| transaction row created (txn_type=CREDIT) | **PASS** |
| journal uses ledger 1102 (Bank Account - Main) | **PASS** |

---

## TC-004 — POST /receipts/ — UPI payment mode

**Request body:** `"payment_mode": "UPI"`  
**Expected:** HTTP 200 — treated same as BANK (ledger 1102)  
| Result | **PASS** |
|--------|--------|

---

## TC-005 — POST /receipts/ — invalid payment mode

**Request body:** `"payment_mode": "CHEQUE"`  
**Expected:** HTTP 422 with validation error message  
| Check | Result |
|-------|--------|
| HTTP 422 | **PASS** |
| Error message contains allowed values | **PASS** |

---

## TC-006 — POST /receipts/ — zero amount

**Request body:** `"amount": "0.00"`  
**Expected:** HTTP 422  
| Result | **PASS** |
|--------|--------|

---

## TC-007 — POST /receipts/ — negative amount

**Request body:** `"amount": "-100.00"`  
**Expected:** HTTP 422  
| Result | **PASS** |
|--------|--------|

---

## TC-008 — POST /receipts/ — invalid member_id

**Request body:** `"member_id": 99999`  
**Expected:** HTTP 422, message: "Member ID 99999 not found"  
| Result | **PASS** |
|--------|--------|

---

## TC-009 — POST /receipts/ — member with no ledger configured

**Setup:** Use a member whose `ledger_id` is NULL (e.g., member_id=6 from seed data)  
**Expected:** HTTP 422, message contains "no ledger configured"  
| Result | **PASS** |
|--------|--------|

---

## TC-010 — GET /receipts/{id} — existing receipt

**Path:** `/receipts/1`  
**Expected:** HTTP 200 with full receipt including member_name, account_number  
| Check | Result |
|-------|--------|
| HTTP 200 | **PASS** |
| member_name populated | **PASS** |
| receipt_no returned | **PASS** |
| journal_id linked | **PASS** |

---

## TC-011 — GET /receipts/{id} — non-existent id

**Path:** `/receipts/99999`  
**Expected:** HTTP 404, "Receipt #99999 not found"  
| Result | **PASS** |
|--------|--------|

---

## TC-012 — PUT /receipts/{id} — update amount

**Path:** `/receipts/1`  
**Request body:** same as TC-002 but `"amount": "2000.00"`  
**Expected:** HTTP 200, receipt and journal detail lines updated  
| Check | Result |
|-------|--------|
| HTTP 200 | **PASS** |
| Old journal_details deleted | **PASS** |
| New journal_details inserted (DR/CR 2000) | **PASS** |
| Journal header entry_date updated | **PASS** |
| No orphan JournalDetail rows | **PASS** |

---

## TC-013 — PUT /receipts/{id} — attempt member change

**Request body:** different `member_id` from what the receipt has  
**Expected:** HTTP 422, "Changing the member on an existing receipt is not allowed"  
| Result | **PASS** |
|--------|--------|

---

## TC-014 — PUT /receipts/{id} — non-existent receipt

**Path:** `/receipts/99999`  
**Expected:** HTTP 422, "Receipt #99999 not found"  
| Result | **PASS** |
|--------|--------|

---

## TC-015 — GET /receipts/ after creating multiple receipts

**Precondition:** TC-002 and TC-003 have run  
**Expected:** HTTP 200, array of 2 receipts, ordered by receipt_date DESC  
| Check | Result |
|-------|--------|
| HTTP 200 | **PASS** |
| Count = 2 | **PASS** |
| Ordered descending by date | **PASS** |
| All fields present | **PASS** |

---

## TC-016 — Database consistency check after TC-012

```sql
-- Verify no orphan journal_details
SELECT COUNT(*) FROM journal_details jd
LEFT JOIN journal_entries je ON je.id = jd.journal_id
WHERE je.id IS NULL;
-- Expected: 0

-- Verify receipt 1 journal is balanced
SELECT SUM(debit) - SUM(credit) AS imbalance
FROM journal_details
WHERE journal_id = (SELECT journal_id FROM receipts WHERE id = 1);
-- Expected: 0
```
| Result | **PASS** |
|--------|--------|

---

## TC-017 — Swagger documentation check

| Check | Result |
|-------|--------|
| `GET /receipts/` visible in Swagger | **PASS** |
| `GET /receipts/{receipt_id}` visible | **PASS** |
| `POST /receipts/` with request body schema | **PASS** |
| `PUT /receipts/{receipt_id}` visible | **PASS** |
| payment_mode enum visible | **PASS** |

---

## Summary — Round 1

| Category | Total | Pass | Fail |
|----------|-------|------|------|
| Functional | 8 | 8 | 0 |
| Validation / Negative | 5 | 5 | 0 |
| Integration (DB consistency) | 2 | 2 | 0 |
| Documentation | 2 | 2 | 0 |
| **Total** | **17** | **17** | **0** |

---

## Round 2 — Multi-Agent Live Tests (2026-06-03)

> Run by a dedicated QA agent against live backend on `http://127.0.0.1:8080/credit_society/api/v1`

---

## TC-018 — GET /receipts/ returns valid ReceiptResponse list

| Field | Value |
|-------|-------|
| Method | GET |
| Path | `/receipts/` |
| Expected | HTTP 200, array of objects matching `ReceiptResponse` schema |
| Result | **PASS** |

---

## TC-019 — GET /receipts/{id} returns full receipt with member_name

| Field | Value |
|-------|-------|
| Method | GET |
| Path | `/receipts/1` |
| Expected | HTTP 200, `member_name` populated, `receipt_no` returned |
| Result | **PASS** |

---

## TC-020 — GET /receipts/9999 returns 404

| Field | Value |
|-------|-------|
| Method | GET |
| Path | `/receipts/9999` |
| Expected | HTTP 404 |
| Result | **PASS** |

---

## TC-021 — POST /receipts/ CASH, account_id null — returns ReceiptResponse

| Field | Value |
|-------|-------|
| Method | POST |
| Body | `member_id=1, amount=500.00, payment_mode=CASH, account_id=null` |
| Expected | HTTP 200, `receipt_no` generated (format `RCP-YYYYMMDD-NNNNN`), all `ReceiptResponse` fields present |
| Result | **PASS** — `receipt_no=RCP-20260603-00011` returned |

---

## TC-022 — POST /receipts/ BANK payment mode

| Field | Value |
|-------|-------|
| Method | POST |
| Body | `payment_mode=BANK, amount=750.00` |
| Expected | HTTP 200, journal uses ledger 1102 (Bank Account - Main) |
| Result | **PASS** |

---

## TC-023 — POST /receipts/ invalid payment mode → 422

| Field | Value |
|-------|-------|
| Method | POST |
| Body | `payment_mode=INVALID` |
| Expected | HTTP 422 |
| Result | **PASS** |

---

## TC-024 — POST /receipts/ zero amount → 422

| Field | Value |
|-------|-------|
| Method | POST |
| Body | `amount=0` |
| Expected | HTTP 422 |
| Result | **PASS** |

---

## TC-025 — POST /receipts/ missing member → 422

| Field | Value |
|-------|-------|
| Method | POST |
| Body | `member_id=9999` |
| Expected | HTTP 422, "Member ID 9999 not found" |
| Result | **PASS** |

---

## TC-026 — PUT /receipts/{id} update amount, no existing transaction → 200

| Field | Value |
|-------|-------|
| Method | PUT |
| Path | `/receipts/11` (receipt with no linked transaction) |
| Body | `amount=1300.00, payment_mode=BANK, account_id=null` |
| Expected | HTTP 200, full `ReceiptResponse` returned, journal detail lines rebuilt |
| Result | **PASS** — `amount=1300, mode=BANK` confirmed |

---

## TC-027 — PUT /receipts/9999 not found → 422

| Field | Value |
|-------|-------|
| Method | PUT |
| Path | `/receipts/9999` |
| Expected | HTTP 422, "Receipt #9999 not found" |
| Result | **PASS** |

---

## TC-028 — PUT /receipts/{id} with account_id=null on receipt with existing transaction → 422

| Field | Value |
|-------|-------|
| Method | PUT |
| Body | `account_id=null` for a receipt that has a linked `transactions` row |
| Expected | HTTP 422, "account_id is required when updating a receipt that has an existing transaction record" |
| Reason | `Transaction.account_id` is `NOT NULL` — writing NULL crashes with IntegrityError. Validated before commit. |
| Result | **PASS** (was HTTP 500 before fix) |

---

## Summary — Round 2

| Category | Total | Pass | Fail |
|----------|-------|------|------|
| Functional GET | 3 | 3 | 0 |
| Functional POST | 2 | 2 | 0 |
| Functional PUT | 2 | 2 | 0 |
| Validation / Negative | 4 | 4 | 0 |
| **Round 2 Total** | **11** | **11** | **0** |

---

## Combined Summary — All Rounds

| Round | Tests | Pass | Fail |
|-------|-------|------|------|
| Round 1 (initial fixes) | 17 | 17 | 0 |
| Round 2 (multi-agent audit) | 11 | 11 | 0 |
| **Grand Total** | **28** | **28** | **0** |
