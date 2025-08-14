-- Create the missing pre_shsat_dnd_assignments table
CREATE TABLE public.pre_shsat_dnd_assignments (
  id SERIAL NOT NULL,
  question_id INTEGER NOT NULL,
  choice_id INTEGER NOT NULL,
  bucket_id INTEGER NOT NULL,
  created_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
  updated_at TIMESTAMP WITHOUT TIME ZONE NULL DEFAULT NOW(),
  CONSTRAINT pre_shsat_dnd_assignments_pkey PRIMARY KEY (id),
  CONSTRAINT pre_shsat_dnd_assignments_question_id_fkey FOREIGN KEY (question_id) REFERENCES pre_shsat_questions_clone (id) ON DELETE CASCADE,
  CONSTRAINT pre_shsat_dnd_assignments_choice_id_fkey FOREIGN KEY (choice_id) REFERENCES pre_shsat_dnd_choices (id) ON DELETE CASCADE,
  CONSTRAINT pre_shsat_dnd_assignments_bucket_id_fkey FOREIGN KEY (bucket_id) REFERENCES pre_shsat_dnd_buckets (id) ON DELETE CASCADE
) TABLESPACE pg_default; 