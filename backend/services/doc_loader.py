"""
Document loader for various file formats.
Based on working-demo implementation.
"""
import csv
import logging
from pathlib import Path
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


def load_document(file_path: str, brand: Optional[str] = None) -> List[Dict]:
    """
    Load a document and return a list of document chunks.
    
    Args:
        file_path: Path to the document
        brand: Optional brand name (required for non-CSV files)
        
    Returns:
        List of document dicts with 'text' and 'brand' keys
    """
    file_path_obj = Path(file_path)
    
    if not file_path_obj.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    ext = file_path_obj.suffix.lower()
    
    if ext == '.csv':
        return _load_csv(file_path)
    elif ext in ['.xlsx', '.xls']:
        return _load_excel(file_path)
    elif ext == '.txt':
        return _load_text(file_path, brand)
    elif ext == '.pdf':
        return _load_pdf(file_path, brand)
    elif ext == '.docx':
        return _load_docx(file_path, brand)
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def _load_csv(file_path: str) -> List[Dict]:
    """Load CSV file with brand column detection."""
    documents = []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            brand = None
            for key in ['brand', 'Brand', 'BRAND', 'brand_name', 'Brand Name']:
                if key in row:
                    brand = row[key]
                    break
            
            if not brand:
                logger.warning(f"No brand column found in CSV, skipping row")
                continue
            
            text_parts = []
            for key, value in row.items():
                if key.lower() != 'brand' and value:
                    text_parts.append(f"{key}: {value}")
            
            text = "\n".join(text_parts)
            
            documents.append({
                'text': text,
                'brand': brand
            })
    
    logger.info(f"Loaded {len(documents)} documents from CSV")
    return documents


def _load_excel(file_path: str) -> List[Dict]:
    """Load Excel file with flexible schema support."""
    try:
        import pandas as pd
    except ImportError:
        raise ImportError("pandas is required to load Excel files")
    
    df = pd.read_excel(file_path)
    documents = []
    
    brand_col = None
    for col in ['brand', 'Brand', 'BRAND', 'brand_name', 'Brand Name']:
        if col in df.columns:
            brand_col = col
            break
    
    if not brand_col:
        file_name = Path(file_path).stem
        logger.info(f"No brand column found, using filename as brand: {file_name}")
        
        brand_name = file_name.replace('-', ' ').replace('_', ' ')
        
        for _, row in df.iterrows():
            text_parts = []
            for col, value in row.items():
                if pd.notna(value):
                    text_parts.append(f"{col}: {value}")
            
            if text_parts:
                text = "\n".join(text_parts)
                documents.append({
                    'text': text,
                    'brand': brand_name
                })
    else:
        for _, row in df.iterrows():
            brand = row[brand_col]
            
            text_parts = []
            for col, value in row.items():
                if col != brand_col and pd.notna(value):
                    text_parts.append(f"{col}: {value}")
            
            text = "\n".join(text_parts)
            
            documents.append({
                'text': text,
                'brand': brand
            })
    
    logger.info(f"Loaded {len(documents)} documents from Excel for brand(s)")
    return documents


def _load_text(file_path: str, brand: str) -> List[Dict]:
    """Load plain text file."""
    if not brand:
        raise ValueError("Brand name is required for text files")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    
    return [{
        'text': text,
        'brand': brand
    }]


def _load_pdf(file_path: str, brand: str) -> List[Dict]:
    """Load PDF file."""
    if not brand:
        raise ValueError("Brand name is required for PDF files")
    
    try:
        import PyPDF2
    except ImportError:
        raise ImportError("PyPDF2 is required to load PDF files")
    
    text_parts = []
    
    with open(file_path, 'rb') as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text_parts.append(page.extract_text())
    
    text = "\n\n".join(text_parts)
    
    return [{
        'text': text,
        'brand': brand
    }]


def _load_docx(file_path: str, brand: str) -> List[Dict]:
    """Load DOCX file."""
    if not brand:
        raise ValueError("Brand name is required for DOCX files")
    
    try:
        from docx import Document
    except ImportError:
        raise ImportError("python-docx is required to load DOCX files")
    
    doc = Document(file_path)
    text_parts = [para.text for para in doc.paragraphs if para.text.strip()]
    text = "\n\n".join(text_parts)
    
    return [{
        'text': text,
        'brand': brand
    }]


def get_available_columns(file_path: str) -> List[str]:
    """Get available columns from a CSV or Excel file."""
    file_path_obj = Path(file_path)
    ext = file_path_obj.suffix.lower()
    
    if ext == '.csv':
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            return list(reader.fieldnames)
    elif ext in ['.xlsx', '.xls']:
        import pandas as pd
        df = pd.read_excel(file_path, nrows=0)
        return list(df.columns)
    else:
        return []
