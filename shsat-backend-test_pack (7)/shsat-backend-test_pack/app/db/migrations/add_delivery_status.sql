-- Add delivery status tracking to transactions table

-- First, let's ensure the enum type exists for delivery status
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'delivery_status') THEN
        CREATE TYPE delivery_status AS ENUM ('pending', 'delivered', 'failed');
    END IF;
END
$$;

-- Add the new columns to track delivery status
ALTER TABLE transactions
ADD COLUMN IF NOT EXISTS delivery_status delivery_status NOT NULL DEFAULT 'pending',
ADD COLUMN IF NOT EXISTS delivery_email_id VARCHAR,
ADD COLUMN IF NOT EXISTS delivered_at TIMESTAMPTZ;

-- Create an index on delivery_status for faster queries
CREATE INDEX IF NOT EXISTS idx_transactions_delivery_status ON transactions(delivery_status);

-- Create an index on the combination of status and delivery_status
CREATE INDEX IF NOT EXISTS idx_transactions_status_delivery ON transactions(status, delivery_status);

-- Add a trigger to automatically send email when status changes to completed
CREATE OR REPLACE FUNCTION trigger_pdf_delivery()
RETURNS TRIGGER AS $$
BEGIN
    -- If status changed to 'completed' and delivery_status is still 'pending'
    IF NEW.status = 'completed' AND NEW.delivery_status = 'pending' THEN
        -- We'll just mark it for delivery, the actual delivery happens in code
        -- This is just a signal that it needs to be processed
        RAISE NOTICE 'Transaction % marked for PDF delivery', NEW.transaction_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create the trigger if it doesn't exist
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger 
        WHERE tgname = 'trigger_transaction_completed'
    ) THEN
        CREATE TRIGGER trigger_transaction_completed
        AFTER UPDATE OF status ON transactions
        FOR EACH ROW
        WHEN (NEW.status = 'completed' AND OLD.status <> 'completed')
        EXECUTE FUNCTION trigger_pdf_delivery();
    END IF;
END
$$; 