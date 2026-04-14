import json
import re
from typing import List, Dict, Any
from abc import ABC, abstractmethod

try:
    import ollama
except ImportError:
    ollama = None

# Max chars per chunk sent to the LLM (~2500 tokens input, leaves room for JSON output)
CHUNK_SIZE = 8000


class LLMInterface(ABC):
    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> Dict:
        pass


class OllamaProvider(LLMInterface):
    def __init__(self, model_name: str = 'llama3', num_ctx: int = 8192):
        self.model_name = model_name
        self.num_ctx = num_ctx

    def generate_json(self, system_prompt: str, user_prompt: str) -> Dict:
        if not ollama:
            raise ImportError('Ollama library not installed. Run: pip install ollama')
        response = ollama.chat(
            model=self.model_name,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
            format='json',
            options={'num_ctx': self.num_ctx},
        )
        return self._parse_json(response['message']['content'])

    @staticmethod
    def _parse_json(raw: str) -> Dict:
        raw = raw.strip()
        fenced = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw)
        if fenced:
            raw = fenced.group(1).strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r'\{[\s\S]*\}', raw)
            if match:
                return json.loads(match.group(0))
            raise


class ScientificAgent:
    """
    Processes academic manuscripts with three focused LLM calls:
      1. Reviewer responses   — small, comment-only input
      2. Editorial notes      — structural analysis of excerpt
      3. Suggested changes    — paragraph-level targeted edits (chunked)
    """

    def __init__(self, provider: LLMInterface):
        self.provider = provider

    def process_manuscript(self, document_data: Dict) -> Dict:
        comments_map = document_data.get('comments', {})
        full_text = self._build_full_text(document_data)

        print('[*] Step 1/3: Generating reviewer responses...')
        responses = self._call_reviewer_responses(comments_map, full_text)

        print('[*] Step 2/3: Generating editorial notes...')
        notes = self._call_editorial_notes(full_text)

        print('[*] Step 3/3: Identifying targeted paragraph changes (chunked)...')
        changes = self._call_suggested_changes(document_data)

        return {
            'suggested_changes': changes,
            'responses_to_reviewers': responses,
            'editorial_notes': notes,
        }

    # ------------------------------------------------------------------ #
    #  Text builders                                                       #
    # ------------------------------------------------------------------ #

    def _build_full_text(self, document_data: Dict) -> str:
        """Plain text with section markers derived from heading styles."""
        comments_map = document_data.get('comments', {})
        paragraphs = []
        for p in document_data.get('content', []):
            text = self._render_paragraph(p, comments_map)
            if not text:
                continue
            style = p.get('style', 'Normal')
            if self._is_heading(style):
                paragraphs.append(f'\n## {text}\n')
            else:
                paragraphs.append(text)
        return '\n\n'.join(paragraphs)

    def _render_paragraph(self, p: Dict, comments_map: Dict) -> str:
        parts = []
        for s in p.get('segments', []):
            if s['type'] == 'text':
                parts.append(s['text'])
            elif s['type'] == 'insertion':
                parts.append(f"[INSERTED: {s['text']}]")
            elif s['type'] == 'deletion':
                parts.append(f"[DELETED: {s['text']}]")
            elif s['type'] == 'comment_ref':
                cid = s['id']
                c = comments_map.get(cid, {'text': 'Unknown'})
                parts.append(f" [REVIEWER COMMENT: {c.get('text', '')}]")
        return ''.join(parts).strip()

    @staticmethod
    def _is_heading(style: str) -> bool:
        s = (style or '').lower()
        return 'heading' in s or s in ('title', 'subtitle')

    @staticmethod
    def _split_into_chunks(text: str, chunk_size: int) -> List[str]:
        paragraphs = text.split('\n\n')
        chunks, current, current_len = [], [], 0
        for para in paragraphs:
            if current_len + len(para) > chunk_size and current:
                chunks.append('\n\n'.join(current))
                current, current_len = [para], len(para)
            else:
                current.append(para)
                current_len += len(para)
        if current:
            chunks.append('\n\n'.join(current))
        return chunks

    # ------------------------------------------------------------------ #
    #  Call 1: Reviewer responses                                          #
    # ------------------------------------------------------------------ #

    def _call_reviewer_responses(self, comments_map: Dict, full_text: str) -> List[Dict]:
        if not comments_map:
            return []

        comment_lines = [
            f"Comment {cid} (by {info.get('author', 'Reviewer')}): {info.get('text', '')}"
            for cid, info in comments_map.items()
        ]
        comments_block = '\n'.join(comment_lines)

        system_prompt = (
            'You are an academic author writing formal responses to peer-review comments. '
            'For each reviewer comment, write a polite, specific author reply and state '
            'what change was made (or why the comment cannot be addressed).\n\n'
            'Return JSON with key "responses_to_reviewers": a list of objects, each with:\n'
            '  - "comment": the reviewer comment (copy verbatim)\n'
            '  - "response": 2-3 sentence author reply (MUST NOT be empty)\n'
            '  - "action": one sentence describing the manuscript change\n\n'
            'Example:\n'
            '{"responses_to_reviewers": [{'
            '"comment": "Add more detail on methods.", '
            '"response": "We thank the reviewer for this observation. We have added a detailed '
            'description of the maceration protocol in the Methods section, citing the original '
            'procedure (Sacchetto et al., 2021).", '
            '"action": "Added maceration protocol description and reference to Methods."}]}'
        )
        user_prompt = (
            f'Manuscript context (first 3000 chars):\n{full_text[:3000]}\n\n'
            f'Reviewer comments to respond to:\n{comments_block}'
        )

        try:
            result = self.provider.generate_json(system_prompt, user_prompt)
            return result.get('responses_to_reviewers', [])
        except Exception as e:
            return [{'comment': 'Processing error', 'response': str(e), 'action': 'Manual review required'}]

    # ------------------------------------------------------------------ #
    #  Call 2: Editorial notes                                             #
    # ------------------------------------------------------------------ #

    def _call_editorial_notes(self, full_text: str) -> List[str]:
        excerpt = full_text[:3500] + '\n\n[...]\n\n' + full_text[-1500:]

        system_prompt = (
            'You are a scientific journal editor evaluating an academic manuscript. '
            'Analyze the provided excerpt and identify structural or content issues '
            'that require author attention. Focus on: missing sections, structural problems, '
            'inconsistent tense, unclear abstracts, missing statistical details, etc.\n\n'
            'Return JSON with key "editorial_notes": a list of specific, actionable strings.\n\n'
            'Example:\n'
            '{"editorial_notes": ['
            '"Abstract does not state the main quantitative finding — add sensitivity/specificity values.", '
            '"Methods section does not specify the statistical test used for group comparisons."]}'
        )
        user_prompt = f'Manuscript excerpt for structural review:\n\n{excerpt}'

        try:
            result = self.provider.generate_json(system_prompt, user_prompt)
            return result.get('editorial_notes', [])
        except Exception as e:
            return [f'Editorial analysis error: {e}']

    # ------------------------------------------------------------------ #
    #  Call 3: Targeted paragraph changes (chunked)                        #
    # ------------------------------------------------------------------ #

    def _call_suggested_changes(self, document_data: Dict) -> List[Dict]:
        """
        For each chunk of the manuscript, ask the LLM which specific paragraphs
        need improvement and provide both the original and revised versions.
        Only paragraphs that genuinely need changes are returned.
        """
        full_text = self._build_full_text(document_data)
        chunks = self._split_into_chunks(full_text, CHUNK_SIZE)
        all_changes: List[Dict] = []

        system_prompt = (
            'You are an expert scientific editor reviewing an academic manuscript for journal submission.\n\n'
            'Review each paragraph below. For paragraphs that need improvement, '
            'provide a targeted rewrite. A paragraph needs improvement if it has:\n'
            '  - Grammar or spelling errors\n'
            '  - Informal or imprecise language not suitable for academic publication\n'
            '  - Unclear structure or logic\n'
            '  - Reviewer comments ([REVIEWER COMMENT: ...]) that require a textual change\n'
            '  - Tracked changes ([INSERTED:] / [DELETED:]) that need to be resolved\n\n'
            'IMPORTANT RULES:\n'
            '  - Only return paragraphs that genuinely need changes. Skip paragraphs that are already well-written.\n'
            '  - The "original" field must contain the EXACT paragraph text as it appears in the input.\n'
            '  - The "revised" field must contain ONLY the improved paragraph (no labels, no explanations).\n'
            '  - The "location" field must name the manuscript section (e.g., "Abstract", "Introduction", "Methods", "Results", "Discussion", "Conclusion").\n'
            '  - The "reason" field must be one clear sentence explaining why this specific change improves the manuscript.\n\n'
            'Return JSON:\n'
            '{\n'
            '  "suggested_changes": [\n'
            '    {\n'
            '      "location": "section name",\n'
            '      "original": "exact original paragraph text",\n'
            '      "revised": "improved paragraph text",\n'
            '      "reason": "one sentence explaining the improvement"\n'
            '    }\n'
            '  ]\n'
            '}\n\n'
            'If no paragraphs in this chunk need changes, return: {"suggested_changes": []}'
        )

        for i, chunk in enumerate(chunks):
            print(f'    Chunk {i+1}/{len(chunks)} ({len(chunk)} chars)...')
            user_prompt = (
                'Review the following manuscript section and return targeted paragraph changes:\n\n'
                f'{chunk}'
            )
            try:
                result = self.provider.generate_json(system_prompt, user_prompt)
                changes = result.get('suggested_changes', [])
                if isinstance(changes, list):
                    # Filter out entries with empty original or revised
                    valid = [
                        c for c in changes
                        if isinstance(c, dict)
                        and c.get('original', '').strip()
                        and c.get('revised', '').strip()
                        and c.get('original', '').strip() != c.get('revised', '').strip()
                    ]
                    all_changes.extend(valid)
            except Exception as e:
                print(f'    [!] Chunk {i+1} error: {e}')

        return all_changes
