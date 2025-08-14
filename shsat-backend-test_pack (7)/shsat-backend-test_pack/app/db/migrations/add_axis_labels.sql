-- Add axis label columns and missing grid_interval column for graph selector questions
ALTER TABLE pre_shsat_questions_clone 
ADD COLUMN x_axis_label TEXT NULL,
ADD COLUMN y_axis_label TEXT NULL,
ADD COLUMN grid_interval NUMERIC NULL DEFAULT 1.0;

-- Add comments for documentation
COMMENT ON COLUMN pre_shsat_questions_clone.x_axis_label IS 'Custom label for X-axis in graph selector questions (e.g., "Number of balls")';
COMMENT ON COLUMN pre_shsat_questions_clone.y_axis_label IS 'Custom label for Y-axis in graph selector questions (e.g., "Number of people")';
COMMENT ON COLUMN pre_shsat_questions_clone.grid_interval IS 'Grid interval for graph selector questions (default: 1.0)'; 