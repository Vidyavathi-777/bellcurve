from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.db.supabase import supabase
from app.models.pre_shsat_chapter import ChapterBase, ChapterCreate, ChapterUpdate, ChapterOut

router = APIRouter()

@router.get("/chapters", response_model=List[ChapterOut])
async def get_chapters(subject: Optional[str] = Query(None)):
    query = supabase.table("pre_shsat_chapters").select("*")
    if subject:
        query = query.eq("subject", subject)
    response = query.execute()
    return response.data

@router.get("/chapters/{chapter_number}", response_model=ChapterOut)
async def get_chapter(chapter_number: int):
    response = supabase.table("pre_shsat_chapters").select("*").eq("chapter_number", chapter_number).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return response.data[0]

@router.get("/chapters/{chapter_number}/title", response_model=str)
async def get_chapter_title(chapter_number: int):
    response = supabase.table("pre_shsat_chapters").select("title").eq("chapter_number", chapter_number).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return response.data[0]["title"]

@router.post("/chapters", response_model=ChapterOut)
async def create_chapter(chapter: ChapterCreate):
    response = supabase.table("pre_shsat_chapters").insert(chapter.dict()).execute()
    return response.data[0]

@router.put("/chapters/{chapter_number}", response_model=ChapterOut)
async def update_chapter(chapter_number: int, chapter: ChapterUpdate):
    response = supabase.table("pre_shsat_chapters").update(chapter.dict(exclude_unset=True)).eq("chapter_number", chapter_number).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return response.data[0]

@router.delete("/chapters/{chapter_number}")
async def delete_chapter(chapter_number: int):
    response = supabase.table("pre_shsat_chapters").delete().eq("chapter_number", chapter_number).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return {"message": "Chapter deleted successfully"}
