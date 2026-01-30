"""FastAPI application entry point."""

import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .routes import router

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="LinkedIn Post Generator",
    description="Generate LinkedIn posts from URLs and local files using Claude AI",
    version="1.0.0"
)

# Include API routes
app.include_router(router)

# Get the directory containing this file
BASE_DIR = Path(__file__).resolve().parent

# Mount static files
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/")
async def serve_index():
    """Serve the main UI."""
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    # Create content folder if it doesn't exist
    content_folder = os.getenv("CONTENT_FOLDER", "./content")
    if not os.path.isabs(content_folder):
        content_folder = os.path.abspath(content_folder)

    os.makedirs(content_folder, exist_ok=True)
    print(f"Content folder: {content_folder}")
    print("LinkedIn Post Generator is running!")
