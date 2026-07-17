# 📄 Bombay High Court Cause List Parser

A full-stack web application developed to parse Bombay High Court Daily Cause List PDFs into structured JSON and display them through a clean, searchable React interface.

This project was developed as a volunteering project for an NGO to reduce the manual effort involved in reading lengthy cause list PDFs.

---

# Features

- Upload Bombay High Court Cause List PDF
- Automatic extraction of:
  - Case Number
  - Case Type
  - Petitioner
  - Respondent
  - Advocates
  - Remarks
  - Page Number
  - City Detection (Maharashtra cities)
  - State Case Identification
- Remarks automatically split into individual points
- Search across all extracted cases
- Modern responsive React UI
- Backend built using FastAPI

---

# Tech Stack

## Backend

- Python
- FastAPI
- pdfplumber
- pandas
- Regular Expressions (Regex)

## Frontend

- React
- Vite
- CSS

---

# Project Structure

```
LegalCauseListParser/
│
├── src/
│   │
│   ├── backend/
│   │   ├── uploads/
│   │   ├── app.py
│   │   ├── parser.py
│   │   └── requirements.txt
│   │
│   └── frontend/
│       ├── public/
│       ├── src/
│       ├── package.json
│       ├── package-lock.json
│       ├── vite.config.js
│       ├── eslint.config.js
│       └── index.html
│
├── .gitignore
└── README.md
```

---

# How It Works

## Step 1

The user uploads a Bombay High Court Cause List PDF.

↓

## Step 2

The backend reads the PDF using pdfplumber.

↓

## Step 3

The PDF is divided row-wise into left and right sections.

↓

## Step 4

Each numbered case is identified using regex patterns.

↓

## Step 5

For every case, the parser extracts:

- Case Number
- Case Type
- Petitioner
- Respondent
- Advocates
- Remarks
- Page Number

↓

## Step 6

Additional processing includes:

- City detection
- State case identification
- Remarks splitting

↓

## Step 7

The extracted data is returned as structured JSON to the frontend.

↓

## Step 8

The React frontend displays each case as an individual card.

---

# Parsing Logic

The parser primarily uses:

- Position-based PDF extraction
- Regular Expressions
- Stateful parsing

The parser identifies transitions such as:

- New Case
- VS
- Remarks
- Case Type
- Advocates

to correctly organize the extracted information.

---

# Remarks Processing

Remarks are cleaned and split into individual points.

Example:

```
REMARK:
1) Notice issued.
2] Affidavit filed.
3) Office objections removed.
```

becomes

```
[
  "Notice issued.",
  "Affidavit filed.",
  "Office objections removed."
]
```

---

# JSON Output

Example

```json
{
    "case_no": "WP/3533/2026",
    "case_type": "Civil",
    "petitioner": "SANDEEP BHASKAR NAIK",
    "respondent": "THE DEPUTY REGISTRAR OF THE CO OP. SOC. AND ORS",
    "advocates": [
        "Deepa Panicker",
        "S S N"
    ],
    "remarks_list": [
        "Note",
        "I.A. disposed.",
        "Office objections removed."
    ],
    "page_no": 2,
    "city": "Unknown",
    "state_case": false
}
```

---

# Running the Backend

Install dependencies

```bash
cd backend
```

```bash
pip install -r requirements.txt
```

Run

```bash
uvicorn app:app --reload
```

Default

```
http://127.0.0.1:8000
```

---

# Running the Frontend

Move into frontend

```bash
cd frontend
```

Install packages

```bash
npm install
```

Run

```bash
npm run dev
```

---

# Current Capabilities

The parser successfully handles:

- Multi-page PDFs
- Multi-line petitioners
- Multi-line respondents
- Multi-line advocates
- Cases containing remarks
- Different case types
- Maharashtra city detection
- State of Maharashtra flag
- Remarks numbering using both ')' and ']'
- Most Bombay High Court daily cause list formats

---

# Current Limitations

Since court PDFs are generated in multiple layouts, a few edge cases may still require improvements.

Examples include:

- Certain linked ("With") cases
- Cases where reference numbers (AMH...) span multiple lines
- Layout shifts across different court formats
- Highly irregular PDF formatting

The parser has been designed to handle the majority of standard Bombay High Court Daily Cause List PDFs, though rare formatting variations may still require additional parsing rules.

---

# Author

Developed by

**Palak Jagwani**

Volunteering Project for an NGO