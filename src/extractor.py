import os
import zipfile
from lxml import etree


class DocxExtractor:
    """
    Extractor for .docx files that handles tracked changes, comments, and paragraph styles.
    """
    NAMESPACES = {
        'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    }

    def __init__(self, file_path):
        self.file_path = file_path
        self.comments = {}
        self.content = []

    def extract(self):
        """
        Extracts content from the .docx file, including comments, tracked changes,
        and paragraph style information.
        """
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"File not found: {self.file_path}")

        with zipfile.ZipFile(self.file_path, 'r') as docx:
            if 'word/comments.xml' in docx.namelist():
                self._parse_comments(docx.read('word/comments.xml'))
            self._parse_document(docx.read('word/document.xml'))

        return {'comments': self.comments, 'content': self.content}

    # ------------------------------------------------------------------ #
    #  Comments                                                            #
    # ------------------------------------------------------------------ #

    def _parse_comments(self, xml_content):
        tree = etree.fromstring(xml_content)
        W = self.NAMESPACES['w']
        for comment in tree.xpath('//w:comment', namespaces=self.NAMESPACES):
            cid = comment.get(f'{{{W}}}id')
            text_nodes = comment.xpath('.//w:t', namespaces=self.NAMESPACES)
            text = ''.join(n.text for n in text_nodes if n.text)
            self.comments[cid] = {
                'author': comment.get(f'{{{W}}}author'),
                'text': text,
            }

    # ------------------------------------------------------------------ #
    #  Document body                                                       #
    # ------------------------------------------------------------------ #

    def _parse_document(self, xml_content):
        tree = etree.fromstring(xml_content)
        body = tree.xpath('//w:body', namespaces=self.NAMESPACES)[0]
        for element in body.iterchildren():
            if element.tag == f'{{{self.NAMESPACES["w"]}}}p':
                self._parse_paragraph(element)

    def _parse_paragraph(self, p_element):
        W = self.NAMESPACES['w']

        # --- Paragraph style (Heading1, Normal, Abstract, etc.) ---
        style_vals = p_element.xpath('w:pPr/w:pStyle/@w:val', namespaces=self.NAMESPACES)
        style = style_vals[0] if style_vals else 'Normal'

        raw_segments = []

        def _walk(element, inside_change=None):
            for child in element:
                tag = child.tag.replace(f'{{{W}}}', '')
                if tag == 'ins':
                    text = ''.join(
                        t.text for t in child.xpath('.//w:t', namespaces=self.NAMESPACES) if t.text
                    )
                    if text:
                        raw_segments.append({
                            'type': 'insertion',
                            'text': text,
                            'author': child.get(f'{{{W}}}author'),
                        })
                elif tag == 'del':
                    text = ''.join(
                        t.text for t in child.xpath('.//w:delText', namespaces=self.NAMESPACES) if t.text
                    )
                    if not text:
                        text = ''.join(
                            t.text for t in child.xpath('.//w:t', namespaces=self.NAMESPACES) if t.text
                        )
                    if text:
                        raw_segments.append({
                            'type': 'deletion',
                            'text': text,
                            'author': child.get(f'{{{W}}}author'),
                        })
                elif tag == 'r' and inside_change is None:
                    text = ''.join(
                        t.text for t in child.xpath('w:t', namespaces=self.NAMESPACES) if t.text
                    )
                    if text:
                        raw_segments.append({'type': 'text', 'text': text})
                    # w:commentReference lives inside w:r — check it here
                    for cr in child.xpath('w:commentReference', namespaces=self.NAMESPACES):
                        cid = cr.get(f'{{{W}}}id')
                        if cid is not None:
                            raw_segments.append({'type': 'comment_ref', 'id': cid})
                elif tag == 'commentReference':
                    cid = child.get(f'{{{W}}}id')
                    if cid is not None:
                        raw_segments.append({'type': 'comment_ref', 'id': cid})
                elif tag not in ('ins', 'del', 'r'):
                    _walk(child, inside_change)

        _walk(p_element)

        # Merge consecutive plain-text segments to reduce token count
        merged = []
        for seg in raw_segments:
            if seg['type'] == 'text' and merged and merged[-1]['type'] == 'text':
                merged[-1]['text'] += seg['text']
            else:
                merged.append(seg)

        if merged:
            self.content.append({'type': 'paragraph', 'segments': merged, 'style': style})


if __name__ == '__main__':
    import sys, pprint
    if len(sys.argv) > 1:
        e = DocxExtractor(sys.argv[1])
        data = e.extract()
        print(f"Comments: {len(data['comments'])}")
        print(f"Paragraphs: {len(data['content'])}")
        styles = set(p.get('style', 'Normal') for p in data['content'])
        print(f"Styles found: {styles}")
