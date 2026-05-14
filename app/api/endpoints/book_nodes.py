from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
import tempfile
import os
from app.services.email_service import send_email
from app.services.node_service import get_chapters_by_outline
from datetime import datetime
import uuid
from app.schemas.book_node import (
    OutlineRequest, OutlineResponse, RetryOutlineRequest,
    ChapterRequest, ChapterResponse, RetryChapterRequest
)
from app.services.deepseek_service import generate_outline, generate_chapter
from app.services.node_service import (
    save_node, get_node, update_node, get_user_nodes,
    get_chapters_up_to_index
)
from app.utils.text_shortener import shorten_text

from app.api.deps import get_current_user
import tempfile
from fastapi.responses import FileResponse
from app.core.config import Settings


router = APIRouter(prefix="/book", tags=["book"])

# ========== OUTLINE ENDPOINTS ==========

@router.post("/outline", response_model=OutlineResponse)
async def create_outline(
    req: OutlineRequest,
    current_user = Depends(get_current_user)
):
    # 1. Call DeepSeek – returns (outline_text, chapters_list)
    outline, chapters_list = await generate_outline(req.title, req.notes_before)
    outline_short = shorten_text(outline, 200)
    
    # 2. Save to DB
    node_id = str(uuid.uuid4())
    now = datetime.now()
    doc = {
        "node_id": node_id,
        "user_id": current_user["id"],
        "type": "outline",
        "title": req.title,
        "notes_before": req.notes_before,
        "generated_outline": outline,
        "outline_short": outline_short,
        "chapters_list": chapters_list,
        "status": "outline_generated",
        "created_at": now,
        "updated_at": now,
        "version": 1
    }
    await save_node(doc)
    
    return OutlineResponse(
        node_id=node_id,
        title=req.title,
        notes_before=req.notes_before,
        generated_outline=outline,
        outline_short=outline_short,
        chapters_list=chapters_list,
        created_at=now,
        status=doc["status"]
    )

@router.get("/outline/{node_id}", response_model=OutlineResponse)
async def get_outline(
    node_id: str,
    current_user = Depends(get_current_user)
):
    node = await get_node(node_id, current_user["id"])
    if not node or node.get("type") != "outline":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Outline not found")
    
    return OutlineResponse(
        node_id=node["node_id"],
        title=node["title"],
        notes_before=node["notes_before"],
        generated_outline=node["generated_outline"],
        outline_short=node["outline_short"],
        chapters_list=node.get("chapters_list", []),
        created_at=node["created_at"],
        status=node["status"]
    )
@router.put("/outline/regenerate", response_model=OutlineResponse)   # 👈 add response_model
async def regenerate_outline(
    req: RetryOutlineRequest,
    current_user = Depends(get_current_user)
):
    node = await get_node(req.node_id, current_user["id"])
    if not node or node.get("type") != "outline":
        raise HTTPException(404, "Outline not found")
    
    # Regenerate with updated notes
    new_outline, new_chapters_list = await generate_outline(node["title"], req.new_notes_before)
    new_short = shorten_text(new_outline, 200)
    now = datetime.utcnow()
    
    await update_node(req.node_id, current_user["id"], {
        "notes_before": req.new_notes_before,
        "generated_outline": new_outline,
        "outline_short": new_short,
        "chapters_list": new_chapters_list,
        "updated_at": now,
        "version": node.get("version", 1) + 1,
        "status": "outline_regenerated"
    })
    
    # 🔁 Fetch the updated node to return a full OutlineResponse
    updated_node = await get_node(req.node_id, current_user["id"])
    
    return OutlineResponse(
        node_id=updated_node["node_id"],
        title=updated_node["title"],
        notes_before=updated_node["notes_before"],
        generated_outline=updated_node["generated_outline"],
        outline_short=updated_node["outline_short"],
        chapters_list=updated_node.get("chapters_list", []),
        created_at=updated_node["created_at"],
        status=updated_node["status"]
    )
    
    return {
        "node_id": req.node_id,
        "new_outline": new_outline,
        "outline_short": new_short,
        "chapters_list": new_chapters_list,
        "message": "Outline regenerated successfully"
    }

# ========== CHAPTER ENDPOINTS ==========

@router.post("/chapter", response_model=ChapterResponse)
async def create_chapter(
    req: ChapterRequest,
    current_user = Depends(get_current_user)
):
    # 1. Get the outline node
    outline_node = await get_node(req.outline_node_id, current_user["id"])
    if not outline_node or outline_node.get("type") != "outline":
        raise HTTPException(404, "Outline node not found")
    
    outline_text = outline_node["generated_outline"]
    
    # 2. Get previous chapters (for context chaining)
    previous_chapters = await get_chapters_up_to_index(
        req.outline_node_id,
        req.chapter_index,   # chapters with index < current index
        current_user["id"]
    )
    previous_summaries = [c.get("chapter_short", "") for c in previous_chapters]
    
    # 3. Generate chapter
    chapter_content = await generate_chapter(
        outline=outline_text,
        chapter_index=req.chapter_index,
        chapter_title=req.chapter_title,
        previous_chapter_summaries=previous_summaries,
        chapter_notes=req.chapter_notes
    )
    chapter_short = shorten_text(chapter_content, 200)
    
    # 4. Save chapter node
    node_id = str(uuid.uuid4())
    now = datetime.utcnow()
    doc = {
        "node_id": node_id,
        "user_id": current_user["id"],
        "type": "chapter",
        "outline_node_id": req.outline_node_id,
        "chapter_index": req.chapter_index,
        "chapter_title": req.chapter_title,
        "chapter_notes": req.chapter_notes,
        "generated_chapter": chapter_content,
        "chapter_short": chapter_short,
        "status": "chapter_generated",
        "created_at": now,
        "updated_at": now,
        "version": 1
    }
    await save_node(doc)
    
    return ChapterResponse(
        node_id=node_id,
        outline_node_id=req.outline_node_id,
        chapter_index=req.chapter_index,
        chapter_title=req.chapter_title,
        chapter_notes=req.chapter_notes,
        generated_chapter=chapter_content,
        chapter_short=chapter_short,
        created_at=now,
        status=doc["status"]
    )

