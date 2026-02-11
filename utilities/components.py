import json
import ast
from utilities.skills import SKILL_REGISTRY

APP_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Söhne,ui-sans-serif,system-ui,sans-serif&display=swap');

[data-testid="stAppViewContainer"],
[data-testid="stSidebar"],
[data-testid="stChatMessage"] {
  font-family: Söhne, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  color: #0d0d0d;
}
[data-testid="stSidebar"] {
  background: #f9f9f9;
  border-right: 1px solid #ebebeb;
}

.chat-title{text-align:center;font-size:1.7rem;font-weight:600;padding:.8rem 0 .15rem;
  color:#0d0d0d;letter-spacing:-.03em}
.chat-sub{text-align:center;font-size:.82rem;margin-bottom:1rem;
  color:#6e6e80;font-weight:400}

.sample-card{border:1px solid #e5e5e5;border-radius:14px;padding:16px;
  font-size:.875rem;line-height:1.5;min-height:72px;cursor:pointer;
  background:#fff;transition:background .15s,border-color .15s}
.sample-card:hover{background:#fafafa;border-color:#cdcdcd}
.sample-lbl{font-weight:600;font-size:.75rem;color:#6e6e80;margin-bottom:6px}

.todo-row{display:flex;align-items:flex-start;gap:8px;padding:8px 12px;
  margin:3px 0;border-radius:12px;font-size:.84rem;line-height:1.5}
.todo-icon{flex-shrink:0;font-size:.9rem;margin-top:2px}
.todo-text{flex:1;color:#0d0d0d}
.todo-status{flex-shrink:0;font-size:.65rem;font-weight:600;padding:2px 8px;
  border-radius:999px;margin-top:2px;text-transform:uppercase;letter-spacing:.3px}
.todo-pending{background:#f7f7f8;color:#6e6e80;border-left:3px solid #d9d9e3}
.todo-in_progress{background:#ede9fe;color:#5b21b6;border-left:3px solid #8b5cf6;font-weight:500}
.todo-completed{background:#ecfdf5;color:#059669;border-left:3px solid #10b981}
.status-pending{background:#efefef;color:#6e6e80}
.status-in_progress{background:#ede9fe;color:#6d28d9}
.status-completed{background:#d1fae5;color:#047857}

.file-row{padding:6px 10px;margin:3px 0;border-radius:8px;font-size:.84rem;
  background:#fffbeb;color:#92400e;border-left:3px solid #f59e0b;word-break:break-all}

.skill-badge{display:flex;align-items:center;gap:10px;padding:10px 14px;margin:6px 0 2px;
  border-radius:12px;background:#f5f3ff;border:1px solid #ddd6fe}
.skill-badge-icon{font-size:1.15rem}
.skill-badge-text{font-size:.84rem;font-weight:600;color:#5b21b6;line-height:1.3}
.skill-badge-sub{font-size:.72rem;font-weight:400;color:#7c3aed;margin-top:1px}
.skill-none{padding:6px 10px;margin:6px 0;border-radius:8px;font-size:.84rem;
  color:#acacbe;background:#f7f7f8;border:1px dashed #d9d9e3}

.trace-box{font-family:'Söhne Mono','Menlo','Consolas',monospace;font-size:.8rem;
  line-height:1.8;padding:12px 16px;margin-bottom:12px;border-radius:12px;
  background:#f7f7f8;border:1px solid #e5e5e5}
.trace-line{padding:1px 0}
.trace-active{color:#5b21b6}
.trace-done{color:#059669}
.trace-skill{color:#7c3aed;font-weight:600;font-size:.84rem}
</style>"""

EXT_LANG = {
    "sql": "sql", "py": "python", "md": "markdown", "json": "json",
    "js": "javascript", "ts": "typescript", "html": "html", "css": "css",
    "yaml": "yaml", "yml": "yaml", "sh": "bash", "txt": None, "": None,
}

TODO_ICONS   = {"pending": "⬜", "in_progress": "🔄", "completed": "✅"}
STATUS_LABEL = {"pending": "pending", "in_progress": "in progress", "completed": "done"}
SKILL_ICONS  = {"sql_assistant": "📊", "email_summarizer": "📧", "blog_writer": "✍️"}

SAMPLES = [
    ("✍️ Blog Post",
     "Write a short blog post about the rise of AI agents in 2026."),
    ("📧 Email Summary",
     "Summarize this email and assess urgency: "
     "'Subject: Database Migration Friday. Hi team, we are migrating to AWS "
     "this Friday at 10 PM. Sarah: backup prod data by Thursday. Mike: prepare "
     "rollback scripts. Budget approved: $15K. — CTO'"),
    ("📊 SQL Query",
     "Write an optimized SQL query to find the top 5 customers by total "
     "spending with their email and number of orders. Save to a file."),
]


def fname(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[-1]


def skill_info(name: str) -> tuple[str, str, str]:
    icon  = SKILL_ICONS.get(name, "🧩")
    title = name.replace("_", " ").title()
    desc  = SKILL_REGISTRY.get(name, {}).get("description", "")
    return icon, title, desc


def parse_todos(raw: str) -> list[dict]:
    text = raw.strip()
    for pfx in ("Updated todo list to ", "Todo list updated to ",
                "Todo list: ", "Todos: ", "Updated todos to "):
        if text.startswith(pfx):
            text = text[len(pfx):]
            break
    for parser in (json.loads, ast.literal_eval):
        try:
            data = parser(text)
            if isinstance(data, list):  return data
            if isinstance(data, dict):  return data.get("todos", [data])
        except Exception:
            pass
    return [{"content": raw.strip(), "status": "pending"}]


def skill_html(name: str | None) -> str:
    if not name or name not in SKILL_REGISTRY:
        return '<div class="skill-none">No skill loaded yet</div>'
    icon, title, desc = skill_info(name)
    return (f'<div class="skill-badge"><span class="skill-badge-icon">{icon}</span>'
            f'<div><div class="skill-badge-text">{title}</div>'
            f'<div class="skill-badge-sub">{desc}</div></div></div>')


def todos_html(todos: list[dict]) -> str:
    if not todos:
        return '<p style="color:#999;font-size:.82rem">Plan will appear here…</p>'
    rows = []
    for i, t in enumerate(todos, 1):
        s = t.get("status", "pending")
        rows.append(
            f'<div class="todo-row todo-{s}">'
            f'<span class="todo-icon">{TODO_ICONS.get(s, "○")}</span>'
            f'<span class="todo-text">{i}. {t.get("content", str(t))}</span>'
            f'<span class="todo-status status-{s}">{STATUS_LABEL.get(s, s)}</span>'
            f'</div>'
        )
    return "".join(rows)


def files_html(files: list[dict]) -> str:
    if not files:
        return '<p style="color:#999;font-size:.82rem">Files will appear here…</p>'
    return "".join(
        f'<div class="file-row">{"📝" if f["action"]=="edited" else "📄"} {fname(f["path"])}</div>'
        for f in files
    )


def trace_html(trace: list[dict]) -> str:
    if not trace:
        return ""
    lines = []
    for t in trace:
        if t.get("is_skill"):   css, marker = "trace-skill", "📚"
        elif t["done"]:         css, marker = "trace-done",  "✅"
        else:                   css, marker = "trace-active", "⏳"
        line = f'<div class="trace-line {css}">{marker} <b>{t["name"]}</b>'
        if t.get("detail"):
            line += f'  —  {t["detail"]}'
        lines.append(line + "</div>")
    return '<div class="trace-box">' + "".join(lines) + "</div>"
