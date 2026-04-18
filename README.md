# Prayer Companion — Simple AI Agent Demo

A minimal AI agent that answers questions about Islamic prayer times by chaining tool calls.

Built on **Google Gemini** (function calling) + the free **Aladhan Prayer Times API**.

## What it shows

Unlike a one-shot `get_prayer_times(city)` wrapper — which is just function calling — this is a real agent because the model:

1. Picks from **multiple tools**
2. **Chains** calls (e.g. get prayer times → use the returned timezone → get current time → compute the difference)
3. Reasons over tool output before answering
4. Decides on its own when it's done

The trajectory is different for different questions — the hallmark of an agent.

## Setup

1. Get a free Gemini API key: https://aistudio.google.com/apikey
2. `cp .env.example .env` and paste your key
3. `pip install -r requirements.txt`

## Run

Interactive:

```bash
python prayer_companion.py
```

One-shot:

```bash
python prayer_companion.py "How long until Maghrib in Hyderabad, India?"
```

Hide the tool trace and only show the final answer:

```bash
python prayer_companion.py --quiet "How long until Maghrib in Hyderabad, India?"
```

## Good demo queries for the class

These progressively force more tool chaining, so the audience sees the agent "work":

1. **One-tool warm-up** — `What are today's prayer times in Hyderabad, India?`
   → just calls `get_prayer_times` once.

2. **Two-tool chain** — `How long until Maghrib in Hyderabad, India?`
   → calls `get_prayer_times` (gets the timezone), then `get_current_time`, then computes.

3. **Different two-tool chain** — `What's tomorrow's Fajr in Mecca, Saudi Arabia, and what Hijri date is that?`
   → `get_prayer_times` + `get_hijri_date`.

4. **Reasoning over tools** — `If it's 6pm in London right now, have I missed Asr?`
   → `get_prayer_times`, then compares the returned Asr time to 6pm and explains.

## How it works

Three tools:

| Tool | Source |
|---|---|
| `get_current_time(timezone)` | Python `datetime` + `zoneinfo` (local) |
| `get_prayer_times(city, country, date)` | Aladhan `/v1/timingsByCity` — method 2 (ISNA) |
| `get_hijri_date(date)` | Aladhan `/v1/gToH` |

The agent loop (in `run_agent`):

1. Send the user's question to Gemini.
2. If Gemini returns one or more `function_call` parts, execute them and send the results back.
3. Repeat until Gemini returns plain text — that's the final answer.

Each live API call has a **5-second timeout** and automatically handles errors gracefully.

## Teaching notes

- Run with the default trace enabled the first time so students can *see* `[TOOL CALL]` → `[TOOL RESULT]` → `[TOOL CALL]` happening. This makes the "loop" tangible.
- Then run with `--quiet` to show how the experience feels to an end user — just a single, natural answer.
- If you point out slide 12 (function calling) during the demo, you can literally show the same `{"tool": ..., "args": {...}}` shape flowing through the real agent.

## Files

```
prayer-companion/
├── prayer_companion.py   # the whole agent (tools + loop + CLI)
├── requirements.txt      # google-genai, python-dotenv, requests
├── .env.example          # copy to .env and add your Gemini key
└── README.md             # this file
```
