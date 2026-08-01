from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import os
import json
import pdfplumber
from typing import List

from parser import parse_pdf, stream_pdf_cases

app = FastAPI(
    title="Bombay High Court Parser API"
)

# CORS for Frontend

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_FOLDER = "uploads"

os.makedirs(
    UPLOAD_FOLDER,
    exist_ok=True
)


@app.get("/")
def home():

    return {
        "status": "running",
        "message": "Bombay High Court Parser API"
    }


@app.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    court: str = Form(None)
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files allowed"
        )

    file_path = os.path.join(
        UPLOAD_FOLDER,
        file.filename
    )

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    def event_generator():
        try:
            for event in stream_pdf_cases(file_path):
                if event["type"] == "case":
                    event["case"]["high_court"] = court if court else ""
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/upload-multiple")
async def upload_multiple(
    files: List[UploadFile] = File(...),
    mappings: str = Form(...)  # JSON string e.g. {"Bombay": "filename1.pdf", "Delhi": "filename2.pdf"}
):
    try:
        mappings_dict = json.loads(mappings)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid mappings format. Must be JSON string."
        )

    uploaded_files_map = {f.filename: f for f in files}
    court_file_paths = {}

    for court, filename in mappings_dict.items():
        if not filename or filename == "None":
            continue

        if filename not in uploaded_files_map:
            raise HTTPException(
                status_code=400,
                detail=f"File {filename} mapped to {court} was not uploaded."
            )

        file_obj = uploaded_files_map[filename]
        file_path = os.path.join(UPLOAD_FOLDER, file_obj.filename)

        with open(file_path, "wb") as f:
            content = await file_obj.read()
            f.write(content)

        court_file_paths[court] = file_path

    def event_generator_multiple():
        try:
            total_pages_all = 0
            file_page_counts = {}
            for court, file_path in court_file_paths.items():
                with pdfplumber.open(file_path) as pdf:
                    file_page_counts[court] = len(pdf.pages)
                    total_pages_all += len(pdf.pages)

            yield f"data: {json.dumps({'type': 'metadata', 'total_pages': total_pages_all})}\n\n"

            pages_processed_so_far = 0
            for court, file_path in court_file_paths.items():
                yield f"data: {json.dumps({'type': 'court_start', 'court': court})}\n\n"

                for event in stream_pdf_cases(file_path):
                    if event["type"] == "metadata":
                        continue
                    elif event["type"] == "case":
                        event["case"]["high_court"] = court
                        yield f"data: {json.dumps(event)}\n\n"
                    elif event["type"] == "progress":
                        overall_page = pages_processed_so_far + event["page"]
                        yield f"data: {json.dumps({
                            'type': 'progress',
                            'page': overall_page,
                            'total_pages': total_pages_all,
                            'court': court,
                            'court_page': event['page'],
                            'court_total': event['total_pages']
                        })}\n\n"

                pages_processed_so_far += file_page_counts[court]

            yield f"data: {json.dumps({'type': 'complete'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(e)})}\n\n"

    return StreamingResponse(event_generator_multiple(), media_type="text/event-stream")