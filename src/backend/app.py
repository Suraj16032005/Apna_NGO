from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os

from parser import parse_pdf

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
    file: UploadFile = File(...)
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

    try:

        parsed_cases = parse_pdf(
            file_path
        )

        return {
            "success": True,
            "filename": file.filename,
            "total_cases": len(parsed_cases),
            "cases": parsed_cases
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )