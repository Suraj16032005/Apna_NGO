from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import os
import json
import pdfplumber
from typing import List

from court_parser import get_stream_parser
from database import (
    init_db,
    get_all_cases,
    is_document_parsed,
    get_cases_for_document,
    insert_case,
    mark_document_parsed,
    flush_all_data,
)

def sse(payload):
    return f"data: {json.dumps(payload, default=str)}\n\n"

def normalize_case(case, court):
    case["high_court"] = court
    if "legal_category" not in case:
        # It is a Bombay case
        case["legal_category"] = case.get("case_type", "Civil")
        case_no = case.get("case_no", "")
        case["case_type"] = case_no.split("/")[0] if "/" in case_no else case_no
        if "/" in case_no:
            parts = case_no.split("/")
            case["case_number"] = parts[1] if len(parts) > 1 else ""
            case["year"] = parts[2] if len(parts) > 2 else ""
        else:
            case["case_number"] = ""
            case["year"] = ""
    return case

app = FastAPI(
    title="Sanjivani Legal Intelligence Parser API"
)

@app.on_event("startup")
def on_startup():
    try:
        init_db()
        print("Database initialized successfully.")
    except Exception as e:
        print(f"Failed to initialize database: {e}")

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
        "message": "Sanjivani Legal Intelligence Parser API"
    }

@app.get("/cases")
def list_cases():
    try:
        cases = get_all_cases()
        return {"cases": cases, "count": len(cases)}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch cases from database: {str(e)}"
        )

@app.delete("/cases")
def clear_cases():
    try:
        result = flush_all_data()
        return {
            "message": "All stored case data has been flushed.",
            **result,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to flush database: {str(e)}"
        )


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

    if not court:
        raise HTTPException(
            status_code=400,
            detail="High Court mapping must be specified"
        )

    if is_document_parsed(court, file.filename):
        def cached_generator():
            cases = get_cases_for_document(court, file.filename)
            yield sse({
                'type': 'cached',
                'court': court,
                'filename': file.filename,
                'case_count': len(cases)
            })
            for case in cases:
                yield sse({'type': 'case', 'case': case})
            yield sse({'type': 'complete'})

        return StreamingResponse(cached_generator(), media_type="text/event-stream")

    try:
        stream_pdf_cases = get_stream_parser(court)
    except ValueError as ve:
        raise HTTPException(
            status_code=400,
            detail=str(ve)
        )

    file_path = os.path.join(
        UPLOAD_FOLDER,
        file.filename
    )

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    def event_generator():
        parsed_count = 0
        try:
            for event in stream_pdf_cases(file_path):
                if event["type"] == "case":
                    event["case"] = normalize_case(event["case"], court)
                    event["case"]["source_filename"] = file.filename
                    if insert_case(event["case"]):
                        parsed_count += 1
                yield sse(event)

            stored_cases = get_cases_for_document(court, file.filename)
            mark_document_parsed(court, file.filename, len(stored_cases))
            yield sse({
                'type': 'saved',
                'court': court,
                'filename': file.filename,
                'new_cases': parsed_count,
                'total_for_document': len(stored_cases)
            })
            yield sse({'type': 'complete'})
        except Exception as e:
            yield sse({'type': 'error', 'detail': str(e)})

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

        try:
            get_stream_parser(court)
        except ValueError as ve:
            raise HTTPException(
                status_code=400,
                detail=str(ve)
            )

        file_obj = uploaded_files_map[filename]
        file_path = os.path.join(UPLOAD_FOLDER, file_obj.filename)

        with open(file_path, "wb") as f:
            content = await file_obj.read()
            f.write(content)

        court_file_paths[court] = {
            "path": file_path,
            "filename": file_obj.filename,
        }

    def event_generator_multiple():
        try:
            total_pages_all = 0
            file_page_counts = {}
            for court, file_info in court_file_paths.items():
                with pdfplumber.open(file_info["path"]) as pdf:
                    file_page_counts[court] = len(pdf.pages)
                    total_pages_all += len(pdf.pages)

            yield sse({'type': 'metadata', 'total_pages': total_pages_all})

            pages_processed_so_far = 0
            for court, file_info in court_file_paths.items():
                filename = file_info["filename"]
                file_path = file_info["path"]

                yield sse({'type': 'court_start', 'court': court})

                if is_document_parsed(court, filename):
                    cases = get_cases_for_document(court, filename)
                    yield sse({
                        'type': 'cached',
                        'court': court,
                        'filename': filename,
                        'case_count': len(cases)
                    })
                    for case in cases:
                        yield sse({'type': 'case', 'case': case})
                    pages_processed_so_far += file_page_counts[court]
                    continue

                stream_pdf_cases = get_stream_parser(court)
                parsed_count = 0
                for event in stream_pdf_cases(file_path):
                    if event["type"] == "metadata":
                        continue
                    elif event["type"] == "case":
                        event["case"] = normalize_case(event["case"], court)
                        event["case"]["source_filename"] = filename
                        if insert_case(event["case"]):
                            parsed_count += 1
                        yield sse(event)
                    elif event["type"] == "progress":
                        overall_page = pages_processed_so_far + event["page"]
                        yield sse({
                            'type': 'progress',
                            'page': overall_page,
                            'total_pages': total_pages_all,
                            'court': court,
                            'court_page': event['page'],
                            'court_total': event['total_pages']
                        })

                stored_cases = get_cases_for_document(court, filename)
                mark_document_parsed(court, filename, len(stored_cases))
                yield sse({
                    'type': 'saved',
                    'court': court,
                    'filename': filename,
                    'new_cases': parsed_count,
                    'total_for_document': len(stored_cases)
                })

                pages_processed_so_far += file_page_counts[court]

            yield sse({'type': 'complete'})

        except Exception as e:
            yield sse({'type': 'error', 'detail': str(e)})

    return StreamingResponse(event_generator_multiple(), media_type="text/event-stream")