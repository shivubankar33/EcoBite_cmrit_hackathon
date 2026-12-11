-- Add metadata for simulated EcoBite checkout transactions.
ALTER TABLE payments
    ADD COLUMN transaction_id VARCHAR(64),
    ADD COLUMN payment_method VARCHAR(32),
    ADD COLUMN is_demo BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE payments
    ADD CONSTRAINT uq_payments_transaction_id UNIQUE (transaction_id),
    ADD CONSTRAINT ck_payments_method
        CHECK (payment_method IS NULL OR payment_method IN ('upi_demo', 'card_demo'));
