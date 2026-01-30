"""API routes for LinkedIn Post Generator."""

import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from .services.url_extractor import extract_from_multiple_urls
from .services.file_parser import list_files_in_folder, parse_file
from .services.post_generator import generate_post, get_available_tones, refine_post

router = APIRouter()


class GenerateRequest(BaseModel):
    urls: Optional[list[str]] = None
    files: Optional[list[str]] = None
    tone: str = "professional"
    custom_tone: Optional[str] = None


class GenerateResponse(BaseModel):
    post: str
    char_count: int
    success: bool
    error: Optional[str] = None


class FilesResponse(BaseModel):
    files: list[dict]
    folder: str


class ParseFilesRequest(BaseModel):
    files: list[str]


class ParseFilesResponse(BaseModel):
    results: list[dict]


class TonesResponse(BaseModel):
    tones: list[dict]


class RefineRequest(BaseModel):
    current_post: str
    feedback: str
    original_content: Optional[str] = None


@router.get("/api/tones", response_model=TonesResponse)
async def get_tones():
    """Get available tones for post generation."""
    return {"tones": get_available_tones()}


@router.get("/api/files", response_model=FilesResponse)
async def list_files():
    """List files in the content folder."""
    content_folder = os.getenv("CONTENT_FOLDER", "./content")

    # Resolve relative path
    if not os.path.isabs(content_folder):
        content_folder = os.path.abspath(content_folder)

    files = list_files_in_folder(content_folder)
    return {"files": files, "folder": content_folder}


@router.post("/api/files/parse", response_model=ParseFilesResponse)
async def parse_files(request: ParseFilesRequest):
    """Parse selected files and return their content."""
    results = []

    for file_path in request.files:
        if os.path.exists(file_path):
            result = parse_file(file_path)
            if result:
                results.append(result)
            else:
                results.append({
                    "filename": os.path.basename(file_path),
                    "type": "unknown",
                    "content": "",
                    "success": False,
                    "error": "Unsupported file type"
                })
        else:
            results.append({
                "filename": file_path,
                "type": "unknown",
                "content": "",
                "success": False,
                "error": "File not found"
            })

    return {"results": results}


@router.post("/api/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    """Generate a LinkedIn post from URLs and/or files."""
    all_content = []
    images = []

    # Process URLs
    if request.urls:
        url_results = await extract_from_multiple_urls(request.urls)
        for result in url_results:
            if result.get("success"):
                title = result.get("title", "")
                content = result.get("content", "")
                if title or content:
                    all_content.append(f"[Source: {result['url']}]\n{title}\n\n{content}")
            else:
                all_content.append(f"[Could not extract from {result['url']}: {result.get('error', 'Unknown error')}]")

    # Process files
    if request.files:
        for file_path in request.files:
            if os.path.exists(file_path):
                result = parse_file(file_path)
                if result and result.get("success"):
                    if result.get("type") == "image":
                        images.append(result)
                    elif result.get("content"):
                        all_content.append(f"[File: {result['filename']}]\n{result['content']}")

                    # Handle images from ZIP files
                    if result.get("images"):
                        images.extend(result["images"])

    # Validate we have content
    combined_content = "\n\n---\n\n".join(all_content)

    if not combined_content.strip() and not images:
        raise HTTPException(
            status_code=400,
            detail="No content could be extracted from the provided URLs or files."
        )

    # Generate the post
    result = await generate_post(
        content=combined_content,
        tone=request.tone,
        custom_tone=request.custom_tone,
        images=images if images else None
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=500,
            detail=result.get("error", "Failed to generate post")
        )

    return result


@router.post("/api/refine", response_model=GenerateResponse)
async def refine(request: RefineRequest):
    """Refine a LinkedIn post based on user feedback."""
    if not request.current_post.strip():
        raise HTTPException(
            status_code=400,
            detail="No post to refine."
        )

    if not request.feedback.strip():
        raise HTTPException(
            status_code=400,
            detail="Please provide feedback for how to refine the post."
        )

    result = await refine_post(
        current_post=request.current_post,
        feedback=request.feedback,
        original_content=request.original_content
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=500,
            detail=result.get("error", "Failed to refine post")
        )

    return result
