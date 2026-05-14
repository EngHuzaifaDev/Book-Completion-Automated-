import httpx
import re
from app.core.config import Settings

async def _call_deepseek(prompt: str, max_tokens: int = 1000, temperature: float = 0.7) -> str:
    """Send a prompt to DeepSeek API and return the response text."""
    headers = {
        "Authorization": f"Bearer {Settings.DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": Settings.MODEL_VERSION,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{Settings.DEEPSEEK_URL}/v1/chat/completions",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


def parse_chapters_from_outline(outline_text: str) -> list[str]:
    """
    Extract chapter titles from outline text.
    Looks for lines starting with a number followed by a dot or parenthesis.
    Example: "1. Introduction" or "1) Background"
    Returns list of chapter titles (without the number prefix).
    """
    lines = outline_text.split('\n')
    chapters = []
    chapter_pattern = re.compile(r'^\s*\d+[\.\)]\s+(.+)')
    
    for line in lines:
        match = chapter_pattern.match(line)
        if match:
            chapters.append(match.group(1).strip())
    
    # If no numbered list found, try to find lines containing "Chapter X:"
    if not chapters:
        alt_pattern = re.compile(r'Chapter\s+\d+[:\-]\s+(.+)', re.IGNORECASE)
        for line in lines:
            match = alt_pattern.match(line)
            if match:
                chapters.append(match.group(1).strip())
    
    return chapters


async def generate_outline(title: str, notes_before: str) -> tuple[str, list[str]]:
    """
    Returns (full_outline_text, list_of_chapter_titles)
    """
    prompt = f"""You are an expert book outline generator.
Title: {title}
Author's notes: {notes_before}

Generate a chapter-by-chapter outline for this book.
First, list the chapters as a numbered list (e.g., "1. Chapter One Title").
Then, after an empty line, provide a detailed description for each chapter.

Example format:
1. Introduction to AI
2. History of AI
3. Modern Applications

Detailed outline:
Chapter 1: Introduction to AI - This chapter covers...
Chapter 2: History of AI - From Turing to deep learning...
...

Now generate for the given title."""

    response_text = await _call_deepseek(prompt, max_tokens=1200, temperature=0.7)
    chapters = parse_chapters_from_outline(response_text)
    return response_text, chapters


async def generate_chapter(
    outline: str,
    chapter_index: int,
    chapter_title: str,
    previous_chapter_summaries: list,
    chapter_notes: str = ""
) -> str:
    context = ""
    if previous_chapter_summaries:
        context = "Previous chapters summaries:\n" + "\n".join(
            f"Chapter {i+1}: {s}" for i, s in enumerate(previous_chapter_summaries)
        )
    
    prompt = f"""You are writing a book chapter.
Book outline:
{outline}

{context}

Now write Chapter {chapter_index}: {chapter_title}

Author's notes for this chapter: {chapter_notes if chapter_notes else "None"}

Write a complete, engaging chapter (approx 500-1000 words). Return only plain text."""
    return await _call_deepseek(prompt, max_tokens=1500, temperature=0.8)