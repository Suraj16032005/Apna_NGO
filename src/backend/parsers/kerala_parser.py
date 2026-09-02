import pdfplumber
import re
from collections import defaultdict
import json

# Kerala districts for mapping city/district
KERALA_DISTRICTS = [
    "ALAPPUZHA", "ALLEPPEY",
    "ERNAKULAM", "COCHIN", "KOCHI",
    "IDUKKI",
    "KANNUR", "CANNANORE",
    "KASARAGOD", "KASARGOD",
    "KOLLAM", "QUILON",
    "KOTTAYAM",
    "KOZHIKODE", "CALICUT",
    "MALAPPURAM",
    "PALAKKAD", "PALGHAT",
    "PATHANAMTHITTA",
    "THIRUVANANTHAPURAM", "TRIVANDRUM",
    "THRISSUR", "TRICHUR",
    "WAYANAD", "WYNAD"
]

# Regex pattern to match Kerala case numbers, e.g. RFA 69/ 2011, CRP(WAKF) 615/ 2015, WP(C) 18761/ 2019, Ex.SA 11/ 2018, UNNUMB.RSA 929/ 2016
KERALA_CASE_PATTERN = re.compile(
    r'\b((?:UNNUMB\.)?[A-Za-z][A-Za-z0-9().\-]*)\s+(\d+)\s*/\s*(\d{4})\b',
    re.IGNORECASE
)

# Generic case pattern for secondary/linked matches
GENERIC_CASE_PATTERN = re.compile(
    r'\b((?:UNNUMB\.)?[A-Za-z][A-Za-z0-9().\-]*)\s*(\d+)\s*/\s*(\d{4})\b',
    re.IGNORECASE
)

# Versus pattern
VS_PATTERN = re.compile(r'\b(?:V[sS]\.?|V/[sS]|versus)\b', re.IGNORECASE)

# Advocate title prefixes common in Kerala High Court
ADV_PREFIXES = r'(?:SRI\.|SMT\.|SHRI\.|ADV\.|DR\.|KUM\.|SEI\.|MR\.|MS\.)'

def is_case_start_line(col1_text):
    if not col1_text:
        return False
    col1_clean = col1_text.strip()
    # Match standard item number (e.g., 801, 802) or sub-item (807.1, 807.2)
    # Also handle lines starting with "WITH" if item number is adjacent e.g. "WITH 807.1"
    if re.match(r'^(?:WITH\s+)?\d+(?:\.\d+)?$', col1_clean, re.IGNORECASE):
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

def split_advocate_line_on_divider(line):
    """
    Checks if a line contains the petitioner/respondent divider '/'.
    Ignores slashes inside parentheses (such as enrollment numbers like (K/340/1994)).
    Returns (has_divider, petitioner_part, respondent_part).
    """
    in_paren = 0
    divider_idx = -1
    for i, ch in enumerate(line):
        if ch == '(':
            in_paren += 1
        elif ch == ')':
            in_paren = max(0, in_paren - 1)
        elif ch == '/' and in_paren == 0:
            divider_idx = i
            break
            
    if divider_idx != -1:
        p_part = line[:divider_idx].strip()
        r_part = line[divider_idx + 1:].strip()
        return True, p_part, r_part
        
    return False, line, ""

def clean_advocate_name(name):
    name = name.strip()
    # Remove leading/trailing slashes, commas, dots
    name = re.sub(r'^[,\.\s\-/]+|[,\.\s\-/]+$', '', name).strip()
    return name

def extract_city(search_texts):
    full_text = " ".join(search_texts).upper()
    for d in KERALA_DISTRICTS:
        if re.search(rf'\b{re.escape(d)}\b', full_text):
            if d in ["COCHIN", "KOCHI"]:
                return "Ernakulam"
            elif d == "ALLEPPEY":
                return "Alappuzha"
            elif d == "CANNANORE":
                return "Kannur"
            elif d == "QUILON":
                return "Kollam"
            elif d == "CALICUT":
                return "Kozhikode"
            elif d == "PALGHAT":
                return "Palakkad"
            elif d == "TRIVANDRUM":
                return "Thiruvananthapuram"
            elif d == "TRICHUR":
                return "Thrissur"
            elif d == "WYNAD":
                return "Wayanad"
            elif d == "KASARGOD":
                return "Kasaragod"
            return d.title()
    return "Ernakulam"

