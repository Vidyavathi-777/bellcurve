-- Create view for test pack topics with passages
CREATE OR REPLACE VIEW test_pack_topics AS
SELECT 
    t.id,
    t.title,
    t.created_at,
    t.updated_at
FROM dev.test_pack_topics t;

-- Create view for test pack subtopics with passages
CREATE OR REPLACE VIEW test_pack_sub_topics AS
SELECT 
    st.id,
    st.topic_id,
    st.title,
    st.created_at,
    st.updated_at
FROM dev.test_pack_sub_topics st; 