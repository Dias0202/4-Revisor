import os
import sys
import unittest
from unittest.mock import MagicMock

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from agent import ScientificAgent, LLMInterface

class MockProvider(LLMInterface):
    def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        return {
            "final_manuscript": "Mocked scientific text.",
            "responses_to_reviewers": [],
            "editorial_notes": []
        }

class TestAgentWithMock(unittest.TestCase):
    def test_agent_processing_flow(self):
        provider = MockProvider()
        agent = ScientificAgent(provider)
        
        mock_doc_data = {
            'comments': {},
            'content': [{'type': 'paragraph', 'segments': [{'type': 'text', 'text': 'Hello'}]}]
        }
        
        result = agent.process_manuscript(mock_doc_data)
        self.assertIn("final_manuscript", result)
        self.assertEqual(result["final_manuscript"], "Mocked scientific text.")

if __name__ == "__main__":
    unittest.main()
