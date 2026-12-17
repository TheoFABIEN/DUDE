"""
Main entrypoint for the detection/classification backend.
Handles image detection and classification using Flatbug and Bioclip2, via 
ZIP uploads.
"""

import time
import re
import zipfile
import os
import shutil
import uuid
import tempfile
import threading
from collections import OrderedDict # used for specialists loading management
from torch import cuda
from fastapi import FastAPI, File, Form, UploadFile, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool

from flatbug_detection import load_model, load_model_cpu
from bioclip_classification import load_classifier
from specialist_classification import (load_open_clip_embeddings_extractor,
    load_specialist, check_compatibility)
from specialist_discovery import discover_specialists
from utils import natural_sort_key, process_single_image, generate_coco, generate_default


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SPECIALISTS_DIR = os.getenv("DUDE_SPECIALISTS_DIR", os.path.join(BASE_DIR, "DUDE_specialists"))
MAX_LOADED_SPECIALISTS = max(1, int(os.getenv("DUDE_MAX_LOADED_SPECIALISTS", "3")))
REQUEST_STATES = {}  # request_id -> "queued" | "running"
VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
MAX_CONCURRENT_JOBS = max(1, int(os.getenv("DUDE_MAX_CONCURRENT_JOBS", "1")))
_job_slots = threading.Semaphore(MAX_CONCURRENT_JOBS)

os.makedirs("/tmp/jobs", exist_ok = True)

app = FastAPI(title="DetectoClassif Backend - Flatbug Only")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.mount("/static", StaticFiles(directory="/tmp/jobs"), name="static")


_load_lock = threading.Lock()

def get_specialist(spec_id):
    """
    Returns the requested specialist, loading the open_clip extractor and
    the specialist weights on first use. When more than
    MAX_LOADED_SPECIALISTS are loaded, the least recently used is evicted.
    Returns None if the id is unknown.
    """
    info = app.state.available_specialists.get(spec_id)
    if info is None:
        return None
    with _load_lock:
        if app.state.extractor is None:
            app.state.extractor = load_open_clip_embeddings_extractor(
                app.state.device
            )
        specialists = app.state.specialists
        if spec_id in specialists:
            specialists.move_to_end(spec_id)
        else:
            specialist = load_specialist(info["path"], app.state.device)
            check_compatibility(app.state.extractor, specialist)
            expected = info["num_classes"]
            if expected is not None and expected != len(specialist.classes):
                raise ValueError(
                    f"'{spec_id}': config says {expected} classes, "
                    f"weights have {len(specialist.classes)}."
                )
            specialists[spec_id] = specialist
            print(f"Specialist '{spec_id}' loaded.")
            while len(specialists) > MAX_LOADED_SPECIALISTS:
                evicted_id, _ = specialists.popitem(last=False)
                print(f"Specialist '{evicted_id}' evicted.")
        return specialists[spec_id]


def cleanup_old_jobs(max_age_seconds = 18000, output_dir="/tmp/jobs"):
    """ Deletes files older than max_age_seconds """
    now = time.time()
    if not os.path.exists(output_dir):
        return

    for item in os.listdir(output_dir):
        item_path = os.path.join(output_dir, item)
        if os.stat(item_path).st_mtime < now - max_age_seconds:
            try:
                if os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                else:
                    os.remove(item_path)
                print(f"GC: Cleaning of {item_path} done.")
            except OSError as e:
                print(f"GC: Error while cleaning {item_path}: {e}")


def run_inference(zip_path, tmpdir, job_path, job_id, specialist_id, request_id):
    """
    Blocking part of an upload (unzip, detection, classification). Runs in a
    worker thread, so that the server keeps answering other requests.
    """
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(tmpdir)

    results = []
    with _job_slots:
        if request_id:
            REQUEST_STATES[request_id] = "running"
        specialist = get_specialist(specialist_id) if specialist_id else None
        files = sorted(os.listdir(tmpdir), key=natural_sort_key)
        for i, fname in enumerate(files):
            fpath = os.path.join(tmpdir, fname)
            if fname.lower().endswith((".png", ".jpg", ".jpeg")):
                results.append(process_single_image(
                    fpath, i, job_path, job_id, app.state, specialist
                ))
    return results


@app.on_event("startup")
async def startup():
    """ Initializes models and sets application state to ready. """
    print("Loading models...")
    device = "cuda:0" if cuda.is_available() else "cpu"
    app.state.device = device
    app.state.detector = load_model(device)
    app.state.detector_cpu = load_model_cpu()
    app.state.classifier = load_classifier(device)
    app.state.extractor = None
    app.state.specialists = OrderedDict()
    app.state.available_specialists = discover_specialists(SPECIALISTS_DIR)
    print(f"{len(app.state.available_specialists)} specialists found.")
    app.state.ready = True
    print("READY")


@app.get("/health")
def health():
    """ Checks if the models are loaded and the service is ready."""
    if getattr(app.state, "ready", False):
        return {"status": "ready"}
    return JSONResponse(status_code=503, content={"status": "loading"})


@app.get("/requests/{request_id}")
def request_state(request_id: str):
    """ State of an upload: queued, running, or unknown. """
    return {"state": REQUEST_STATES.get(request_id, "unknown")}


@app.get("/specialists")
def list_specialists():
    """Lists the available specialists and wether they are loaded in memory."""
    return {
        "specialists": [
            {
                "id": spec_id,
                **{k: v for k, v in info.items() if k != "path"},
                "loaded": spec_id in app.state.specialists
            }
            for spec_id, info in app.state.available_specialists.items()
        ]
    }


@app.post("/specialists/{spec_id}/load")
def preload_specialist(spec_id: str):
    """Loads a specialist (and open clip extractor if needed) in memory."""
    if get_specialist(spec_id) is None:
        return JSONResponse(
            status_code=404, content={"status": "unknownspecialist"}
        )
    get_specialist(spec_id)
    return {"status": "loaded", "id": spec_id}


@app.post("/upload")
async def upload_zip(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    specialist_id: str | None = Form(None),
    request_id: str | None = Form(None),
    output_dir="/tmp/jobs"
):
    """Extracts zip, runs inference, and returns detection results."""
    background_tasks.add_task(cleanup_old_jobs)

    if not file.filename.endswith(".zip"):
        return {"status": "notzipformat"}

    if specialist_id and specialist_id not in app.state.available_specialists:
        return {"status": "unknownspecialist"}

    job_id = str(uuid.uuid4())
    job_path = os.path.join(output_dir, job_id)
    os.makedirs(job_path, exist_ok=True)

    if request_id and not VALID_REQUEST_ID.match(request_id):
        request_id = None

    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, "upload.zip")
        with open(zip_path, "wb") as buffer:
            buffer.write(await file.read())

        if request_id:
            REQUEST_STATES[request_id] = "queued"
        try:
            results = await run_in_threadpool(
                run_inference, zip_path, tmpdir, job_path, job_id, specialist_id, request_id
            )
        finally:
            REQUEST_STATES.pop(request_id, None) 

    if not results:
        return {"status": "novalidinput"}

    return {"status": "done", "pred_output": results}



@app.post("/download")
async def download_results(data: dict):
    """
    Returns the results as a .zip file containing JSON text files.
    """
    format_type = data.get("format", "default")
    if format_type == "coco":
        return generate_coco(data)
    return generate_default(data)
