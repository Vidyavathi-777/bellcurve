from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.db.supabase import supabase
from app.models.pre_shsat_topic import TopicBase, TopicCreate, TopicUpdate, TopicOut
from app.models.pre_shsat_sub_topic import SubTopicOut

router = APIRouter()

@router.get("/topics", response_model=List[TopicOut])
async def get_topics():
    response = supabase.table("pre_shsat_topics").select("*").execute()
    return response.data

@router.get("/topics/{topic_id}", response_model=TopicOut)
async def get_topic(topic_id: int):
    response = supabase.table("pre_shsat_topics").select("*").eq("id", topic_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Topic not found")
    return response.data[0]

@router.get("/chapters/{chapter_number}/topics", response_model=List[TopicOut])
async def get_chapter_topics(chapter_number: int):
    response = supabase.table("pre_shsat_topics").select("*").eq("chapter_number", chapter_number).execute()
    return response.data

@router.post("/topics", response_model=TopicOut)
async def create_topic(topic: TopicCreate):
    response = supabase.table("pre_shsat_topics").insert(topic.dict()).execute()
    return response.data[0]

@router.put("/topics/{topic_id}", response_model=TopicOut)
async def update_topic(topic_id: int, topic: TopicUpdate):
    response = supabase.table("pre_shsat_topics").update(topic.dict(exclude_unset=True)).eq("id", topic_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Topic not found")
    return response.data[0]

@router.delete("/topics/{topic_id}")
async def delete_topic(topic_id: int):
    response = supabase.table("pre_shsat_topics").delete().eq("id", topic_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Topic not found")
    return {"message": "Topic deleted successfully"}

@router.get("/chapters/{chapter_number}/topics-with-subtopics", response_model=List[dict])
async def get_chapter_topics_with_subtopics(chapter_number: int):
    # First get all topics for the chapter
    topics_response = supabase.table("pre_shsat_topics").select("*").eq("chapter_number", chapter_number).execute()
    if not topics_response.data:
        return []
    
    # For each topic, get its sub-topics
    result = []
    for topic in topics_response.data:
        subtopics_response = supabase.table("pre_shsat_sub_topics").select("*").eq("topic_id", topic["id"]).execute()
        topic_data = {
            "id": topic["id"],
            "chapter_number": topic["chapter_number"],
            "title": topic["title"],
            "created_at": topic["created_at"],
            "updated_at": topic["updated_at"],
            "sub_topics": subtopics_response.data
        }
        result.append(topic_data)
    
    return result 