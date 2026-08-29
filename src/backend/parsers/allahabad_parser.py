import pdfplumber
import re
from collections import defaultdict
import json

UP_CITIES = [
    "AGRA", "ALIGARH", "ALLAHABAD", "AMBEDKAR NAGAR", "AMETHI", "AMROHA", "AURAIYA", "AZAMGARH",
    "BAGHPAT", "BAHRAICH", "BALLIA", "BALRAMPUR", "BANDA", "BARABANKI", "BAREILLY", "BASTI",
    "BHADOHI", "BIJNOR", "BUDAUN", "BULANDSHAHR", "CHANDAULI", "CHITRAKOOT", "DEORIA", "ETAH",
    "ETAWAH", "FAIZABAD", "FARRUKHABAD", "FATEHPUR", "FIROZABAD", "GAUTAM BUDDH NAGAR", "GHAZIABAD",
    "GHAZIPUR", "GONDA", "GORAKHPUR", "HAMIRPUR", "HAPUR", "HARDOI", "HATHRAS", "JALAUN", "JAUNPUR",
    "JHANSI", "JYOTIBA PHULE NAGAR", "KANNAUJ", "KANPUR DEHAT", "KANPUR NAGAR", "KASGANJ",
    "KAUSHAMBI", "KHERI", "KUSHINAGAR", "LALITPUR", "LUCKNOW", "MAHARAJGANJ", "MAHOBA", "MAINPURI",
    "MATHURA", "MAU", "MEERUT", "MIRZAPUR", "MORADABAD", "MUZAFFAR NAGAR", "PANCHSHEEL NAGAR",
    "PILIBHIT", "PRATAPGARH", "PRAYAGRAJ", "RAEBARELI", "RAMPUR", "SAHARANPUR", "SAMBHAL",
    "SANT KABIR NAGAR", "SANT RAVIDAS NAGAR", "SHAHJAHANPUR", "SHAMLI", "SHRAVASTI",
    "SIDDHARTH NAGAR", "SITAPUR", "SONBHADRA", "SULTANPUR", "UNNAO", "VARANASI"
]

CASE_PATTERN = re.compile(
    r'\b[A-Z0-9().\-\s/&]+?/\d+/\d{4}\b|\b[A-Z0-9().\-\s/&]+?-\d+-\d{4}\b|\b\d+/\d{4}\b',
    re.IGNORECASE
)

VS_PATTERN = re.compile(r'\s+(?:V[sS]\.?|V/[sS]|versus)\s+', re.IGNORECASE)

def is_case_start_line(item_text):
    if not item_text:
        return False
    item_clean = item_text.strip()
    return bool(re.match(r'^\d+', item_clean))

def is_linked_case_start(item_text):
    if not item_text:
        return False
    return item_text.strip().lower() == "with"

def split_parties(party_lines):
    full_text = " ".join(party_lines).strip()
    match = VS_PATTERN.search(full_text)
    if match:
        petitioner = full_text[:match.start()].strip()
        respondent = full_text[match.end():].strip()
        return petitioner, respondent
        
    pet_parts = []
    res_parts = []
    found_vs = False
    for line in party_lines:
        line_strip = line.strip()
        if line_strip.lower() in ["vs", "vs.", "versus", "v/s"]:
            found_vs = True
            continue
        if not found_vs:
            m = re.match(r'^(?:V[sS]\.?|V/[sS]|versus)\s*(.*)', line_strip, re.IGNORECASE)
            if m:
                found_vs = True
                rest = m.group(1).strip()
                if rest:
                    res_parts.append(rest)
            else:
                pet_parts.append(line_strip)
        else:
            res_parts.append(line_strip)
            
    if found_vs:
        return " ".join(pet_parts).strip(), " ".join(res_parts).strip()
        
    return full_text, ""

