import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2"  # Change to your preferred model: mistral, gemma2, phi3, etc.


def call_ollama(prompt: str, system_prompt: str = "") -> str:
    """Call local Ollama model and return response."""
    full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
    payload = {
        "model": MODEL,
        "prompt": full_prompt,
        "stream": False
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        return response.json().get("response", "No response from model.")
    except requests.exceptions.ConnectionError:
        return "❌ Cannot connect to Ollama. Run `ollama serve` and ensure the model is pulled."
    except requests.exceptions.Timeout:
        return "❌ Request timed out. Try again."
    except Exception as e:
        return f"❌ Error: {str(e)}"


def _format_updates(updates: list) -> str:
    """Format updates list into readable text for prompts."""
    lines = []
    for u in updates:
        lines.append(
            f"- {u['name']} [{u['status']}] on {u['date']}:\n"
            f"  Yesterday: {u['yesterday']}\n"
            f"  Today: {u['today']}\n"
            f"  Blockers: {u['blockers'] or 'None'}\n"
            f"  Tasks: {u['tasks_done']}/{u['tasks_total']} completed"
        )
    return "\n".join(lines)


def summary_agent(updates: list, sprint_name: str) -> str:
    """Agent 1: Summarizes all team standup updates."""
    system_prompt = """You are an Agile team assistant that summarizes daily standup updates.
    Write concise, clear summaries that highlight what the team accomplished, 
    what they plan to do, and the overall team momentum.
    Use bullet points and keep it scannable for busy engineering managers."""

    updates_text = _format_updates(updates)

    prompt = f"""Summarize the following standup updates for {sprint_name}:

{updates_text}

Please provide:
1. **Overall Team Status** - One sentence on team health
2. **Key Accomplishments** - What got done (bullet points)
3. **Today's Focus** - What the team is working on
4. **Team Momentum** - Brief assessment of sprint velocity
5. **Action Items** - Any follow-ups needed

Keep it concise and actionable."""

    return call_ollama(prompt, system_prompt)


def blocker_detector(updates: list, sprint_name: str) -> str:
    """Agent 2: Detects and prioritizes blockers from updates."""
    system_prompt = """You are an expert Scrum Master and blocker resolution specialist.
    Analyze standup updates to identify, categorize, and prioritize blockers.
    Suggest concrete resolution steps for each blocker.
    Be specific and actionable."""

    updates_text = _format_updates(updates)

    # Filter to only those with blockers or at risk/blocked status
    blockers_present = [u for u in updates if u.get("blockers") or u["status"] in ["At Risk", "Blocked"]]

    if not blockers_present:
        return "✅ **No blockers detected!** All team members are on track."

    blocked_text = _format_updates(blockers_present)

    prompt = f"""Analyze these standup updates from {sprint_name} and identify all blockers:

{blocked_text}

Please provide:
1. **Critical Blockers** (must resolve today) — with owner and suggested resolution
2. **At-Risk Items** (may become blockers) — with preventive actions
3. **Dependencies** — any cross-team or external dependencies causing delays
4. **Recommended Actions** — specific steps the Scrum Master should take
5. **Escalations Needed** — anything that requires management attention

Be specific about who is blocked, what is blocking them, and how to fix it."""

    return call_ollama(prompt, system_prompt)


def sprint_progress_estimator(updates: list, sprint_name: str, sprint_meta: dict = None) -> str:
    """Agent 3: Estimates sprint completion and velocity."""
    system_prompt = """You are an expert Agile coach specializing in sprint forecasting and velocity analysis.
    Analyze team progress data to estimate sprint completion likelihood.
    Use data-driven insights to provide honest, helpful forecasts."""

    updates_text = _format_updates(updates)

    # Compute aggregate stats
    total_done = sum(u["tasks_done"] for u in updates)
    total_tasks = sum(u["tasks_total"] for u in updates)
    blocked_count = sum(1 for u in updates if u["status"] == "Blocked")
    at_risk_count = sum(1 for u in updates if u["status"] == "At Risk")
    on_track_count = sum(1 for u in updates if u["status"] == "On Track")
    completion_pct = round((total_done / total_tasks * 100), 1) if total_tasks else 0

    meta_text = ""
    if sprint_meta:
        meta_text = f"""
Sprint Goal: {sprint_meta.get('goal', 'N/A')}
Sprint Start: {sprint_meta.get('start', 'N/A')}
Sprint End: {sprint_meta.get('end', 'N/A')}"""

    prompt = f"""Estimate sprint progress and completion for {sprint_name}:
{meta_text}

Team Stats:
- Total tasks completed: {total_done}/{total_tasks} ({completion_pct}%)
- Team members On Track: {on_track_count}
- Team members At Risk: {at_risk_count}
- Team members Blocked: {blocked_count}

Individual Updates:
{updates_text}

Please provide:
1. **Sprint Health Score** — Rate 1-10 with justification
2. **Completion Forecast** — Will the sprint goal be met? What % likely?
3. **Velocity Analysis** — Current pace vs needed pace
4. **Risk Factors** — Top 3 things that could derail the sprint
5. **Recommendations** — What should the team do to stay on track?
6. **Scope Adjustment** — Should any items be moved to next sprint?

Be honest even if the forecast is not positive."""

    return call_ollama(prompt, system_prompt)
