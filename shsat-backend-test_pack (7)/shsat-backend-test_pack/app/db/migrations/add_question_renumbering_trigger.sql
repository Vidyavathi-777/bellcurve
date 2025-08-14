-- Migration: Add automatic question renumbering trigger for test_pack_questions
-- This trigger automatically renumbers questions within the same test_id when a question is deleted

-- Create the function that handles renumbering after deletion
CREATE OR REPLACE FUNCTION dev.renumber_questions_after_delete() 
RETURNS TRIGGER AS $$
BEGIN
  -- Update subsequent questions' question_number within the same test_id
  UPDATE dev.test_pack_questions
  SET question_number = question_number - 1,
      updated_at = NOW()
  WHERE test_id = OLD.test_id
    AND question_number > OLD.question_number;
  
  -- Return the deleted row (required for DELETE trigger)
  RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- Create the trigger on DELETE event
DROP TRIGGER IF EXISTS trigger_renumber_questions_after_delete ON dev.test_pack_questions;
CREATE TRIGGER trigger_renumber_questions_after_delete
  AFTER DELETE ON dev.test_pack_questions
  FOR EACH ROW
  EXECUTE FUNCTION dev.renumber_questions_after_delete();

-- Create index for better performance on the renumbering operation
CREATE INDEX IF NOT EXISTS idx_test_pack_questions_test_id_question_number 
ON dev.test_pack_questions (test_id, question_number);

-- Function to clean up existing gaps in question_number sequences per test_id
CREATE OR REPLACE FUNCTION dev.cleanup_question_number_sequences()
RETURNS TABLE(test_id INTEGER, questions_renumbered INTEGER) AS $$
DECLARE
    test_record RECORD;
    question_record RECORD;
    new_number INTEGER;
    questions_updated INTEGER;
BEGIN
    -- Loop through each test_id
    FOR test_record IN 
        SELECT DISTINCT test_id 
        FROM dev.test_pack_questions 
        WHERE test_id IS NOT NULL 
        ORDER BY test_id
    LOOP
        new_number := 1;
        questions_updated := 0;
        
        -- Renumber questions for this test_id in order
        FOR question_record IN 
            SELECT question_id, question_number
            FROM dev.test_pack_questions 
            WHERE test_id = test_record.test_id 
            ORDER BY question_number, question_id
        LOOP
            -- Only update if the number is different
            IF question_record.question_number != new_number THEN
                UPDATE dev.test_pack_questions 
                SET question_number = new_number,
                    updated_at = NOW()
                WHERE question_id = question_record.question_id;
                questions_updated := questions_updated + 1;
            END IF;
            
            new_number := new_number + 1;
        END LOOP;
        
        -- Return the results for this test_id
        test_id := test_record.test_id;
        questions_renumbered := questions_updated;
        RETURN NEXT;
    END LOOP;
    
    RETURN;
END;
$$ LANGUAGE plpgsql; 