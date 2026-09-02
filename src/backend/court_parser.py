import re

def get_stream_parser(court: str):
    court_norm = court.strip().lower() if court else ""
    if "bombay" in court_norm:
        from parser import stream_pdf_cases
        return stream_pdf_cases
    elif "delhi" in court_norm:
        from parsers.delhi_parser import stream_pdf_cases
        return stream_pdf_cases
    elif "allahabad" in court_norm:
        from parsers.allahabad_parser import stream_pdf_cases
        return stream_pdf_cases
    elif "gujarat" in court_norm:
        from parsers.gujarat_parser import stream_pdf_cases
        return stream_pdf_cases
    elif "kerala" in court_norm:
        from parsers.kerala_parser import stream_pdf_cases
        return stream_pdf_cases
    else:
        raise ValueError(f"Unsupported High Court: {court}")
