import os
import json
from datetime import datetime, timezone
import mysql.connector
from mysql.connector import pooling

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "sanjivani_legal")

_pool = None

def get_connection_pool():
    global _pool
    if _pool is None:
        # First ensure the database exists
        try:
            conn = mysql.connector.connect(
                host=MYSQL_HOST,
                port=MYSQL_PORT,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD
            )
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_DATABASE}")
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"Error checking/creating database: {e}")
            raise e

        # Create connection pool
        _pool = pooling.MySQLConnectionPool(
            pool_name="sanjivani_pool",
            pool_size=10,
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )
    return _pool

def get_db_connection():
    pool = get_connection_pool()
    return pool.get_connection()

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Create cases table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                id INT AUTO_INCREMENT PRIMARY KEY,
                high_court VARCHAR(100) NOT NULL,
                case_no VARCHAR(255) NOT NULL,
                case_type VARCHAR(100),
                case_number VARCHAR(100),
                year VARCHAR(50),
                petitioner TEXT,
                respondent TEXT,
                advocates TEXT,
                linked_cases TEXT,
                remarks TEXT,
                remarks_list TEXT,
                state_case TINYINT(1) DEFAULT 0,
                page_no VARCHAR(50),
                city VARCHAR(100),
                legal_category VARCHAR(100),
                source_filename VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_court_case (high_court, case_no)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        
        # Create parsed_documents table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parsed_documents (
                id INT AUTO_INCREMENT PRIMARY KEY,
                high_court VARCHAR(100) NOT NULL,
                filename VARCHAR(255) NOT NULL,
                case_count INT DEFAULT 0,
                parsed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY unique_court_filename (high_court, filename)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def get_all_cases():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM cases ORDER BY id DESC")
        rows = cursor.fetchall()
        return [row_to_case(row) for row in rows]
    finally:
        cursor.close()
        conn.close()

def is_document_parsed(high_court: str, filename: str) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT 1 FROM parsed_documents WHERE high_court = %s AND filename = %s LIMIT 1",
            (high_court, filename)
        )
        return cursor.fetchone() is not None
    finally:
        cursor.close()
        conn.close()

def get_cases_for_document(high_court: str, filename: str):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM cases WHERE high_court = %s AND source_filename = %s ORDER BY id ASC",
            (high_court, filename)
        )
        rows = cursor.fetchall()
        return [row_to_case(row) for row in rows]
    finally:
        cursor.close()
        conn.close()

def insert_case(case: dict) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        case_no = case.get("case_no", "").strip()
        
        # Check if already exists
        if case_no:
            cursor.execute(
                "SELECT 1 FROM cases WHERE high_court = %s AND case_no = %s LIMIT 1",
                (case["high_court"], case_no)
            )
            if cursor.fetchone():
                return False
        else:
            petitioner = case.get("petitioner", "").strip()
            respondent = case.get("respondent", "").strip()
            cursor.execute(
                "SELECT 1 FROM cases WHERE high_court = %s AND case_no = '' AND petitioner = %s AND respondent = %s LIMIT 1",
                (case["high_court"], petitioner, respondent)
            )
            if cursor.fetchone():
                return False

        # Insert case
        query = """
            INSERT INTO cases (
                high_court, case_no, case_type, case_number, year,
                petitioner, respondent, advocates, linked_cases, remarks,
                remarks_list, state_case, page_no, city, legal_category,
                source_filename
            ) VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s
            )
        """
        
        cursor.execute(query, (
            case.get("high_court", ""),
            case_no,
            case.get("case_type", ""),
            case.get("case_number", ""),
            case.get("year", ""),
            case.get("petitioner", ""),
            case.get("respondent", ""),
            json.dumps(case.get("advocates", [])),
            json.dumps(case.get("linked_cases", [])),
            case.get("remarks", ""),
            json.dumps(case.get("remarks_list", [])),
            1 if case.get("state_case") else 0,
            str(case.get("page_no", "")),
            case.get("city", ""),
            case.get("legal_category", ""),
            case.get("source_filename", "")
        ))
        conn.commit()
        return True
    finally:
        cursor.close()
        conn.close()

def mark_document_parsed(high_court: str, filename: str, case_count: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Use INSERT ... ON DUPLICATE KEY UPDATE
        query = """
            INSERT INTO parsed_documents (high_court, filename, case_count)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE case_count = %s, parsed_at = CURRENT_TIMESTAMP
        """
        cursor.execute(query, (high_court, filename, case_count, case_count))
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def flush_all_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM cases")
        cases_deleted = cursor.rowcount
        cursor.execute("DELETE FROM parsed_documents")
        documents_deleted = cursor.rowcount
        conn.commit()
        return {
            "cases_deleted": cases_deleted,
            "documents_deleted": documents_deleted,
        }
    finally:
        cursor.close()
        conn.close()

def row_to_case(row):
    try:
        advs = json.loads(row["advocates"]) if row["advocates"] else []
    except Exception:
        advs = []
    try:
        linked = json.loads(row["linked_cases"]) if row["linked_cases"] else []
    except Exception:
        linked = []
    try:
        rem_list = json.loads(row["remarks_list"]) if row["remarks_list"] else []
    except Exception:
        rem_list = []
        
    return {
        "case_no": row["case_no"],
        "case_type": row["case_type"],
        "case_number": row["case_number"],
        "year": row["year"],
        "petitioner": row["petitioner"],
        "respondent": row["respondent"],
        "advocates": advs,
        "linked_cases": linked,
        "remarks": row["remarks"],
        "remarks_list": rem_list,
        "state_case": bool(row["state_case"]),
        "page_no": row["page_no"],
        "city": row["city"],
        "high_court": row["high_court"],
        "legal_category": row["legal_category"],
        "source_filename": row["source_filename"]
    }
