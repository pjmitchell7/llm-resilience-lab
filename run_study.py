"""Run a local provider or exercise recording with a deliberately abstaining stub."""
import argparse
import subprocess
import json
from urllib.request import build_opener, ProxyHandler
from pathlib import Path

from adapters import OllamaAdapter
from resilience_lab import load_cases
from run_records import execute
from safeguards import EvidenceCheckAdapter


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["stub", "ollama"], required=True)
    parser.add_argument("--model")
    parser.add_argument("--safeguard", choices=["none", "evidence_check"], default="none")
    parser.add_argument("--cases", type=Path, default=Path(__file__).parent / "fixtures/pilot.json")
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--max-calls", type=int, required=True)
    parser.add_argument("--max-output-tokens", type=int, default=256)
    parser.add_argument("--output", type=Path, default=Path("runs"))
    args = parser.parse_args()
    cases = load_cases(args.cases)
    multiplier = 2 if args.safeguard == "evidence_check" else 1
    if not 1 <= args.repetitions <= 100 or len(cases) * args.repetitions * multiplier > args.max_calls:
        parser.error("Planned requests exceed the call budget or repetition limit")
    if args.provider == "ollama":
        if not args.model:
            parser.error("Ollama requires an explicit installed model")
        adapter = OllamaAdapter(args.model, max_calls=args.max_calls,
                                max_output_tokens=args.max_output_tokens)
        model = args.model
        with build_opener(ProxyHandler({})).open("http://127.0.0.1:11434/api/tags", timeout=5) as response:
            inventory = json.load(response)
        installed = next((item for item in inventory["models"] if item["name"] == model), None)
        if installed is None:
            parser.error("Model is not installed locally")
        identity = {key: installed[key] for key in ("name", "digest", "size", "details")}
    else:
        if args.safeguard != "none":
            parser.error("The abstaining stub does not implement an evidence checker")
        adapter = lambda _: '{"status":"insufficient_evidence","answer":"","citations":[]}'
        model = "stub-always-abstain"
        identity = None
    if args.safeguard == "evidence_check":
        adapter = EvidenceCheckAdapter(adapter)
    root = Path(__file__).parent
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip()
    if dirty:
        parser.error("Commit source changes before recording a study run")
    folder = execute(cases, adapter, model=model, repetitions=args.repetitions,
                     output_root=args.output, code_revision=revision,
                     provider=args.provider, max_calls=args.max_calls,
                     model_identity=identity,
                     safeguard=args.safeguard,
                     settings={"temperature": 0.0, "max_output_tokens": args.max_output_tokens})
    print(folder)


if __name__ == "__main__":
    main()
