-- Create view for test pack DND assignments
CREATE OR REPLACE VIEW public.test_pack_dnd_assignments AS
SELECT 
    id,
    question_id,
    choice_id,
    bucket_id,
    created_at,
    updated_at,
    created_by,
    last_edited_by
FROM dev.test_pack_dnd_assignments;

-- Create view for test pack DND buckets
CREATE OR REPLACE VIEW public.test_pack_dnd_buckets AS
SELECT 
    id,
    question_id,
    label,
    bucket_order,
    created_at,
    updated_at,
    created_by,
    last_edited_by
FROM dev.test_pack_dnd_buckets;

-- Create view for test pack DND choices
CREATE OR REPLACE VIEW public.test_pack_dnd_choices AS
SELECT 
    id,
    question_id,
    label,
    choice_order,
    created_at,
    updated_at,
    created_by,
    last_edited_by
FROM dev.test_pack_dnd_choices; 