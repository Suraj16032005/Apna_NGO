import pdfplumber
import re
from collections import defaultdict
import json

# List of Gujarat districts to map the city/district of the case
GUJARAT_DISTRICTS = [
    "AHMEDABAD", "AMRELI", "ANAND", "ARAVALLI", "BANASKANTHA", "BHARUCH", "BHAVNAGAR", 
    "BOTAD", "CHHOTA UDEPUR", "CHHOTA UDEYPUR", "DAHOD", "DANGS", "DANG", "DEVBHUMI DWARKA", "GANDHINAGAR", 
    "GIR SOMNATH", "JAMNAGAR", "JUNAGADH", "KACHCHH", "KUTCH", "KHEDA", "MAHISAGAR", 
    "MEHSANA", "MAHESANA", "MORBI", "NARMADA", "NAVSARI", "PANCHMAHALS", "PANCHMAHAL", "PATAN", "PORBANDAR", 
    "RAJKOT", "SABARKANTHA", "SURAT", "SURENDRANAGAR", "TAPI", "VADODARA", "BARODA", "VALSAD"
]

# Regex pattern to match Gujarat case numbers, e.g. R/MCA/1203/2023 or CA/1/2026
GUJARAT_CASE_PATTERN = re.compile(
    r'\b(?:[RF]/)?[A-Z0-9.\-@#&]+/\d+/\d{4}\b|\b(?:[RF]/)?[A-Z0-9.\-@#&]+-\d+-\d{4}\b',
    re.IGNORECASE
)

VS_PATTERN = re.compile(r'\b(?:V[sS]\.?|V/[sS]|versus)\b', re.IGNORECASE)

# Advocate name noise words to filter out
NOISE_NAMES = {
    "PLEADER", "GOVERNMENT", "ADVANCED", "COPY", "SERVED", "SERVICE", "TO", "FOR", "ON",
    "DELETED", "LD", "ADVOCATE", "ADVOCATES", "PARTY IN PERSON", "PARTY-IN-PERSON", "BY",
    "YEARS", "10 YEARS"
}

def is_case_start_line(col1_text):
    if not col1_text:
        return False
    return bool(re.match(r'^\d+$', col1_text.strip()))

def split_parties(party_lines):
    full_text = " ".join(party_lines).strip()
    match = VS_PATTERN.search(full_text)
    if match:
        petitioner = full_text[:match.start()].strip()
        respondent = full_text[match.end():].strip()
        return petitioner, respondent
    return full_text, ""

