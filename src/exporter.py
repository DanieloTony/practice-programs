"""
Report Exporter Utility.
Exports generated report to Markdown, HTML, and DOCX/PDF formats.
"""

from pathlib import Path
from typing import Optional
import logging
from src.report_generator import GeneratedReport

logger = logging.getLogger(__name__)


class ReportExporter:
    """Handles exporting GeneratedReport to disk in multiple formats."""

    def __init__(self, report: GeneratedReport):
        self.report = report

    def export_markdown(self, output_path: str = "output/report_output.md") -> str:
        """Exports report as Markdown document."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        content = self.report.to_markdown()
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        logger.info(f"Exported Markdown report to {path}")
        return str(path)

    def export_html(self, output_path: str = "output/report_output.html") -> str:
        """Exports report as styled HTML document."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        import markdown
        md_text = self.report.to_markdown()
        html_content = markdown.markdown(md_text, extensions=["tables", "fenced_code"])

        full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{self.report.report_title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            line-height: 1.6;
            color: #24292e;
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
            background-color: #f6f8fa;
        }}
        .report-card {{
            background: #ffffff;
            border: 1px solid #e1e4e8;
            border-radius: 6px;
            padding: 32px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        }}
        h1 {{
            border-bottom: 2px solid #0366d6;
            padding-bottom: 8px;
            color: #0366d6;
        }}
        h2 {{
            border-bottom: 1px solid #eaecef;
            padding-bottom: 6px;
            margin-top: 28px;
            color: #1b1f23;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 16px 0;
        }}
        th, td {{
            border: 1px solid #dfe2e5;
            padding: 8px 12px;
            text-align: left;
        }}
        th {{
            background-color: #f1f8ff;
            font-weight: 600;
        }}
        tr:nth-child(even) {{
            background-color: #f6f8fa;
        }}
    </style>
</head>
<body>
    <div class="report-card">
        {html_content}
    </div>
</body>
</html>
"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(full_html)

        logger.info(f"Exported HTML report to {path}")
        return str(path)

    def export_docx(self, output_path: str = "output/report_output.docx") -> Optional[str]:
        """Exports report as Word (.docx) document if python-docx is installed."""
        try:
            import docx
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)

            doc = docx.Document()
            doc.add_heading(self.report.report_title, level=0)
            doc.add_paragraph(f"Report Type: {self.report.report_type_id.upper()} | Overall Grounding Score: {self.report.overall_grounding_score * 100:.1f}%")

            for sec in self.report.sections:
                doc.add_heading(sec.title, level=1)
                for paragraph in sec.content.split("\n\n"):
                    if paragraph.strip():
                        doc.add_paragraph(paragraph.strip())

            doc.save(path)
            logger.info(f"Exported DOCX report to {path}")
            return str(path)
        except ImportError:
            logger.warning("python-docx not installed. Skipping DOCX export.")
            return None
