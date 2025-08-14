-- Drop existing view if it exists
DROP VIEW IF EXISTS public.test_pack_graph_selector_points;

-- Create view for graph selector points in public schema
CREATE OR REPLACE VIEW public.test_pack_graph_selector_points AS
SELECT * FROM dev.test_pack_graph_selector_points;

-- Create INSTEAD OF triggers for INSERT, UPDATE, and DELETE operations
CREATE OR REPLACE FUNCTION public.test_pack_graph_selector_points_insert()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO dev.test_pack_graph_selector_points (
        question_id, x, y, is_correct, point_label, 
        created_by, last_edited_by, created_at, updated_at
    ) VALUES (
        NEW.question_id, NEW.x, NEW.y, NEW.is_correct, NEW.point_label,
        NEW.created_by, NEW.last_edited_by, COALESCE(NEW.created_at, NOW()), COALESCE(NEW.updated_at, NOW())
    )
    RETURNING * INTO NEW;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION public.test_pack_graph_selector_points_update()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE dev.test_pack_graph_selector_points SET
        question_id = NEW.question_id,
        x = NEW.x,
        y = NEW.y,
        is_correct = NEW.is_correct,
        point_label = NEW.point_label,
        created_by = NEW.created_by,
        last_edited_by = NEW.last_edited_by,
        created_at = NEW.created_at,
        updated_at = COALESCE(NEW.updated_at, NOW())
    WHERE id = OLD.id
    RETURNING * INTO NEW;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION public.test_pack_graph_selector_points_delete()
RETURNS TRIGGER AS $$
BEGIN
    DELETE FROM dev.test_pack_graph_selector_points WHERE id = OLD.id;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS test_pack_graph_selector_points_insert_trigger ON public.test_pack_graph_selector_points;
CREATE TRIGGER test_pack_graph_selector_points_insert_trigger
    INSTEAD OF INSERT ON public.test_pack_graph_selector_points
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_graph_selector_points_insert();

DROP TRIGGER IF EXISTS test_pack_graph_selector_points_update_trigger ON public.test_pack_graph_selector_points;
CREATE TRIGGER test_pack_graph_selector_points_update_trigger
    INSTEAD OF UPDATE ON public.test_pack_graph_selector_points
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_graph_selector_points_update();

DROP TRIGGER IF EXISTS test_pack_graph_selector_points_delete_trigger ON public.test_pack_graph_selector_points;
CREATE TRIGGER test_pack_graph_selector_points_delete_trigger
    INSTEAD OF DELETE ON public.test_pack_graph_selector_points
    FOR EACH ROW
    EXECUTE FUNCTION public.test_pack_graph_selector_points_delete(); 