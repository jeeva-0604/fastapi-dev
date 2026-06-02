# Receipt Module — API Contract

> Agent: API Contract Reviewer + Frontend Handoff Coordinator  
> Base URL: `http://localhost:8000/credit_society/api/v1`  
> Date: 2026-06-03

---

## Endpoints Summary

| Method | Path | Description |
|--------|------|-------------|
| GET | `/receipts/` | List all receipts |
| GET | `/receipts/{receipt_id}` | Get single receipt by ID |
| POST | `/receipts/` | Create new receipt |
| PUT | `/receipts/{receipt_id}` | Update existing receipt |

---

## GET /receipts/

Returns all receipts ordered by receipt_date descending.

### Response — HTTP 200

```json
[
  {
    "id": 1,
    "receipt_no": "RCP-20260603-00001",
    "receipt_date": "2026-06-03",
    "amount": 1500.0,
    "payment_mode": "CASH",
    "reference_no": null,
    "narration": "Monthly thrift deposit",
    "status": "POSTED",
    "member_name": "TESTt",
    "member_id": 1,
    "account_number": null,
    "account_id": null
  }
]
```

### Response — HTTP 500

```json
{ "detail": "Receipt creation failed: <error message>" }
```

---

## GET /receipts/{receipt_id}

### Response — HTTP 200

```json
{
  "id": 1,
  "receipt_no": "RCP-20260603-00001",
  "receipt_date": "2026-06-03",
  "member_id": 1,
  "member_name": "TESTt",
  "account_id": null,
  "account_number": null,
  "amount": 1500.0,
  "payment_mode": "CASH",
  "reference_no": null,
  "narration": "Monthly thrift deposit",
  "journal_id": 1,
  "status": "POSTED"
}
```

### Response — HTTP 404

```json
{ "detail": "Receipt #99 not found" }
```

---

## POST /receipts/

Create a new receipt. Automatically creates a balanced journal entry and (if account_id is provided) a transaction record.

### Request Body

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

### Field Rules

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `receipt_date` | date (YYYY-MM-DD) | Yes | Must be a valid date |
| `member_id` | integer | Yes | Member must exist and have a ledger assigned |
| `account_id` | integer | No | If provided, must be a valid account ID |
| `amount` | decimal string | Yes | Must be > 0 |
| `payment_mode` | string | Yes | Must be one of: `CASH`, `BANK`, `UPI`, `ONLINE` |
| `reference_no` | string | No | Max 100 chars; use for cheque/UTR number |
| `narration` | string | No | Free text description |

### Response — HTTP 200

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

### Response — HTTP 422 (Validation Error)

```json
{ "detail": "amount must be greater than 0" }
```

```json
{ "detail": "payment_mode must be one of ['BANK', 'CASH', 'ONLINE', 'UPI']" }
```

```json
{ "detail": "Member ID 999 not found" }
```

```json
{ "detail": "Member 'John Doe' has no ledger configured. Contact the administrator to assign a member ledger." }
```

### Response — HTTP 500

```json
{ "detail": "Receipt creation failed: Ledger with code '1101' not found. Ensure ledger seed data is loaded (run all_inserts.sql)." }
```

---

## PUT /receipts/{receipt_id}

Update an existing receipt. Re-creates journal detail lines. Updates transaction if present.

### Request Body

Same schema as POST.

### Constraints

- `member_id` **cannot** be changed. If a different `member_id` is sent, the request will be rejected.
- A `LOCKED` receipt cannot be edited.

### Response — HTTP 200

```json
{
  "message": "Receipt updated successfully",
  "receipt_id": 1,
  "receipt_no": "RCP-20260603-00001",
  "amount": 2000.0,
  "payment_mode": "BANK",
  "journal_id": 1
}
```

### Response — HTTP 422

```json
{ "detail": "Changing the member on an existing receipt is not allowed. Cancel and recreate." }
```

```json
{ "detail": "Receipt #99 not found" }
```

---

## Payment Mode Ledger Mapping

| payment_mode | Ledger Code | Ledger Name |
|-------------|-------------|-------------|
| CASH | 1101 | Cash in Hand |
| BANK | 1102 | Bank Account - Main |
| UPI | 1102 | Bank Account - Main |
| ONLINE | 1102 | Bank Account - Main |

---

## Error Code Reference

| HTTP Status | When |
|-------------|------|
| 200 | Success |
| 404 | Receipt ID not found |
| 422 | Domain validation failed (bad member, bad amount, member change attempt) |
| 422 | Pydantic field validation failed (invalid payment_mode, negative amount) |
| 500 | Unexpected server error (DB down, missing seed data) |
