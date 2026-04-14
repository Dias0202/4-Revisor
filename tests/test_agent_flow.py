import os
import sys
import unittest
from unittest.mock import MagicMock
import json

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from extractor import DocxExtractor
from generator import ArtifactGenerator
from agent import ScientificAgent

class TestAgentFlow(unittest.TestCase):

    def setUp(self):
        self.output_dir = "test_output"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def test_artifact_generation(self):
        # Mock processed data
        processed_data = {
            "final_manuscript": "This is the final, clean manuscript text.\n\nAbstract: We analyzed everything.",
            "responses_to_reviewers": [
                {
                    "comment": "Sentence was unclear.",
                    "response": "Thank you for the suggestion. We rephrased it.",
                    "action": "Rephrased paragraph 1."
                }
            ],
            "editorial_notes": [
                "The methodology section was missing some details about parameters."
            ]
        }

        generator = ArtifactGenerator(self.output_dir)
        generator.generate(processed_data)

        # Check if files exist
        self.assertTrue(os.path.exists(os.path.join(self.output_dir, 'Final_Manuscript.docx')))
        self.assertTrue(os.path.exists(os.path.join(self.output_dir, 'Response_to_Reviewers.docx')))
        self.assertTrue(os.path.exists(os.path.join(self.output_dir, 'Editorial_Notes.docx')))

    def test_extractor_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            extractor = DocxExtractor("missing.docx")
            extractor.extract()

if __name__ == "__main__":
    unittest.main()
