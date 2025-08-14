-- Add image URL fields for questions and choices
-- Questions can have an image in the question prompt
ALTER TABLE pre_shsat_questions_clone 
ADD COLUMN question_image_url TEXT NULL;

-- Choices can have images  
ALTER TABLE pre_shsat_choices
ADD COLUMN choice_image_url TEXT NULL;

-- Add comments for documentation
COMMENT ON COLUMN pre_shsat_questions_clone.question_image_url IS 'URL to question image stored in Supabase Storage';
COMMENT ON COLUMN pre_shsat_choices.choice_image_url IS 'URL to choice image stored in Supabase Storage'; 