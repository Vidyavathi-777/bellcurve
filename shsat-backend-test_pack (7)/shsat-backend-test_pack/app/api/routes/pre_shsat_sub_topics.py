from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.db.supabase import supabase
from app.models.pre_shsat_sub_topic import SubTopicBase, SubTopicCreate, SubTopicUpdate, SubTopicOut

router = APIRouter()

@router.get("/sub-topics", response_model=List[SubTopicOut])
async def get_sub_topics():
    response = supabase.table("pre_shsat_sub_topics").select("*").execute()
    return response.data

@router.get("/sub-topics/{sub_topic_id}", response_model=SubTopicOut)
async def get_sub_topic(sub_topic_id: int):
    response = supabase.table("pre_shsat_sub_topics").select("*").eq("id", sub_topic_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Sub-topic not found")
    return response.data[0]

@router.get("/topics/{topic_id}/sub-topics", response_model=List[SubTopicOut])
async def get_topic_sub_topics(topic_id: int):
    response = supabase.table("pre_shsat_sub_topics").select("*").eq("topic_id", topic_id).execute()
    return response.data

@router.post("/sub-topics", response_model=SubTopicOut)
async def create_sub_topic(sub_topic: SubTopicCreate):
    response = supabase.table("pre_shsat_sub_topics").insert(sub_topic.dict()).execute()
    return response.data[0]

@router.put("/sub-topics/{sub_topic_id}", response_model=SubTopicOut)
async def update_sub_topic(sub_topic_id: int, sub_topic: SubTopicUpdate):
    response = supabase.table("pre_shsat_sub_topics").update(sub_topic.dict(exclude_unset=True)).eq("id", sub_topic_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Sub-topic not found")
    return response.data[0]

@router.delete("/sub-topics/{sub_topic_id}")
async def delete_sub_topic(sub_topic_id: int):
    response = supabase.table("pre_shsat_sub_topics").delete().eq("id", sub_topic_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Sub-topic not found")
    return {"message": "Sub-topic deleted successfully"}

@router.get("/topics/{topic_title}/sub-topics", response_model=List[SubTopicOut])
async def get_subtopics_by_topic_title(topic_title: str):
    # First get the topic by title
    topic_response = supabase.table("pre_shsat_topics").select("id").eq("title", topic_title).execute()
    if not topic_response.data:
        raise HTTPException(status_code=404, detail="Topic not found")
    
    topic_id = topic_response.data[0]["id"]
    
    # Then get all sub-topics for this topic
    subtopics_response = supabase.table("pre_shsat_sub_topics").select("*").eq("topic_id", topic_id).execute()
    return subtopics_response.data 