-- Add audit fields to pre_shsat_choices if missing
ALTER TABLE public.pre_shsat_choices 
ADD COLUMN IF NOT EXISTS created_by TEXT NULL,
ADD COLUMN IF NOT EXISTS last_edited_by TEXT NULL,
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW();

-- Add audit fields to pre_shsat_dnd_choices if missing
ALTER TABLE public.pre_shsat_dnd_choices 
ADD COLUMN IF NOT EXISTS created_by TEXT NULL,
ADD COLUMN IF NOT EXISTS last_edited_by TEXT NULL,
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW();

-- Add audit fields to pre_shsat_dnd_buckets if missing
ALTER TABLE public.pre_shsat_dnd_buckets 
ADD COLUMN IF NOT EXISTS created_by TEXT NULL,
ADD COLUMN IF NOT EXISTS last_edited_by TEXT NULL,
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW();

-- Add audit fields to pre_shsat_dnd_assignments if missing
ALTER TABLE public.pre_shsat_dnd_assignments 
ADD COLUMN IF NOT EXISTS created_by TEXT NULL,
ADD COLUMN IF NOT EXISTS last_edited_by TEXT NULL,
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW();

-- Add comments for documentation
COMMENT ON COLUMN pre_shsat_choices.created_by IS 'Username or ID of the user who created this choice';
COMMENT ON COLUMN pre_shsat_choices.last_edited_by IS 'Username or ID of the user who last edited this choice';
COMMENT ON COLUMN pre_shsat_choices.created_at IS 'Timestamp when this choice was created';
COMMENT ON COLUMN pre_shsat_choices.updated_at IS 'Timestamp when this choice was last updated';

COMMENT ON COLUMN pre_shsat_dnd_choices.created_by IS 'Username or ID of the user who created this DND choice';
COMMENT ON COLUMN pre_shsat_dnd_choices.last_edited_by IS 'Username or ID of the user who last edited this DND choice';
COMMENT ON COLUMN pre_shsat_dnd_choices.created_at IS 'Timestamp when this DND choice was created';
COMMENT ON COLUMN pre_shsat_dnd_choices.updated_at IS 'Timestamp when this DND choice was last updated';

COMMENT ON COLUMN pre_shsat_dnd_buckets.created_by IS 'Username or ID of the user who created this bucket';
COMMENT ON COLUMN pre_shsat_dnd_buckets.last_edited_by IS 'Username or ID of the user who last edited this bucket';
COMMENT ON COLUMN pre_shsat_dnd_buckets.created_at IS 'Timestamp when this bucket was created';
COMMENT ON COLUMN pre_shsat_dnd_buckets.updated_at IS 'Timestamp when this bucket was last updated';

COMMENT ON COLUMN pre_shsat_dnd_assignments.created_by IS 'Username or ID of the user who created this assignment';
COMMENT ON COLUMN pre_shsat_dnd_assignments.last_edited_by IS 'Username or ID of the user who last edited this assignment';
COMMENT ON COLUMN pre_shsat_dnd_assignments.created_at IS 'Timestamp when this assignment was created';
COMMENT ON COLUMN pre_shsat_dnd_assignments.updated_at IS 'Timestamp when this assignment was last updated'; 