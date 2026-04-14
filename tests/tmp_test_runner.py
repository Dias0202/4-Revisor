
import os
import sys
from unittest.mock import MagicMock

# Add src to path
sys.path.append(os.path.abspath('src'))

from extractor import DocxExtractor
from generator import ArtifactGenerator
import agent

# Mock the ScientificAgent
mock_data = {
    "final_manuscript": "FINAL TEXT: Effects of AI on Scientific Writing\\n\\nAI is fast but can hallucinate.",
    "responses_to_reviewers": [
        {"comment": "Initial thought", "response": "Acknowledged", "action": "None"}
    ],
    "editorial_notes": ["Note 1"]
}

original_agent = agent.ScientificAgent
agent.ScientificAgent = MagicMock()
instance = agent.ScientificAgent.return_value
instance.process_manuscript.return_value = mock_data

import main
sys.argv = ["main.py", "sample_manuscript.docx", "--output_dir", "integration_test_output"]
main.main()
