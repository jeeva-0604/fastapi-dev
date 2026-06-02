# Receipt Module — Known Limitations & Future Improvements

> Agent: QA/UAT Tester + Documentation Engineer  
> Date: 2026-06-03

---

## Current Assumptions

| # | Assumption |
|---|------------|
| 1 | `user_id` is hardcoded to `1` in all receipt routes. When auth is wired, the logged-in user's ID should be extracted from the JWT token. |
| 2 | `BANK` / `UPI` / `ONLINE` all map to ledger code `1102` (Bank Account - Main). Multi-bank support requires a bank selection field and a dynamic ledger lookup. |
| 3 | Receipt status is always set to `"POSTED"`. Workflow states (DRAFT → APPROVED → POSTED) are not yet implemented. |
| 4 | The member `ledger_id` on the `members` table is a direct FK. All_inserts.sql seeds only member ID 1 with a ledger. All other members need ledger assignment before receipts can be created for them. |

---

## Current Constraints

| # | Constraint | Reason |
|---|------------|--------|
| 1 | Member cannot be changed on an existing receipt | Would require reversing and re-posting the journal entry — business-critical audit requirement |
| 2 | `LOCKED` receipts cannot be edited | No lock mechanism is implemented yet; the status check is in place for when it is |
| 3 | Demand adjustment (`adjust_demand_payment`) removed from receipt flow | The original implementation used raw SQL with wrong SQLAlchemy 2.x syntax; demand adjustment belongs in the collections/demand service, not in the receipt CRUD |
| 4 | Receipt audit log removed | `receipt_audit_log` table does not exist; the original `create_receipt_audit_log` function was using a non-existent table and raw SQL |
| 5 | No receipt cancellation endpoint | Cannot cancel/void a receipt once posted |
| 6 | No pagination on GET /receipts/ | Will be slow with large datasets |

---

## Future Improvements

| Priority | Item |
|----------|------|
| HIGH | Wire `user_id` from JWT authentication token |
| HIGH | Create `receipt_audit_log` table and restore audit logging |
| HIGH | Add demand adjustment trigger in the demand service (not receipt CRUD) |
| HIGH | Add receipt cancellation: `POST /receipts/{id}/cancel` — reverses journal entries |
| MEDIUM | Add pagination: `GET /receipts/?page=1&per_page=50` |
| MEDIUM | Add date-range filter: `GET /receipts/?from_date=2026-01-01&to_date=2026-06-30` |
| MEDIUM | Add member filter: `GET /receipts/?member_id=1` |
| MEDIUM | Support multiple bank accounts (dynamic bank ledger selection) |
| MEDIUM | Receipt PDF generation endpoint: `GET /receipts/{id}/pdf` |
| LOW | Receipt DRAFT status — save before posting |
| LOW | Bulk receipt import from Excel/CSV |
| LOW | Receipt number prefix configuration via `system_config` table |
