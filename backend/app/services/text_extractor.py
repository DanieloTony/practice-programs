import pdfplumber
import docx
from typing import Optional

class TextExtractor:
    @staticmethod
    def extract_text(file_path: str, source_type: str) -> Optional[str]:
        if source_type == 'pdf':
            return TextExtractor._extract_from_pdf(file_path)
        elif source_type in ['docx', 'doc']:
            return TextExtractor._extract_from_docx(file_path)
        elif source_type == 'txt':
            return TextExtractor._extract_from_txt(file_path)
        return None

    @staticmethod
    def _extract_from_pdf(file_path: str) -> str:
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        return text

    @staticmethod
    def _extract_from_docx(file_path: str) -> str:
        doc = docx.Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text

    @staticmethod
    def _extract_from_txt(file_path: str) -> str:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
