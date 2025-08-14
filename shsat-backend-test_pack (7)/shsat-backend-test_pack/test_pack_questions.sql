-- New consolidated table for test pack questions
CREATE TABLE public.test_pack_questions (
  id SERIAL PRIMARY KEY,
  question_id TEXT NOT NULL,                                -- Reference from source (raw)
  question_type TEXT NOT NULL,                             -- RC, MC, etc.
  prompt TEXT NOT NULL,
  passage TEXT,                                            -- Optional text if passage-based
  passage_id INT REFERENCES pre_shsat_passages(id),       -- For shared passages
  custom_passage TEXT,                                     -- Raw text version

  question_number INT,                                     -- From workbook/QB if available
  page_number INT,                                         -- Useful for filters
  difficulty TEXT,                                         -- e.g. easy, medium, hard
  question_category TEXT,                                  -- e.g. Drill, Practice (if needed)

  choices JSONB,                                           -- Structured choices
  correct_answer TEXT,                                     -- For MC/TF/BLANK
  answer TEXT,                                             -- Open answers

  selection_mode TEXT NOT NULL DEFAULT 'single',           -- single / multiple
  min_selections INT,                                      -- For HOT_TEXT, DND, etc.
  max_selections INT,

  row_labels JSONB,
  column_labels JSONB,
  row_order JSONB,
  column_order JSONB,

  tick_interval NUMERIC,                                   -- For number line questions
  numberline_min INT,
  numberline_max INT,

  ray_correct_type TEXT CHECK (
    ray_correct_type IN ('closed_left', 'open_left', 'closed_right', 'open_right')
  ),
  ray_correct_position NUMERIC,

  graph_type TEXT,                                         -- For GRAPH_SELECTOR
  x_min INT,
  x_max INT,
  y_min INT,
  y_max INT,
  max_selectable_points INT,
  graph_instruction TEXT,
  show_axes BOOLEAN DEFAULT TRUE,
  show_labels BOOLEAN DEFAULT TRUE,
  snap_to_grid BOOLEAN DEFAULT TRUE,

  media JSONB,                                             -- For AI content / tables / images
  video_url TEXT,                                          -- If video explanation exists
  asset_description TEXT,
  asset_filename TEXT,

  group_id INT,
  test_pack_section_id UUID,
  test_pack_question_type_id UUID,

  review_comment TEXT,
  created_by TEXT,
  last_edited_by TEXT,
  created_at TIMESTAMP DEFAULT now(),
  updated_at TIMESTAMP DEFAULT now(),

  -- Foreign key constraints (if needed in phase 2)
  practice_paper_id INT REFERENCES pre_shsat_practice_papers(id)
);

-- Indexes for faster filtering
CREATE INDEX IF NOT EXISTS idx_testpack_qtype ON public.test_pack_questions (question_type);
