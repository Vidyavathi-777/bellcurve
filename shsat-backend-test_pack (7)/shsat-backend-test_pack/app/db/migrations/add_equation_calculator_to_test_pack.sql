-- First, check if EQUATION_CALCULATOR already exists in test_pack_question_type table
-- If not, insert it
INSERT INTO dev.test_pack_question_type (name, description, created_at, updated_at)
SELECT 'EQUATION_CALCULATOR', 'Equation Calculator Question Type', NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM dev.test_pack_question_type WHERE name = 'EQUATION_CALCULATOR'
);

-- Update the question_type check constraint for test_pack_questions if needed
-- Note: The test_pack_questions table uses integer question_type that references test_pack_question_type.id
-- So we don't need to modify the constraint, just ensure the type exists in the reference table