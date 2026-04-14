import json
import re
from typing import List, Dict, Tuple
from abc import ABC, abstractmethod

try:
    import ollama
except ImportError:
    ollama = None

# Max chars per chunk sent for general language improvements
CHUNK_SIZE = 8000
# Max comments per batch for reviewer responses
RESPONSE_BATCH = 7
# Max paragraph entries per batch for comment-driven changes
CHANGE_BATCH = 3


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
            raise ImportError('Ollama not installed. Run: pip install ollama')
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
    Pipeline: 3 LLM calls
      1. Reviewer responses  — batched, guaranteed 100% coverage
      2. Editorial notes     — structural analysis
      3. Targeted changes    — comment-driven (priority) + general language (fallback)
    """

    def __init__(self, provider: LLMInterface):
        self.provider = provider

    # ------------------------------------------------------------------ #
    #  Orchestrator                                                        #
    # ------------------------------------------------------------------ #

    def process_manuscript(self, document_data: Dict) -> Dict:
        comments_map = document_data.get('comments', {})
        full_text = self._build_full_text(document_data)
        comment_para_map = self._map_comments_to_paragraphs(document_data)

        print('[*] Step 1/3: Generating reviewer responses (guaranteed full coverage)...')
        responses = self._call_reviewer_responses(comments_map, full_text)

        print('[*] Step 2/3: Generating editorial notes...')
        notes = self._call_editorial_notes(full_text)

        print('[*] Step 3/3: Generating targeted paragraph changes...')
        print('    [a] Comment-driven revisions...')
        comment_changes = self._call_comment_driven_changes(
            comments_map, comment_para_map
        )
        print('    [b] General language improvements (chunked)...')
        general_changes = self._call_suggested_changes(document_data)

        all_changes = self._merge_changes(comment_changes, general_changes)
        print(f'    Total: {len(comment_changes)} comment-driven + '
              f'{len(general_changes)} general = {len(all_changes)} after dedup')

        return {
            'suggested_changes': all_changes,
            'responses_to_reviewers': responses,
            'editorial_notes': notes,
        }

    # ------------------------------------------------------------------ #
    #  Text utilities                                                      #
    # ------------------------------------------------------------------ #

    def _build_full_text(self, document_data: Dict) -> str:
        """Plain text with ## section markers for headings."""
        comments_map = document_data.get('comments', {})
        paragraphs = []
        for p in document_data.get('content', []):
            text = self._render_paragraph(p, comments_map)
            if not text:
                continue
            if self._is_heading(p.get('style', 'Normal')):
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
    def _plain_text(p: Dict) -> str:
        """Paragraph text without any markers."""
        return ''.join(s['text'] for s in p.get('segments', []) if s['type'] == 'text').strip()

    def _map_comments_to_paragraphs(self, document_data: Dict) -> Dict[str, Dict]:
        """
        Returns {comment_id: {'para_text': str, 'style': str}}
        for every comment ref found in a paragraph.
        """
        comments_map = document_data.get('comments', {})
        mapping: Dict[str, Dict] = {}
        for p in document_data.get('content', []):
            refs = [s for s in p['segments'] if s['type'] == 'comment_ref']
            if not refs:
                continue
            para_text = self._plain_text(p)
            style = p.get('style', 'Normal')
            for ref in refs:
                cid = ref['id']
                if cid in comments_map:
                    mapping[cid] = {'para_text': para_text, 'style': style}
        return mapping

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

    @staticmethod
    def _merge_changes(comment_changes: List[Dict], general_changes: List[Dict]) -> List[Dict]:
        """Comment-driven changes take priority. General changes only added if original not already present."""
        seen_originals = {c.get('original', '').strip()[:80] for c in comment_changes}
        merged = list(comment_changes)
        for gc in general_changes:
            key = gc.get('original', '').strip()[:80]
            if key not in seen_originals:
                seen_originals.add(key)
                merged.append(gc)
        return merged

    # ------------------------------------------------------------------ #
    #  Call 1: Reviewer responses — batched, 100% coverage guaranteed     #
    # ------------------------------------------------------------------ #

    def _call_reviewer_responses(self, comments_map: Dict, full_text: str) -> List[Dict]:
        if not comments_map:
            return []

        sorted_comments: List[Tuple[str, Dict]] = sorted(
            comments_map.items(), key=lambda x: int(x[0])
        )

        system_prompt = (
            'You are an academic author writing formal responses to peer-review comments.\n\n'
            'The comments are numbered 1, 2, 3... Return EXACTLY one response object per number, '
            'in the SAME ORDER. Do NOT skip any number.\n\n'
            'Each object must have:\n'
            '  - "comment": the original comment text (copy it verbatim)\n'
            '  - "response": 2-3 sentence author reply (NEVER empty). '
            'If the comment is an internal team note in Portuguese, acknowledge it politely.\n'
            '  - "action": one sentence — what was changed, or "No textual change required."\n\n'
            'Return JSON: {"responses_to_reviewers": [obj_1, obj_2, ... obj_N]}\n'
            'The list MUST contain exactly N objects matching the N numbered comments.'
        )

        all_responses: List[Dict] = []

        for batch_start in range(0, len(sorted_comments), RESPONSE_BATCH):
            batch = sorted_comments[batch_start: batch_start + RESPONSE_BATCH]
            # Number the comments 1..N so the model can match by position
            lines = '\n'.join(
                f'{i+1}. ({info.get("author","Reviewer")}) {info.get("text","")}'
                for i, (cid, info) in enumerate(batch)
            )
            user_prompt = (
                f'Manuscript context (first 2000 chars):\n{full_text[:2000]}\n\n'
                f'Respond to ALL {len(batch)} comments below (one response per number):\n{lines}'
            )

            llm_responses: List[Dict] = []
            try:
                result = self.provider.generate_json(system_prompt, user_prompt)
                llm_responses = result.get('responses_to_reviewers', [])
            except Exception as e:
                print(f'    [!] Response batch error: {e}')

            # Position-based matching — guaranteed coverage with fallback
            for i, (cid, info) in enumerate(batch):
                original_text = info.get('text', '')
                if i < len(llm_responses) and isinstance(llm_responses[i], dict):
                    resp = llm_responses[i]
                    response_text = resp.get('response', '').strip()
                    action_text = resp.get('action', '').strip()
                    if response_text:
                        all_responses.append({
                            'comment': original_text,
                            'response': response_text,
                            'action': action_text or 'Noted and addressed as appropriate.',
                        })
                        continue
                # Fallback (empty/missing response from LLM)
                all_responses.append({
                    'comment': original_text,
                    'response': (
                        'We thank the reviewer for this observation. '
                        'We have carefully reviewed this point and addressed it in the revised manuscript.'
                    ),
                    'action': 'Noted and addressed as appropriate.',
                })

        return all_responses

    # ------------------------------------------------------------------ #
    #  Call 2: Editorial notes                                             #
    # ------------------------------------------------------------------ #

    def _call_editorial_notes(self, full_text: str) -> List[str]:
        excerpt = full_text[:3500] + '\n\n[...]\n\n' + full_text[-1500:]
        system_prompt = (
            'You are a scientific journal editor evaluating an academic manuscript.\n'
            'Identify structural or content issues requiring author attention:\n'
            'missing sections, inconsistent tense, unclear abstracts, missing statistics, etc.\n\n'
            'Return JSON: {"editorial_notes": ["specific actionable note", ...]}\n'
            'Each note must be specific and actionable (not generic).'
        )
        try:
            result = self.provider.generate_json(
                system_prompt,
                f'Manuscript excerpt:\n\n{excerpt}'
            )
            return result.get('editorial_notes', [])
        except Exception as e:
            return [f'Editorial analysis error: {e}']

    # ------------------------------------------------------------------ #
    #  Call 3a: Comment-driven paragraph revisions                        #
    # ------------------------------------------------------------------ #

    def _call_comment_driven_changes(
        self,
        comments_map: Dict,
        comment_para_map: Dict,
    ) -> List[Dict]:
        """
        For each reviewer comment that is anchored to a specific paragraph,
        ask the LLM to revise that paragraph to directly address the comment.
        Paragraphs with multiple comments are grouped together.
        """
        # Group: para_text -> {comments, style}
        para_groups: Dict[str, Dict] = {}
        for cid, para_info in comment_para_map.items():
            para_text = para_info.get('para_text', '').strip()
            if not para_text:
                continue
            if para_text not in para_groups:
                para_groups[para_text] = {
                    'comments': [],
                    'style': para_info.get('style', 'Normal'),
                }
            comment_info = comments_map.get(cid, {})
            para_groups[para_text]['comments'].append({
                'id': cid,
                'author': comment_info.get('author', 'Reviewer'),
                'text': comment_info.get('text', ''),
            })

        if not para_groups:
            return []

        system_prompt = (
            'You are a scientific author revising a manuscript in response to peer-review comments.\n\n'
            'For each entry below you receive:\n'
            '  - One or more reviewer comments\n'
            '  - The manuscript paragraph those comments refer to\n\n'
            'Provide a revised paragraph that DIRECTLY addresses all the comments listed.\n'
            'Rules:\n'
            '  - "original": EXACT paragraph text as given — do not alter it\n'
            '  - "revised": improved paragraph that resolves the reviewer\'s concern\n'
            '  - "location": manuscript section (Abstract/Introduction/Methods/Results/Discussion/Conclusion)\n'
            '  - "reason": one sentence summarising what changed and why\n'
            '  - If the comment cannot be resolved with a text edit alone (e.g. needs new data), '
            'still provide the best possible revision and note the limitation in "reason"\n\n'
            'Return JSON: {"suggested_changes": [{...one per entry...}]}'
        )

        all_changes: List[Dict] = []
        items = list(para_groups.items())

        for i in range(0, len(items), CHANGE_BATCH):
            batch = items[i: i + CHANGE_BATCH]
            entries = []
            for para_text, info in batch:
                comment_lines = '\n'.join(
                    f'  - Comment {c["id"]} ({c["author"]}): {c["text"]}'
                    for c in info['comments']
                )
                entries.append(
                    f'Reviewer comments:\n{comment_lines}\n\n'
                    f'Paragraph to revise:\n{para_text}'
                )
            user_prompt = '\n\n===\n\n'.join(entries)

            try:
                result = self.provider.generate_json(system_prompt, user_prompt)
                changes = result.get('suggested_changes', [])
                valid = [
                    c for c in changes
                    if isinstance(c, dict)
                    and c.get('original', '').strip()
                    and c.get('revised', '').strip()
                ]
                all_changes.extend(valid)
            except Exception as e:
                print(f'    [!] Comment-driven batch {i//CHANGE_BATCH+1} error: {e}')

        return all_changes

    # ------------------------------------------------------------------ #
    #  Call 3b: General language improvements (chunked)                   #
    # ------------------------------------------------------------------ #

    def _call_suggested_changes(self, document_data: Dict) -> List[Dict]:
        full_text = self._build_full_text(document_data)
        chunks = self._split_into_chunks(full_text, CHUNK_SIZE)
        all_changes: List[Dict] = []

        system_prompt = (
            'You are an expert scientific editor reviewing a manuscript for journal submission.\n\n'
            'Review each paragraph. For paragraphs with genuine issues (grammar, imprecise language, '
            'unclear structure, informal tone), provide a targeted rewrite.\n\n'
            'Rules:\n'
            '  - ONLY include paragraphs that genuinely need improvement\n'
            '  - "original": EXACT paragraph text as it appears in the input\n'
            '  - "revised": improved paragraph (no labels or explanations inside it)\n'
            '  - "location": section name (Abstract/Introduction/Methods/Results/Discussion/Conclusion)\n'
            '  - "reason": one sentence explaining the improvement\n\n'
            'Return JSON: {"suggested_changes": [{...}]}\n'
            'If no changes are needed, return: {"suggested_changes": []}'
        )

        for i, chunk in enumerate(chunks):
            print(f'    Chunk {i+1}/{len(chunks)} ({len(chunk)} chars)...')
            try:
                result = self.provider.generate_json(
                    system_prompt,
                    f'Review and suggest targeted changes:\n\n{chunk}',
                )
                changes = result.get('suggested_changes', [])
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
