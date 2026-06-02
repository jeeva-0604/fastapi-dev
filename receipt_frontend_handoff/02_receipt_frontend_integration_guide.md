# Receipt Module — Frontend Integration Guide

> Agent: Frontend Handoff Coordinator  
> Date: 2026-06-03

---

## Page Structure

```
Receipt List Page
└── Table: id, receipt_no, receipt_date, member_name, amount, payment_mode, status
    └── [Edit] button → Receipt Edit Form

Receipt Create / Edit Form
├── receipt_date  (date picker)
├── member_id     (member search / dropdown)
├── account_id    (account dropdown — optional)
├── amount        (number input)
├── payment_mode  (dropdown: CASH | BANK | UPI | ONLINE)
├── reference_no  (text input — optional)
└── narration     (textarea — optional)
```

---

## Field Mappings

### Receipt List Response → Table Columns

| API Field | Display Label | Notes |
|-----------|--------------|-------|
| `id` | # | Row identifier |
| `receipt_no` | Receipt No | Format: `RCP-YYYYMMDD-NNNNN` |
| `receipt_date` | Date | ISO date string — format as DD/MM/YYYY for display |
| `member_name` | Member | Resolved server-side via JOIN |
| `account_number` | Account | May be `null` — show "-" |
| `amount` | Amount | Float — format as ₹1,500.00 |
| `payment_mode` | Mode | `CASH` / `BANK` / `UPI` / `ONLINE` |
| `status` | Status | `POSTED` (show as green badge) |

### Receipt Form → POST Body Mapping

| Form Field | API Field | Type | Notes |
|------------|-----------|------|-------|
| Date picker | `receipt_date` | `"YYYY-MM-DD"` | Required |
| Member dropdown | `member_id` | `integer` | Required — show member_name in dropdown |
| Account dropdown | `account_id` | `integer \| null` | Optional |
| Amount | `amount` | `"1500.00"` | Send as string to preserve decimal precision |
| Payment mode | `payment_mode` | `"CASH" \| "BANK" \| "UPI" \| "ONLINE"` | Required |
| Cheque/UTR # | `reference_no` | `string \| null` | Optional |
| Narration | `narration` | `string \| null` | Optional |

---

## Dropdown Population

### Member Dropdown

```
GET /credit_society/api/v1/members/
```

Show: `member_name` (value: `id`)  
Filter: Only members with `status = "APPROVED"` are eligible to have receipts.

> **Important:** Members with `ledger_id = null` will cause a 422 error on POST. You should either filter them out in the dropdown or show a warning if selected.

---

### Account Dropdown

```
GET /credit_society/api/v1/accounts/
```

Show: `account_number` (value: `id`)  
Filter: `status = "ACTIVE"` recommended  
This field is optional — leave it null if the receipt is not tied to a specific account (e.g., cash receipts at the counter).

---

### Payment Mode Dropdown (static)

```javascript
const PAYMENT_MODES = [
  { value: "CASH",   label: "Cash" },
  { value: "BANK",   label: "Bank Transfer" },
  { value: "UPI",    label: "UPI" },
  { value: "ONLINE", label: "Online" },
];
```

---

## Receipt Workflow

### Create Receipt

```
1. User fills form
2. Frontend validates: amount > 0, member selected, date selected, payment_mode selected
3. POST /receipts/ with JSON body
4. On HTTP 200: show success toast, reload receipt list
5. On HTTP 422: show error.detail as inline form error
6. On HTTP 500: show generic error toast ("Server error, please try again")
```

### Edit Receipt

```
1. User clicks [Edit] on a receipt row
2. GET /receipts/{id} to pre-fill form
3. member_id field should be READ-ONLY (cannot change member)
4. User edits and submits
5. PUT /receipts/{id} with JSON body
6. Same success / error handling as Create
```

---

## Error Handling Guide

| HTTP Status | User-Facing Message |
|-------------|-------------------|
| 404 | "Receipt not found." |
| 422 (member) | "Member is not eligible for receipts. Contact administrator." |
| 422 (amount) | "Amount must be greater than zero." |
| 422 (mode) | "Please select a valid payment mode." |
| 422 (member change) | "Member cannot be changed on an existing receipt." |
| 500 | "An unexpected error occurred. Please contact support." |

---

## Date Format Notes

- API sends `receipt_date` as `"YYYY-MM-DD"` string (e.g., `"2026-06-03"`)
- Display to user as `"03/06/2026"` or `"03 Jun 2026"` per locale
- When sending to API, always send in `"YYYY-MM-DD"` format

---

## Amount Display

- API returns `amount` as a float (e.g., `1500.0`)
- Display with Indian Rupee formatting: `₹1,500.00`
- When sending to API, send as a decimal string: `"1500.00"`

---

## Known Behaviour

1. `receipt_no` is server-generated — do not show it as an editable field in the form
2. `journal_id` is internal — do not expose to end users
3. `status` will always be `"POSTED"` for created/edited receipts in the current version
4. If `account_id` is null, no transaction record is created for the account balance
