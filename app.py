import streamlit as st
from agent import stream_response
from utilities.components import (
    APP_CSS, SAMPLES, EXT_LANG,
    skill_html, todos_html, files_html, trace_html,
    parse_todos, fname, skill_info,
)

st.set_page_config(page_title="Deep Agent", page_icon="✦",
                   layout="centered", initial_sidebar_state="expanded")
st.markdown(APP_CSS, unsafe_allow_html=True)

for key, default in {"messages": [], "todos": [], "files": [],
                      "active_skill": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def _needs_response() -> bool:
    msgs = st.session_state.messages
    return bool(msgs) and msgs[-1]["role"] == "user"


def _reset_sidebar():
    st.session_state.todos = []
    st.session_state.files = []
    st.session_state.active_skill = None


# --- Sidebar ---
_pending = _needs_response()

with st.sidebar:
    st.markdown("## ✦ Deep Agent")
    st.caption("Plan · Skill · Execute · Deliver")
    st.markdown("---")

    st.markdown("**🎯 Active Skill**")
    sb_skill = st.empty()
    sb_skill.markdown(skill_html(None if _pending else st.session_state.active_skill),
                      unsafe_allow_html=True)

    st.markdown(""); st.markdown("**📋 Plan**")
    sb_todos = st.empty()
    sb_todos.markdown(todos_html([] if _pending else st.session_state.todos),
                      unsafe_allow_html=True)

    st.markdown(""); st.markdown("**📄 Files**")
    sb_files_box = st.container()
    sb_files = st.empty()

    if st.session_state.files and not _pending:
        sb_files.empty()
        with sb_files_box:
            for i, f in enumerate(st.session_state.files):
                fn  = fname(f["path"])
                ext = fn.rsplit(".", 1)[-1] if "." in fn else ""
                icon = "📝" if f["action"] == "edited" else "📄"
                with st.expander(f"{icon}  {fn}", expanded=False):
                    content = f.get("content", "")
                    if content:
                        st.code(content, language=EXT_LANG.get(ext))
                        st.download_button("⬇️ Download", content, fn,
                                           "text/plain", use_container_width=True,
                                           key=f"dl_{i}")
                    else:
                        st.caption("Content not captured.")
    else:
        sb_files.markdown(files_html([] if _pending else st.session_state.files),
                          unsafe_allow_html=True)

    st.markdown("---")
    if st.button("🗑️  New conversation", use_container_width=True):
        st.session_state.messages = []
        _reset_sidebar()
        st.rerun()


# --- Main area ---
st.markdown('<div class="chat-title">✦ Deep Agent + Skills</div>', unsafe_allow_html=True)
st.markdown('<div class="chat-sub">Plan · Load Skill · Execute · Deliver</div>',
            unsafe_allow_html=True)

cols = st.columns(3)
for i, (label, text) in enumerate(SAMPLES):
    with cols[i]:
        st.markdown(f'<div class="sample-card"><div class="sample-lbl">{label}'
                    f'</div>{text}</div>', unsafe_allow_html=True)
        if st.button("Try this", key=f"s{i}", use_container_width=True):
            _reset_sidebar()
            st.session_state.messages.append({"role": "user", "content": text})
            st.rerun()
st.markdown("---")

for msg in st.session_state.messages:
    avatar = "👤" if msg["role"] == "user" else "✨"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("trace"):
            with st.expander("🔍 Trace", expanded=False):
                st.markdown(trace_html(msg["trace"]), unsafe_allow_html=True)


# --- Streaming ---
if _needs_response():
    _reset_sidebar()
    sb_skill.markdown(skill_html(None), unsafe_allow_html=True)
    sb_todos.markdown(todos_html([]), unsafe_allow_html=True)
    sb_files.markdown(files_html([]), unsafe_allow_html=True)

    history = [{"role": m["role"], "content": m["content"]}
               for m in st.session_state.messages]

    trace_list: list[dict] = []
    full_text = ""
    error_msg = ""

    with st.chat_message("assistant", avatar="✨"):
        with st.status("✦ Thinking…", expanded=True) as status_box:
            trace_ph = st.empty()
            trace_list.append({"name": "💭 Thinking…", "raw_name": "_thinking",
                               "detail": "", "done": False, "is_skill": False})
            trace_ph.markdown(trace_html(trace_list), unsafe_allow_html=True)

        text_ph = st.empty()
        text_ph.markdown("▌")

        try:
            first_real_event = False
            for event in stream_response(history):
                kind = event["type"]

                if not first_real_event and kind in ("token", "tool_start"):
                    first_real_event = True
                    trace_list = [t for t in trace_list if t["raw_name"] != "_thinking"]
                    status_box.update(label="✦ Working…", state="running")

                if kind == "token":
                    tok = event["content"] if isinstance(event["content"], str) else str(event["content"])
                    full_text += tok
                    text_ph.markdown(full_text + "▌")

                elif kind == "tool_start":
                    trace_list.append({
                        "name": event.get("label", event["name"]),
                        "raw_name": event["name"],
                        "detail": "", "done": False, "is_skill": False,
                    })
                    trace_ph.markdown(trace_html(trace_list), unsafe_allow_html=True)

                elif kind == "tool_end":
                    for t in reversed(trace_list):
                        if t.get("raw_name") == event["name"] and not t["done"]:
                            t["done"] = True
                            break
                    trace_ph.markdown(trace_html(trace_list), unsafe_allow_html=True)

                elif kind == "skill_loaded":
                    skill = event["skill"]
                    if skill != st.session_state.active_skill:
                        si, stitle, _ = skill_info(skill)
                        for t in reversed(trace_list):
                            rn = (t.get("raw_name") or "").lower()
                            if ("read" in rn or "file" in rn) and not t.get("is_skill"):
                                t["name"] = f"{si} Retrieved skill: {stitle}"
                                t["is_skill"] = t["done"] = True
                                break
                        trace_list.append({"name": f"Active skill: {stitle}",
                                           "detail": "", "done": True, "is_skill": True})
                        trace_ph.markdown(trace_html(trace_list), unsafe_allow_html=True)
                        st.session_state.active_skill = skill
                        sb_skill.markdown(skill_html(skill), unsafe_allow_html=True)

                elif kind == "todos":
                    st.session_state.todos = parse_todos(event["content"])
                    sb_todos.markdown(todos_html(st.session_state.todos),
                                      unsafe_allow_html=True)

                elif kind == "file":
                    entry = {"path": event["path"], "action": event["action"],
                             "content": event.get("content", "")}
                    existing = next((f for f in st.session_state.files
                                     if f["path"] == entry["path"]), None)
                    if existing:
                        existing.update(entry)
                    else:
                        st.session_state.files.append(entry)
                    sb_files.markdown(files_html(st.session_state.files),
                                      unsafe_allow_html=True)

                elif kind == "done":
                    break

        except Exception as e:
            error_msg = f"Error: {e}"

        for t in trace_list:
            t["done"] = True
        trace_ph.markdown(trace_html(trace_list), unsafe_allow_html=True)
        status_box.update(label="✅ Done", state="complete", expanded=False)

        if error_msg:
            text_ph.markdown(full_text + f"\n\n{error_msg}" if full_text else error_msg)
            full_text = full_text or error_msg
        elif full_text.strip():
            text_ph.markdown(full_text)
        else:
            full_text = "*(No text response generated)*"
            text_ph.markdown(full_text)

        for t in st.session_state.todos:
            if t.get("status") in ("pending", "in_progress"):
                t["status"] = "completed"
        if st.session_state.todos:
            sb_todos.markdown(todos_html(st.session_state.todos), unsafe_allow_html=True)

    st.session_state.messages.append({
        "role": "assistant", "content": full_text, "trace": trace_list,
    })
    st.rerun()


# --- Chat input ---
if prompt := st.chat_input("Ask Deep Agent…"):
    _reset_sidebar()
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.rerun()
