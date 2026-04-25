import json
import os
from datetime import date, datetime, timedelta

DATA_DIR = "sprint_data"


def _ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _sprint_file(sprint_name: str) -> str:
    return os.path.join(DATA_DIR, f"{sprint_name}_updates.json")


def _meta_file(sprint_name: str) -> str:
    return os.path.join(DATA_DIR, f"{sprint_name}_meta.json")


def get_all_sprints() -> list:
    """Return list of all sprint names from data directory."""
    _ensure_dir()
    sprints = []
    for fname in sorted(os.listdir(DATA_DIR)):
        if fname.endswith("_meta.json"):
            sprints.append(fname.replace("_meta.json", ""))
    return sprints


def save_sprint_meta(sprint_name: str, meta: dict):
    """Save sprint metadata (goal, dates)."""
    _ensure_dir()
    with open(_meta_file(sprint_name), "w") as f:
        json.dump(meta, f, indent=2)


def load_sprint_meta(sprint_name: str) -> dict:
    """Load sprint metadata."""
    path = _meta_file(sprint_name)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {}


def save_update(sprint_name: str, entry: dict):
    """Append a standup update to the sprint log."""
    _ensure_dir()
    updates = load_sprint_updates(sprint_name)
    updates.append(entry)
    with open(_sprint_file(sprint_name), "w") as f:
        json.dump(updates, f, indent=2)


def load_sprint_updates(sprint_name: str) -> list:
    """Load all updates for a sprint."""
    path = _sprint_file(sprint_name)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return []


def export_daily_digest(sprint_name: str, target_date: str) -> str:
    """Export a plain-text daily digest for a given date."""
    updates = load_sprint_updates(sprint_name)
    day_updates = [u for u in updates if u["date"] == target_date]
    meta = load_sprint_meta(sprint_name)

    lines = [
        f"=== DAILY STANDUP DIGEST ===",
        f"Sprint: {sprint_name}",
        f"Date: {target_date}",
        f"Sprint Goal: {meta.get('goal', 'N/A')}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"{'=' * 40}",
        ""
    ]

    if not day_updates:
        lines.append("No updates submitted for this date.")
    else:
        lines.append(f"TEAM UPDATES ({len(day_updates)} members)\n")
        for u in day_updates:
            status_map = {"On Track": "[ON TRACK]", "At Risk": "[AT RISK]", "Blocked": "[BLOCKED]"}
            lines += [
                f"--- {u['name']} {status_map.get(u['status'], '')} ---",
                f"Yesterday : {u['yesterday']}",
                f"Today     : {u['today']}",
                f"Blockers  : {u['blockers'] or 'None'}",
                f"Progress  : {u['tasks_done']}/{u['tasks_total']} tasks",
                ""
            ]

        # Summary stats
        total_done = sum(u["tasks_done"] for u in day_updates)
        total_tasks = sum(u["tasks_total"] for u in day_updates)
        statuses = [u["status"] for u in day_updates]
        lines += [
            f"{'=' * 40}",
            "SUMMARY",
            f"On Track : {statuses.count('On Track')}",
            f"At Risk  : {statuses.count('At Risk')}",
            f"Blocked  : {statuses.count('Blocked')}",
            f"Tasks    : {total_done}/{total_tasks} done",
        ]

    return "\n".join(lines)


def export_weekly_digest(sprint_name: str) -> str:
    """Export a plain-text weekly digest for the past 7 days."""
    updates = load_sprint_updates(sprint_name)
    meta = load_sprint_meta(sprint_name)

    today = date.today()
    week_dates = [(today - timedelta(days=i)).isoformat() for i in range(7)]
    week_updates = [u for u in updates if u["date"] in week_dates]

    lines = [
        f"=== WEEKLY STANDUP DIGEST ===",
        f"Sprint: {sprint_name}",
        f"Sprint Goal: {meta.get('goal', 'N/A')}",
        f"Period: {week_dates[-1]} to {week_dates[0]}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"{'=' * 40}",
        ""
    ]

    if not week_updates:
        lines.append("No updates in the past 7 days.")
        return "\n".join(lines)

    # Group by date
    for d in week_dates:
        day_updates = [u for u in week_updates if u["date"] == d]
        if not day_updates:
            continue
        lines.append(f"\n📅 {d} ({len(day_updates)} updates)")
        lines.append("-" * 30)
        for u in day_updates:
            lines += [
                f"  {u['name']} [{u['status']}]",
                f"    Done    : {u['yesterday']}",
                f"    Plan    : {u['today']}",
                f"    Blockers: {u['blockers'] or 'None'}",
                f"    Tasks   : {u['tasks_done']}/{u['tasks_total']}",
                ""
            ]

    # Weekly summary stats
    all_statuses = [u["status"] for u in week_updates]
    total_done = sum(u["tasks_done"] for u in week_updates)
    total_tasks = sum(u["tasks_total"] for u in week_updates)
    unique_members = list(set(u["name"] for u in week_updates))

    lines += [
        f"\n{'=' * 40}",
        "WEEKLY SUMMARY",
        f"Active Members : {', '.join(unique_members)}",
        f"Total Updates  : {len(week_updates)}",
        f"On Track       : {all_statuses.count('On Track')}",
        f"At Risk        : {all_statuses.count('At Risk')}",
        f"Blocked        : {all_statuses.count('Blocked')}",
        f"Tasks Done     : {total_done}/{total_tasks}",
        f"Completion     : {round(total_done/total_tasks*100, 1) if total_tasks else 0}%",
    ]

    return "\n".join(lines)
