import os
from datetime import datetime, timezone

from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGODB_DB_NAME", "sanjivani_legal")

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        _client = MongoClient(MONGODB_URI)
        _db = _client[DB_NAME]
        _ensure_indexes(_db)
    return _db


def _ensure_indexes(db):
    db.cases.create_index(
        [("high_court", ASCENDING), ("case_no", ASCENDING)],
        unique=True,
        name="unique_court_case",
    )
    db.parsed_documents.create_index(
        [("high_court", ASCENDING), ("filename", ASCENDING)],
        unique=True,
        name="unique_court_filename",
    )


def get_all_cases():
    return list(get_db().cases.find({}, {"_id": 0}))


def is_document_parsed(high_court: str, filename: str) -> bool:
    return (
        get_db().parsed_documents.find_one(
            {"high_court": high_court, "filename": filename}
        )
        is not None
    )


def get_cases_for_document(high_court: str, filename: str):
    return list(
        get_db().cases.find(
            {"high_court": high_court, "source_filename": filename},
            {"_id": 0},
        )
    )


def insert_case(case: dict) -> bool:
    """Insert a case if it does not already exist. Returns True when inserted."""
    doc = {**case, "created_at": datetime.now(timezone.utc)}
    try:
        get_db().cases.insert_one(doc)
        return True
    except DuplicateKeyError:
        return False


def mark_document_parsed(high_court: str, filename: str, case_count: int):
    get_db().parsed_documents.update_one(
        {"high_court": high_court, "filename": filename},
        {
            "$set": {
                "high_court": high_court,
                "filename": filename,
                "case_count": case_count,
                "parsed_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )


def flush_all_data():
    db = get_db()
    cases_deleted = db.cases.delete_many({}).deleted_count
    documents_deleted = db.parsed_documents.delete_many({}).deleted_count
    return {
        "cases_deleted": cases_deleted,
        "documents_deleted": documents_deleted,
    }
