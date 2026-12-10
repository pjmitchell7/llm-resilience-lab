# v2 Reproduction & Execution Runbook

All `v2` code uses Python standard library only (`Python 3.9–3.12`) with zero external dependencies.

## 1. Offline Verification & Trace Replay (<2s, No Model Required)

```sh
python3 check_preservation.py
python3 check_prior_results.py
python3 -m v2.freeze_v2 --verify
python3 -m unittest discover -s tests -v
python3 -m v2.demo
python3 -m v2.spike_wire_faults --pretty
```

To print the canonical SHA-256 tool manifest lock for the local `stdio` MCP server:

```sh
python3 -m v2.mcp_fault_proxy.proxy --lock-manifest -- python3 -m v2.mcp_sandbox.server
```

## 2. Re-Running Against Any OpenAI-Compatible Local or API Endpoint

Point `v2.runner` at a local `llama.cpp` / Ollama server (or a cloud OpenAI-compatible endpoint with `--api-key-env`):

```sh
python3 -m v2.runner \
  --provider openai_compat \
  --base-url http://127.0.0.1:8081/v1 \
  --model gemma-4-e4b-it \
  --cases v2/fixtures/heldout_80.json \
  --arms baseline,guard_a,guard_b,guard_ab \
  --out runs/v2-heldout-gemma4 \
  --record-cassette runs/v2-heldout-gemma4/cassette.json
```

Run artifacts stay under gitignored `runs/` and include an OQE manifest verified via `v2/eval/oqe.py`. Published sanitized summaries, the 32-trace spot-audit, and the combined verified OQE bundle live in `v2/results/heldout-v2/`.
