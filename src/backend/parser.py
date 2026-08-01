import pdfplumber
import pandas as pd
from collections import defaultdict
import re
import json
import multiprocessing

COLUMN_SPLIT = 380

# Footer: 
PAGE_FOOTER_PATTERN = re.compile(r'^\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}')

# Header:
PAGE_HEADER_PATTERN = re.compile(r'^DAILY MAIN CAUSELIST COURT NO')

# ====================================================
# STEP 1
# EXTRACT LEFT/RIGHT ROWS (MULTIPROCESSING ACCELERATED)
# ====================================================

def extract_pages_chunk(pdf_path, page_indices):
    rows_list = []
    with pdfplumber.open(pdf_path) as pdf:
        for idx in page_indices:
            page = pdf.pages[idx]
            page_no = idx + 1
            words = page.extract_words()
            rows = defaultdict(list)
            for word in words:
                y = round(word["top"])
                rows[y].append(word)

            for y in sorted(rows):
                left_words = []
                right_words = []
                for w in sorted(rows[y], key=lambda x: x["x0"]):
                    if w["x0"] < COLUMN_SPLIT:
                        left_words.append(w["text"])
                    else:
                        right_words.append(w["text"])

                left_text = " ".join(left_words).strip()
                right_text = " ".join(right_words).strip()

                if PAGE_FOOTER_PATTERN.match(left_text):
                    continue

                if PAGE_HEADER_PATTERN.match(left_text):
                    continue

                rows_list.append({
                    "page": page_no,
                    "left": left_text,
                    "right": right_text
                })
    return rows_list

def extract_rows(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)

    num_workers = min(multiprocessing.cpu_count(), 8)

    if total_pages < 10 or num_workers <= 1:
        # Fallback to single-threaded extraction for small lists
        return pd.DataFrame(extract_pages_chunk(pdf_path, range(total_pages)))

    page_indices = list(range(total_pages))
    chunk_size = (total_pages + num_workers - 1) // num_workers
    chunks = [page_indices[i:i + chunk_size] for i in range(0, total_pages, chunk_size)]
    pool_args = [(pdf_path, chunk) for chunk in chunks if chunk]

    all_rows = []
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(processes=num_workers) as pool:
        results = pool.starmap(extract_pages_chunk, pool_args)
        for r in results:
            all_rows.extend(r)

    return pd.DataFrame(all_rows)


# ====================================================
# STEP 2
# CASE START DETECTION
# ====================================================

CASE_PATTERN = re.compile(
    r'^\d+\.?\s+([A-Za-z][A-Za-z().\-\s]*?)(?:\/|\s+)(\d+)\/(\d{4})'
)

LINKED_CASE_PATTERN = re.compile(
    r'\b([A-Za-z][A-Za-z().\-\s]*?)(?:\/|\s+)(\d+)\/(\d{4})\b'
)

IN_CASE_PATTERN = re.compile(
    r'^In\s+([A-Za-z][A-Za-z().\-\s]*?)(?:\/|\s+)(\d+)\/(\d{4})\b',
    re.IGNORECASE
)

def is_case_start(text):
    return bool(CASE_PATTERN.match(text.strip()))


# ====================================================
# STEP 3
# SPLIT INTO CASES
# ====================================================

def split_cases(df):

    cases = []
    current = []

    for _, row in df.iterrows():

        left = row["left"]

        if is_case_start(left):

            if current:
                cases.append(current)

            current = [row]

        else:

            if current:
                current.append(row)

    if current:
        cases.append(current)

    return cases


# ====================================================
# STEP 4
# SPLIT REMARKS INTO LIST
# ====================================================

def split_remarks(remarks):

    remarks = remarks.replace("REMARK :", "")
    remarks = remarks.replace("REMARK:", "")

    remarks = re.sub(
        r"\s+",
        " ",
        remarks
    ).strip()

    # Split only on actual remark points
    parts = re.split(
        r'(?<=\s)(?=\d+[\)\]]\s+[A-Za-z])',
        remarks
    )

    cleaned = [
        p.strip()
        for p in parts
        if p.strip()
    ]

    return cleaned


# ====================================================
# STEP 5
# Detect City
# ====================================================
MAHARASHTRA_CITIES = [
    "Mumbai",
    "Pune",
    "Nagpur",
    "Nashik",
    "Thane",
    "Aurangabad",
    "Kolhapur",
    "Solapur",
    "Amravati",
    "Jalgaon",
    "Satara",
    "Sangli",
    "Ratnagiri",
    "Raigad",
    "Ahmednagar",
    "Latur",
    "Nanded",
    "Akola",
    "Yavatmal",
    "Chandrapur"
]

