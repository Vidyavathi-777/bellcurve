-- Add first_column_header column for table grid questions
ALTER TABLE pre_shsat_questions_clone 
ADD COLUMN first_column_header TEXT NULL;

-- Add comment for documentation
COMMENT ON COLUMN pre_shsat_questions_clone.first_column_header IS 'Header text for the first column in table grid questions (e.g., "Categories", "Items", etc.)'; 