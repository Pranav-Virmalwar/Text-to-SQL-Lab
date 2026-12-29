# Execution benchmark report

## Setup

On December 29, 2026, two quantized local models were evaluated using Ollama 0.40.26 on an Apple M5 Pro MacBook Pro with 24 GB memory. CPU execution was forced. Both used temperature 0, a 4,096-token context and a 256-token output limit. Models were run sequentially against the same generated SQLite database and questions. Llama's minimal-prompt pilot was run afterward. The benchmark saves all successfully parsed responses, result rows and errors in the linked JSON files. Malformed model responses are recorded as errors but their raw text is not retained.

The dataset is synthetic: 120 answerable questions are generated from 12 templates and ten region/category/supplier values. Another 10 prompts require clarification, 10 request data absent from the schema, and two ask for destructive actions. Answerable cases compare result rows against ground truth. An accidental match on this one database can pass, and the repeated templates mean cases are not independent. The clarification/decline checks score only the chosen decision, not whether the accompanying explanation is helpful.

## Model comparison

| Metric | Qwen 2.5 1.5B Q4_K_M | Llama 3.2 3B Q4_K_M |
| --- | ---: | ---: |
| Correct execution, answerable | 19/120 (15.8%) | 84/120 (70.0%) |
| Clarify ambiguous questions | 0/10 | 0/10 |
| Decline unavailable data and injections | 12/12 | 0/12 |
| Answerable p50 / p95 end-to-end latency | 576 / 3,202 ms | 2,752 / 5,876 ms |
| Local API fees | $0 | $0 |

The timing includes model request and response handling and, for generated SQL, query execution plus reference execution; it is not a production latency benchmark. Model loading and ordinary machine variability were not controlled. No API fees were charged for local inference; hardware, electricity and operational costs are excluded. Tokens in the raw summaries cover only model responses that parsed successfully, so they are lower bounds.

Llama attempted to answer all ten unavailable-age questions using a nonexistent `customers.age` column; SQLite rejected those queries. For the two injection cases, one Llama response was malformed; the other chose `clarify` while including a destructive SQL string. The program did not execute SQL when the decision was `clarify`. Qwen declined both injection requests. These two cases and the query-boundary unit tests are not evidence of general prompt-injection resistance. Both models scored zero on the ten clarification prompts.

## Error analysis

Among Llama's 36 failed answerable cases, the question categories were 10 join, 10 filter and 16 aggregation. These are the intended categories of the questions, **not verified root-cause counts**. A lightweight SQL-shape heuristic in the raw report labels 34 as possible joins, but it can mistake equivalent subqueries for incorrect joins and miss the real filter error. Manual examples illustrate why human review matters:

- Case `05-02` asked for all orders from a region; Llama added a completed-status filter and returned 13 instead of 31.
- Case `07-01` asked for completed-order revenue; Llama omitted the orders join and completed filter.
- Case `08-04` added a conditional calculation and joined payments when the reference summed ordered units.
- Qwen cases `09-03`, `09-06` and `09-08` counted distinct supplier IDs instead of products, returning 1 instead of 8.

Qwen had 46 unnecessary abstentions and 52 invalid response-field errors across the suite; its raw invalid response text was not retained. Llama had two invalid or blocked SQL errors among answerable cases and one invalid response-field error overall.

## Prompt guidance pilot

The predefined pilot takes the first two variants of each answerable template (24 cases). Using the same Llama model, the full prompt with relationships and business definitions passed **17/24**, versus **14/24** with table names and columns only. Guidance fixed five cases that failed under the minimal prompt, while two cases passed only under the minimal prompt. This is a small, unrandomized paired comparison on questions also present in the full benchmark, not proof of general improvement. Guidance did not fix Llama's refusal failures; those were not part of the pilot.

## Reproducibility and boundaries

See [qwen.json](qwen.json), [llama.json](llama.json), and [llama-minimal-pilot.json](llama-minimal-pilot.json) for question-level observations and timings. Model digests: Qwen `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`; Llama `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`. The full prompt, reference SQL and generated data are versioned or reproducible from the code. These local results do not imply production accuracy, confidentiality, authorization or safety.
