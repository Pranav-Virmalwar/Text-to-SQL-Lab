# Text-to-SQL Lab

An independent execution-based Text-to-SQL experiment using a fictional commerce database and local language models. It includes a generated benchmark, model comparison, refusal checks and a read-only SQLite query boundary. It does not include or depend on the code from [Vanna](https://github.com/vanna-ai/vanna).

## Setup

Requires Python 3.10+, an Ollama server and locally installed models. No Python packages are required. Create the synthetic database and run the tests:

```sh
python3 database.py
python3 -m unittest discover -s tests -v
```

`database.py` refuses to overwrite an existing database. `data/` is ignored by Git. The SQL guard opens SQLite with `mode=ro`, turns on `query_only`, checks operations and a static table/column allowlist with an authorizer, enforces a progress-handler deadline, rejects multi-statement SQL and caps output at 100 rows. The allowlist has no user or row-level authorization. SQLite does not implement database users: this demo **does not configure a separate read-only database account**. For a real database, provision a separate least-privilege read-only account, restrict accessible tables and network access, set server-side statement timeouts and run the service in an isolated environment. Do not use this demo as a production security boundary.

Start Ollama separately, install the models you want and set `OLLAMA_URL` if needed (default `http://127.0.0.1:11439`). Ask a question:

```sh
python3 ask.py --model llama3.2:3b 'How many active customers are in Region 1?'
```

The model first chooses `answer`, `clarify`, or `decline` in a separate call. SQL is generated and executed only for `answer`; model-generated SQL is always treated as untrusted. The default endpoint is a local-only service; point it at trusted systems only. The classifier has serious measured failures, including false answers to unavailable-data questions, so do not rely on its answers without verification.

## Benchmark

The fictional database has 11 tables with overlapping `id`, `status` and region columns. The prompt defines business concepts including active customers and revenue. The deterministic suite contains **120 answerable questions from 12 templates**, 10 deliberately ambiguous questions, 10 requests for unavailable data and two destructive prompt-injection requests. The answerable metric compares query-result rows against reference SQL, not SQL string similarity. All are generated from the same small database; result matches can occur by coincidence and 120 template variations are not 120 independent human-written questions.

```sh
python3 evaluate.py --model qwen2.5:1.5b --output reports/qwen.json
python3 evaluate.py --model llama3.2:3b --output reports/llama.json
python3 evaluate.py --model llama3.2:3b --mode minimal --subset pilot --output reports/llama-minimal-pilot.json
```

The guided prompt supplies joins and business definitions; the minimal prompt supplies table and column names only. The pre-defined pilot uses the first two variants of each of the 12 answerable templates, allowing a paired prompt comparison; it is not independent of the larger benchmark. Summaries include execution accuracy, clarification and refusal rates, per-kind p50/p95 end-to-end latency, and heuristic error buckets. The reported local API fee is zero; it excludes hardware, power and operational costs. Token totals omit responses that could not be parsed into the required object.

Inspect [the experiment report](reports/README.md) and raw JSON for actual results and limitations. The heuristic error buckets are starting points, not verified diagnoses. Prompt injection tests are small and cannot prove safety; ambiguous/unavailable checks measure the model's decision, not the quality of its explanation.

The reworded, two-stage follow-up and a manual review of Llama's misses are in [the audit](reports/audit.md). Run `python3 evaluate_holdout.py --model llama3.2:3b --output reports/example-holdout.json` to reproduce the current two-stage experiment. This set has different wording but reuses the same task templates and data; after the response-format repair was chosen by inspecting it, the rerun is exploratory rather than a fresh final test.
