# OpenCode Go research (checked 2026-12-07)

## Findings and caveats

**Go today.** The current [official Go guide](https://opencode.ai/docs/console/go/) says Go costs $10/month. Paid model usage is one shared allowance, and each model's monthly limit differs: the 5-hour rolling limit is 20% of that model’s monthly limit, weekly is 50% (Monday 00:00 UTC reset), monthly is 100%. Hence limits are model-specific equivalent billed usage, not a universal $12/$30/$60 pool; old documentation/results still circulate with the earlier flat-limit model. Go estimates are typical-workload estimates only and OpenCode says they may change.

**Connect / IDs.** Subscribe in OpenCode Console, then in OpenCode TUI run `/connect`, choose **OpenCode**, and sign in to the same OpenCode account; `/models` lists eligible Go models. Set a model as `opencode-go/<model-id>` (e.g. `opencode-go/deepseek-v4.1-flash`). The machine’s existing Zen login is a separate pay-as-you-go provider credential; it does not itself activate Go. [Go docs](https://opencode.ai/docs/console/go/), [Providers](https://opencode.ai/docs/providers/).

**Zen free models.** Zen is pay-as-you-go, but the models explicitly marked Free have $0 input/output/cache rates and do not require a positive balance. Paid Zen models require credits; Zen's auto-reload can buy $20 when balance drops below $5 unless disabled. This distinction is separate from Go’s allowance. [Zen docs and pricing](https://opencode.ai/docs/zen/), [Console free-model rates](https://opencode.ai/docs/console/models/).

## Current Go catalog and estimated requests

The model IDs below come from the current Go catalog. “Monthly limit” is Go's per-model eligible usage amount; multiply by 0.2 for 5-hour and 0.5 for weekly amount. The Go page separately provides estimated request counts for typical usage. To keep the matrix readable, estimates are formatted `5h / week / month`; exact model requests differ with prompt/output sizes and reasoning.

| Current model | ID | Monthly limit | Est. requests 5h / week / month |
|---|---|---:|---:|
| Grok 4.7 | `grok-4.7` | $60 | 169 / 423 / 845 |
| GLM-5.3-Flash | `glm-5.3-flash` | $60 | 6,320 / 15,790 / 31,580 |
| GLM-5.3 | `glm-5.3` | $15 | 220 / 540 / 1,080 |
| GLM-5.2 | `glm-5.2` | $60 | 880 / 2,150 / 4,300 |
| GPT 6 Luna | `gpt-6-luna` | $60 | 4,230 / 10,560 / 21,130 |
| GPT 5.6 Luna | `gpt-5.6-luna` | $60 | 2,050 / 5,100 / 10,250 |
| Claude Haiku 5.5 | `claude-haiku-5-5` | $60 | 3,850 / 9,620 / 19,230 |
| Gemini 4 Argon | `gemini-4-argon` | $120 | 440 / 1,080 / 2,120 |
| Kimi K3.1 Pro | `kimi-k3.1-pro` | $15 | 147 / 368 / 735 |
| Kimi K3 | `kimi-k3` | $15 | 110 / 250 / 490 |
| Kimi K2.7 Code | `kimi-k2.7-code` | $60 | 1,350 / 3,380 / 6,750 |
| LongCat-2.0 | `longcat-2.0` | $60 | 11,400 / 28,600 / 57,200 |
| Step 5 Preview | `step-5-preview` | $15 | 430 / 1,070 / 2,130 |
| MiMo-V2.6-Flash | `mimo-v2.6-flash` | $60 | 30,100 / 75,200 / 150,400 |
| MiMo-V2.6-Pro | `mimo-v2.6-pro` | $60 | 3,250 / 8,150 / 16,300 |
| MiMo-V2.5 | `mimo-v2.5` | $60 | 30,100 / 75,200 / 150,400 |
| MiMo-V2.5-Pro | `mimo-v2.5-pro` | $60 | 3,250 / 8,150 / 16,300 |
| MiniMax M3.1 Flash | `minimax-m3.1-flash` | $60 | 3,880 / 9,690 / 19,380 |
| MiniMax M3 | `minimax-m3` | $60 | 3,200 / 8,000 / 16,000 |
| Muse Spark 1.3 Contributor* | `muse-spark-1.3-contributor` | $120 | 45,300 / 113,300 / 226,600 |
| Muse Spark 1.2 Contributor* | `muse-spark-1.2-contributor` | $120 | 45,300 / 113,300 / 226,600 |
| Qwen3.8 Max | `qwen3.8-max` | $60 | 160 / 400 / 810 |
| Qwen3.8 Flash | `qwen3.8-flash` | $90 | 5,400 / 13,500 / 27,000 |
| Qwen3.7 Plus | `qwen3.7-plus` | $60 | 4,300 / 10,800 / 21,600 |
| DeepSeek V4.1 Flash | `deepseek-v4.1-flash` | $200 | 43,330 / 108,330 / 216,670 |
| DeepSeek V4 Pro | `deepseek-v4-pro` | $60 | 1,050 / 2,600 / 5,200 |
| Hy4 | `hy4` | $120 | 2,710 / 6,770 / 13,500 |
| Hy4 preview | `hy4-preview` | $60 | 1,350 / 3,380 / 6,770 |
| Hy3 | `hy3` | $240 | 4,300 / 10,750 / 21,500 |
| LongCat 2.5 Preview Free† | `longcat-2.5-preview-free` | free | unlimited advertised |
| Beam Contributor Free†‡ | `beam-contributor-free` | free | unlimited advertised |
| Iceman Contributor Free†‡ | `iceman-contributor-free` | free | unlimited advertised |
| Crouton Alpha Free† | `crouton-alpha-free` | free | unlimited advertised |

* Limited regions and requires opting into endpoints that may train on request data. † Availability/region/time limited. ‡ “Unlimited” is the displayed estimate; practical service limits/availability can still apply. The model catalog and estimates are live, and docs sometimes lag API data: for definitive current IDs/limits, request `https://opencode.ai/inference/go/v1/models` after login. The current guide sometimes describes catalog names without spelling model IDs in its prose; IDs above are from the live model endpoint/catalog table. [Official Go guide](https://opencode.ai/docs/console/go/).

## Cost, speed, context, likely fit

OpenCode computes Go usage against each model’s listed monthly limit using token-equivalent costs. Low-cost models buy more request-equivalents. Provider token prices below are the published regular prices where exposed; estimates are not per-request promises. Artificial Analysis throughput is model/provider benchmark data and does **not** guarantee the OpenCode route’s latency. No credible, comparable public benchmark could establish web-scraping or tool-call reliability per Go route, so those fit judgments are conservative heuristics, not measured pass rates.

| Model | Go allowance / relative drain | Context and speed evidence | Best use / caution |
|---|---|---|---|
| DeepSeek V4.1 Flash | $200 limit; very high headroom (43,330 typical req/5h). $0.15/$0.60 per million input/output off peak, peak doubles. | 1M context; Artificial Analysis reports 221–243 tok/s depending mode and ~0.82s first answer for non-reasoning; reasoning modes take longer. | Best default for light coding, tests, triage, extraction/classification; use non-reasoning for simple tasks. Strong value; inspect outputs on delicate changes. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/deepseek-v4-1-flash) |
| GLM-5.3-Flash | $60; very high request estimate 6,320/5h. $0.15/$0.50 per million. | 1M context; AA speed page shows 54–69 tok/s across updated snapshots; ~97s TTFT on one snapshot. | Strong reasoning per allowance, code/test generation; generous context. Can be verbose and slower to first token. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/glm-5-3-flash) |
| Qwen3.8 Flash | $90; 5,400 estimated requests/5h. $0.15/$0.47 per million. | Qwen’s official cloud page lists 1M context; AA snapshot for “Flash-Next” shows 89 tok/s and 101.8s first answer, but a separate AA entry reports 256K. Serving/model revision differs; verify the exact Go metadata. | General coding, research and extraction with multimodal/context capacity; actual version’s context is uncertain across sources. [Go](https://opencode.ai/docs/console/go/) · [Qwen](https://docs.qwencloud.com/developer-guides/getting-started/text-generation-models) · [AA](https://artificialanalysis.ai/models/qwen3-8-flash-next) |
| MiMo-V2.6-Flash | $60; 30,100 estimated requests/5h. | 1M context; AA 39 tok/s, 27.8s TTFT, 56.9 min per benchmark task; highly verbose in that test. | Extremely high allowance; cheap triage, summaries, extraction. Lengthy reasoning may spend time/output despite high limit. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/mimo-v2-6-flash) |
| MiniMax M3 | $60; 3,200 estimated requests/5h. | 1M context; AA ~122 tok/s; ~61–74s TTFT depending snapshot. | Fast outputs; short coding tasks, tests and summaries. Lower benchmark intelligence than stronger choices; M4 may be newer but is not in this current Go catalog. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/minimax-m3) |
| GPT 6 Luna | $60; 4,230 estimated requests/5h. | 1M context per AA; ~89–103 tok/s; low/medium effort is substantially faster than max. Go price $0.10/$0.50 per million at ≤272K, more above. | Reliable general-purpose coding, test writing, review/synthesis; set low/medium effort for routine work. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/gpt-6-luna) |
| Claude Haiku 5.5 | $60; 3,850 estimated requests/5h. | 1M context; AA low effort ~2.1 minutes/task and 6.5s first answer; max effort is ~14.8 min and 178.7s. Go pricing jumps 5× over 100K context. | Good concise research, summaries, classification and careful test/review at low/medium effort. Avoid max effort for bulk triage; >100K contexts drain faster. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/claude-haiku-5-5) |
| DeepSeek V4 Pro | $60; only 1,050 estimated requests/5h; off-peak $0.66/$1.98, peak doubles. | 1M context; AA ~79–83 tok/s; ~53s TTFT max; benchmark task 14.6–20.5 min. | More capable reasoning fallback for hard review/research; not economical as a routine default. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/deepseek-v4-pro) |
| GLM-5.3 | $15; 220 estimated requests/5h, among most restrictive; $1.40/$4.40 per million. | 1M context; AA 71–85 tok/s, max effort ~23.9 min/task (low ~12.1). | Reserve for demanding coding/review; avoid routine work because it drains Go quickly. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/glm-5-3) |
| Kimi K3 / K3.1 Pro | Each $15; K3 ~110 and K3.1 Pro ~147 estimates per 5h. K3 $3/$15, K3.1 $2/$10 per million. | 1M context. K3.1 Pro AA ~31–33 tok/s and ~155–175s first answer. K3 low effort ~17–19 min/task. | Stronger deep reasoning/review; avoid as everyday model because among highest cost/lowest request headroom. [Go](https://opencode.ai/docs/console/go/) · [AA K3](https://artificialanalysis.ai/models/kimi-k3) · [AA K3.1](https://artificialanalysis.ai/models/kimi-k3-1-pro) |
| Qwen3.8 Max | $60; ~160 requests/5h; $2/$6 per million. | AA lists 1M context, but comparable speed detail not verified. | Hard research/reasoning; avoid routine triage/coding due to low request estimate. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/qwen3-8-max) |
| Kimi K2.7 Code (legacy catalog) | $60; 1,350/5h, but deprecated Dec 1 per Console model list. | AA listed 256K for its public model entry. | Code-specific fallback if it remains visible; prefer current models. [Go](https://opencode.ai/docs/console/go/) · [model deprecations](https://opencode.ai/docs/console/models/) |
| Qwen3.7 Plus / Qwen3.6 Plus | Current Go list includes 3.7 Plus; 3.6 Plus is absent. 3.7 Plus $60, 4,300/5h. | 3.6 Plus AA says 1M context, 56 tok/s, but is not listed currently. | Do not assume 3.6 Plus is an active Go option. [Go](https://opencode.ai/docs/console/go/) · [AA 3.6](https://artificialanalysis.ai/models/qwen3-6-plus) |
| Zen free (`deepseek-v4.1-flash-free`, `mimo-v2.6-flash-free`, etc.) | Free, no Go allowance drain; transient free-tier availability. | Same named model family does not promise identical serving/context/limits. | Keep as no-cost fallback if present; never mistake Zen `opencode/<id>` for Go `opencode-go/<id>`. [Zen](https://opencode.ai/docs/zen/) · [free prices](https://opencode.ai/docs/console/models/) |

## Recommendation matrix (favoring endurance)

The first choice is the cheap, high-headroom model that is credible for the task; second is a different high-headroom fallback. Prefer free models for disposable low-stakes requests when available. External web search/browser tools still do the actual browsing; a language model cannot scrape a site by itself without tools.

| Work | 1st choice | 2nd choice | Why / when to upgrade |
|---|---|---|---|
| Light coding | DeepSeek V4.1 Flash | GPT 6 Luna (low/medium) | Flash has the best headroom; Luna is a more polished general fallback. |
| Tests | GLM-5.3-Flash | DeepSeek V4.1 Flash | Strong reasoning per cost; use V4 Pro / Haiku when correctness is critical. |
| Research | GPT 6 Luna | Claude Haiku 5.5 (low/medium) | Good synthesis; browser/web tooling is separate. Use Qwen3.8 Max only for especially hard analysis. |
| GitHub lookups | DeepSeek V4.1 Flash | GPT 6 Luna | The lookup itself needs GitHub/web tools; these summarize results affordably. |
| Scraping / extraction | Qwen3.8 Flash | DeepSeek V4.1 Flash | Structured extraction, long inputs; no claim of measured tool-call reliability. |
| Summarising | MiMo-V2.6-Flash | DeepSeek V4.1 Flash | High allowance and context; use Haiku when concise prose is more important. |
| Log triage | DeepSeek V4.1 Flash | MiMo-V2.6-Flash | Cheap long-context pattern analysis; classify individual snippets with a free model if acceptable. |
| Classification | DeepSeek V4.1 Flash | GLM-5.3-Flash | Low token use and high allowance; use explicit schema/validation outside the model. |
| Code review | GPT 6 Luna (low/medium) | GLM-5.3-Flash | Strong review at moderate allowance; use Kimi K3.1 Pro or Haiku for high-stakes second opinions. |

### Avoid for routine, high-volume requests

- **Kimi K3 / K3.1 Pro, GLM-5.3, Step 5 Preview, Qwen3.8 Max, Grok 4.7:** lowest displayed request headroom per 5h (110–430 typical); reserve for cases where you explicitly need their quality/style.
- **DeepSeek V4 Pro:** only ~1,050 requests/5h, much less headroom than Flash.
- **Claude Haiku 5.5 at max effort or above 100K context:** quality can be useful, but high effort is slow and long context uses a higher token tier.
- Do not infer request counts from model names alone: Go bills according to input, output, cached tokens, peak periods and context tier.

## What I could not verify

- Exact live API catalog response and metadata were not directly fetched from the authenticated endpoint; the official public docs/Console catalog were used. Some catalog rows can be stale or vary by plan/region.
- Public benchmarks do not test OpenCode Go’s exact routed endpoint for tool-call reliability, repository-edit success, test-writing success, web extraction, or log classification. Recommendations map available general benchmarks and prices to tasks, not task-specific measured win rates.
- Speed is provider-side benchmark evidence; Go routing, queueing, region and request length can change latency. Qwen3.8 Flash context reports conflict (Qwen Cloud lists 1M while AA’s newer “Flash-Next” entry lists 256K); verify Go’s live model metadata before relying on huge prompts.

## Sources

- [OpenCode Go guide (catalog, allowances, auth, model IDs)](https://opencode.ai/docs/console/go/)
- [OpenCode Zen guide and pay-as-you-go pricing](https://opencode.ai/docs/zen/)
- [OpenCode Console model catalog and free pricing](https://opencode.ai/docs/console/models/)
- [OpenCode provider connection docs](https://opencode.ai/docs/providers/)
- [Artificial Analysis: DeepSeek V4.1 Flash](https://artificialanalysis.ai/models/deepseek-v4-1-flash)
- [Artificial Analysis: GLM-5.3 Flash](https://artificialanalysis.ai/models/glm-5-3-flash)
- [Artificial Analysis: Qwen3.8 Flash](https://artificialanalysis.ai/models/qwen3-8-flash-next)
- [Qwen Cloud model context specifications](https://docs.qwencloud.com/developer-guides/getting-started/text-generation-models)
- [Artificial Analysis: MiMo-V2.6 Flash](https://artificialanalysis.ai/models/mimo-v2-6-flash)
- [Artificial Analysis: MiniMax M3](https://artificialanalysis.ai/models/minimax-m3)
- [Artificial Analysis: GPT 6 Luna](https://artificialanalysis.ai/models/gpt-6-luna)
- [Artificial Analysis: Claude Haiku 5.5](https://artificialanalysis.ai/models/claude-haiku-5-5)
- [Artificial Analysis: DeepSeek V4 Pro](https://artificialanalysis.ai/models/deepseek-v4-pro)
- [Artificial Analysis: GLM-5.3](https://artificialanalysis.ai/models/glm-5-3)
- [Artificial Analysis: Kimi K3](https://artificialanalysis.ai/models/kimi-k3)
- [Artificial Analysis: Kimi K3.1 Pro](https://artificialanalysis.ai/models/kimi-k3-1-pro)
- [Artificial Analysis: Qwen3.6 Plus](https://artificialanalysis.ai/models/qwen3-6-plus)

> **Owner, 2026-12-07:** OpenCode is used only for the cheap open models; the GPT/Claude picks below are superseded by the global rule.

> **Owner, 2026-12-07 (later):** helpers use only DeepSeek V4.1 Flash, then Qwen3.8 Flash; GLM-5.3-Flash and MiMo dropped (verbose, smaller limits, slow on long tasks).
