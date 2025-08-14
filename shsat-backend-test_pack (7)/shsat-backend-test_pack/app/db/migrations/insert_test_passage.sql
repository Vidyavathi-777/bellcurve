-- Insert a test passage
INSERT INTO dev.test_pack_passages (
    passage,
    created_by,
    last_edited_by,
    created_at,
    updated_at
) VALUES (
    'This is a sample reading passage about a scientific topic. The text should be comprehensive enough for multiple questions.',
    'admin@example.com',
    'admin@example.com',
    now(),
    now()
) RETURNING id; 