def is_header_or_info_line(line_text):
    text_upper = line_text.upper().strip()
    if not text_upper:
        return True
    if re.match(r'^[\d\s.]+$', text_upper):
        return True
    if "HTTP://" in text_upper or "HTTPS://" in text_upper:
        return True
    if "DISCLAIMER" in text_upper or "PRINTED ON" in text_upper:
        return True
    if "CAUSE LIST" in text_upper or "STATUS REPORT" in text_upper:
        return True
    if "COURT NO" in text_upper or "HON'BLE" in text_upper or "HONBLE" in text_upper or "JUSTICE" in text_upper:
        return True
    if "AT 10:00 AM" in text_upper or "AT 10:00AM" in text_upper or "AT 02:00 PM" in text_upper or "AT 02:00PM" in text_upper:
        return True
    if "SR.NO." in text_upper and "CASE DETAIL" in text_upper:
        return True
    return False

def clean_advocate_name(name):
    name = name.strip()
    name = re.sub(r'^[,\.\s]+|[,\.\s]+$', '', name)
    return name

def detect_columns(page):
    W = page.width
    words = page.extract_words()
    
    sr_words = []
    case_words = []
    party_words = []
    pet_words = []
    res_words = []
    
    for w in words:
        txt = w["text"].upper()
        if "SR.NO" in txt or "SR. NO" in txt:
            sr_words.append(w)
        elif "CASE" in txt or "DETAIL" in txt:
            case_words.append(w)
        elif "PARTY" in txt or "PAR" in txt or "TY" in txt:
            party_words.append(w)
        elif "PETITIONER" in txt or "PETITIONERS" in txt:
            pet_words.append(w)
        elif "RESPONDENT" in txt or "RESPONDENTS" in txt:
            res_words.append(w)
            
    header_ys = []
    for w in sr_words:
        if w["top"] < 250:
            header_ys.append(w["top"])
            
    best_y = None
    for y in header_ys:
        has_case = any(abs(w["top"] - y) < 5 for w in case_words)
        has_party = any(abs(w["top"] - y) < 5 for w in party_words)
        has_pet = any(abs(w["top"] - y) < 5 for w in pet_words)
        has_res = any(abs(w["top"] - y) < 5 for w in res_words)
        if has_case or has_party or has_pet or has_res:
            best_y = y
            break
            
    if best_y is not None:
        try:
            x_sr = min(w["x0"] for w in sr_words if abs(w["top"] - best_y) < 5)
            x_case = min(w["x0"] for w in case_words if abs(w["top"] - best_y) < 5)
            x_party = min(w["x0"] for w in party_words if abs(w["top"] - best_y) < 5)
            x_pet = min(w["x0"] for w in pet_words if abs(w["top"] - best_y) < 5)
            x_res = min(w["x0"] for w in res_words if abs(w["top"] - best_y) < 5)
            
            b1 = (x_sr + x_case) / 2 if x_sr < x_case else x_case - 15
            b2 = (x_case + x_party) / 2 if x_case < x_party else x_party - 15
            b3 = (x_party + x_pet) / 2 if x_party < x_pet else x_pet - 15
            b4 = (x_pet + x_res) / 2 if x_pet < x_res else x_res - 15
            
            if 0 < b1 < b2 < b3 < b4 < W:
                return b1, b2, b3, b4
        except Exception:
            pass
            
    return W * 0.13, W * 0.34, W * 0.56, W * 0.76

