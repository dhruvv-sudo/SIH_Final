import os
import logging
from typing import Protocol, List, Dict, Any
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class CanonicalDocument(BaseModel):
    document_id: str
    text: str
    pages: Dict[int, str] = {}
    sections: List[Dict[str, Any]] = []
    tables: List[Dict[str, Any]] = []
    metadata: Dict[str, Any] = {}

class DocumentParser(Protocol):
    def parse(self, file_path: str, document_id: str) -> CanonicalDocument:
        ...

class ExistingTextParser:
    """Fallback parser using PyPDF2 / docx / plain text, keeping legacy behavior."""
    def parse(self, file_path: str, document_id: str) -> CanonicalDocument:
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        text = ""
        
        if ext == '.pdf':
            text = self._extract_text_from_pdf(file_path)
        elif ext in ['.txt', '.md']:
            text = self._extract_text_from_txt(file_path)
        elif ext == '.docx':
            text = self._extract_text_from_docx(file_path)
        else:
            logger.warning(f"Unsupported extension {ext} for ExistingTextParser, returning empty.")
            text = ""
            
        return CanonicalDocument(
            document_id=document_id,
            text=text,
            metadata={"source": os.path.basename(file_path), "parser": "ExistingTextParser"}
        )

    def _extract_text_from_pdf(self, file_path: str) -> str:
        try:
            import fitz
            text = ""
            with fitz.open(file_path) as doc:
                for page in doc:
                    text += page.get_text("text") + "\n\n"
            return text
        except Exception:
            pass
            
        try:
            import PyPDF2
            text = ""
            with open(file_path, "rb") as f:
                pdf_reader = PyPDF2.PdfReader(f)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n\n"
            return text
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
            return ""

    def _extract_text_from_txt(self, file_path: str) -> str:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading TXT {file_path}: {e}")
            return ""

    def _extract_text_from_docx(self, file_path: str) -> str:
        try:
            import docx
            doc = docx.Document(file_path)
            return "\n\n".join([paragraph.text for paragraph in doc.paragraphs if paragraph.text])
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {e}")
            return ""

class DoclingParser:
    """Parser utilizing IBM Docling for advanced document parsing (OCR, tables, layout)."""
    def parse(self, file_path: str, document_id: str) -> CanonicalDocument:
        try:
            from docling.document_converter import DocumentConverter
            from docling.datamodel.base_models import InputFormat
        except ImportError:
            logger.warning("Docling not installed, falling back to ExistingTextParser")
            return ExistingTextParser().parse(file_path, document_id)

        try:
            converter = DocumentConverter()
            result = converter.convert(file_path)
            doc = result.document
            
            # Export to markdown as the primary text representation
            text = doc.export_to_markdown()
            
            tables = []
            if hasattr(doc, "tables"):
                for t in doc.tables:
                    try:
                        tables.append({
                            "html": t.export_to_html(),
                            "markdown": t.export_to_markdown()
                        })
                    except Exception as e:
                        logger.warning(f"Failed to export table: {e}")

            # Basic sections parsing could be derived from the doc items if needed,
            # but markdown export usually retains headers cleanly for the chunker.

            return CanonicalDocument(
                document_id=document_id,
                text=text,
                tables=tables,
                metadata={"source": os.path.basename(file_path), "parser": "DoclingParser"}
            )
        except Exception as e:
            logger.error(f"DoclingParser failed for {file_path}: {e}")
            # Fallback to existing
            return ExistingTextParser().parse(file_path, document_id)
