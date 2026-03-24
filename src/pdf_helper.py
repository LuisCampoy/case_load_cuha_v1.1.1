# pdf_helper Script
# Script created  10/10/2025
# Last updated 11/19/2025

import re
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import pdfplumber
from pathlib import Path
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Precompile regex patterns for speed
_RE_CUSTOM = re.compile(r'Custom[:\s]*(\d{6})', re.IGNORECASE)
_RE_SIX_DIGIT = re.compile(r'\b(\d{6})\b')
_RE_EXTUBATION = re.compile(r'(?:[A-Za-z]+\s+\d{1,2},\s+\d{4}\s+)?(\d{1,2}:\d{2})')
_RE_ANESTHETIC = re.compile(r'(\d{1,2}:\d{2}:\d{2})')

def extract_data_from_pdf(pdf_path: str, consult_num: str | int) -> dict[str, str | None]:
    '''
    Extract case data from a single PDF file.
    Args:
        pdf_path (str): Path to the PDF file
        consult_num (str | int): Consult number to verify (used for logging/validation)
    Returns:
        Dictionary with 'case_number', 'anesthetic_time', and 'extubation_time'
    '''
    case_data: dict[str, str | None] = {
        'case_number': None,
        'anesthetic_time': None,
        'extubation_time': None
    }
    
    with pdfplumber.open(pdf_path) as pdf:
        # Extract Custom Case Number from Page 1
        if pdf.pages:
            page_1 = pdf.pages[0]
            text = page_1.extract_text() or ""
            match = _RE_CUSTOM.search(text)
            if match:
                case_data['case_number'] = match.group(1)
            if not case_data['case_number']:
                # Tables extraction is expensive; guard with presence of keyword
                if 'custom' in text.lower():
                    tables = page_1.extract_tables()
                    for table in tables:
                        for row in table:
                            for cell in row:
                                if not cell:
                                    continue
                                low = cell.lower() if isinstance(cell, str) else str(cell).lower()
                                if 'custom' in low:
                                    m2 = _RE_SIX_DIGIT.search(str(cell))
                                    if m2:
                                        case_data['case_number'] = m2.group(1)
                                        break
                            if case_data['case_number']:
                                break
                        if case_data['case_number']:
                            break
            if not case_data['case_number']:
                case_data['case_number'] = str(consult_num)
        
        # Extract Extubation and Anesthetic Time from Page 3 (index 2)
        page_index = 2  # Page 3 is index 2
        if len(pdf.pages) > page_index:
            page = pdf.pages[page_index]
            # Quick heuristic: only extract tables if keywords may exist
            page_text = page.extract_text() or ""
            need_tables = ('extubation' in page_text.lower()) or ('anesthetic' in page_text.lower())
            if need_tables:
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        for cell in row:
                            if not cell:
                                continue
                            s = cell if isinstance(cell, str) else str(cell)
                            low = s.lower()
                            if ('extubation' in low) and not case_data['extubation_time']:
                                tm = _RE_EXTUBATION.search(s)
                                if tm:
                                    case_data['extubation_time'] = tm.group(1)
                            if ('anesthetic' in low and 'time' in low) and not case_data['anesthetic_time']:
                                tm2 = _RE_ANESTHETIC.search(s)
                                if tm2:
                                    case_data['anesthetic_time'] = tm2.group(1)
                        if case_data['extubation_time'] and case_data['anesthetic_time']:
                            break
                    if case_data['extubation_time'] and case_data['anesthetic_time']:
                        break
    
    return case_data