def detect_city(case):

    text = (
        case["petitioner"] + " " +
        case["respondent"] + " " +
        " ".join(case["advocates"]) + " " +
        case["remarks"]
    ).upper()

    for city in MAHARASHTRA_CITIES:

        if city.upper() in text:
            return city

    return "Unknown"

# ====================================================
# STEP 6
# PARSE ONE CASE
# ====================================================

def parse_case(case_rows):

    case = {
    "case_no": "",
    "case_type": "",
    "petitioner": "",
    "respondent": "",
    "advocates": [],
    "linked_cases": [],
    "remarks": "",
    "remarks_list": [],
    "state_case": False,
    "page_no": "",
    "city": "",
    "high_court": ""
}

    petitioner_lines = []
    respondent_lines = []
    advocates = []

    mode = "petitioner"

    first_row = case_rows[0]

    linked_cases = []

    # ----------------------------
    # CASE NUMBER
    # ----------------------------

    m = LINKED_CASE_PATTERN.search(first_row["left"])

    if m:
        case["case_no"] = m.group().strip()

    # ----------------------------
    # PETITIONER
    # ----------------------------

    left = first_row["left"]

    left = re.sub(
        r'^\d+\.?\s+',
        '',
        left
    )

    left = LINKED_CASE_PATTERN.sub(
        '',
        left
    )

    petitioner_lines.append(left.strip())

    if first_row["right"]:
        advocates.append(first_row["right"])

    # ----------------------------
    # PROCESS REMAINING ROWS
    # ----------------------------

    for row in case_rows[1:]:

        left = row["left"].strip()
        right = row["right"].strip()

        if PAGE_FOOTER_PATTERN.match(left):
            continue

        if PAGE_HEADER_PATTERN.match(left):
            continue

        if "REMARK" in left:

            mode = "remark"

            case["remarks"] += left + " "

            if right:
                case["remarks"] += right + " "

            continue

        if mode == "remark":

            # Exit remark mode when "with" block starts
            if left.lower() == "with":
                mode = "linked"
                continue

            # Skip linked case noise inside remark mode
            if LINKED_CASE_PATTERN.match(left):
                continue

            if IN_CASE_PATTERN.match(left):
                continue

            left_lower = left.lower()
            if "[civil]" in left_lower or "[criminal]" in left_lower or "[original]" in left_lower:
                continue

            if left == "VS":
                continue

            case["remarks"] += left + " "

            if right:
                case["remarks"] += right + " "

            continue

        if left.lower() == "with":
            mode = "linked"
            continue

        if mode == "linked":
            continue

        if left == "In":
            continue

        if IN_CASE_PATTERN.match(left):
            continue

        if LINKED_CASE_PATTERN.match(left) and mode == "respondent":
            continue

        left_lower = left.lower()
        if "[civil]" in left_lower or "[criminal]" in left_lower or "[original]" in left_lower:

            type_match = re.search(
                r'\[(Civil|Criminal|Original)\]',
                left,
                re.IGNORECASE
            )

            if type_match:
                case["case_type"] = type_match.group(1).title()

            # Sometimes VS is on same row
            if re.search(r'\bVS\b', left, re.IGNORECASE):

                before_vs, after_vs = re.split(
                    r'\bVS\b',
                    left,
                    maxsplit=1,
                    flags=re.IGNORECASE
                )

                if before_vs.strip():
                    petitioner_lines.append(before_vs.strip())

                if after_vs.strip():
                    respondent_lines.append(after_vs.strip())

                mode = "respondent"

            if right:
                advocates.append(right)

            continue

        if left == "VS":

            mode = "respondent"

            if right:
                advocates.append(right)

            continue

        if mode == "petitioner" and re.search(r'\bVS\b', left, re.IGNORECASE):

            before_vs, after_vs = re.split(
                r'\bVS\b',
                left,
                maxsplit=1,
                flags=re.IGNORECASE
            )

            petitioner_lines.append(before_vs.strip())

            if after_vs.strip():
                respondent_lines.append(after_vs.strip())

            mode = "respondent"

            continue

        elif mode == "respondent":

            respondent_lines.append(left)

        if right:
            advocates.append(right)

    in_linked_block = False
    in_remarks = False

    for row in case_rows:

        left = row["left"].strip()

        if "REMARK" in left:
            in_remarks = True

        if left.lower() == "with":
            in_remarks = False
            in_linked_block = True
            continue

        if in_remarks:
            continue

        if IN_CASE_PATTERN.match(left):
            in_linked_block = True
            continue

        if in_linked_block:

            match = LINKED_CASE_PATTERN.search(left)

            if match:

                linked_cases.append({
                    "case_no": match.group(),
                    "title": left
                })

    # ----------------------------
    # CLEAN
    # ----------------------------

    petitioner = " ".join(
        x for x in petitioner_lines if x
    )

    respondent = " ".join(
        x for x in respondent_lines if x
    )

    petitioner = re.sub(r'\s+', ' ', petitioner)
    petitioner = LINKED_CASE_PATTERN.sub(
        '',
        petitioner
    ).strip()
    petitioner = re.sub(r'\[(Civil|Criminal|Original)\]', '', petitioner, flags=re.IGNORECASE).strip()  # ← ADD

    respondent = re.sub(r'\s+', ' ', respondent)
    respondent = re.sub(r'\[(Civil|Criminal|Original)\]', '', respondent, flags=re.IGNORECASE).strip()  # ← ADD

    case["petitioner"] = petitioner.strip()
    case["respondent"] = respondent.strip()

    # remove duplicates

    cleaned_advocates = []

    for adv in advocates:

        adv = adv.strip()

        if adv and adv not in cleaned_advocates:
            cleaned_advocates.append(adv)

    case["advocates"] = cleaned_advocates

    # state flag

    combined = (
        petitioner +
        " " +
        respondent
    ).upper()

    if "STATE OF MAHARASHTRA" in combined:

        case["state_case"] = True

    # frontend-friendly remarks list

    case["remarks_list"] = split_remarks(
        case["remarks"]
    )

    case["page_no"] = case_rows[0]["page"]
    case["city"] = detect_city(case)
    case["linked_cases"] = linked_cases

    return case


