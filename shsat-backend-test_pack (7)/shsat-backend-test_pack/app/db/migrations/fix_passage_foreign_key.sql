-- Drop the existing foreign key constraint
ALTER TABLE dev.test_pack_questions 
DROP CONSTRAINT IF EXISTS test_pack_questions_passage_id_fkey,
DROP CONSTRAINT IF EXISTS test_pack_questions_passage_id_fkey1;

-- Add the correct foreign key constraint
ALTER TABLE dev.test_pack_questions
ADD CONSTRAINT fk_test_pack_passages 
FOREIGN KEY (passage_id) 
REFERENCES dev.test_pack_passages(id); 