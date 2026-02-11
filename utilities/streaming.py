import json
from langchain_core.messages import ToolMessage
from utilities.skills import detect_skill_in_text

TOOL_LABELS = {
    "write_todos":          "📋 Planning tasks",
    "read_file":            "📖 Reading file",
    "write_file":           "💾 Saving file",
    "edit_file":            "✏️ Editing file",
    "ls":                   "📂 Listing directory",
    "web_search":           "🌐 Searching the web",
    "get_current_datetime": "🕐 Getting date/time",
    "format_report":        "📄 Formatting report",
}


def _extract_text(raw) -> str:
    if isinstance(raw, str):
        return raw
    if isinstance(raw, list):
        return "".join(
            b.get("text", "") if isinstance(b, dict) and b.get("type") == "text"
            else b if isinstance(b, str) else ""
            for b in raw
        )
    return str(raw) if raw is not None else ""


def _get_args_dict(args) -> dict | None:
    if isinstance(args, dict):
        return args
    if isinstance(args, str):
        try:
            parsed = json.loads(args)
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, TypeError, ValueError):
            pass
    return None


def _tool_label(name: str, todos_seen: int) -> str:
    if name == "write_todos":
        return "📋 Planning tasks" if todos_seen == 1 else "📋 Updating planned tasks"
    return TOOL_LABELS.get(name, name)


def stream_agent_response(agent, messages: list[dict]):
    tc_args: dict[int, dict] = {}
    skills_found: set[str] = set()
    todos_seen = 0
    _next_idx = 0

    for chunk, _meta in agent.stream({"messages": messages}, stream_mode="messages"):

        # Text tokens
        if not isinstance(chunk, ToolMessage):
            content = getattr(chunk, "content", None)
            if content:
                text = _extract_text(content)
                if text:
                    yield {"type": "token", "content": text}

        # Streaming tool-call chunks
        tool_call_chunks = getattr(chunk, "tool_call_chunks", None)
        if tool_call_chunks:
            for tcc in tool_call_chunks:
                idx, name, args = tcc.get("index"), tcc.get("name", ""), tcc.get("args", "")
                if name:
                    if name == "write_todos":
                        todos_seen += 1
                    yield {"type": "tool_start", "name": name, "label": _tool_label(name, todos_seen)}
                    if idx is not None:
                        tc_args[idx] = {"name": name, "args": args, "id": tcc.get("id")}
                elif idx is not None and idx in tc_args:
                    tc_args[idx]["args"] += args

        # Complete tool calls
        if not tool_call_chunks:
            for tc in getattr(chunk, "tool_calls", None) or []:
                name = tc.get("name", "")
                if name:
                    if name == "write_todos":
                        todos_seen += 1
                    yield {"type": "tool_start", "name": name, "label": _tool_label(name, todos_seen)}
                    tc_args[_next_idx] = {"name": name, "args": tc.get("args", {}), "id": tc.get("id", "")}
                    _next_idx += 1

        # Tool results
        if isinstance(chunk, ToolMessage):
            content = str(chunk.content)
            tool_name = chunk.name or ""

            yield {"type": "tool_end", "name": tool_name, "content": content}

            if tool_name == "write_todos":
                yield {"type": "todos", "content": content}

            # Skill detection
            skill = detect_skill_in_text(content)
            if not skill:
                tc_id = getattr(chunk, "tool_call_id", None)
                for tc in tc_args.values():
                    if (tc_id and tc.get("id") == tc_id) or tc.get("name") == tool_name:
                        args_text = tc["args"] if isinstance(tc["args"], str) else json.dumps(tc["args"])
                        skill = detect_skill_in_text(args_text)
                        break
            if skill and skill not in skills_found:
                skills_found.add(skill)
                yield {"type": "skill_loaded", "skill": skill}

            # File events
            if tool_name in ("write_file", "edit_file"):
                file_path, file_content = content, ""
                tc_id = getattr(chunk, "tool_call_id", None)
                matched_idx = None
                for idx, tc in list(tc_args.items()):
                    if (tc_id and tc.get("id") == tc_id) or tc["name"] == tool_name:
                        parsed = _get_args_dict(tc["args"])
                        if parsed:
                            file_path = parsed.get("path", file_path)
                            file_content = parsed.get("content", "")
                        matched_idx = idx
                        break
                if matched_idx is not None:
                    del tc_args[matched_idx]
                yield {"type": "file", "path": file_path,
                       "action": "created" if tool_name == "write_file" else "edited",
                       "content": file_content}

    yield {"type": "done"}
