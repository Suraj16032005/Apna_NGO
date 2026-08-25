import pdfplumber
import re
from collections import defaultdict
import json

DELHI_CASE_PATTERN = re.compile(
    r'\b[A-Za-z0-9().\-\s/&]+?\d+/\d{4}\b',
    re.IGNORECASE
)

CASE_NO_SPLIT_PATTERN = re.compile(
    r'^([A-Za-z0-9().\-\s*&]+?)(?:\s+|-)(\d+)/(\d{4})',
    re.IGNORECASE
)

VS_PATTERN = re.compile(r'\s+(?:V[sS]\.?|V/[sS]|versus)\s+', re.IGNORECASE)

def is_case_start_line(item_text, case_text, next_case_text=None):
    if not item_text:
        return False
    item_clean = item_text.strip().replace(".", "")
    # Check if item number is 1 to 3 digits followed by optional letter
    if not re.match(r'^\d{1,3}[A-Z]?$', item_clean):
        return False
    # And case_text must contain a year slash (e.g. /2025)
    if re.search(r'/\d{4}', case_text):
        return True
    # If case_text doesn't have the year slash, but ends with a hyphen or contains common case indicators,
    # and the year slash is in the next line of case text
    if next_case_text and re.search(r'/\d{4}', next_case_text):
        if re.search(r'[A-Za-z]', case_text):
            return True
    return False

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
    # Skip lines that are only numbers and spaces/dots
    if re.match(r'^[\d\s.]+$', text_upper):
        return True
    if "CLICK HERE" in text_upper or "WEBEX" in text_upper or "MEETING NO" in text_upper or "MEETING ID" in text_upper or "MEETING NUMBER" in text_upper or "PASSCODE" in text_upper:
        return True
    if "HTTP://" in text_upper or "HTTPS://" in text_upper:
        return True
    if "@DHC.NIC.IN" in text_upper or "@GMAIL.COM" in text_upper or "@GOV.IN" in text_upper:
        return True
    if text_upper.startswith("NOTE"):
        return True
    if "___" in text_upper:
        return True
    if "COURT NO" in text_upper or "DIVISION BENCH" in text_upper or "HON'BLE" in text_upper or "SINGLE BENCH" in text_upper:
        return True
    if "REGISTRAR" in text_upper and "LISTING" in text_upper:
        return True
        
    heading_keywords = [
        "REGULAR MATTERS", "TOP OF THE BOARD", "FOR ADMISSION", "AFTER NOTICE",
        "FRESH MATTERS", "FOR DIRECTION", "FOR COMPLIANCE", "FOR HEARING",
        "FOR DISPOSAL", "OLD MATTERS", "PERSONAL LIBERTY", "SUSPENSION OF SENTENCE",
        "CIVIL SIDE", "CRIMINAL SIDE", "PAROLE/FURLOUGH", "FOR ARGUMENT",
        "FOR CONSIDERATION", "BATCH MATTERS", "PRACTICE DIRECTIONS", "CIRCULAR",
        "END OF THE BOARD", "CONNECTED MATTERS"
    ]
    if any(keyword in text_upper for keyword in heading_keywords):
        return True
        
    return False

