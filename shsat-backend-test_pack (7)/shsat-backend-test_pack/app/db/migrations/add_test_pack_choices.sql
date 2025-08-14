-- Create test_pack_choices table in dev schema
CREATE TABLE IF NOT EXISTS dev.test_pack_choices (
    id SERIAL PRIMARY KEY,
    question_id INTEGER NOT NULL REFERENCES dev.test_pack_questions(question_id) ON DELETE CASCADE,
    choice_text TEXT NOT NULL,
    is_correct BOOLEAN NOT NULL DEFAULT false,
    choice_order INTEGER,
    created_by TEXT,
    last_edited_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Create index on question_id for faster lookups
CREATE INDEX IF NOT EXISTS idx_test_pack_choices_question_id ON dev.test_pack_choices(question_id);

-- Create view in public schema
CREATE OR REPLACE VIEW public.test_pack_choices AS 
SELECT * FROM dev.test_pack_choices;

-- Create instead of insert trigger
CREATE OR REPLACE FUNCTION public.test_pack_choices_insert()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO dev.test_pack_choices (
        question_id,
        choice_text,
        is_correct,
        choice_order,
        created_by,
        last_edited_by,
        created_at,
        updated_at
    ) VALUES (
        NEW.question_id,
        NEW.choice_text,
        COALESCE(NEW.is_correct, false),
        NEW.choice_order,
        NEW.created_by,
        NEW.last_edited_by,
        COALESCE(NEW.created_at, now()),
        COALESCE(NEW.updated_at, now())
    )
    RETURNING * INTO NEW;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER test_pack_choices_insert_trigger
    INSTEAD OF INSERT ON public.test_pack_choices
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_choices_insert();

-- Create instead of update trigger
CREATE OR REPLACE FUNCTION public.test_pack_choices_update()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE dev.test_pack_choices SET
        choice_text = NEW.choice_text,
        is_correct = NEW.is_correct,
        choice_order = NEW.choice_order,
        last_edited_by = NEW.last_edited_by,
        updated_at = COALESCE(NEW.updated_at, now())
    WHERE id = OLD.id
    RETURNING * INTO NEW;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER test_pack_choices_update_trigger
    INSTEAD OF UPDATE ON public.test_pack_choices
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_choices_update();

-- Create instead of delete trigger
CREATE OR REPLACE FUNCTION public.test_pack_choices_delete()
RETURNS TRIGGER AS $$
BEGIN
    DELETE FROM dev.test_pack_choices WHERE id = OLD.id;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER test_pack_choices_delete_trigger
    INSTEAD OF DELETE ON public.test_pack_choices
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_choices_delete(); 