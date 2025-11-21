import os
import ast
import uuid
import html
import argparse
import docstring_parser
from datetime import datetime

# ReportLab imports
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether, PageBreak, Table, TableStyle
from reportlab.platypus.flowables import Flowable
from reportlab.platypus.tableofcontents import TableOfContents


# --- 1. THEME & CONFIGURATION ---
class Theme:
    PRIMARY = colors.HexColor("#2c3e50")  # Dark Slate
    ACCENT = colors.HexColor("#3498db")  # Bright Blue
    BG_HEAD = colors.HexColor("#ecf0f1")  # Light Grey (Headers)
    TEXT = colors.HexColor("#34495e")  # Dark Grey (Body)
    CODE_BG = colors.HexColor("#fcfcfc")  # Off-White (Code)
    BORDER = colors.HexColor("#e0e0e0")  # Subtle Border

    # Syntax Highlighting
    SYN_FUNC = "#6f42c1"  # Purple
    SYN_ARG = "#24292e"  # Black/Grey
    SYN_TYPE = "#22863a"  # Green
    SYN_DEFAULT = "#d73a49"  # Red
    SYN_PUNCT = "#6a737d"  # Grey


# --- 2. CUSTOM COMPONENTS ---
class HorizontalRule(Flowable):
    def __init__(self, width_pct="100%", thickness=1, color=Theme.PRIMARY, space_before=2, space_after=2):
        Flowable.__init__(self)
        self.width_pct = width_pct
        self.thickness = thickness
        self.color = color
        self.space_before = space_before
        self.space_after = space_after
        self.width = 0
        self.height = thickness + space_before + space_after

    def wrap(self, availWidth, availHeight):
        if isinstance(self.width_pct, str) and "%" in self.width_pct:
            pct = float(self.width_pct.strip("%")) / 100.0
            self.width = availWidth * pct
        elif isinstance(self.width_pct, (int, float)):
            self.width = self.width_pct
        else:
            self.width = availWidth
        return (self.width, self.height)

    def draw(self):
        self.canv.saveState()
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        y = self.height / 2
        self.canv.line(0, y, self.width, y)
        self.canv.restoreState()


class BookmarkedParagraph(Paragraph):
    def __init__(self, text, style, toc_level):
        super().__init__(text, style)
        self.toc_level = toc_level
        self.bookmark_key = str(uuid.uuid4())


class DocumentationPDF(SimpleDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, **kw)
        self.title_text = "Documentation"  # Default

    def afterFlowable(self, flowable):
        if isinstance(flowable, BookmarkedParagraph):
            text = flowable.getPlainText()
            key = flowable.bookmark_key
            level = flowable.toc_level
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=False)
            self.notify("TOCEntry", (level, text, self.page, key))

    def on_page(self, canvas, doc):
        canvas.saveState()
        # Footer
        page_num = f"Page {doc.page}"
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.grey)
        canvas.drawCentredString(A4[0] / 2, 0.5 * inch, page_num)

        # Header
        canvas.setFont("Helvetica-Bold", 10)
        canvas.setFillColor(Theme.PRIMARY)
        canvas.drawString(doc.leftMargin, A4[1] - 0.5 * inch, self.title_text)

        canvas.setStrokeColor(Theme.ACCENT)
        canvas.setLineWidth(1)
        canvas.line(doc.leftMargin, A4[1] - 0.6 * inch, A4[0] - doc.rightMargin, A4[1] - 0.6 * inch)
        canvas.restoreState()


