import os
import sys
import subprocess
import shutil

def run_integration_test():
    # 1. Create a sample manuscript
    print("[*] Creating sample manuscript...")
    subprocess.run([sys.executable, "tests/create_mock_docx.py"], check=True)
    
    # 2. Run main.py with a mock API key (it will fail at LLM call if not mocked)
    # So we need to mock the agent in main.py or use a test wrapper.
    
    # Let's create a test-specific main.py that uses a mock agent
    test_main_content = """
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
    "final_manuscript": "FINAL TEXT: Effects of AI on Scientific Writing\\\\n\\\\nAI is fast but can hallucinate.",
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
"""
    with open("tests/tmp_test_runner.py", "w") as f:
        f.write(test_main_content)

    print("[*] Running integration test runner...")
    subprocess.run([sys.executable, "tests/tmp_test_runner.py"], check=True)

    # 3. Verify output
    output_dir = "integration_test_output"
    files = [
        'Final_Manuscript.docx',
        'Response_to_Reviewers.docx',
        'Editorial_Notes.docx'
    ]
    for f in files:
        path = os.path.join(output_dir, f)
        if os.path.exists(path):
            print(f"[✔] Found output: {path}")
        else:
            print(f"[✘] Missing output: {path}")
            sys.exit(1)

    print("\n[✔] Integration test passed!")

if __name__ == "__main__":
    run_integration_test()
