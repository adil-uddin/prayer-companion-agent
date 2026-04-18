"""
Prayer Companion — a simple AI agent demo.

Built on Gemini (function calling) + Aladhan Prayer Times API.
Showcases the agent loop: Think → Tool → Think → Tool → Answer.

Run:
    python prayer_companion.py
    python prayer_companion.py "How long until Maghrib in Hyderabad, India?"
    python prayer_companion.py --quiet  # hide THINK/TOOL trace
"""

import os
import sys
import json
import argparse
import datetime as dt
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types


# -----------------------------------------------------------------------------
# CONFIG
# -----------------------------------------------------------------------------
ALADHAN_BASE = "https://api.aladhan.com/v1"
CALC_METHOD = 2  # 2 = ISNA (North America)
GEMINI_MODEL = "gemini-3-flash-preview"
HTTP_TIMEOUT = 5


# -----------------------------------------------------------------------------
# TOOL IMPLEMENTATIONS
# -----------------------------------------------------------------------------
# Each tool is a plain Python function. The agent will call these via Gemini's
# function-calling mechanism. Keep return values small, structured, and JSON-
# serializable so the model can reason over them easily.


def get_current_time(timezone: str) -> dict:
    """Current time for an IANA timezone."""
    try:
        tz = ZoneInfo(timezone)
    except Exception:
        res = {
            "error": f"Unknown timezone '{timezone}'. Use IANA format like 'Asia/Kolkata'."
        }
        print(f"Tool get_current_time output: {res}")
        return res
    now = dt.datetime.now(tz)
    res = {
        "now": now.strftime("%Y-%m-%d %H:%M:%S"),
        "timezone": timezone,
        "weekday": now.strftime("%A"),
    }
    print(f"Tool get_current_time output: {res}")
    return res


def get_prayer_times(city: str, country: str, date: str | None = None) -> dict:
    """Five daily prayer times + sunrise, for a city on a given date. Also returns the timezone."""
    if not date:
        date = dt.date.today().isoformat()
    try:
        y, m, d = date.split("-")
        aladhan_date = f"{d}-{m}-{y}"  # Aladhan wants DD-MM-YYYY in the path
    except ValueError:
        res = {"error": f"Date must be YYYY-MM-DD, got '{date}'"}
        print(f"Tool get_prayer_times output: {res}")
        return res

    url = f"{ALADHAN_BASE}/timingsByCity/{aladhan_date}"
    params = {"city": city, "country": country, "method": CALC_METHOD}
    try:
        r = requests.get(url, params=params, timeout=HTTP_TIMEOUT)
        r.raise_for_status()
        data = r.json()["data"]
        wanted = ("Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha")
        res = {
            "city": city,
            "country": country,
            "date": date,
            "timings": {k: v for k, v in data["timings"].items() if k in wanted},
            "timezone": data["meta"]["timezone"],
            "source": "live",
        }
        print(f"Tool get_prayer_times output: {res}")
        return res
    except (requests.RequestException, KeyError, ValueError) as e:
        res = {"error": f"live API failed ({e.__class__.__name__}): {e}"}
        print(f"Tool get_prayer_times output: {res}")
        return res


def get_hijri_date(date: str | None = None) -> dict:
    """Convert a Gregorian date (YYYY-MM-DD) to the Islamic (Hijri) calendar."""
    if not date:
        date = dt.date.today().isoformat()
    try:
        y, m, d = date.split("-")
        aladhan_date = f"{d}-{m}-{y}"
    except ValueError:
        res = {"error": f"Date must be YYYY-MM-DD, got '{date}'"}
        print(f"Tool get_hijri_date output: {res}")
        return res

    url = f"{ALADHAN_BASE}/gToH/{aladhan_date}"
    try:
        r = requests.get(url, timeout=HTTP_TIMEOUT)
        r.raise_for_status()
        h = r.json()["data"]["hijri"]
        res = {
            "gregorian_date": date,
            "hijri_date": f"{int(h['day'])} {h['month']['en']} {h['year']} AH",
            "hijri_date_short": h["date"],
            "source": "live",
        }
        print(f"Tool get_hijri_date output: {res}")
        return res
    except (requests.RequestException, KeyError, ValueError) as e:
        res = {"error": f"live API failed ({e.__class__.__name__}): {e}"}
        print(f"Tool get_hijri_date output: {res}")
        return res


# -----------------------------------------------------------------------------
# TOOL REGISTRY
# -----------------------------------------------------------------------------
TOOL_IMPLS = {
    "get_current_time": get_current_time,
    "get_prayer_times": get_prayer_times,
    "get_hijri_date": get_hijri_date,
}

