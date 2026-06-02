-- =============================================================
-- CREDIT SOCIETY — Receipt Module Migration
-- =============================================================
-- Purpose : Align the live PostgreSQL schema with the ORM models.
-- Run AFTER : societydata.sql  →  all_inserts.sql  →  THIS FILE
-- Safe     : All statements use IF NOT EXISTS / IF EXISTS guards.
-- =============================================================

-- ─────────────────────────────────────────────────────────────
-- 1. LEDGERS TABLE — add columns that exist in the ORM model
--    but are absent from societydata.sql schema dump.
--    These are required for ANY ledger query via SQLAlchemy ORM.
-- ─────────────────────────────────────────────────────────────
ALTER TABLE public.ledgers
    ADD COLUMN IF NOT EXISTS account_type        character varying(20),
    ADD COLUMN IF NOT EXISTS category            character varying(30),
    ADD COLUMN IF NOT EXISTS entity_id           integer,
    ADD COLUMN IF NOT EXISTS branch_id           integer,
    ADD COLUMN IF NOT EXISTS nature              character varying(10),
    ADD COLUMN IF NOT EXISTS allow_transaction   boolean DEFAULT true,
    ADD COLUMN IF NOT EXISTS schedule_code       character varying(5),
    ADD COLUMN IF NOT EXISTS opening_balance     numeric(15,2) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS opening_balance_type character varying(5),
    ADD COLUMN IF NOT EXISTS is_system           boolean DEFAULT false,
    ADD COLUMN IF NOT EXISTS is_active           boolean DEFAULT true,
    ADD COLUMN IF NOT EXISTS remarks             text;

-- ─────────────────────────────────────────────────────────────
-- 2. RECEIPTS TABLE — add audit / status columns
--    Required by the updated Receipt ORM model and CRUD layer.
-- ─────────────────────────────────────────────────────────────
ALTER TABLE public.receipts
    ADD COLUMN IF NOT EXISTS status     character varying(20) DEFAULT 'POSTED',
    ADD COLUMN IF NOT EXISTS updated_by integer REFERENCES public.users(id),
    ADD COLUMN IF NOT EXISTS updated_at timestamp without time zone;

-- ─────────────────────────────────────────────────────────────
-- 3. RECEIPTS UNIQUE CONSTRAINT
--    Ensure receipt_no uniqueness (ORM model declares this).
-- ─────────────────────────────────────────────────────────────
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM   pg_constraint
        WHERE  conname    = 'uq_receipt_no'
          AND  conrelid   = 'public.receipts'::regclass
    ) THEN
        ALTER TABLE public.receipts
            ADD CONSTRAINT uq_receipt_no UNIQUE (receipt_no);
    END IF;
END $$;

-- ─────────────────────────────────────────────────────────────
-- 4. MEMBER_LEDGERS — add created_at if absent
--    ORM model has this column; some schema versions omit it.
-- ─────────────────────────────────────────────────────────────
ALTER TABLE public.member_ledgers
    ADD COLUMN IF NOT EXISTS created_at timestamp without time zone DEFAULT now();

-- ─────────────────────────────────────────────────────────────
-- 5. Seed default ledger flags so existing rows are consistent
-- ─────────────────────────────────────────────────────────────
UPDATE public.ledgers
SET    is_active          = true,
       allow_transaction  = CASE WHEN is_group = false THEN true ELSE false END
WHERE  is_active IS NULL
   OR  allow_transaction IS NULL;

-- ─────────────────────────────────────────────────────────────
-- 6. Backfill status on any pre-existing receipts
-- ─────────────────────────────────────────────────────────────
UPDATE public.receipts
SET    status = 'POSTED'
WHERE  status IS NULL;

-- Done.
SELECT 'Receipt module migration completed successfully.' AS result;
