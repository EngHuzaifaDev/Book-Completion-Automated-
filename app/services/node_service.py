import asyncio
from app.core.database import db

nodes_collection = db["book_nodes"]

async def save_node(doc: dict):
    await asyncio.to_thread(nodes_collection.insert_one, doc)

async def get_node(node_id: str, user_id: str = None):
    query = {"node_id": node_id}
    if user_id:
        query["user_id"] = user_id
    doc = await asyncio.to_thread(nodes_collection.find_one, query)
    return doc

async def update_node(node_id: str, user_id: str, updates: dict):
    await asyncio.to_thread(
        nodes_collection.update_one,
        {"node_id": node_id, "user_id": user_id},
        {"$set": updates}
    )

async def get_user_nodes(user_id: str, node_type: str = None):
    query = {"user_id": user_id}
    if node_type:
        query["type"] = node_type
    cursor = nodes_collection.find(query).sort("created_at", -1)
    return await asyncio.to_thread(list, cursor)

async def get_chapters_by_outline(outline_node_id: str, user_id: str = None):
    query = {"outline_node_id": outline_node_id, "type": "chapter"}
    if user_id:
        query["user_id"] = user_id
    cursor = nodes_collection.find(query).sort("chapter_index", 1)
    return await asyncio.to_thread(list, cursor)

async def get_chapters_up_to_index(outline_node_id: str, max_index: int, user_id: str = None):
    """Get chapters with chapter_index < max_index (useful for context chaining)."""
    query = {
        "outline_node_id": outline_node_id,
        "type": "chapter",
        "chapter_index": {"$lt": max_index}
    }
    if user_id:
        query["user_id"] = user_id
    cursor = nodes_collection.find(query).sort("chapter_index", 1)
    return await asyncio.to_thread(list, cursor)