def extract_case_info_pdf(lst: list, pdf_dir: str, parallel: bool = True, max_workers: int = 6) -> pd.DataFrame:
    '''
    Extracts case information from PDF files for given consult numbers.
    Uses optimized direct file access first (O(1) lookup), then falls back to search if needed.  
    The files are named as '{consult_number}.pdf' where consult_number is from lst.
    Extracts Custom Case Number, Anesthetic Time and Extubation time from specific pages:
    - Custom Case Number: Page 1 (6-digit number in GENERAL INFO section, extracted via regex)
    - Anesthetic Time: Page 3 (table cell containing 'anesthetic' and 'time', format HH:MM:SS)
    - Extubation Time: Page 3 (table cell containing 'extubation', format HH:MM or datetime)    
    Args:
        lst: List of consult numbers to find
        pdf_dir: Path to the directory containing PDF files or a specific PDF file      
    Returns:
        DataFrame with 'case_number', 'anesthetic_time', and 'extubation_time'
    '''
    
    # Create a list to store results
    results = []
    
    logger.info(f"Processing {len(lst)} consult numbers (parallel={parallel})...")
    
    # Handle single file case
    if os.path.isfile(pdf_dir):
        logger.info(f"Processing single PDF file: {pdf_dir}")
        def _process_single(cn):
            try:
                data = extract_data_from_pdf(pdf_dir, cn)
                logger.debug(f"Single file extracted consult {cn}")
                return data
            except Exception as e:
                logger.warning(f"Single file extraction error for {cn}: {e}")
                return {'case_number': str(cn), 'anesthetic_time': None, 'extubation_time': None}
        if parallel and len(lst) > 1:
            with ThreadPoolExecutor(max_workers=min(max_workers, len(lst))) as ex:
                for fut in as_completed([ex.submit(_process_single, cn) for cn in lst]):
                    results.append(fut.result())
        else:
            for consult_num in lst:
                results.append(_process_single(consult_num))
        return pd.DataFrame(results)
    
    # Handle directory case
    if not os.path.isdir(pdf_dir):
        logger.error(f"Path is neither file nor directory: {pdf_dir}")
        return pd.DataFrame(columns=['case_number', 'anesthetic_time', 'extubation_time'])
    
    # Build filename lookup for O(1) direct access (optimization from audit)
    logger.debug("Building filename lookup table...")
    all_files = os.listdir(pdf_dir)
    pdf_files_map = {}  # Maps consult_num -> full_path
    other_pdf_files = []  # PDFs that don't match naming pattern (for fallback search)
    
    for filename in all_files:
        if not filename.endswith('.pdf'):
            continue
        
        full_path = os.path.join(pdf_dir, filename)
        # Try to extract consult number from filename (e.g., "1234567.pdf")
        base_name = filename[:-4]  # Remove .pdf extension
        if base_name.isdigit():
            pdf_files_map[base_name] = full_path
        else:
            # File doesn't follow naming convention, add to fallback list
            other_pdf_files.append(full_path)
    
    logger.info(f"Found {len(pdf_files_map)} PDFs with numeric names, {len(other_pdf_files)} other PDFs")

    # Pre-index non-numeric named PDFs once
    other_index: dict[str, str] = {}
    if other_pdf_files:
        logger.debug("Indexing non-numeric PDF files for consult mapping...")
        for pdf_path in other_pdf_files:
            try:
                with pdfplumber.open(pdf_path) as pdf:
                    if not pdf.pages:
                        continue
                    text = (pdf.pages[0].extract_text() or "")
                    for consult_num in lst:
                        consult_str = str(consult_num)
                        if consult_str in text:
                            other_index[consult_str] = pdf_path
            except Exception as e:
                logger.debug(f"Indexing skip for {os.path.basename(pdf_path)}: {e}")

    def _process_consult(consult_num):
        consult_str = str(consult_num)
        case_data: dict[str, str | None] = {
            'case_number': None,
            'anesthetic_time': None,
            'extubation_time': None
        }
        found = False
        if consult_str in pdf_files_map:
            pdf_path = pdf_files_map[consult_str]
            try:
                case_data = extract_data_from_pdf(pdf_path, consult_num)
                found = True
            except Exception as e:
                logger.warning(f"Direct access error for {consult_str}: {e}")
        elif consult_str in other_index:
            pdf_path = other_index[consult_str]
            try:
                case_data = extract_data_from_pdf(pdf_path, consult_num)
                found = True
            except Exception as e:
                logger.warning(f"Indexed access error for {consult_str}: {e}")
        if not found:
            case_data['case_number'] = consult_str
        return case_data

    if parallel and len(lst) > 1:
        with ThreadPoolExecutor(max_workers=min(max_workers, len(lst))) as ex:
            futures = [ex.submit(_process_consult, c) for c in lst]
            for fut in as_completed(futures):
                results.append(fut.result())
    else:
        for consult_num in lst:
            results.append(_process_consult(consult_num))

    df = pd.DataFrame(results)
    logger.info(f"Extracted info for {len(df)} cases")
    
    return df

