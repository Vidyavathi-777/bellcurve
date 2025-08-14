-- Make topic_id and sub_topic_id columns nullable in pre_shsat_passages table
ALTER TABLE public.pre_shsat_passages 
ALTER COLUMN topic_id DROP NOT NULL,
ALTER COLUMN sub_topic_id DROP NOT NULL; 