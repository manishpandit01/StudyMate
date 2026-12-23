import pymupdf
from docx import Document 
from pathlib import Path

def extract_pdf_text(file_path):
    """Extract text from a PDF file.
    Preserve the original PDF page numbers."""
    
    extracted_text = []
    pdf=pymupdf.open(file_path)
    try:
        for page_number,page in enumerate(pdf,start=1):
            text=page.get_text("text").strip()
            
            if text:
                extracted_text.append( {
                    "page_number": page_number,
                    "text": text,
                    "location":f"Page{page_number}",
                    "file_type":"pdf"
                })
    finally:
        pdf.close()
        
    return extracted_text

def extract_docx_text(file_path):
    """
    Extract text from a Word document.
    Extract both paragraph and tables.
    Preserve paragraph and table locations.
    """
    document=Document(file_path)
    extracted_data=[]
    
    for paragraph_number,paragraph in enumerate(
        document.paragraphs,start=1
    ):
        text=paragraph.text.strip()
        
        if text:
            extracted_data.append({
                "text":text,
                "page_number":None,
                "location":f"Paragraph{paragraph_number}",
                "file_type":"docx"
            })
            
    for table_number,table in enumerate(
        document.tables, start=1
    ):
        
        for row_number, row in enumerate(
            table.rows,start=1
        ):
            row_text=[]
            
            for cell in row.cells:
                cell_text=cell.text.strip()
                
                if cell_text:
                    row_text.append(cell_text)
            text="|".join(row_text)
            
            if text:
                extracted_data.append({
                    "text":text,
                    "page_number":None,
                    "location":(
                        f"Table{table_number},"
                        f"Row{row_number}"
                    ),
                    "file_type":"docx"
                })
    
    return extracted_data

def extract_document_text(file_path):
    file_path=Path(file_path)
    extension=file_path.suffix.lower()
    
    if not file_path.exists():
        raise FileNotFoundError(
        f"Document not found: {file_path}"
    )
                
    if extension==".pdf":
        return extract_pdf_text(file_path)
    
    elif extension==".docx":
        return extract_docx_text(file_path)
    
    else:
        raise ValueError(
            "Unsupported file format."
            "Only Pdf and docx files are supported."
        )
    