import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _set_para_shading(paragraph, hex_fill: str):
    """Apply a background fill color to a paragraph via OOXML shading."""
    pPr = paragraph._p.get_or_add_pPr()
    # Remove existing shd elements
    for shd in pPr.findall(qn('w:shd')):
        pPr.remove(shd)
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_fill)
    pPr.append(shd)


def _add_label(doc: Document, text: str, hex_color: str):
    """Add a bold label paragraph with a colored background."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    _set_para_shading(p, hex_color)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    return p


def _add_body(doc: Document, text: str, hex_color: str, indent: bool = True):
    """Add a body paragraph with background fill."""
    p = doc.add_paragraph(text)
    _set_para_shading(p, hex_color)
    if indent:
        p.paragraph_format.left_indent = Pt(12)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    return p


class ArtifactGenerator:
    """Generates the three output documents."""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(self, processed_data: dict):
        self._generate_suggested_changes(processed_data.get('suggested_changes', []))
        self._generate_responses_to_reviewers(processed_data.get('responses_to_reviewers', []))
        self._generate_editorial_notes(processed_data.get('editorial_notes', []))

    # ------------------------------------------------------------------ #
    #  Suggested Changes document                                          #
    # ------------------------------------------------------------------ #

    def _generate_suggested_changes(self, changes: list):
        doc = Document()

        # Title
        doc.add_heading('Suggested Changes to Manuscript', 0)

        if not changes:
            doc.add_paragraph(
                'No specific textual changes were identified. '
                'The manuscript language appears suitable for submission.'
            )
            doc.save(os.path.join(self.output_dir, 'Suggested_Changes.docx'))
            return

        # Instructions
        intro = doc.add_paragraph()
        intro.add_run('How to use this document: ').bold = True
        intro.add_run(
            f'This document contains {len(changes)} targeted paragraph-level suggestion(s). '
            'For each change, locate the ORIGINAL text in your manuscript and replace it '
            'with the REVISED version. Each entry includes the manuscript section, '
            'the reason for the change, and a direct before/after comparison.'
        )
        doc.add_paragraph()  # spacer

        for i, change in enumerate(changes, 1):
            location = str(change.get('location', 'Unspecified section')).strip()
            original = str(change.get('original', '')).strip()
            revised = str(change.get('revised', '')).strip()
            reason = str(change.get('reason', '')).strip()

            # ---- Change heading ----
            heading = doc.add_heading(f'Change {i}  ·  {location}', level=2)

            # ---- Reason ----
            reason_p = doc.add_paragraph()
            reason_p.add_run('Reason: ').bold = True
            reason_p.add_run(reason)
            reason_p.paragraph_format.space_after = Pt(8)

            # ---- Original block (light red) ----
            _add_label(doc, '  ORIGINAL PARAGRAPH  ', 'FFD6D6')
            _add_body(doc, original, 'FFF0F0')

            # ---- Arrow ----
            arrow_p = doc.add_paragraph('▼  Replace with:')
            arrow_p.paragraph_format.space_before = Pt(4)
            arrow_p.paragraph_format.space_after = Pt(4)
            for run in arrow_p.runs:
                run.bold = True
                run.font.color.rgb = RGBColor(0x33, 0x66, 0x33)

            # ---- Revised block (light green) ----
            _add_label(doc, '  REVISED PARAGRAPH  ', 'C6EFCE')
            _add_body(doc, revised, 'EBFAEB')

            # ---- Separator ----
            sep = doc.add_paragraph('─' * 90)
            sep.paragraph_format.space_before = Pt(10)
            sep.paragraph_format.space_after = Pt(10)
            for run in sep.runs:
                run.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)

        doc.save(os.path.join(self.output_dir, 'Suggested_Changes.docx'))

    # ------------------------------------------------------------------ #
    #  Response to Reviewers                                               #
    # ------------------------------------------------------------------ #

    def _generate_responses_to_reviewers(self, responses: list):
        doc = Document()
        doc.add_heading('Response to Reviewers', 0)

        if not responses:
            doc.add_paragraph('No reviewer comments were found in the document.')
            doc.save(os.path.join(self.output_dir, 'Response_to_Reviewers.docx'))
            return

        table = doc.add_table(rows=1, cols=3)
        table.style = 'Table Grid'
        hdr = table.rows[0].cells
        for cell, label in zip(hdr, ['Reviewer Comment', 'Author Response', 'Action Taken']):
            cell.text = label
            for para in cell.paragraphs:
                for run in para.runs:
                    run.bold = True

        for res in responses:
            row = table.add_row().cells
            # comment_id is internal — display the comment text, not the ID
            row[0].text = str(res.get('comment', ''))
            row[1].text = str(res.get('response', ''))
            row[2].text = str(res.get('action', ''))

        doc.save(os.path.join(self.output_dir, 'Response_to_Reviewers.docx'))

    # ------------------------------------------------------------------ #
    #  Editorial Notes                                                     #
    # ------------------------------------------------------------------ #

    def _generate_editorial_notes(self, notes: list):
        doc = Document()
        doc.add_heading('Editorial Notes', 0)

        if not notes:
            doc.add_paragraph('No specific editorial notes.')
        else:
            for note in notes:
                doc.add_paragraph(str(note), style='List Bullet')

        doc.save(os.path.join(self.output_dir, 'Editorial_Notes.docx'))
