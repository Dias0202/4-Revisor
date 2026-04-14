from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import datetime

def add_comment(paragraph, comment_text, author="Reviewer 1"):
    """
    Adds a comment to a paragraph in a .docx file.
    Note: This is a simplified version of adding comments.
    """
    comments_part = paragraph.part.package.get_or_add_parts_relationship('http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments')
    # Actually, it's easier to use a pre-existing template if we want complex things.
    # But let's try to do it via python-docx if possible, or just add a simple comment reference.
    
    # For testing our extractor, we need the XML to be correct.
    # Our extractor looks for w:commentReference in the document.xml
    
    run = paragraph.add_run()
    comment_id = "1"
    
    comment_ref = OxmlElement('w:commentReference')
    comment_ref.set(qn('w:id'), comment_id)
    run._r.append(comment_ref)
    
    # We also need to add the comment text to the comments.xml part...
    # This is getting complex for a quick script. 
    # Let's just create a very basic document and see if our extractor handles it.
    pass

def create_sample_manuscript(filename):
    doc = Document()
    doc.add_heading('Title: Effects of AI on Scientific Writing', 0)
    
    p1 = doc.add_paragraph('Artificial Intelligence (AI) is transforming how we write papers.')
    # Simulating a comment via raw XML if needed, but let's just add text for now.
    
    p2 = doc.add_paragraph('Methods: We used a large language model to rewrite 100 abstracts.')
    
    p3 = doc.add_paragraph('Results: The results show that AI is very fast but sometimes it hallucinates.')
    
    doc.save(filename)
    print(f"Created sample manuscript: {filename}")

if __name__ == "__main__":
    create_sample_manuscript("sample_manuscript.docx")