def parse_case_block(rows, current_side_mode):
    first_row = rows[0]
    
    item_raw = first_row["item"].strip()
    m = re.match(r'^(\d+)', item_raw)
    item_number = m.group(1) if m else ""
    
    case_lines = []
    for r in rows:
        val = r["case"].strip()
        if val and val.lower() != "case detail" and val.lower() != "case details":
            case_lines.append(val)
            
    main_case_no = ""
    for line in case_lines:
        match = CASE_PATTERN.search(line)
        if match:
            main_case_no = match.group().strip()
            break
            
    if not main_case_no and case_lines:
        main_case_no = case_lines[0]
        
    case_type = ""
    case_number_only = ""
    year = ""
    if main_case_no:
        parts = re.split(r'[/-]', main_case_no)
        if len(parts) >= 3:
            case_type = parts[0].strip()
            case_number_only = parts[1].strip()
            year = parts[2].strip()
        elif len(parts) == 2:
            case_number_only = parts[0].strip()
            year = parts[1].strip()
            
    city = "Allahabad"
    city_found = False
    for line in case_lines:
        line_upper = line.upper().strip()
        for uc in UP_CITIES:
            if uc in line_upper:
                if "(" in line:
                    city = line.strip()
                else:
                    city = uc.title()
                city_found = True
                break
        if city_found:
            break
            
    notice_no = ""
    remarks_list = []
    for i, line in enumerate(case_lines):
        if "NOTICE NO" in line.upper():
            m = re.search(r'NOTICE NO:?\s*([A-Z0-9]+)', line, re.IGNORECASE)
            if m:
                notice_no = m.group(1).strip()
            elif i + 1 < len(case_lines):
                next_line = case_lines[i+1].strip()
                if re.match(r'^[A-Z0-9]+$', next_line):
                    notice_no = next_line
            if notice_no:
                remarks_list.append(f"Notice No: {notice_no}")
                
    party_lines = [r["party"].strip() for r in rows if r["party"].strip()]
    petitioner, respondent = split_parties(party_lines)
    parties = f"{petitioner} Vs. {respondent}" if respondent else petitioner
    
    state_case = False
    combined_parties = parties.upper()
    if any(p in combined_parties for p in ["STATE OF U.P.", "STATE OF UP", "UNION OF INDIA", "U.O.I.", "STATE OF U. P."]):
        state_case = True
        
    raw_pet_advs = [r["adv_pet"].strip() for r in rows if r["adv_pet"].strip()]
    raw_res_advs = [r["adv_res"].strip() for r in rows if r["adv_res"].strip()]
    
    advocates = []
    for block in (raw_pet_advs + raw_res_advs):
        for part in re.split(r'[,/\n]', block):
            part_clean = clean_advocate_name(part)
            if part_clean and len(part_clean) > 2 and part_clean not in advocates:
                if part_clean.lower() in ["petitioner's counsel", "respondent's counsel", "counsel"]:
                    continue
                advocates.append(part_clean)
                
    linked_cases = []
    for r in rows:
        item_text = r["item"].strip().lower()
        if item_text == "with":
            linked_case_text = r["case"].strip()
            match = CASE_PATTERN.search(linked_case_text)
            if match:
                linked_cases.append({
                    "case_no": match.group().strip(),
                    "title": linked_case_text
                })
                
    for r in rows:
        case_text = r["case"].strip()
        if "TC NO" in case_text.upper():
            remarks_list.append(case_text)
            
    determined_side = current_side_mode
    if case_type:
        type_upper = case_type.upper()
        if any(p in type_upper for p in ["CRL", "BAIL", "CRIL", "CRM"]):
            determined_side = "Criminal"
        elif any(p in type_upper for p in ["CO.PET", "CO.APPL", "COMPANY"]):
            determined_side = "Original"
            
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
        "remarks": "; ".join(remarks_list),
        "remarks_list": remarks_list,
        "state_case": state_case,
        "page_no": first_row["page"],
        "city": city,
        "high_court": "Allahabad"
    }

def stream_pdf_cases(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        
    yield {"type": "metadata", "total_pages": total_pages}
    
    current_side_mode = "Civil"
    current_case_rows = []
    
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
                    
                b1, b2, b3, b4 = detect_columns(page)
                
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
                        "adv_pet": col4_text,
                        "adv_res": col5_text
                    }
                    
                    if is_case_start_line(col1_text):
                        if current_case_rows:
                            case_data = parse_case_block(current_case_rows, current_side_mode)
                            yield {"type": "case", "case": case_data}
                        current_case_rows = [row_data]
                    elif is_linked_case_start(col1_text):
                        if current_case_rows:
                            current_case_rows.append(row_data)
                    else:
                        if current_case_rows:
                            current_case_rows.append(row_data)
                            
                yield {"type": "progress", "page": page_no, "total_pages": total_pages}
                
    if current_case_rows:
        case_data = parse_case_block(current_case_rows, current_side_mode)
        yield {"type": "case", "case": case_data}
