# OpenCode Go research (checked 2026-12-08)

## Findings and caveats

**Go today.** The current [official Go guide](https://opencode.ai/docs/console/go/) says Go costs $10/month. All the paid models you use on Go share one allowance, and switching models draws from the same allowance. A model's monthly limit only says how far that allowance goes if you use that model alone: $1.50 of usage on a $15 model uses 10% of the monthly allowance, and so does $6 on a $60 model. The 5-hour limit is 20% of the monthly allowance (the window starts at first use and lasts five hours), the weekly limit is 50% and resets Monday 00:00 UTC, and the monthly allowance resets when a new paid period starts. The earlier "separate pool per model" reading still circulates and is wrong. Go estimates are typical-workload estimates only and OpenCode says they may change.

**Connect / IDs.** Subscribe in OpenCode Console, then in OpenCode TUI run `/connect`, choose **OpenCode**, and sign in to the same OpenCode account; `/models` lists eligible Go models. Set a model as `opencode-go/<model-id>` (e.g. `opencode-go/deepseek-v4.1-flash`). The machine’s existing Zen login is a separate pay-as-you-go provider credential; it does not itself activate Go. [Go docs](https://opencode.ai/docs/console/go/), [Providers](https://opencode.ai/docs/providers/).

**Zen free models.** Zen is pay-as-you-go, but the models explicitly marked Free have $0 input/output/cache rates and do not require a positive balance. Paid Zen models require credits; Zen's auto-reload can buy $20 when balance drops below $5 unless disabled. This distinction is separate from Go’s allowance. [Zen docs and pricing](https://opencode.ai/docs/zen/), [Console free-model rates](https://opencode.ai/docs/console/models/).

## Go Plus and the 2026-12-10 cap

Go Plus exists alongside Go: Go is $10 + VAT ($12.10 including 21% VAT), while Go Plus is $40 + VAT ($48.40 including 21% VAT). The console usage page says Go Plus provides 2× the allowance on most models and 3×–4× on a few; no GLM-5.3 multiplier was observed (checked 2026-12-10).

On 2026-12-10, Go weekly usage reached about 94%. GLM-5.3 accounted for $56.62 that week, about 57% of the weekly cap, so the earlier “<1% used” note from 2026-12-08 is stale. Decision (owner, 2026-12-10): stay on Go and reassess Go Plus if the weekly cap blocks work again in 2 of the next 3 weeks.

## Current Go catalog and estimated requests

The model IDs below come from the current Go catalog. “Monthly limit” is how far the one shared allowance goes on that model alone; multiply by 0.2 for the 5-hour and 0.5 for the weekly limit. The Go page separately provides estimated request counts for typical usage. To keep the matrix readable, estimates are formatted `5h / week / month`; exact model requests differ with prompt/output sizes and reasoning. Estimates are shown only where the limit is unchanged from the 2026-12-07 check, so a "-" means they are stale.

| Current model | ID | Monthly limit | Est. requests 5h / week / month |
|---|---|---:|---:|
| Claude Haiku 5.5 | `claude-haiku-5-5` | $15 | - |
| DeepSeek V4.1 Flash | `deepseek-v4.1-flash` | $100 | - |
| DeepSeek V4 Pro | `deepseek-v4-pro` | $15 | - |
| Gemini 4 Argon | `gemini-4-argon` | $15 | - |
| GLM-5.3 | `glm-5.3` | $200 | - |
| GLM-5.3-Flash | `glm-5.3-flash` | $60 | 6,320 / 15,790 / 31,580 |
| GLM-5.4 | `glm-5.4` | $15 | - |
| GPT 5.6 Luna | `gpt-5.6-luna` | $15 | - |
| GPT 6 Luna | `gpt-6-luna` | $15 | - |
| Grok 4.7 | `grok-4.7` | $15 | - |
| Hy4 | `hy4` | $60 | - |
| Hy4 flash | `hy4-flash` | $100 | - |
| Kimi K3 | `kimi-k3` | $15 | 110 / 250 / 490 |
| Kimi K3.1 Pro | `kimi-k3.1-pro` | $60 | - |
| LongCat 2.5 | `longcat-2.5` | $60 | - |
| MiMo-V2.6-Flash | `mimo-v2.6-flash` | $60 | 30,100 / 75,200 / 150,400 |
| MiMo-V2.6-Pro | `mimo-v2.6-pro` | $15 | - |
| MiniMax M3 | `minimax-m3` | $60 | 3,200 / 8,000 / 16,000 |
| MiniMax M3.1 Flash | `minimax-m3.1-flash` | $20 | - |
| MiniMax M4 | `minimax-m4` | $15 | - |
| Muse Spark 1.2 Contributor* | `muse-spark-1.2-contributor` | $60 | - |
| Muse Spark 1.3 Contributor* | `muse-spark-1.3-contributor` | $60 | - |
| Qwen3.7 Plus | `qwen3.7-plus` | $60 | 4,300 / 10,800 / 21,600 |
| Qwen3.8 Flash | `qwen3.8-flash` | $30 | - |
| Qwen3.8 Max | `qwen3.8-max` | $15 | - |
| Qwen4 Max | `qwen4-max` | $15 | - |
| Step 5 | `step-5` | $60 | - |
| Beam Contributor Free†‡ | `beam-contributor-free` | free | unlimited advertised |
| Iceman Contributor Free†‡ | `iceman-contributor-free` | free | unlimited advertised |
| SubQ Savant 1.4 Free† | `subq-savant-1.4-free` | free | unlimited advertised |

* Requires opting into endpoints that may train on request data, and limited regions. † Availability/region/time limited (LongCat 2.5 needs Global regions). ‡ “Unlimited” is the displayed estimate; practical service limits/availability can still apply. The model catalog and estimates are live, and docs sometimes lag API data: for definitive current IDs/limits, request `https://opencode.ai/inference/go/v1/models` after login. The current guide sometimes describes catalog names without spelling model IDs in its prose; IDs above follow the live catalog naming. [Official Go guide](https://opencode.ai/docs/console/go/).

## Usage tracking

Models by the limit (owner, 2026-12-08): from 50 % of the allowance GLM-5.3 and Qwen3.7 Plus give way to DeepSeek V4.1 Flash, from 75 % GLM-5.3 Flash and Qwen3.8 Flash too (`GO_SAVER` in agent-usage; routes, handoffs and the watchdog all apply it).

`agent-usage` reads Go usage itself: token counts come from OpenCode's local database (`~/.local/share/opencode/opencode.db`), priced at the list prices in OpenCode's models cache (`~/.cache/opencode/models.json`), and summed as a share of the one shared allowance (the limits live in `providers.json` under `usage.limits`). It shows as the `opencode` row, and routes skip Go once it nears its threshold. Known gaps: the month is the last 30 days, the 5-hour window rolls, and peak-hour prices are not counted. On 2026-12-08 DeepSeek V4.1 Flash had used about $0.56 of its $100, under 1% of the allowance, so Go was barely used.

## Capacity check (2026-12-08)

From OpenCode's own token counts: all OpenCode traffic of the last 3 days (864 requests, free and Go), priced as if it all ran on one model, would use these shares of Go's weekly allowance:

| Model | Share of weekly cap | Est. requests / 5h |
|---|---:|---:|
| GLM-5.3 | 30.5 % | ~1,100 |
| Qwen3.7 Plus | 20.8 % | ~1,700 |
| GLM-5.3 Flash | 11.5 % | ~3,000 |
| DeepSeek V4.1 Flash | 2.8 % | ~12,000 |
| Hy4 Flash | 1.6 % | ~22,000 |

So the allowance can carry the mix; `agent-usage` skips Go near its threshold anyway.

## Cost, speed, context, likely fit

OpenCode computes Go usage against the one shared allowance using token-equivalent costs. Low-cost models buy more request-equivalents. Provider token prices below are the published regular prices where exposed; estimates are not per-request promises. Artificial Analysis throughput is model/provider benchmark data and does **not** guarantee the OpenCode route’s latency. No credible, comparable public benchmark could establish web-scraping or tool-call reliability per Go route, so those fit judgments are conservative heuristics, not measured pass rates.

| Model | Go allowance / relative drain | Context and speed evidence | Best use / caution |
|---|---|---|---|
| DeepSeek V4.1 Flash | $100 limit; high headroom (2.8 % of Go's weekly cap in the 2026-12-08 check). $0.15/$0.60 per million input/output off peak, peak doubles. | 1M context; Artificial Analysis reports 221–243 tok/s depending mode and ~0.82s first answer for non-reasoning; reasoning modes take longer. | Best default for light coding, tests, triage, extraction/classification; use non-reasoning for simple tasks. Strong value; inspect outputs on delicate changes. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/deepseek-v4-1-flash) |
| GLM-5.3-Flash | $60; very high request estimate 6,320/5h. $0.15/$0.50 per million. | 1M context; AA speed page shows 54–69 tok/s across updated snapshots; ~97s TTFT on one snapshot. | Allowed (owner, 2026-12-08) for extra second-opinion reviews: good all-round, SWE-bench 92.0 % (Vals), but slow first token (64.8 s). Can be verbose. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/glm-5-3-flash) |
| Qwen3.8 Flash | $30. $0.15/$0.47 per million. | Qwen’s official cloud page lists 1M context; AA snapshot for “Flash-Next” shows 89 tok/s and 101.8s first answer, but a separate AA entry reports 256K. Serving/model revision differs; verify the exact Go metadata. | Kept off (owner, 2026-12-08): no longer used. [Go](https://opencode.ai/docs/console/go/) · [Qwen](https://docs.qwencloud.com/developer-guides/getting-started/text-generation-models) · [AA](https://artificialanalysis.ai/models/qwen3-8-flash-next) |
| Hy4 Flash | `hy4-flash`; $100 limit in the catalog. | Concise: 73.9M tokens on AA's run, cheapest ($0.056/task), but weak at terminal work (Terminal-Bench 4.1 11.8 %) and low AA non-hallucination rate (7.6 %). | Allowed (owner, 2026-12-08) for docs and notes; the main agent checks its docs. [Go](https://opencode.ai/docs/console/go/) |
| MiMo-V2.6-Flash | $60; 30,100 estimated requests/5h. | 1M context; AA 39 tok/s, 27.8s TTFT, 56.9 min per benchmark task; highly verbose in that test. | Extremely high allowance; cheap triage, summaries, extraction. Lengthy reasoning may spend time/output despite high limit. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/mimo-v2-6-flash) |
| MiniMax M3 | $60; 3,200 estimated requests/5h. | 1M context; AA ~122 tok/s; ~61–74s TTFT depending snapshot. | Fast outputs; short coding tasks, tests and summaries. Lower benchmark intelligence than stronger choices; M4 is now listed separately at $15. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/minimax-m3) |
| GPT 6 Luna | $15. Go price $0.10/$0.50 per million at ≤272K, more above. | 1M context per AA; ~89–103 tok/s; low/medium effort is substantially faster than max. | Reliable general-purpose coding, test writing, review/synthesis; set low/medium effort for routine work. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/gpt-6-luna) |
| Claude Haiku 5.5 | $15. Go pricing jumps 5× over 100K context. | 1M context; AA low effort ~2.1 minutes/task and 6.5s first answer; max effort is ~14.8 min and 178.7s. | Good concise research, summaries, classification and careful test/review at low/medium effort. Avoid max effort for bulk triage; >100K contexts drain faster. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/claude-haiku-5-5) |
| DeepSeek V4 Pro | $15; low headroom; off-peak $0.66/$1.98, peak doubles. | 1M context; AA ~79–83 tok/s; ~53s TTFT max; benchmark task 14.6–20.5 min. | More capable reasoning fallback, but kept off with the other strong models. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/deepseek-v4-pro) |
| GLM-5.3 | $200; $1.40/$4.40 per million. | 1M context; AA 71–85 tok/s, max effort ~23.9 min/task (low ~12.1). | Allowed (owner, 2026-12-08) for simple build parts and main-thread takeovers on Go: SWE-bench Verified 95.4 % (Vals), Terminal-Bench 4.1 41.2 %, best for long sessions. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/glm-5-3) |
| Kimi K3 / K3.1 Pro | K3 $15, K3.1 Pro $60. K3 $3/$15, K3.1 $2/$10 per million. | 1M context. K3.1 Pro AA ~31–33 tok/s and ~155–175s first answer. K3 low effort ~17–19 min/task. | Not used, like the other strong models. [Go](https://opencode.ai/docs/console/go/) · [AA K3](https://artificialanalysis.ai/models/kimi-k3) · [AA K3.1](https://artificialanalysis.ai/models/kimi-k3-1-pro) |
| Qwen3.8 Max | $15; $2/$6 per million. | AA lists 1M context, but comparable speed detail not verified. | Hard research/reasoning, but kept off per the owner's rule. [Go](https://opencode.ai/docs/console/go/) · [AA](https://artificialanalysis.ai/models/qwen3-8-max) |
| Qwen3.7 Plus / Qwen3.6 Plus | Current Go list includes 3.7 Plus; 3.6 Plus is absent. 3.7 Plus $60, 4,300/5h. | 3.6 Plus AA says 1M context, 56 tok/s, but is not listed currently. | Qwen3.7 Plus is allowed (owner, 2026-12-08) for research in long documents: MRCR-v2 91.7 %, AA-LCR 73.0 %, but weak at terminal work (Terminal-Bench 4.1 1.0 %). Do not assume 3.6 Plus is an active Go option. [Go](https://opencode.ai/docs/console/go/) · [AA 3.6](https://artificialanalysis.ai/models/qwen3-6-plus) |
| Zen free (`deepseek-v4.1-flash-free`, `mimo-v2.6-flash-free`, etc.) | Free, no Go allowance drain; transient free-tier availability. | Same named model family does not promise identical serving/context/limits. | Keep as no-cost fallback if present; never mistake Zen `opencode/<id>` for Go `opencode-go/<id>`. [Zen](https://opencode.ai/docs/zen/) · [free prices](https://opencode.ai/docs/console/models/) |

## Recommendation matrix (favoring endurance)

The first choice is the cheap, high-headroom model that is credible for the task; second is a different high-headroom fallback. The owner's rule (2026-12-08) now wins over this matrix: only five Go models are allowed, each for the work it does best — DeepSeek V4.1 Flash (tests, small fixes, bug-finding, research), Qwen3.7 Plus (research in long documents), Hy4 Flash (docs and notes), GLM-5.3 (simple build parts and main-thread takeovers on Go) and GLM-5.3 Flash (extra second-opinion reviews). Every other Go model stays off, including Qwen3.8 Flash. External web search/browser tools still do the actual browsing; a language model cannot scrape a site by itself without tools.

| Work | 1st choice | 2nd choice | Why / when to upgrade |
|---|---|---|---|
| Light coding | DeepSeek V4.1 Flash | GLM-5.3 | Flash has the best headroom; GLM-5.3 handles bounded implementation. |
| Tests | GLM-5.3-Flash | DeepSeek V4.1 Flash | Strong reasoning per cost; use V4 Pro / Haiku when correctness is critical. |
| Research | DeepSeek V4.1 Flash | Claude Haiku 5.5 (low/medium) | Good synthesis; browser/web tooling is separate. Use Qwen3.8 Max only for especially hard analysis. |
| GitHub lookups | DeepSeek V4.1 Flash | Gemini 4 Hydrogen | The lookup itself needs GitHub/web tools; these summarize results affordably. |
| Scraping / extraction | Qwen3.8 Flash | DeepSeek V4.1 Flash | Structured extraction, long inputs; no claim of measured tool-call reliability. |
| Summarising | MiMo-V2.6-Flash | DeepSeek V4.1 Flash | High allowance and context; use Haiku when concise prose is more important. |
| Log triage | DeepSeek V4.1 Flash | MiMo-V2.6-Flash | Cheap long-context pattern analysis; classify individual snippets with a free model if acceptable. |
| Classification | DeepSeek V4.1 Flash | GLM-5.3-Flash | Low token use and high allowance; use explicit schema/validation outside the model. |
| Code review | Routed cross-family reviewer | GLM-5.3-Flash for a second opinion | Strong review at moderate allowance; use Kimi K3.1 Pro or Haiku for high-stakes second opinions. |

### Avoid for routine, high-volume requests

- **Every Go model except the six allowed ones:** DeepSeek V4.1 Flash, Qwen3.7 Plus, Qwen3.8 Flash, Hy4 Flash, GLM-5.3 and GLM-5.3 Flash; all draw on the one shared allowance and the stronger ones use it many times faster. Qwen3.8 Flash is kept off (no longer used).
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

> **Owner, 2026-12-07 (later, superseded):** helpers used only DeepSeek V4.1 Flash, then Qwen3.8 Flash; GLM-5.3-Flash and MiMo were dropped then, but GLM-5.3 Flash is allowed again from 2026-12-08 and Qwen3.8 Flash is no longer used.

> **Owner, 2026-12-08:** all Go models share one allowance, so only five are used, each for what it does best: DeepSeek V4.1 Flash (tests, small fixes, bug-finding, research), Qwen3.7 Plus (research in long documents), Hy4 Flash (docs and notes), GLM-5.3 (simple build parts and main-thread takeovers on Go) and GLM-5.3 Flash (extra second-opinion reviews). Every other Go model stays off, including Qwen3.8 Flash. Main-thread takeovers go to OpenCode free first until its daily cap, then OpenCode Go on GLM-5.3; `agent-usage` tracks the shared allowance.

> **Owner, 2026-12-08 (later):** Qwen3.8 Flash is allowed again, for classification and structured extraction (`small`, in turns with DeepSeek V4.1 Flash). On the 3-day traffic check it would use 15.5 % of the weekly cap.

> **Owner, 2026-12-10:** `opencode/nemotron-3.5-lightning-free` and `opencode/nemotron-3.5-super-vl-free` are free fallbacks, the last tier of `small` and `research` only, for public or synthetic inputs only (not Go models; they use no Go allowance).