def clean_advocate_name(name):
    name = name.strip()
    
    # Strip common advanced service note prefixes
    name = re.sub(r'^(?:ADVANCED\s+)?COPY\s+SERVED\s+TO\s+', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^ADVANCED\s+COPY\s+SERVED\s+', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^SERVED\s+TO\s+', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^TO\s+', '', name, flags=re.IGNORECASE)
    
    # Strip representation suffixes (preceded by space or at start of line)
    name = re.sub(r'(?:\s+|^)for\s+R-?[\d\s.,\-–/]+.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'(?:\s+|^)for\s+Respondent.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'(?:\s+|^)for\s+Petitioner.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'(?:\s+|^)on\s+\d{2}/\d{2}/\d{4}.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'(?:\s+|^)on\s+\d{4}-\d{2}-\d{2}.*$', '', name, flags=re.IGNORECASE)
    
    # Remove trailing numbers/ranges
    name = re.sub(r'\s+[\d\s.,\-–/]+$', '', name)
    
    # Remove leading/trailing punctuation, slashes, and conjunctions like &
    name = re.sub(r'^[,\.\s\-/&]+|[,\.\s\-/&]+$', '', name)
    
    return name

def extract_city(case_lines):
    for line in case_lines:
        m = re.search(r'\(([^)]+)\)', line)
        if m:
            val = m.group(1).strip().upper()
            if val in GUJARAT_DISTRICTS:
                return val.title()
    # Fallback to search in all text
    text_upper = " ".join(case_lines).upper()
    for d in GUJARAT_DISTRICTS:
        if d in text_upper:
            return d.title()
    return "Gujarat"

def is_header_or_info_line(line_text):
    text_upper = line_text.upper().strip()
    if not text_upper:
        return True
    if re.match(r'^[\d\s.]+$', text_upper):
        return True
    if "HIGH COURT OF GUJARAT" in text_upper:
        return True
    if "DAILY BOARD" in text_upper or "SUPPLEMENTARY BOARD" in text_upper:
        return True
    if "LIST DATE:" in text_upper or "1ST SITTING:" in text_upper or "2ND SITTING:" in text_upper:
        return True
    if "ZOOM VC HYBRID" in text_upper or "MEETING ID:" in text_upper or "PASSWORD:" in text_upper:
        return True
    if "TOTAL SR. NOS." in text_upper or "CONNECTED MATTERS" in text_upper:
        return True
    if "SUMMARY" in text_upper and len(text_upper) < 20:
        return True
    if "CORAM:" in text_upper or "COURT:" in text_upper:
        return True
    if "SNO CASE DETAILS" in text_upper or "NAME OF PARTIES" in text_upper:
        return True
    if "IT CELL" in text_upper or "CREATED ON" in text_upper:
        return True
    if "PAGE OF" in text_upper or "PAGE " in text_upper:
        return True
    if "DEPUTY/ASSISTANT REGISTRAR" in text_upper or "AHMEDABAD (GUJARAT)" in text_upper:
        return True
    if "NOTE :" in text_upper or "DISPLAY NAME" in text_upper or "ZOOM VC SHALL BE PROPERLY SET" in text_upper:
        return True
    if "11 TO 20 YEARS" in text_upper or "CRITICALLY OLD" in text_upper:
        return True
    if re.search(r'\b\d{1,2}:\d{2}\s*(?:AM|PM)\b', text_upper):
        return True
    if "2:30 P.M" in text_upper or "11:00 A.M" in text_upper or "02:30 PM" in text_upper or "11:00 AM" in text_upper or "01:45 PM" in text_upper:
        return True
        
    section_headings = [
        "URGENT MATTER", "FRESH MATTERS", "FOR ADMISSION", "FOR ORDERS",
        "NOTICE & ADJOURNED MATTERS", "NOTICE RETURNABLE MATTERS",
        "FOR FINAL HEARING", "FOR REMOVAL OF OFFICE OBJECTIONS",
        "FOR HEARING AT", "ON THE TOP OF THE BOARD"
    ]
    if any(sh in text_upper for sh in section_headings):
        return True
        
    return False

def parse_case_block(rows, current_side_mode):
    first_row = rows[0]
    
    item_raw = "".join(r["item"] for r in rows if r["item"]).strip()
    m = re.match(r'^(\d+)', item_raw)
    item_number = m.group(1) if m else ""
    
    case_lines = [r["case"].strip() for r in rows if r["case"].strip()]
    
    # Extract all case numbers in the block
    all_case_nos = []
    for line in case_lines:
        matches = GUJARAT_CASE_PATTERN.findall(line)
        for m_case in matches:
            c_no = m_case.strip()
            if c_no not in all_case_nos:
                all_case_nos.append(c_no)
                
    main_case_no = ""
    if all_case_nos:
        main_case_no = all_case_nos[0]
    elif case_lines:
        main_case_no = case_lines[0]
        
    case_type = ""
    case_number_only = ""
    year = ""
    if main_case_no:
        parts = re.split(r'[/-]', main_case_no)
        if len(parts) >= 3:
            year = parts[-1].strip()
            case_number_only = parts[-2].strip()
            case_type = "/".join(p.strip() for p in parts[:-2])
        elif len(parts) == 2:
            case_number_only = parts[0].strip()
            year = parts[1].strip()
            
    city = extract_city(case_lines)
    
    party_lines = [r["party"].strip() for r in rows if r["party"].strip()]
    petitioner, respondent = split_parties(party_lines)
    parties = f"{petitioner} Vs. {respondent}" if respondent else petitioner
    
    # Advocates extraction & cleaning
    raw_advs = [r["adv"].strip() for r in rows if r["adv"].strip()]
    advocates = []
    for line in raw_advs:
        parts = re.split(r'[,/]', line)
        for part in parts:
            part_clean = clean_advocate_name(part)
            if not part_clean:
                continue
            if len(part_clean) <= 2:
                continue
                
            # Additional filters for noise
            name_upper = part_clean.upper()
            if name_upper in NOISE_NAMES:
                continue
            if name_upper.startswith("FOR R-") or name_upper.startswith("FOR R ") or name_upper == "FOR R" or name_upper.startswith("ON "):
                continue
            if name_upper.startswith("R-") or re.match(r'^R\d+', name_upper):
                continue
            if "ADVANCED COPY" in name_upper or "COPY SERVED" in name_upper or "SERVED TO" in name_upper:
                continue
            if "RECEIVED BACK" in name_upper or "POST SERVED" in name_upper or "SPEED POST" in name_upper or "NOTICE UNSERVED" in name_upper:
                continue
            if "ON LEAVE" in name_upper:
                continue
            if re.match(r'^[\d\s.,\-–/()]+$', part_clean):
                continue
            if re.match(r'^\([A-Z0-9]\)\(\d+\)$', name_upper):
                continue
                
            if part_clean not in advocates:
                advocates.append(part_clean)
                
    # Linked Cases (any other case numbers in the same block)
    linked_cases = []
    for line in case_lines:
        matches = GUJARAT_CASE_PATTERN.findall(line)
        for m_case in matches:
            c_no = m_case.strip()
            if c_no != main_case_no:
                if not any(lc["case_no"] == c_no for lc in linked_cases):
                    linked_cases.append({
                        "case_no": c_no,
                        "title": line
                    })
                    
    remarks_lines = [r["remarks"].strip() for r in rows if r["remarks"].strip()]
    remarks = " ".join(remarks_lines).strip()
    
    remarks_list = []
    if remarks:
        clean_remarks = re.sub(r'\s+', ' ', remarks)
        remarks_list = [r.strip() for r in re.split(r'(?<=[\w\)])\s+(?=\d+[\)\]\s])', clean_remarks) if r.strip()]
        if not remarks_list:
            remarks_list = [clean_remarks]
            
    state_case = False
    combined_parties = parties.upper()
    if any(p in combined_parties for p in ["STATE OF GUJARAT", "UNION OF INDIA", "U.O.I.", "HIGH COURT OF GUJARAT"]):
        state_case = True
        
    determined_side = current_side_mode
    if case_type:
        type_upper = case_type.upper()
        if any(p in type_upper for p in ["CR", "SCR", "CRIMINAL"]):
            determined_side = "Criminal"
        elif any(p in type_upper for p in ["OJA", "OJCA", "COMP", "COMA", "ORIGINAL"]):
            determined_side = "Original"
        else:
            determined_side = "Civil"
            
    return {
        "item_no": item_number,
        "case_no": main_case_no,
        "case_type": case_type,
        "case_number": case_number_only,
        "year": year,
        "legal_category": determined_side,
        "parties": parties,
        "petitioner": petitioner,
        "respondent": respondent,
        "advocates": advocates,
        "linked_cases": linked_cases,
        "remarks": remarks,
        "remarks_list": remarks_list,
        "state_case": state_case,
        "page_no": first_row["page"],
        "city": city,
        "high_court": "Gujarat"
    }

def stream_pdf_cases(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        
    yield {"type": "metadata", "total_pages": total_pages}
    
    current_side_mode = "Civil"
    current_case_rows = []
    
    # Pre-defined coordinate boundaries for Gujarat template columns
    b1, b2, b3, b4 = 70, 210, 340, 470
    
    chunk_size = 50
    for chunk_start in range(0, total_pages, chunk_size):
        chunk_end = min(chunk_start + chunk_size, total_pages)
        
        with pdfplumber.open(pdf_path) as pdf:
            for idx in range(chunk_start, chunk_end):
                page = pdf.pages[idx]
                page_no = idx + 1
                
                try:
                    words = page.extract_words()
                except Exception:
                    yield {"type": "progress", "page": page_no, "total_pages": total_pages}
                    continue
                    
                rows = defaultdict(list)
                for w in words:
                    y = round(w["top"], 1)
                    found = False
                    for ry in rows:
                        if abs(ry - w["top"]) < 3:
                            rows[ry].append(w)
                            found = True
                            break
                    if not found:
                        rows[w["top"]] = [w]
                        
                sorted_ys = sorted(rows.keys())
                for y in sorted_ys:
                    line_words = sorted(rows[y], key=lambda x: x["x0"])
                    line_text = " ".join(w["text"] for w in line_words)
                    
                    if "CRIMINAL" in line_text.upper():
                        current_side_mode = "Criminal"
                    elif "ORIGINAL" in line_text.upper():
                        current_side_mode = "Original"
                    elif "CIVIL" in line_text.upper():
                        current_side_mode = "Civil"
                        
                    if is_header_or_info_line(line_text):
                        continue
                        
                    col1 = []
                    col2 = []
                    col3 = []
                    col4 = []
                    col5 = []
                    for w in line_words:
                        x = w["x0"]
                        if x < b1:
                            col1.append(w["text"])
                        elif x < b2:
                            col2.append(w["text"])
                        elif x < b3:
                            col3.append(w["text"])
                        elif x < b4:
                            col4.append(w["text"])
                        else:
                            col5.append(w["text"])
                            
                    col1_text = " ".join(col1).strip()
                    col2_text = " ".join(col2).strip()
                    col3_text = " ".join(col3).strip()
                    col4_text = " ".join(col4).strip()
                    col5_text = " ".join(col5).strip()
                    
                    if not (col1_text or col2_text or col3_text or col4_text or col5_text):
                        continue
                        
                    row_data = {
                        "page": page_no,
                        "item": col1_text,
                        "case": col2_text,
                        "party": col3_text,
                        "adv": col4_text,
                        "remarks": col5_text
                    }
                    
                    if is_case_start_line(col1_text):
                        if current_case_rows:
                            case_data = parse_case_block(current_case_rows, current_side_mode)
                            yield {"type": "case", "case": case_data}
                        current_case_rows = [row_data]
                    else:
                        if current_case_rows:
                            current_case_rows.append(row_data)
                            
                yield {"type": "progress", "page": page_no, "total_pages": total_pages}
                
    if current_case_rows:
        case_data = parse_case_block(current_case_rows, current_side_mode)
        yield {"type": "case", "case": case_data}
