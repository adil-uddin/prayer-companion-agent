# Build-Your-Own: Prayer Companion Agent

Paste the prompt below into your AI-powered IDE (Antigravity, Cursor, Windsurf, Claude Code, Copilot Chat, etc.) to build your own version of the class demo.

Feel free to tweak any part — especially the city defaults, the system prompt personality, or the stretch goals.

---

## 📋 THE PROMPT (copy everything below this line)

```
You are my pair programmer. Help me build a small AI agent from scratch, step by step.
I'm learning, so pause after each step and explain what you just did before moving on.
Do NOT dump the whole project in one response.

═══════════════════════════════════════════════════════════════
PROJECT: "Prayer Companion" — a command-line AI agent
═══════════════════════════════════════════════════════════════

GOAL
A simple Python CLI agent that answers questions about Islamic prayer
times by chaining tool calls. It uses Google Gemini (function calling)
and the free Aladhan Prayer Times API (no auth required).

Why this is a real AGENT (not just a chatbot with one tool):
  • It has multiple tools and picks between them
  • It CHAINS calls — uses the output of tool A to decide tool B
  • It reasons over tool results before it answers
  • The path it takes is different for different questions

═══════════════════════════════════════════════════════════════
TECH STACK
═══════════════════════════════════════════════════════════════
  • Python 3.10+
  • google-genai            (unified Gemini SDK: `from google import genai`)
  • requests                (HTTP calls to Aladhan)
  • python-dotenv           (load GEMINI_API_KEY from .env)
  • Standard library only otherwise (argparse, datetime, zoneinfo, json)

No web framework, no database, no frontend. ONE Python file.

═══════════════════════════════════════════════════════════════
FILE STRUCTURE
═══════════════════════════════════════════════════════════════
  prayer-companion/
  ├── prayer_companion.py    # the whole agent
  ├── requirements.txt
  ├── .env.example           # GEMINI_API_KEY=your-key-here
  └── README.md

═══════════════════════════════════════════════════════════════
THE 3 TOOLS
═══════════════════════════════════════════════════════════════

1) get_current_time(timezone: str) -> dict
   Local-only. Uses zoneinfo.ZoneInfo.
   Returns: { now, timezone, weekday }

2) get_prayer_times(city: str, country: str, date: str | None) -> dict
   Calls:  GET https://api.aladhan.com/v1/timingsByCity/{DD-MM-YYYY}
           params: city, country, method=2     # method 2 = ISNA
   Returns: { city, country, date, timings: {Fajr, Sunrise, Dhuhr, Asr,
             Maghrib, Isha}, timezone, source: "live" }

3) get_hijri_date(date: str | None) -> dict
   Calls:  GET https://api.aladhan.com/v1/gToH/{DD-MM-YYYY}
   Returns: { gregorian_date, hijri_date, hijri_date_short, source }

Note: Aladhan wants dates in DD-MM-YYYY, but our functions accept the
friendlier YYYY-MM-DD and convert internally. If date is None, use today.

═══════════════════════════════════════════════════════════════
ROBUSTNESS (important — this will run live in a classroom)
═══════════════════════════════════════════════════════════════
  • 5-second timeout on every live API call
  • On ANY error (timeout, bad JSON, HTTP 5xx, etc.) return a clear error dict.

═══════════════════════════════════════════════════════════════
THE AGENT LOOP
═══════════════════════════════════════════════════════════════
Maintain the conversation as a list[types.Content]. Each turn:

  1. client.models.generate_content(model="gemini-2.0-flash",
                                    contents=contents, config=config)
  2. Look at response.candidates[0].content.parts:
       • If there are function_call parts → execute each tool, wrap the
         result in types.Part(function_response=...), append to contents
         as a user turn, and LOOP.
       • If there is only text → that's the final answer. Print and exit.
  3. Cap at 8 turns just in case.

Print these trace lines so the loop is visible to the user:
  [USER]        the question
  [THINK]       any model text emitted alongside a tool call (optional)
  [TOOL CALL]   name(args-as-json)
  [TOOL RESULT] json of the return value
  [ANSWER]      final text

═══════════════════════════════════════════════════════════════
SYSTEM PROMPT FOR THE AGENT
═══════════════════════════════════════════════════════════════
Tell Gemini:
  • It is "Prayer Companion"
  • It has the 3 tools (with descriptions)
  • For "how long until X" or "have I missed X" questions it should:
      1. call get_prayer_times (response includes the timezone)
      2. call get_current_time with that timezone
      3. compute the difference and answer
  • Default to today if the user doesn't say a date
  • Be concise and friendly
  • Stop calling tools once it can answer
Also inject today's date into the system prompt so the model knows "now".

═══════════════════════════════════════════════════════════════
CLI
═══════════════════════════════════════════════════════════════
  python prayer_companion.py                        # interactive REPL
  python prayer_companion.py "your question here"   # one-shot
  python prayer_companion.py --quiet                # hide trace

═══════════════════════════════════════════════════════════════
DEMO QUERIES (your acceptance tests)
═══════════════════════════════════════════════════════════════
All four must work end-to-end, with the trace visible:

  1. "What are today's prayer times in Hyderabad, India?"
     → 1 tool call: get_prayer_times
  2. "How long until Maghrib in Hyderabad, India?"
     → 2 chained tools: get_prayer_times, then get_current_time
  3. "What's tomorrow's Fajr in Mecca, Saudi Arabia,
      and what Hijri date is that?"
     → 2 chained tools: get_prayer_times + get_hijri_date
  4. "If it's 6pm in London right now, have I missed Asr?"
     → tool + reasoning over its result

═══════════════════════════════════════════════════════════════
HOW TO WORK WITH ME (build plan)
═══════════════════════════════════════════════════════════════
Do these in order. PAUSE after each step and wait for me.

  Step 1. Scaffold the folder + empty files. Show me the tree.
  Step 2. Write requirements.txt and .env.example.
  Step 3. Implement the 3 tool functions (NO Gemini yet).
          Run each one directly with sample inputs. Show me the output.
  Step 4. Write the Gemini function-call declarations matching the tools.
  Step 5. Write the agent loop with the trace lines.
  Step 6. Wire up argparse with --quiet.
  Step 8. Run all 4 demo queries. Show me the full trace for each.
  Step 9. Write the README.

═══════════════════════════════════════════════════════════════
CONSTRAINTS
═══════════════════════════════════════════════════════════════
  • Keep everything in ONE Python file.
  • Do NOT add frameworks, servers, or databases.
  • Do NOT skip straight to the end — I want to learn each step.
  • When you hit a design choice, state it out loud before coding.
  • Comment the agent loop generously.

═══════════════════════════════════════════════════════════════
STRETCH GOALS (only after the core works)
═══════════════════════════════════════════════════════════════
  A. Add a 4th tool get_qibla_direction(city, country) using
     Aladhan's /qibla/{lat}/{lng}. You'll need to geocode the city first —
     another chained call, good practice.
  B. Add --trace-json <path> that writes the full tool trace to a JSONL
     file for later inspection.
  C. Swap Gemini for a local model via Ollama (same tool schema).
     Show that the agent logic is model-agnostic.
  D. Add pytest tests for the 3 tool functions, mocking requests.get.
  E. Give the agent MEMORY across turns in the REPL (not just within one
     query) so follow-ups like "and Isha?" work.

═══════════════════════════════════════════════════════════════
YOUR FIRST MESSAGE
═══════════════════════════════════════════════════════════════
Confirm you understood the plan in ONE short paragraph.
Then do Step 1 (scaffold the folder and empty files) and stop.
```

---

## 🎓 Notes for students

- **Get a free Gemini key** at https://aistudio.google.com/apikey before you start.
- If your IDE assistant tries to dump the whole project in one go, reply with: *"Stop. Go back to step N and walk me through it."*
- When a tool call fails, read the `[TOOL RESULT]` carefully — that's where bugs hide in agent code.
- Good signs your agent is working: different questions produce different sequences of `[TOOL CALL]` lines. Same sequence every time = you're not building an agent, you're building a workflow.

## 🛠️ Customization ideas

Try editing the prompt to build a different agent with the same shape:

- **Zakat Calculator** — tools for gold/silver prices + currency conversion + savings input
- **Ramadan Meal Planner** — tools for Suhoor/Iftar times + recipe lookup
- **Umrah Helper** — tools for flight search + hotel availability near the Haram + weather
- **Islamic Calendar** — tools for next Islamic holiday + moon phase + Hijri conversion

Replace the 3 tools in the prompt and leave everything else the same. The agent loop doesn't change.
