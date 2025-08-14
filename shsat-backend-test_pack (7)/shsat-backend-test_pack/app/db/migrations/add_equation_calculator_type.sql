-- Add EQUATION_CALCULATOR to the question_type check constraint
ALTER TABLE public.pre_shsat_questions_clone 
DROP CONSTRAINT IF EXISTS pre_shsat_questions_clone_question_type_check;

ALTER TABLE public.pre_shsat_questions_clone 
ADD CONSTRAINT pre_shsat_questions_clone_question_type_check 
CHECK (
    question_type = ANY (ARRAY[
        'practice'::text,
        'drill'::text,
        'example'::text,
        'strategy'::text,
        'RESP'::text,
        'MC'::text,
        'TF'::text,
        'BLANK'::text,
        'GI'::text,
        'RC'::text,
        'REA'::text,
        'REB'::text,
        'MA'::text,
        'HOT_TEXT'::text,
        'DND'::text,
        'TABLE_GRID'::text,
        'RAY_SELECTOR'::text,
        'GRAPH_SELECTOR'::text,
        'EQUATION_CALCULATOR'::text
    ])
);