-- Create quiz_questions table
CREATE TABLE IF NOT EXISTS quiz_questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    question TEXT NOT NULL,
    options JSONB NOT NULL,
    correct_answer TEXT NOT NULL,
    explanation TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create quiz_attempts table
CREATE TABLE IF NOT EXISTS quiz_attempts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES user_info(user_id),
    answers JSONB NOT NULL,
    score INTEGER NOT NULL,
    completed BOOLEAN DEFAULT FALSE,
    saved_state JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create RLS policies
ALTER TABLE quiz_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE quiz_attempts ENABLE ROW LEVEL SECURITY;

-- Policy for quiz_questions (read-only for authenticated users)
CREATE POLICY "Allow read access to quiz questions for authenticated users"
    ON quiz_questions FOR SELECT
    TO authenticated
    USING (true);

-- Policy for quiz_attempts (users can only see their own attempts)
CREATE POLICY "Users can view their own quiz attempts"
    ON quiz_attempts FOR SELECT
    TO authenticated
    USING (auth.uid() = user_id);

CREATE POLICY "Users can create their own quiz attempts"
    ON quiz_attempts FOR INSERT
    TO authenticated
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own quiz attempts"
    ON quiz_attempts FOR UPDATE
    TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Insert initial quiz questions
INSERT INTO quiz_questions (question, options, correct_answer, explanation) VALUES
(
    'What is the main purpose of the SHSAT?',
    '["To determine high school admissions", "To measure general academic ability", "To test specific subject knowledge", "To evaluate extracurricular activities"]',
    'To determine high school admissions',
    'The SHSAT is specifically designed to determine admissions to New York City''s specialized high schools.'
),
(
    'How many questions are on the SHSAT?',
    '["50 questions", "75 questions", "100 questions", "125 questions"]',
    '100 questions',
    'The SHSAT consists of 100 questions, with 57 questions in the English Language Arts section and 57 questions in the Mathematics section.'
),
(
    'What is the time limit for the SHSAT?',
    '["2 hours", "2.5 hours", "3 hours", "3.5 hours"]',
    '3 hours',
    'Students have 3 hours to complete the entire SHSAT exam.'
),
(
    'Which of these is NOT a specialized high school in NYC?',
    '["Stuyvesant High School", "Bronx Science", "Brooklyn Tech", "LaGuardia High School"]',
    'LaGuardia High School',
    'LaGuardia High School is not part of the specialized high schools that use the SHSAT for admissions.'
),
(
    'What is the minimum score needed to get into a specialized high school?',
    '["There is no minimum score", "500 points", "600 points", "700 points"]',
    'There is no minimum score',
    'There is no set minimum score. Admission is based on the cutoff scores which vary each year and by school.'
); 