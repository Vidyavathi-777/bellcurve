-- Add image_url column to pre_shsat_passages table
ALTER TABLE public.pre_shsat_passages 
ADD COLUMN IF NOT EXISTS image_url TEXT;

-- Add index for performance if needed
CREATE INDEX IF NOT EXISTS idx_passages_image_url ON public.pre_shsat_passages(image_url) WHERE image_url IS NOT NULL;

-- Update updated_at trigger if it exists
-- (assuming there might be a trigger for updated_at) 