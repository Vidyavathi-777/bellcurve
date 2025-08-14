-- Create test pack passages table in dev schema
CREATE TABLE IF NOT EXISTS dev.test_pack_passages (
  id serial not null,
  topic_id integer null,
  sub_topic_id integer null,
  passage text not null,
  start_page integer null,
  end_page integer null,
  created_at timestamp without time zone null default now(),
  updated_at timestamp without time zone null default now(),
  media jsonb null,
  image_url text null,
  created_by text null,
  last_edited_by text null,
  constraint test_pack_passages_pkey primary key (id),
  constraint test_pack_passages_sub_topic_id_fkey foreign KEY (sub_topic_id) references dev.test_pack_sub_topics (id),
  constraint test_pack_passages_topic_id_fkey foreign KEY (topic_id) references dev.test_pack_topics (id)
) TABLESPACE pg_default;

-- Create index for image_url
CREATE INDEX IF NOT EXISTS idx_test_pack_passages_image_url 
ON dev.test_pack_passages using btree (image_url) TABLESPACE pg_default
WHERE (image_url is not null);

-- Create view in public schema
CREATE OR REPLACE VIEW public.test_pack_passages AS
SELECT * FROM dev.test_pack_passages;

-- Create INSTEAD OF triggers for the view
CREATE OR REPLACE FUNCTION public.test_pack_passages_insert()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO dev.test_pack_passages (
        topic_id, sub_topic_id, passage, start_page, end_page,
        media, image_url, created_by, last_edited_by,
        created_at, updated_at
    ) VALUES (
        NEW.topic_id, NEW.sub_topic_id, NEW.passage, NEW.start_page, NEW.end_page,
        NEW.media, NEW.image_url, NEW.created_by, NEW.last_edited_by,
        COALESCE(NEW.created_at, NOW()), COALESCE(NEW.updated_at, NOW())
    )
    RETURNING * INTO NEW;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION public.test_pack_passages_update()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE dev.test_pack_passages SET
        topic_id = NEW.topic_id,
        sub_topic_id = NEW.sub_topic_id,
        passage = NEW.passage,
        start_page = NEW.start_page,
        end_page = NEW.end_page,
        media = NEW.media,
        image_url = NEW.image_url,
        created_by = NEW.created_by,
        last_edited_by = NEW.last_edited_by,
        updated_at = COALESCE(NEW.updated_at, NOW())
    WHERE id = OLD.id
    RETURNING * INTO NEW;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION public.test_pack_passages_delete()
RETURNS TRIGGER AS $$
BEGIN
    DELETE FROM dev.test_pack_passages WHERE id = OLD.id;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS test_pack_passages_insert_trigger ON public.test_pack_passages;
CREATE TRIGGER test_pack_passages_insert_trigger
    INSTEAD OF INSERT ON public.test_pack_passages
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_passages_insert();

DROP TRIGGER IF EXISTS test_pack_passages_update_trigger ON public.test_pack_passages;
CREATE TRIGGER test_pack_passages_update_trigger
    INSTEAD OF UPDATE ON public.test_pack_passages
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_passages_update();

DROP TRIGGER IF EXISTS test_pack_passages_delete_trigger ON public.test_pack_passages;
CREATE TRIGGER test_pack_passages_delete_trigger
    INSTEAD OF DELETE ON public.test_pack_passages
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_passages_delete(); 