-- Migration to update selection_mode constraint to allow 'multiple' value
-- This fixes the Table Grid multi-select creation issue

-- Drop the existing constraint
ALTER TABLE pre_shsat_questions_clone 
DROP CONSTRAINT IF EXISTS pre_shsat_questions_clone_selection_mode_check;

-- Add new constraint that allows both 'single' and 'multiple'
ALTER TABLE pre_shsat_questions_clone 
ADD CONSTRAINT pre_shsat_questions_clone_selection_mode_check 
CHECK (selection_mode = ANY(ARRAY['single'::text, 'multiple'::text]));

-- Update any existing 'multi' values to 'multiple' (if any exist)
UPDATE pre_shsat_questions_clone 
SET selection_mode = 'multiple' 
WHERE selection_mode = 'multi';