# ====================================================
# STEP 7
# PARSING FUNCTION FOR FASTAPI
# ====================================================
    
def stream_pdf_cases(pdf_path):
    # First find total pages without keeping the file open
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        
    yield {"type": "metadata", "total_pages": total_pages}
    
    current_case_rows = []
    
    # Process in chunks of 50 pages to prevent memory leaks from pdfplumber caching
    chunk_size = 50
    for chunk_start in range(0, total_pages, chunk_size):
        chunk_end = min(chunk_start + chunk_size, total_pages)
        
        with pdfplumber.open(pdf_path) as pdf:
            for idx in range(chunk_start, chunk_end):
                page = pdf.pages[idx]
                page_no = idx + 1
                
                try:
                    words = page.extract_words()
                except Exception as e:
                    # If page extraction fails, skip or log error
                    yield {"type": "progress", "page": page_no, "total_pages": total_pages}
                    continue
                
                rows = defaultdict(list)
                for w in words:
                    y = round(w["top"])
                    rows[y].append(w)
                    
                for y in sorted(rows):
                    left_words = []
                    right_words = []
                    for w in sorted(rows[y], key=lambda x: x["x0"]):
                        if w["x0"] < COLUMN_SPLIT:
                            left_words.append(w["text"])
                        else:
                            right_words.append(w["text"])
                            
                    left_text = " ".join(left_words).strip()
                    right_text = " ".join(right_words).strip()
                    
                    if PAGE_FOOTER_PATTERN.match(left_text):
                        continue
                    if PAGE_HEADER_PATTERN.match(left_text):
                        continue
                        
                    row_data = {
                        "page": page_no,
                        "left": left_text,
                        "right": right_text
                    }
                    
                    if is_case_start(left_text):
                        if current_case_rows:
                            case_data = parse_case(current_case_rows)
                            yield {"type": "case", "case": case_data}
                        current_case_rows = [row_data]
                    else:
                        if current_case_rows:
                            current_case_rows.append(row_data)
                            
                yield {"type": "progress", "page": page_no, "total_pages": total_pages}
                
    if current_case_rows:
        case_data = parse_case(current_case_rows)
        yield {"type": "case", "case": case_data}

def parse_pdf(pdf_path):
    generator = stream_pdf_cases(pdf_path)
    cases = []
    for item in generator:
        if item["type"] == "case":
            cases.append(item["case"])
    return cases



# ====================================================
# MAIN
# ====================================================

def main():

    pdf_path = "example_causelist2.pdf"

    parsed_cases = parse_pdf(pdf_path)

    print(f"\nTOTAL CASES = {len(parsed_cases)}\n")

    for case in parsed_cases:

        print("=" * 120)

        print(
            json.dumps(
                case,
                indent=4
            )
        )

    with open(
        "cases.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            parsed_cases,
            f,
            indent=4,
            ensure_ascii=False
        )

    print("\nSaved to cases.json")


if __name__ == "__main__":
    main()