def parse_case_block(rows, current_side_mode):
    first_row = rows[0]
    
    item_number = "".join(r["item"] for r in rows if r["item"]).strip()
    if item_number.endswith("."):
        item_number = item_number[:-1]
        
    case_lines = [r["case"].strip() for r in rows if r["case"].strip()]
    party_lines = [r["party"].strip() for r in rows if r["party"].strip()]
    adv_lines = [r["adv"].strip() for r in rows if r["adv"].strip()]
    other_lines = [r["other"].strip() for r in rows if r["other"].strip()]
    
    main_case_no = ""
    consumed_count = 0
    if case_lines:
        main_case_no = case_lines[0]
        consumed_count = 1
        if not re.search(r'/\d{4}', main_case_no) and len(case_lines) > 1:
            combined_case_no = main_case_no
            for i in range(1, len(case_lines)):
                if not re.search(r'/\d{4}', combined_case_no):
                    next_line = case_lines[i]
                    if combined_case_no.endswith("-"):
                        combined_case_no += next_line
                    else:
                        combined_case_no += " " + next_line
                    consumed_count += 1
                else:
                    break
            if re.search(r'/\d{4}', combined_case_no):
                main_case_no = combined_case_no
    
    case_type = ""
    year = ""
    case_number_only = ""
    if main_case_no:
        m = CASE_NO_SPLIT_PATTERN.search(main_case_no)
        if m:
            case_type = m.group(1).strip()
            case_number_only = m.group(2).strip()
            year = m.group(3).strip()
            
    linked_cases = []
    remarks_list = []
    
    for line in case_lines[consumed_count:]:
        match = DELHI_CASE_PATTERN.search(line)
        if match:
            linked_cases.append({
                "case_no": match.group().strip(),
                "title": line
            })
        else:
            remarks_list.append(f"Connected: {line}")
            
    primary_advocates = []
    detail_lines = []
    in_details = False
    
    all_adv_party = adv_lines + party_lines
    for line in all_adv_party:
        line_strip = line.strip()
        if not line_strip:
            continue
        if "OTHER DETAILS OF ADVOCATES" in line_strip.upper():
            in_details = True
            parts = re.split(r'OTHER DETAILS OF ADVOCATES:?', line_strip, flags=re.IGNORECASE)
            if len(parts) > 1 and parts[1].strip():
                detail_lines.append(parts[1].strip())
            continue
        if in_details:
            detail_lines.append(line_strip)
        else:
            if line in adv_lines:
                for name in re.split(r',\s*', line_strip):
                    if name.strip() and name.strip() not in primary_advocates:
                        primary_advocates.append(name.strip())
                        
    detail_advs = []
    for line in detail_lines:
        name_match = re.match(r'^([^(]+)', line)
        if name_match:
            name = name_match.group(1).strip()
            if name and len(name) > 2 and not name.upper().startswith("OTHER DETAILS"):
                if name not in detail_advs and name not in primary_advocates:
                    detail_advs.append(name)
        remarks_list.append(f"Advocate Detail: {line}")
        
    final_advocates = primary_advocates + detail_advs
    
    clean_party_lines = []
    for line in party_lines:
        if "OTHER DETAILS OF ADVOCATES" in line.upper():
            break
        clean_party_lines.append(line)
        
    petitioner, respondent = split_parties(clean_party_lines)
    parties = f"{petitioner} Vs. {respondent}" if respondent else petitioner
    
    for line in other_lines:
        if line.strip():
            remarks_list.append(line.strip())
            
    determined_side = current_side_mode
    if case_type:
        type_upper = case_type.upper()
        if any(p in type_upper for p in ["CRL", "BAIL"]):
            determined_side = "Criminal"
        elif any(p in type_upper for p in ["CS(", "ARB", "OMP", "EX.P", "CO.PET", "CO.APPL", "TEST.CAS"]):
            determined_side = "Original"
        elif any(p in type_upper for p in ["LPA", "W.P.(C)", "FAO", "RFA", "CM(M)", "MAT.APP", "MAC.APP"]):
            determined_side = "Civil"
            
    state_case = False
    combined_parties = parties.upper()
    if "STATE OF NCT OF DELHI" in combined_parties or "STATE NCT OF DELHI" in combined_parties or "UOI" in combined_parties or "UNION OF INDIA" in combined_parties:
        state_case = True
        
    city = "Delhi"
    search_text = (parties + " " + " ".join(final_advocates) + " " + " ".join(remarks_list)).upper()
    for c in ["NOIDA", "GURUGRAM", "GURGAON", "FARIDABAD", "GHAZIABAD"]:
        if c in search_text:
            city = c.title()
            break
            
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
        "advocates": final_advocates,
        "linked_cases": linked_cases,
        "remarks": "; ".join(remarks_list),
        "remarks_list": remarks_list,
        "state_case": state_case,
        "page_no": first_row["page"],
        "city": city,
        "high_court": "Delhi"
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
                        
                sorted_ys = sorted(rows)
                for idx_y, y in enumerate(sorted_ys):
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
                        if w["x0"] < 90:
                            col1.append(w["text"])
                        elif w["x0"] < 170:
                            col2.append(w["text"])
                        elif w["x0"] < 440:
                            col3.append(w["text"])
                        else:
                            col4.append(w["text"])
                            
                    item_text = " ".join(col1).strip()
                    case_text = " ".join(col2).strip()
                    party_text = " ".join(col3).strip()
                    adv_text = " ".join(col4).strip()
                    other_text = ""
                    
                    if y < 70 or y > 800:
                        continue
                        
                    row_data = {
                        "page": page_no,
                        "item": item_text,
                        "case": case_text,
                        "party": party_text,
                        "adv": adv_text,
                        "other": other_text
                    }
                    
                    next_case_text = ""
                    for j in range(idx_y + 1, len(sorted_ys)):
                        ny = sorted_ys[j]
                        n_words = sorted(rows[ny], key=lambda x: x["x0"])
                        n_text = " ".join(w["text"] for w in n_words)
                        if is_header_or_info_line(n_text):
                            continue
                        ncol2 = []
                        for nw in n_words:
                            if 75 <= nw["x0"] < 265:
                                ncol2.append(nw["text"])
                        next_case_text = " ".join(ncol2).strip()
                        break
                    
                    if is_case_start_line(item_text, case_text, next_case_text):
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
