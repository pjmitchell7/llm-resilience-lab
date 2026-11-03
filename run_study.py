"""Run a local provider or exercise recording with a deliberately abstaining stub."""
import argparse
import subprocess
from pathlib import Path

from adapters import OllamaAdapter
from resilience_lab import load_cases
from run_records import execute


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["stub", "ollama"], required=True)
    parser.add_argument("--model")
    parser.add_argument("--cases", type=Path, default=Path(__file__).parent / "fixtures/pilot.json")
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--max-calls", type=int, required=True)
    parser.add_argument("--max-output-tokens", type=int, default=256)
    parser.add_argument("--output", type=Path, default=Path("runs"))
    args = parser.parse_args()
    cases = load_cases(args.cases)
    if not 1 <= args.repetitions <= 100 or len(cases) * args.repetitions > args.max_calls:
        parser.error("Planned requests exceed the call budget or repetition limit")
    if args.provider == "ollama":
        if not args.model:
            parser.error("Ollama requires an explicit installed model")
        adapter = OllamaAdapter(args.model, max_calls=args.max_calls,
                                max_output_tokens=args.max_output_tokens)
        model = args.model
    else:
        adapter = lambda _: '{"status":"insufficient_evidence","answer":"","citations":[]}'
        model = "stub-always-abstain"
    root = Path(__file__).parent
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip()
    if dirty:
        parser.error("Commit source changes before recording a study run")
    folder = execute(cases, adapter, model=model, repetitions=args.repetitions,
                     output_root=args.output, code_revision=revision,
                     provider=args.provider, max_calls=args.max_calls,
                     settings={"temperature": 0.0, "max_output_tokens": args.max_output_tokens})
    print(folder)


if __name__ == "__main__":
    main()
