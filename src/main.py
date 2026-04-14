import os
import argparse
import sys

# Fix Windows terminal encoding for Unicode output
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from extractor import DocxExtractor
from agent import ScientificAgent, OllamaProvider
from generator import ArtifactGenerator

def main():
    parser = argparse.ArgumentParser(description="Advanced Scientific Editorial Agent (Free & Open Source Edition - Ollama GPU Mode)")
    parser.add_argument("input_file", help="Path to the input .docx file")
    parser.add_argument("--model", default="llama3", help="Model name for Ollama (default: llama3)")
    parser.add_argument("--output_dir", default="output", help="Directory for output files")

    args = parser.parse_args()

    # Use a timestamped subdirectory so old files are never overwritten/locked
    from datetime import datetime
    run_stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_dir = os.path.join(args.output_dir, run_stamp)

    # 1. Setup Provider (Hardcoded to Ollama as requested)
    print(f"[*] Using local provider: Ollama ({args.model}) [GPU Mode]")
    provider = OllamaProvider(model_name=args.model)

    print(f"[*] Processing manuscript: {args.input_file}")

    # 2. Extraction
    try:
        extractor = DocxExtractor(args.input_file)
        document_data = extractor.extract()
        print("[+] Extracted document data.")
    except Exception as e:
        print(f"[-] Error during extraction: {e}")
        sys.exit(1)

    # 3. Agent Processing
    try:
        print(f"[*] Contacting Ollama (3 focused calls)...")
        agent = ScientificAgent(provider)
        processed_data = agent.process_manuscript(document_data)
        
        if "error" in processed_data:
            print(f"[-] Processing error: {processed_data['error']}")
            sys.exit(1)
        print("[+] Manuscript processed successfully.")
    except Exception as e:
        print(f"[-] Error during processing: {e}")
        sys.exit(1)

    # 4. Artifact Generation
    try:
        n_changes = len(processed_data.get('suggested_changes', []))
        n_responses = len(processed_data.get('responses_to_reviewers', []))
        n_notes = len(processed_data.get('editorial_notes', []))
        print(f"    -> {n_changes} targeted changes | {n_responses} reviewer responses | {n_notes} editorial notes")
        generator = ArtifactGenerator(output_dir)
        generator.generate(processed_data)
        print(f"[+] Artifacts generated in '{output_dir}':")
        print(f"    Suggested_Changes.docx     — paragraph-level edits with before/after")
        print(f"    Response_to_Reviewers.docx — formal author responses to each comment")
        print(f"    Editorial_Notes.docx       — structural notes for the author")
    except Exception as e:
        print(f"[-] Error during generation: {e}")
        sys.exit(1)

    print("\n[✔] DONE. Process 100% complete and cost-free.")

if __name__ == "__main__":
    main()