def is_header_or_info_line(line_text):
    text_upper = line_text.upper().strip()
    if not text_upper:
        return True
    # Page numbers like 1/7, 2/40, etc.
    if re.match(r'^\d+\s*/\s*\d+$', text_upper):
        return True
    if re.match(r'^[\d\s.]+$', text_upper):
        return True
    if "IN THE HIGH COURT OF KERALA" in text_upper:
        return True
    if "WEEKLY LIST CAUSELIST" in text_upper or "DAILY LIST CAUSELIST" in text_upper:
        return True
    if "WEEKLY LIST COURT NO" in text_upper or "DAILY LIST COURT NO" in text_upper:
        return True
    if "BEFORE:" in text_upper or "BEFORE :" in text_upper:
        return True
    if "HON'BLE MR. JUSTICE" in text_upper or "HON'BLE MR.JUSTICE" in text_upper or "HON'BLE MS. JUSTICE" in text_upper:
        return True
    if "HON'BLE" in text_upper and "JUSTICE" in text_upper:
        return True
    if "COURT NO." in text_upper and ("-" in text_upper or len(text_upper) < 30):
        return True
    if "FROM " in text_upper and " TO " in text_upper and re.search(r'\d{2}/\d{2}/\d{4}', text_upper):
        return True
    if re.search(r'\b(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY)\s*,\s*\d+', text_upper):
        return True
    if "SR.NO." in text_upper and "CASE NUMBER" in text_upper:
        return True
    if "MAIN PARTIES" in text_upper and "ADVOCATE" in text_upper:
        return True
    if "X==========" in text_upper or "==========X" in text_upper:
        return True
    if "AS PER HIGH COURT NOTIFICATION NO." in text_upper:
        return True
    if "AFFIDAVITS, MEMORANDA OF APPEAL" in text_upper:
        return True
    if "SHALL MANDATORILY BE IN A4 SIZE PAPERS" in text_upper:
        return True
    if "THE DETAILED SPECIFICATIONS ARE AS FOLLOWS" in text_upper:
        return True
    if "PAPER - A4 SIZE PAPER" in text_upper or "PAGE SET UP AND MARGINS" in text_upper:
        return True
        
    section_headings = [
        "FOR HEARING", "PART HEARD", "FOR ADMISSION", "FOR ORDERS", "FOR JUDGMENT",
        "AFTER NOTICE", "URGENT MATTERS", "TOP OF THE BOARD", "FOR DISPOSAL",
        "FOR APPEARANCE", "FOR FURTHER HEARING"
    ]
    if any(text_upper == sh or text_upper.startswith(sh + " ") for sh in section_headings):
        return True
        
    return False

def detect_columns(page):
    W = page.width
    words = page.extract_words()
    
    sr_words = []
    case_words = []
    party_words = []
    adv_words = []
    
    for w in words:
        txt = w["text"].upper()
        if "SR.NO" in txt or "SR. NO" in txt:
            sr_words.append(w)
        elif "CASE" in txt or "NUMBER" in txt:
            case_words.append(w)
        elif "MAIN" in txt or "PARTIES" in txt:
            party_words.append(w)
        elif "ADVOCATE" in txt or "PETITIONER" in txt or "RESPONDENT" in txt:
            adv_words.append(w)
            
    header_ys = [w["top"] for w in sr_words if w["top"] < 300]
    best_y = None
    for y in header_ys:
        has_case = any(abs(w["top"] - y) < 8 for w in case_words)
        has_party = any(abs(w["top"] - y) < 8 for w in party_words)
        has_adv = any(abs(w["top"] - y) < 8 for w in adv_words)
        if has_case or has_party or has_adv:
            best_y = y
            break
            
    if best_y is not None:
        try:
            x_sr = min(w["x0"] for w in sr_words if abs(w["top"] - best_y) < 8)
            x_case = min(w["x0"] for w in case_words if abs(w["top"] - best_y) < 8)
            x_party = min(w["x0"] for w in party_words if abs(w["top"] - best_y) < 8)
            x_adv = min(w["x0"] for w in adv_words if abs(w["top"] - best_y) < 8)
            
            b1 = (x_sr + x_case) / 2 if x_sr < x_case else x_case - 10
            b2 = (x_case + x_party) / 2 if x_case < x_party else x_party - 10
            b3 = (x_party + x_adv) / 2 if x_party < x_adv else x_adv - 10
            
            if 0 < b1 < b2 < b3 < W:
                return b1, b2, b3
        except Exception:
            pass
            
    return W * 0.14, W * 0.38, W * 0.60

