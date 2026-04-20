from datetime import datetime
from pathlib import Path
import re

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

app = FastAPI(title="Precision Curator Capture API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://frontend-4a4vsx6gr-johncarlogamayos-projects.vercel.app",
        "https://frontend-johncarlogamayos-projects.vercel.app",
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent.parent
CAPTURE_DIR = BASE_DIR / "captures"
CAPTURE_DIR.mkdir(parents=True, exist_ok=True)

SAFE_CAMERA_KIND = re.compile(r"[^a-zA-Z0-9_-]+")
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
ADMIN_KEY = "C1cSzjkMav63CF3MhzPKefd47wj5P15oKiqOTnylZDhANaZ6nB"

@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "backend"}

@app.get("/admin/captures")
async def list_captures(key: str) -> dict:
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Invalid admin key")
    # Return all webp files, newest first
    files = sorted(
        [f.name for f in CAPTURE_DIR.glob("*.webp")],
        reverse=True
    )
    return {"files": files}

@app.get("/admin/captures/{filename}")
async def get_capture(filename: str, key: str):
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Invalid admin key")
    
    file_path = CAPTURE_DIR / filename
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
        
    return FileResponse(file_path, media_type="image/webp")

@app.post("/capture")
async def capture_image(
    file: UploadFile = File(...),
    camera_kind: str = Form(...),
    captured_at: str | None = Form(default=None),
) -> dict[str, str]:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image uploads are supported")

    clean_camera_kind = SAFE_CAMERA_KIND.sub("", camera_kind.lower().strip())

    if not clean_camera_kind:
        raise HTTPException(status_code=400, detail="camera_kind is invalid")

    payload = await file.read()

    if len(payload) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    if len(payload) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded image is too large")

    extension = ".webp"
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
    output_name = f"{timestamp}_{clean_camera_kind}{extension}"
    output_path = CAPTURE_DIR / output_name
    output_path.write_bytes(payload)

    return {
        "status": "saved",
        "file_name": output_name,
        "camera_kind": clean_camera_kind,
        "captured_at": captured_at or "",
    }