# Tool schemas exposed to Gemini.
TOOL_DECLS = [
    {
        "name": "get_current_time",
        "description": "Return the current date and time in a given IANA timezone.",
        "parameters": {
            "type": "object",
            "properties": {
                "timezone": {
                    "type": "string",
                    "description": "IANA timezone, e.g. 'Asia/Kolkata', 'Asia/Riyadh', 'Europe/London'.",
                }
            },
            "required": ["timezone"],
        },
    },
    {
        "name": "get_prayer_times",
        "description": (
            "Return the five daily Islamic prayer times (Fajr, Dhuhr, Asr, Maghrib, Isha) "
            "plus Sunrise for a given city, country, and date. Also returns the city's "
            "IANA timezone so you can combine it with get_current_time."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "City name, e.g. 'Hyderabad'.",
                },
                "country": {
                    "type": "string",
                    "description": "Country name, e.g. 'India'.",
                },
                "date": {
                    "type": "string",
                    "description": "Date in YYYY-MM-DD. Defaults to today.",
                },
            },
            "required": ["city", "country"],
        },
    },
    {
        "name": "get_hijri_date",
        "description": "Convert a Gregorian date to the Islamic (Hijri) calendar.",
        "parameters": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Gregorian date in YYYY-MM-DD. Defaults to today.",
                },
            },
        },
    },
]


SYSTEM_PROMPT = """You are "Prayer Companion", a helpful assistant that answers questions about Islamic prayer times.

You have three tools:
  - get_current_time: current time in an IANA timezone
  - get_prayer_times: prayer times for a city + country + date (also returns the timezone)
  - get_hijri_date:   convert a Gregorian date to the Hijri (Islamic) calendar

How to work:
  - For "how long until X prayer" or "have I missed X" questions:
      1) call get_prayer_times (the response includes the city's timezone)
      2) call get_current_time with that timezone
      3) compute the difference and answer
  - If the user doesn't say a date, use today.
  - If the user gives a city but not a country, ask only if it's truly ambiguous; otherwise make a sensible guess.
  - Be concise and friendly. After you have the info, give one short paragraph plus the key times.
  - Do not call tools you don't need. Stop calling tools once you can answer.
"""


# -----------------------------------------------------------------------------
# AGENT LOOP
# -----------------------------------------------------------------------------
def run_agent(
    query: str, *, verbose: bool = True, max_turns: int = 8
) -> str | None:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        sys.exit("ERROR: set GEMINI_API_KEY in .env or your environment.")

    client = genai.Client(api_key=api_key)
    today = dt.date.today().isoformat()

    config = types.GenerateContentConfig(
        tools=[types.Tool(function_declarations=TOOL_DECLS)],
        system_instruction=SYSTEM_PROMPT + f"\nToday is {today}.",
    )

    # Manage the conversation history manually so we can see each step.
    contents: list[types.Content] = [
        types.Content(role="user", parts=[types.Part(text=query)])
    ]

    if verbose:
        print(f"\n[USER] {query}")

    for turn in range(max_turns):
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=config,
        )

        candidate = response.candidates[0]
        parts = candidate.content.parts or []

        # Collect function calls (Gemini may emit several in parallel).
        fn_calls = [p.function_call for p in parts if getattr(p, "function_call", None)]

        # Also collect any textual commentary — sometimes the model "thinks out loud".
        thoughts = "".join(p.text for p in parts if getattr(p, "text", None))

        if verbose and thoughts.strip():
            print(f"  [THINK] {thoughts.strip()}")

        if not fn_calls:
            # Final answer
            if verbose:
                print(f"\n[ANSWER] {thoughts.strip()}\n")
            else:
                print(thoughts.strip())
            return thoughts.strip()

        # Append model turn (with its function_call parts) to history.
        contents.append(candidate.content)

        # Execute each tool call and collect responses.
        response_parts = []
        for fc in fn_calls:
            name = fc.name
            args = dict(fc.args) if fc.args else {}
            if verbose:
                print(f"  [TOOL CALL] {name}({json.dumps(args)})")
            impl = TOOL_IMPLS.get(name)
            try:
                result = impl(**args) if impl else {"error": f"unknown tool: {name}"}
            except TypeError as e:
                result = {"error": f"bad arguments for {name}: {e}"}
            if verbose:
                print(f"  [TOOL RESULT] {json.dumps(result)}")
            response_parts.append(
                types.Part(
                    function_response=types.FunctionResponse(
                        name=name, response={"result": result}
                    )
                )
            )

        # Append tool results as a user turn so the model can observe them.
        contents.append(types.Content(role="user", parts=response_parts))

    print("[WARN] max turns reached without a final answer")
    return None


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------
def main():
    load_dotenv()
    p = argparse.ArgumentParser(
        description="Prayer Companion — a Gemini + Aladhan agent demo"
    )
    p.add_argument("query", nargs="*", help="question to ask (interactive if omitted)")
    p.add_argument("--quiet", action="store_true", help="hide the [THINK]/[TOOL] trace")
    args = p.parse_args()

    verbose = not args.quiet

    if args.query:
        run_agent(" ".join(args.query), verbose=verbose)
        return

    print("Prayer Companion  ·  type 'quit' to exit\n")
    while True:
        try:
            q = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not q:
            continue
        if q.lower() in ("quit", "exit"):
            break
        run_agent(q, verbose=verbose)


if __name__ == "__main__":
    main()