# --- 3. PARSER LOGIC ---
class PySourceToPDF:
    def __init__(self, args):
        self.source_dir = os.path.abspath(args.source)
        self.output_file = args.output
        self.project_title = args.title
        self.author = args.author
        self.version = args.version
        self.exclude_dirs = args.exclude

        self.story = []
        self.styles = getSampleStyleSheet()
        self.setup_styles()

    def setup_styles(self):
        # Title Page Styles
        self.styles.add(
            ParagraphStyle(
                name="TitlePageMain",
                parent=self.styles["Title"],
                fontName="Helvetica-Bold",
                fontSize=32,
                leading=40,
                alignment=TA_CENTER,
                textColor=Theme.PRIMARY,
                spaceAfter=30,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="TitlePageMeta",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=14,
                leading=18,
                alignment=TA_CENTER,
                textColor=Theme.TEXT,
            )
        )

        # Content Styles
        self.styles.add(
            ParagraphStyle(
                name="ModHeader",
                parent=self.styles["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=18,
                textColor=Theme.PRIMARY,
                spaceAfter=6,
                spaceBefore=12,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ClassHeader",
                parent=self.styles["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=14,
                textColor=Theme.PRIMARY,
                spaceBefore=0,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FuncHeader",
                parent=self.styles["Heading3"],
                fontName="Helvetica-Bold",
                fontSize=11,
                textColor=colors.black,
                spaceBefore=0,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="CodeSignature",
                parent=self.styles["Code"],
                fontSize=9,
                leading=13,
                backColor=Theme.CODE_BG,
                textColor=colors.black,
                borderPadding=8,
                borderColor=Theme.BORDER,
                borderWidth=0.5,
                fontName="Courier-Bold",
                spaceAfter=8,
                leftIndent=0,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="DocBody",
                parent=self.styles["Normal"],
                fontSize=10,
                leading=14,
                textColor=Theme.TEXT,
                spaceAfter=8,
            )
        )

    def escape_text(self, text):
        return html.escape(str(text))

    def get_type_hint(self, annotation):
        if annotation is None:
            return "Any"
        try:
            return self.escape_text(ast.unparse(annotation))
        except Exception:
            return "Unknown"

    def format_signature(self, name, args_node, returns_node):
        # HTML coloring helpers
        c_func = Theme.SYN_FUNC
        c_arg = Theme.SYN_ARG
        c_type = Theme.SYN_TYPE
        c_def = Theme.SYN_DEFAULT
        c_punct = Theme.SYN_PUNCT

        punct_open = f"<font color='{c_punct}'>(</font>"
        punct_close = f"<font color='{c_punct}'>)</font>"
        punct_comma = f"<font color='{c_punct}'>,</font> "
        punct_colon = f"<font color='{c_punct}'>:</font>"
        punct_equal = f" <font color='{c_punct}'>=</font> "
        punct_arrow = f" <font color='{c_punct}'>-&gt;</font> "

        formatted_args = []
        defaults = [None] * (len(args_node.args) - len(args_node.defaults)) + args_node.defaults

        for arg, default in zip(args_node.args, defaults):
            part = f"<font color='{c_arg}'>{arg.arg}</font>"
            if arg.annotation:
                part += f"{punct_colon} <font color='{c_type}'>{self.get_type_hint(arg.annotation)}</font>"
            if default:
                part += f"{punct_equal}<font color='{c_def}'>{self.escape_text(ast.unparse(default))}</font>"
            formatted_args.append(part)

        if args_node.vararg:
            part = f"<font color='{c_punct}'>*</font><font color='{c_arg}'>{args_node.vararg.arg}</font>"
            if args_node.vararg.annotation:
                part += f"{punct_colon} <font color='{c_type}'>{self.get_type_hint(args_node.vararg.annotation)}</font>"
            formatted_args.append(part)

        if args_node.kwarg:
            part = f"<font color='{c_punct}'>**</font><font color='{c_arg}'>{args_node.kwarg.arg}</font>"
            if args_node.kwarg.annotation:
                part += f"{punct_colon} <font color='{c_type}'>{self.get_type_hint(args_node.kwarg.annotation)}</font>"
            formatted_args.append(part)

        args_str = punct_comma.join(formatted_args)
        ret_str = ""
        if returns_node:
            ret_str = f"{punct_arrow}<font color='{c_type}'>{self.get_type_hint(returns_node)}</font>"

        return f"<font color='{c_func}'>{name}</font>{punct_open}{args_str}{punct_close}{ret_str}"

    def create_param_table(self, params):
        if not params:
            return None
        data = [
            [
                Paragraph("<b>Name</b>", self.styles["Normal"]),
                Paragraph("<b>Type</b>", self.styles["Normal"]),
                Paragraph("<b>Description</b>", self.styles["Normal"]),
            ]
        ]
        for p in params:
            p_desc = html.escape(p.description) if p.description else ""
            p_name = Paragraph(f"<b><font color='{Theme.SYN_ARG}'>{p.arg_name}</font></b>", self.styles["Normal"])
            p_type = Paragraph(
                f"<i><font color='{Theme.SYN_TYPE}'>{p.type_name}</font></i>" if p.type_name else "-",
                self.styles["Normal"],
            )
            p_desc_p = Paragraph(p_desc, self.styles["Normal"])
            data.append([p_name, p_type, p_desc_p])

        t = Table(data, colWidths=[1.5 * inch, 1.5 * inch, 4.0 * inch])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), Theme.BG_HEAD),
                    ("TEXTCOLOR", (0, 0), (-1, 0), Theme.PRIMARY),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.5, Theme.BORDER),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return t

    def get_docstring_elements(self, doc_raw):
        elements = []
        if not doc_raw:
            return elements
        try:
            parsed = docstring_parser.parse(doc_raw)
        except Exception:
            elements.append(Paragraph(self.escape_text(doc_raw), self.styles["DocBody"]))
            return elements

        if parsed.short_description:
            elements.append(Paragraph(f"<b>{self.escape_text(parsed.short_description)}</b>", self.styles["DocBody"]))
        if parsed.long_description:
            desc = self.escape_text(parsed.long_description).replace("\n", "<br/>")
            elements.append(Paragraph(desc, self.styles["DocBody"]))

        if parsed.params:
            elements.append(Spacer(1, 5))
            elements.append(Paragraph("Parameters:", self.styles["FuncHeader"]))
            tbl = self.create_param_table(parsed.params)
            if tbl:
                elements.append(tbl)
            elements.append(Spacer(1, 8))

        if parsed.returns:
            elements.append(
                Paragraph(
                    f"<b>Returns (<font color='{Theme.SYN_TYPE}'>{parsed.returns.type_name or 'Any'}</font>):</b>",
                    self.styles["Normal"],
                )
            )
            if parsed.returns.description:
                elements.append(Paragraph(self.escape_text(parsed.returns.description), self.styles["DocBody"]))
            elements.append(Spacer(1, 5))
        return elements

    def process_node(self, node, filename):
        for child in node.body:
            if isinstance(child, ast.ClassDef):
                class_block = []
                class_block.append(BookmarkedParagraph(f"Class: {child.name}", self.styles["ClassHeader"], toc_level=1))
                doc = ast.get_docstring(child)
                if doc:
                    class_block.extend(self.get_docstring_elements(doc))
                self.story.append(KeepTogether(class_block))
                self.story.append(Spacer(1, 6))
                self.process_node(child, filename)

            elif isinstance(child, ast.FunctionDef):
                is_method = isinstance(node, ast.ClassDef)
                prefix = "Method" if is_method else "Function"
                level = 2 if is_method else 1
                style = "FuncHeader" if is_method else "ClassHeader"

                func_block = []
                func_block.append(BookmarkedParagraph(f"{prefix}: {child.name}", self.styles[style], toc_level=level))

                sig_html = self.format_signature(child.name, child.args, child.returns)
                func_block.append(Paragraph(sig_html, self.styles["CodeSignature"]))

                doc = ast.get_docstring(child)
                if doc:
                    func_block.extend(self.get_docstring_elements(doc))

                func_block.append(Spacer(1, 12))
                self.story.append(KeepTogether(func_block))

    def create_title_page(self):
        # 1. Vertical Space to center content
        self.story.append(Spacer(1, 2.5 * inch))

        # 2. Main Title
        self.story.append(Paragraph(self.project_title, self.styles["TitlePageMain"]))

        # 3. Graphic Separator
        self.story.append(HorizontalRule(width_pct="50%", thickness=2, color=Theme.ACCENT))
        self.story.append(Spacer(1, 0.5 * inch))

        # 4. Meta Data Table
        meta_data = []

        # Always show date
        date_str = datetime.now().strftime("%B %d, %Y")
        meta_data.append(["Generated Date:", date_str])

        # Optional fields
        if self.version:
            meta_data.append(["Version:", self.version])
        if self.author:
            meta_data.append(["Author:", self.author])

        # Create a simple centered table for metadata
        if meta_data:
            t_data = [
                [
                    Paragraph(f"<b>{row[0]}</b>", self.styles["TitlePageMeta"]),
                    Paragraph(row[1], self.styles["TitlePageMeta"]),
                ]
                for row in meta_data
            ]

            t = Table(t_data, colWidths=[2.5 * inch, 3 * inch])
            t.setStyle(
                TableStyle(
                    [
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("TEXTCOLOR", (0, 0), (-1, -1), Theme.TEXT),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ]
                )
            )
            self.story.append(t)

        self.story.append(PageBreak())

    def scan_directory(self):
        self.create_title_page()

        # TOC
        self.story.append(Paragraph("<b>Table of Contents</b>", self.styles["ModHeader"]))
        self.story.append(Spacer(1, 10))
        toc = TableOfContents()
        toc.levelStyles = [
            ParagraphStyle(
                name="TOC1", fontSize=12, leading=14, spaceBefore=5, fontName="Helvetica-Bold", textColor=Theme.PRIMARY
            ),
            ParagraphStyle(name="TOC2", fontSize=10, leading=12, leftIndent=15, textColor=Theme.TEXT),
            ParagraphStyle(name="TOC3", fontSize=9, leading=11, leftIndent=30, textColor=colors.grey),
        ]
        self.story.append(toc)
        self.story.append(PageBreak())

        for root, dirs, files in os.walk(self.source_dir):
            # Exclusion Logic
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]

            for file in files:
                if file.endswith(".py"):
                    filepath = os.path.join(root, file)
                    relpath = os.path.relpath(filepath, self.source_dir)

                    self.story.append(PageBreak())
                    self.story.append(BookmarkedParagraph(f"Module: {relpath}", self.styles["ModHeader"], toc_level=0))
                    self.story.append(HorizontalRule(width_pct="100%", color=Theme.ACCENT, thickness=2))
                    self.story.append(Spacer(1, 10))

                    try:
                        with open(filepath, "r", encoding="utf-8") as f:
                            tree = ast.parse(f.read())

                        doc = ast.get_docstring(tree)
                        if doc:
                            mod_desc = [Paragraph("Module Description:", self.styles["FuncHeader"])]
                            mod_desc.extend(self.get_docstring_elements(doc))
                            mod_desc.append(Spacer(1, 15))
                            self.story.append(KeepTogether(mod_desc))

                        self.process_node(tree, relpath)
                    except Exception as e:
                        self.story.append(Paragraph(f"Error parsing {relpath}: {e}", self.styles["Code"]))

    def generate(self):
        print(f"Scanning {self.source_dir}...")
        self.scan_directory()

        doc = DocumentationPDF(
            self.output_file,
            pagesize=A4,
            rightMargin=inch / 2,
            leftMargin=inch / 2,
            topMargin=1.0 * inch,
            bottomMargin=0.8 * inch,
        )
        doc.title_text = self.project_title  # Set title for header

        print(f"Generating '{self.output_file}'...")
        try:
            doc.multiBuild(self.story, onFirstPage=doc.on_page, onLaterPages=doc.on_page)
            print(f"Success! PDF generated at: {os.path.abspath(self.output_file)}")
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate PDF documentation from Python source code.")

    # Positional argument for source directory
    parser.add_argument("source", nargs="?", default=".", help="Source code directory (default: current)")

    # Options
    parser.add_argument("-o", "--output", default="Project_Documentation.pdf", help="Output PDF filename")
    parser.add_argument("-t", "--title", default="Source Code Documentation", help="Project title for the cover page")
    parser.add_argument("-a", "--author", help="Author name to display on the cover page")
    parser.add_argument("-v", "--version", help="Project version string (e.g., 1.0.0)")
    parser.add_argument(
        "-x",
        "--exclude",
        nargs="+",
        default=["venv", ".git", "__pycache__", "build", "dist", "migrations"],
        help="List of directory names to exclude",
    )

    args = parser.parse_args()

    pdf_gen = PySourceToPDF(args)
    pdf_gen.generate()
