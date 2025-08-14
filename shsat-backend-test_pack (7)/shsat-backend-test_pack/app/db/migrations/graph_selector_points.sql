-- Create the graph_selector_points table for storing clickable points
CREATE TABLE IF NOT EXISTS public.pre_shsat_graph_selector_points (
  id SERIAL NOT NULL,
  question_id INTEGER NOT NULL,
  x DECIMAL(10, 4) NOT NULL,
  y DECIMAL(10, 4) NOT NULL,
  is_correct BOOLEAN NOT NULL DEFAULT FALSE,
  point_label TEXT NULL,
  created_by TEXT NULL,
  last_edited_by TEXT NULL,
  created_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
  updated_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
  CONSTRAINT pre_shsat_graph_selector_points_pkey PRIMARY KEY (id),
  CONSTRAINT pre_shsat_graph_selector_points_question_id_fkey 
    FOREIGN KEY (question_id) REFERENCES pre_shsat_questions_clone (id) ON DELETE CASCADE
) TABLESPACE pg_default;

-- Create index for efficient querying by question_id
CREATE INDEX IF NOT EXISTS idx_graph_selector_points_question_id 
ON public.pre_shsat_graph_selector_points USING btree (question_id) TABLESPACE pg_default;

-- Create unique constraint to prevent duplicate points per question
CREATE UNIQUE INDEX IF NOT EXISTS idx_graph_selector_points_unique_coords 
ON public.pre_shsat_graph_selector_points USING btree (question_id, x, y) TABLESPACE pg_default; 