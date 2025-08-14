-- Create test_pack_questions table
CREATE TABLE IF NOT EXISTS dev.test_pack_questions (
  id serial not null,
  question_id bigint not null,
  prompt text not null,
  passage_id integer null,
  custom_passage text null,
  question_number integer null,
  page_number integer null,
  difficulty integer null,
  question_category text null,
  choices jsonb null,
  correct_answer text null,
  answer text null,
  selection_mode text not null default 'single'::text,
  min_selections integer null,
  max_selections integer null,
  row_labels jsonb null,
  column_labels jsonb null,
  row_order jsonb null,
  column_order jsonb null,
  tick_interval numeric null,
  numberline_min integer null,
  numberline_max integer null,
  ray_correct_type text null,
  ray_correct_position numeric null,
  graph_type text null,
  x_min integer null,
  x_max integer null,
  y_min integer null,
  y_max integer null,
  max_selectable_points integer null,
  graph_instruction text null,
  show_axes boolean null default true,
  show_labels boolean null default true,
  snap_to_grid boolean null default true,
  media jsonb null,
  video_url text null,
  asset_description text null,
  asset_filename text null,
  test_pack_id uuid null,
  review_comment text null,
  created_by text null,
  last_edited_by text null,
  created_at timestamp without time zone null default now(),
  updated_at timestamp without time zone null default now(),
  practice_paper_id integer null,
  question_order integer null,
  question text null,
  question_category_id integer null,
  question_type integer null,
  test_id integer null,
  grid_interval numeric null default 1.0,
  first_column_header text null,
  question_image_url text null,
  instruction_id integer null,
  x_axis_label text null,
  y_axis_label text null,
  is_active boolean not null default true,
  constraint test_pack_questions_pkey primary key (id),
  constraint uq_test_pack_questions_question_id unique (question_id),
  constraint fk_test_pack_question_type foreign key (question_type) references dev.test_pack_question_type (id),
  constraint test_pack_questions_passage_id_fkey foreign key (passage_id) references pre_shsat_passages (id),
  constraint fk_shsat_test foreign key (test_id) references dev.shsat_tests (id),
  constraint test_pack_questions_practice_paper_id_fkey foreign key (practice_paper_id) references pre_shsat_practice_papers (id),
  constraint fk_question_category foreign key (question_category_id) references dev.question_categories (id),
  constraint test_pack_questions_ray_correct_type_check check (
    ray_correct_type = any (array['closed_left'::text, 'open_left'::text, 'closed_right'::text, 'open_right'::text])
  )
);

-- Create test_pack_answer_choices table
CREATE TABLE IF NOT EXISTS dev.test_pack_answer_choices (
  id uuid not null,
  question_id bigint null,
  display_order bigint null,
  answer_text text null,
  answer_explanation text null,
  is_correct text null,
  choice_label text null,
  choice_image_url text null,
  choice_category_tags jsonb null,
  choice_category_tag_rationale text null,
  skill_gap text null,
  teaching_action text null,
  created_by text null,
  last_edited_by text null,
  updated_at timestamp with time zone null,
  constraint test_pack_answer_choices_pkey primary key (id),
  constraint fk_test_pack_answer_choices_question_id foreign key (question_id) references dev.test_pack_questions (question_id)
);

-- Create unique index for answer choices
CREATE UNIQUE INDEX IF NOT EXISTS unique_test_pack_answer_choice 
ON dev.test_pack_answer_choices using btree (question_id, display_order);

-- Create function to fetch choices
CREATE OR REPLACE FUNCTION dev.fetch_test_pack_choices(p_question_id bigint)
RETURNS TABLE (
    id uuid,
    question_id bigint,
    display_order bigint,
    answer_text text,
    answer_explanation text,
    is_correct text,
    choice_label text,
    choice_image_url text,
    choice_category_tags jsonb,
    choice_category_tag_rationale text,
    skill_gap text,
    teaching_action text,
    created_by text,
    last_edited_by text,
    updated_at timestamp with time zone
) AS $$
BEGIN
    -- First verify the question exists
    IF NOT EXISTS (SELECT 1 FROM dev.test_pack_questions WHERE question_id = p_question_id) THEN
        RAISE EXCEPTION 'Question with ID % not found', p_question_id;
    END IF;

    RETURN QUERY
    SELECT 
        tpac.id,
        tpac.question_id,
        tpac.display_order,
        tpac.answer_text,
        tpac.answer_explanation,
        tpac.is_correct,
        tpac.choice_label,
        tpac.choice_image_url,
        tpac.choice_category_tags,
        tpac.choice_category_tag_rationale,
        tpac.skill_gap,
        tpac.teaching_action,
        tpac.created_by,
        tpac.last_edited_by,
        tpac.updated_at
    FROM dev.test_pack_answer_choices tpac
    WHERE tpac.question_id = p_question_id
    ORDER BY tpac.display_order ASC;
END;
$$ LANGUAGE plpgsql; 