import os
import subprocess
import jinja2
from datetime import datetime
import tempfile
import shutil

class PDFService:
    def __init__(self, template_dir: str = "src/features/cv/templates"):
        self.template_dir = template_dir
        
        # customized jinja2 environment for LaTeX
        self.jinja_env = jinja2.Environment(
            block_start_string='\BLOCK{',
            block_end_string='}',
            variable_start_string='\VAR{',
            variable_end_string='}',
            comment_start_string='\#{',
            comment_end_string='}',
            line_statement_prefix='%%',
            line_comment_prefix='%#',
            trim_blocks=True,
            autoescape=False,
            loader=jinja2.FileSystemLoader(os.path.abspath(template_dir))
        )

    def escape_latex(self, text: str) -> str:
        """Sanitize text to prevent LaTeX injection and syntax errors."""
        if not isinstance(text, str):
            return str(text)
        
        # Use placeholders for chars that produce commands containing {}
        # to prevent double-escaping when we later escape { and }
        text = text.replace('\\', '\x00BACKSLASH\x00')
        text = text.replace('~', '\x00TILDE\x00')
        text = text.replace('^', '\x00CARET\x00')
        
        # Escape remaining special chars
        text = text.replace('&', r'\&')
        text = text.replace('%', r'\%')
        text = text.replace('$', r'\$')
        text = text.replace('#', r'\#')
        text = text.replace('_', r'\_')
        text = text.replace('{', r'\{')
        text = text.replace('}', r'\}')
        
        # Replace placeholders with final LaTeX commands
        text = text.replace('\x00BACKSLASH\x00', r'\textbackslash{}')
        text = text.replace('\x00TILDE\x00', r'\textasciitilde{}')
        text = text.replace('\x00CARET\x00', r'\textasciicircum{}')
        
        return text

    def sanitize_data(self, data: dict) -> dict:
        """Recursively sanitize all string values in the data dictionary."""
        clean_data = {}
        for key, value in data.items():
            if isinstance(value, str):
                clean_data[key] = self.escape_latex(value)
            elif isinstance(value, dict):
                clean_data[key] = self.sanitize_data(value)
            elif isinstance(value, list):
                clean_data[key] = [self.sanitize_data(i) if isinstance(i, dict) else (self.escape_latex(i) if isinstance(i, str) else i) for i in value]
            else:
                clean_data[key] = value
        return clean_data

    def generate_pdf(self, cv_data: dict, output_filename: str = "resume.pdf") -> str:
        """
        Render the LaTeX template and compile it to PDF.
        Returns the path to the generated PDF.
        """
        # 1. Sanitize Input
        safe_data = self.sanitize_data(cv_data)
        
        # 2. Render Template
        template = self.jinja_env.get_template('jakes_resume.tex.j2')
        rendered_tex = template.render(**safe_data)
        
        # 3. Compile
        with tempfile.TemporaryDirectory() as temp_dir:
            tex_path = os.path.join(temp_dir, "resume.tex")
            
            with open(tex_path, "w", encoding="utf-8") as f:
                f.write(rendered_tex)
            
            # Run pdflatex twice for cross-references
            for _ in range(2):
                result = subprocess.run(
                    ["pdflatex", "-interaction=nonstopmode", "resume.tex"],
                    cwd=temp_dir,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=True
                )
            
            pdf_path = os.path.join(temp_dir, "resume.pdf")
            final_path = os.path.join(tempfile.gettempdir(), f"{datetime.now().timestamp()}_{output_filename}")
            shutil.copy(pdf_path, final_path)
            
            return final_path
    
    def generate_pdf_bytes(self, cv_data: dict) -> bytes:
        """
        Render the LaTeX template and compile it to PDF.
        Returns the PDF as bytes for API response.
        """
        # 1. Sanitize Input
        safe_data = self.sanitize_data(cv_data)
        
        # 2. Render Template
        template = self.jinja_env.get_template('jakes_resume.tex.j2')
        rendered_tex = template.render(**safe_data)
        
        # 3. Compile
        with tempfile.TemporaryDirectory() as temp_dir:
            tex_path = os.path.join(temp_dir, "resume.tex")
            
            with open(tex_path, "w", encoding="utf-8") as f:
                f.write(rendered_tex)
            
            # Run pdflatex twice for cross-references
            for _ in range(2):
                result = subprocess.run(
                    ["pdflatex", "-interaction=nonstopmode", "resume.tex"],
                    cwd=temp_dir,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=True
                )
            
            pdf_path = os.path.join(temp_dir, "resume.pdf")
            
            # Read PDF as bytes
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()
            
            return pdf_bytes

pdf_service = PDFService()
