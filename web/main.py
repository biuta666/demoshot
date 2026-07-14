"""
DemoShot API - FastAPI backend
Endpoints:
  POST /upload   - Upload screenshots, start video generation
  GET  /status/{job_id} - Check job status
  GET  /download/{job_id} - Download result
"""
import os, uuid, json, shutil, threading
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from engine import make_demo

app = FastAPI(title="DemoShot API")

DATA_DIR = Path(__file__).parent / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

jobs = {}  # {job_id: {"status": "processing|done|error", "output": path}}

class GenerateRequest(BaseModel):
    screenshots: list
    voiceover: str = None
    bgm: str = None
    duration: float = 4.0
    transition: float = 0.5

@app.get("/")
def root():
    return {"message": "DemoShot API", "version": "1.0", "endpoints": ["/upload", "/status/{id}", "/download/{id}"]}

@app.post("/upload")
async def upload(files: list[UploadFile] = File(...)):
    """Upload screenshots and start video generation"""
    job_id = uuid.uuid4().hex[:12]
    job_dir = UPLOAD_DIR / job_id
    os.makedirs(job_dir, exist_ok=True)
    
    saved = []
    for f in files:
        if f.filename.lower().endswith(('.png','.jpg','.jpeg','.webp')):
            path = job_dir / f.filename
            content = await f.read()
            with open(path, "wb") as fh: fh.write(content)
            saved.append(str(path))
    
    if not saved:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(400, "No valid image files uploaded")
    
    output_path = str(OUTPUT_DIR / f"{job_id}.mp4")
    jobs[job_id] = {"status": "processing", "output": output_path}
    
    # Process in background
    def process():
        try:
            result = make_demo(
                screenshots=saved,
                output=output_path,
                per_shot_duration=4.0,
                transition_duration=0.5
            )
            jobs[job_id]["status"] = "done"
            jobs[job_id]["info"] = result
        except Exception as e:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["error"] = str(e)
        finally:
            shutil.rmtree(job_dir, ignore_errors=True)
    
    threading.Thread(target=process, daemon=True).start()
    
    return {"job_id": job_id, "screenshots": len(saved), "status": "processing"}

@app.get("/status/{job_id}")
def get_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    return jobs[job_id]

@app.get("/download/{job_id}")
def download(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    job = jobs[job_id]
    if job["status"] == "processing":
        raise HTTPException(400, "Still processing")
    if job["status"] == "error":
        raise HTTPException(500, job.get("error", "Unknown error"))
    if not os.path.exists(job["output"]):
        raise HTTPException(404, "Output file not found")
    return FileResponse(job["output"], media_type="video/mp4",
                        filename=f"demoshot_{job_id}.mp4")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