@router.put("/chapter/regenerate", response_model=ChapterResponse)   # 👈 add response_model
async def regenerate_chapter(
    req: RetryChapterRequest,
    current_user = Depends(get_current_user)
):
    # 1. Fetch existing chapter node
    chapter_node = await get_node(req.node_id, current_user["id"])
    if not chapter_node or chapter_node.get("type") != "chapter":
        raise HTTPException(404, "Chapter not found")
    
    # 2. Fetch parent outline
    outline_node = await get_node(chapter_node["outline_node_id"], current_user["id"])
    if not outline_node:
        raise HTTPException(404, "Parent outline not found")
    
    # 3. Fetch all previous chapters (to keep context)
    previous_chapters = await get_chapters_up_to_index(
        chapter_node["outline_node_id"],
        chapter_node["chapter_index"],
        current_user["id"]
    )
    previous_summaries = [c.get("chapter_short", "") for c in previous_chapters]
    
    # 4. Regenerate with new notes
    new_chapter = await generate_chapter(
        outline=outline_node["generated_outline"],
        chapter_index=chapter_node["chapter_index"],
        chapter_title=chapter_node["chapter_title"],
        previous_chapter_summaries=previous_summaries,
        chapter_notes=req.new_chapter_notes
    )
    new_short = shorten_text(new_chapter, 200)
    now = datetime.utcnow()
    
    # 5. Update chapter node
    await update_node(req.node_id, current_user["id"], {
        "chapter_notes": req.new_chapter_notes,
        "generated_chapter": new_chapter,
        "chapter_short": new_short,
        "updated_at": now,
        "version": chapter_node.get("version", 1) + 1,
        "status": "chapter_regenerated"
    })
    
    # 6. Fetch the updated node
    updated_node = await get_node(req.node_id, current_user["id"])
    
    # 7. Return ChapterResponse (same shape as create_chapter)
    return ChapterResponse(
        node_id=updated_node["node_id"],
        outline_node_id=updated_node["outline_node_id"],
        chapter_index=updated_node["chapter_index"],
        chapter_title=updated_node["chapter_title"],
        chapter_notes=updated_node.get("chapter_notes", ""),
        generated_chapter=updated_node["generated_chapter"],
        chapter_short=updated_node["chapter_short"],
        created_at=updated_node["created_at"],
        status=updated_node["status"]
    )

# ========== LIST NODES ==========

@router.get("/my-nodes")
async def list_my_nodes(current_user = Depends(get_current_user)):
    nodes = await get_user_nodes(current_user["id"])
    return [
        {
            "node_id": n["node_id"],
            "type": n["type"],
            "title": n.get("title") or n.get("chapter_title"),
            "status": n["status"],
            "created_at": n["created_at"]
        }
        for n in nodes
    ]
    
    
    


@router.get("/compile")
async def compile_book(
    outline_node_id: str,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user)
):
    # 1. Verify outline exists and belongs to user
    outline_node = await get_node(outline_node_id, current_user["id"])
    if not outline_node or outline_node.get("type") != "outline":
        raise HTTPException(404, "Outline not found")
    
    # 2. Fetch all chapters for this outline, sorted by chapter_index
    chapters = await get_chapters_by_outline(outline_node_id, current_user["id"])
    if not chapters:
        raise HTTPException(400, "No chapters found for this outline")
    
    # 3. Build the full text content (THIS WAS MISSING)
    book_title = outline_node["title"]
    content = f"{book_title}\n{'=' * len(book_title)}\n\n"
    
    for ch in chapters:
        content += f"Chapter {ch['chapter_index']}: {ch['chapter_title']}\n"
        content += "-" * len(f"Chapter {ch['chapter_index']}: {ch['chapter_title']}") + "\n"
        content += ch['generated_chapter'] + "\n\n"
    
    # 4. Create a temporary file and write content
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    
    # 5. Send email with attachment (if email configured)
    user_email = current_user.get("email")
    if user_email and Settings.RESEND_API_KEY:
        background_tasks.add_task(
            send_email,
            to=user_email,
            subject=f"Book '{book_title}' compilation complete",
            text=f"Your book '{book_title}' has been successfully compiled.\n\nThe file is attached to this email.",
            attachment_path=tmp_path
        )
    
    # 6. Return the file for download
    return FileResponse(
        path=tmp_path,
        media_type="text/plain",
        filename=f"{book_title.replace(' ', '_')}.txt"
    )