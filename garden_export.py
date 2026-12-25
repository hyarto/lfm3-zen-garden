"""Export one simulated day (chronicle + diaries) as Markdown or a self-contained HTML zine."""
import html


def _day_data(db, day: int):
    chron = db.query("SELECT * FROM chronicles WHERE sim_day=?", (day,))
    events = db.list_events_for_day(day)
    diaries: dict[str, list[dict]] = {}
    for e in events:
        diaries.setdefault(e["resident_name"], []).append(e)
    return (chron[0] if chron else None), diaries


def _line(e: dict) -> str:
    return f"{e['sim_time']} @{e['zone_id']} — {e['action_detail']}" + (f" “{e['say']}”" if e["say"] else "")


def export_markdown(db, day: int) -> str:
    chron, diaries = _day_data(db, day)
    out = [f"# Zen Garden — Day {day}", ""]
    if chron:
        out += [f"## {chron['headline']}", "", chron["summary"], "", f"> {chron['poem']}", ""]
    for name, evs in sorted(diaries.items()):
        out += [f"## {name}", ""] + ["- " + _line(e).replace("\n", " ") for e in evs] + [""]
    return "\n".join(out)


def export_html(db, day: int) -> str:
    esc = html.escape
    chron, diaries = _day_data(db, day)
    body = [f"<h1>Zen Garden — Day {day}</h1>"]
    if chron:
        body.append(f"<h2>{esc(chron['headline'])}</h2><p>{esc(chron['summary'])}</p>"
                    f"<blockquote>{esc(chron['poem'])}</blockquote>")
    for name, evs in sorted(diaries.items()):
        body.append(f"<h3>{esc(name)}</h3><ul>" + "".join(f"<li>{esc(_line(e))}</li>" for e in evs) + "</ul>")
    return ("<!doctype html><meta charset='utf-8'><title>Zen Garden zine</title><style>body{font:16px/1.6 Georgia,serif;"
            "max-width:720px;margin:40px auto;padding:0 16px;background:#f6f1e4;color:#2b2a26}</style>" + "".join(body))