def parse_case_block(rows, current_side_mode):
    first_row = rows[0]
    
    # Extract item number
    item_raw = ""
    for r in rows:
        val = r["item"].strip()
        if val:
            if re.match(r'^(?:WITH\s+)?\d+(?:\.\d+)?$', val, re.IGNORECASE):
                item_raw = re.sub(r'^WITH\s+', '', val, flags=re.IGNORECASE).strip()
                break
            elif not item_raw and val.lower() != "with":
                m = re.search(r'\d+(?:\.\d+)?', val)
                if m:
                    item_raw = m.group()
                    break
                    
    item_number = item_raw
    
    # Extract case lines
    case_lines = [r["case"].strip() for r in rows if r["case"].strip()]
    
    # Combine multi-line "IN" references (e.g. "IN" on line i and "WP(C) 30702/ 2021" on line i+1)
    combined_case_lines = []
    i = 0
    while i < len(case_lines):
        line = case_lines[i]
        if line.upper() == "IN" and i + 1 < len(case_lines):
            combined_case_lines.append(f"IN {case_lines[i+1]}")
            i += 2
        else:
            combined_case_lines.append(line)
            i += 1
            
    case_lines = combined_case_lines
    
    main_case_no = ""
    case_type = ""
    case_number_only = ""
    year = ""
    
    # Search for primary case number
    for line in case_lines:
        if line.upper().startswith("IN "):
            continue
        match = KERALA_CASE_PATTERN.search(line)
        if match:
            c_type = match.group(1).strip()
            c_num = match.group(2).strip()
            c_yr = match.group(3).strip()
            main_case_no = f"{c_type} {c_num}/{c_yr}"
            case_type = c_type
            case_number_only = c_num
            year = c_yr
            break
            
    if not main_case_no and case_lines:
        main_case_no = case_lines[0]
        parts = re.split(r'[/-]', main_case_no)
        if len(parts) >= 3:
            case_type = parts[0].strip()
            case_number_only = parts[1].strip()
            year = parts[2].strip()
        elif len(parts) == 2:
            case_number_only = parts[0].strip()
            year = parts[1].strip()
            
    # Linked Cases (connected cases or 'IN WP(C) 30702/ 2021')
    linked_cases = []
    remarks_list = []
    
    for line in case_lines:
        # Look for connected cases mentioned via 'IN ...'
        m_in = re.search(r'\bIN\s+([A-Za-z0-9().\-]+\s+\d+\s*/\s*\d{4})\b', line, re.IGNORECASE)
        if m_in:
            m_case = GENERIC_CASE_PATTERN.search(m_in.group(1))
            if m_case:
                ref_case = f"{m_case.group(1).strip()} {m_case.group(2).strip()}/{m_case.group(3).strip()}"
            else:
                ref_case = re.sub(r'\s+', ' ', m_in.group(1).strip())
                
            if ref_case != main_case_no and not any(lc["case_no"] == ref_case for lc in linked_cases):
                linked_cases.append({
                    "case_no": ref_case,
                    "title": f"In {ref_case}"
                })
            remarks_list.append(f"In: {ref_case}")
            continue
            
        # Match other case numbers in the block
        all_matches = GENERIC_CASE_PATTERN.finditer(line)
        for m in all_matches:
            found_c_no = f"{m.group(1).strip()} {m.group(2).strip()}/{m.group(3).strip()}"
            if found_c_no != main_case_no and not any(lc["case_no"] == found_c_no for lc in linked_cases):
                if not line.startswith("&"):
                    linked_cases.append({
                        "case_no": found_c_no,
                        "title": line
                    })
                    
        # Interlocutory applications & remarks
        if line.startswith("&") or "IA" in line or "CM.Appl" in line or "CMAP" in line or "CMCP" in line or "CMA" in line:
            remarks_list.append(line)
        elif "OFFLINE" in line or "ONLINE" in line or "ADMITTED" in line or "PENDING" in line or "INTERIM ORDER" in line or "TCR" in line or "PETN" in line or "STEPS NOT TAKEN" in line:
            remarks_list.append(line)
        elif "CAVT" in line or "CAVEAT" in line:
            remarks_list.append(line)
        elif line != main_case_no and line not in [lc["title"] for lc in linked_cases]:
            remarks_list.append(line)
            
    # Check item column for caveats (e.g. CAVT. NO. 107/2025)
    for r in rows:
        item_text = r["item"].strip()
        if "CAVT" in item_text.upper() or "CAVEAT" in item_text.upper():
            if item_text not in remarks_list:
                remarks_list.append(item_text)
                
    # Parties extraction
    party_lines = [r["party"].strip() for r in rows if r["party"].strip()]
    petitioner, respondent = split_parties(party_lines)
    parties = f"{petitioner} Vs {respondent}" if respondent else petitioner
    
    # Advocates extraction & Petitioner/Respondent splitting by '/'
    adv_lines = [r["adv"].strip() for r in rows if r["adv"].strip()]
    pet_advs = []
    res_advs = []
    all_advs = []
    
    is_respondent_section = False
    for line in adv_lines:
        if not line:
            continue
            
        has_divider, p_part, r_part = split_advocate_line_on_divider(line)
        
        if has_divider:
            if p_part:
                clean_p = clean_advocate_name(p_part)
                if clean_p and clean_p != "NO ADVOCATE" and clean_p not in pet_advs:
                    pet_advs.append(clean_p)
                    if clean_p not in all_advs:
                        all_advs.append(clean_p)
                        
            is_respondent_section = True
            
            if r_part:
                clean_r = clean_advocate_name(r_part)
                if clean_r and clean_r != "NO ADVOCATE" and clean_r not in res_advs:
                    res_advs.append(clean_r)
                    if clean_r not in all_advs:
                        all_advs.append(clean_r)
        else:
            clean_name = clean_advocate_name(line)
            if clean_name and clean_name != "NO ADVOCATE":
                if is_respondent_section:
                    if clean_name not in res_advs:
                        res_advs.append(clean_name)
                else:
                    if clean_name not in pet_advs:
                        pet_advs.append(clean_name)
                if clean_name not in all_advs:
                    all_advs.append(clean_name)
                    
    # District / City extraction
    search_texts = party_lines + adv_lines + case_lines
    city = extract_city(search_texts)
    
    # State case check
    state_case = False
    combined_check_text = (parties + " " + " ".join(adv_lines)).upper()
    state_indicators = [
        "STATE OF KERALA", "STATE OF KERAL A", "GOVERNMENT OF KERALA",
        "GOVERNMENT PLEADER", "PUBLIC PROSECUTOR", "UNION OF INDIA",
        "U.O.I.", "CENTRAL GOVERNMENT COUNSEL", "CGC", "ASG",
        "HIGH COURT OF KERALA", "KERALA STATE"
    ]
    if any(ind in combined_check_text for ind in state_indicators):
        state_case = True
        
    # Determine legal category
    determined_side = current_side_mode
    if case_type:
        type_upper = case_type.upper()
        if any(p in type_upper for p in ["CR", "CRL", "BAIL", "BA", "Crl.A", "Crl.MC", "Crl.Rev.Pet", "Crl.RP"]):
            determined_side = "Criminal"
        elif any(p in type_upper for p in ["WP(C)", "W.P.(C)", "WP(CRL)", "WA", "OP(KAT)", "OP(C)", "OP(FC)", "OP(MAC)", "CONT.CASE", "COC", "ARB", "CO.PET", "CO.APPL"]):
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
        "advocates": all_advs,
        "petitioner_advocates": pet_advs,
        "respondent_advocates": res_advs,
        "linked_cases": linked_cases,
        "remarks": "; ".join(remarks_list),
        "remarks_list": remarks_list,
        "state_case": state_case,
        "page_no": first_row["page"],
        "city": city,
        "high_court": "Kerala"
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
                    
                b1, b2, b3 = detect_columns(page)
                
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
                    for w in line_words:
                        x = w["x0"]
                        if x < b1:
                            col1.append(w["text"])
                        elif x < b2:
                            col2.append(w["text"])
                        elif x < b3:
                            col3.append(w["text"])
                        else:
                            col4.append(w["text"])
                            
                    col1_text = " ".join(col1).strip()
                    col2_text = " ".join(col2).strip()
                    col3_text = " ".join(col3).strip()
                    col4_text = " ".join(col4).strip()
                    
                    if not (col1_text or col2_text or col3_text or col4_text):
                        continue
                        
                    row_data = {
                        "page": page_no,
                        "item": col1_text,
                        "case": col2_text,
                        "party": col3_text,
                        "adv": col4_text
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
