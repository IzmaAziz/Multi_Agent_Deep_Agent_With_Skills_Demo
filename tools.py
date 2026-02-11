import os
import json
from datetime import datetime, timezone
from typing import Optional
from langchain_core.tools import tool


def _search_tavily(query: str, max_results: int) -> str | None:
    try:
        from tavily import TavilyClient
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            return None
        response = TavilyClient(api_key=api_key).search(query=query, max_results=max_results)
        results = [f"**{r['title']}**\nURL: {r['url']}\n{r['content']}\n"
                   for r in response.get("results", [])]
        return f"## Web Search Results for: '{query}'\n\n" + "\n---\n".join(results) if results else None
    except Exception:
        return None


def _search_duckduckgo(query: str, max_results: int) -> str | None:
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            raw = list(ddgs.text(query, max_results=max_results))
        if not raw:
            return None
        results = [f"**{r.get('title', 'Untitled')}**\nURL: {r.get('href', '')}\n{r.get('body', '')}\n"
                   for r in raw]
        return f"## Web Search Results for: '{query}' (via DuckDuckGo)\n\n" + "\n---\n".join(results)
    except Exception:
        return None


@tool
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web for real-time information.

    Args:
        query: The search query string.
        max_results: Maximum number of results to return (default 5).
    """
    return (_search_tavily(query, max_results)
            or _search_duckduckgo(query, max_results)
            or f"Search error: both Tavily and DuckDuckGo failed for query: {query}")


@tool
def get_current_datetime(timezone_name: Optional[str] = None) -> str:
    """Get the current date, time, and day of week.

    Args:
        timezone_name: Optional timezone (e.g. 'UTC'). Defaults to local time.
    """
    now = datetime.now(timezone.utc) if timezone_name == "UTC" else datetime.now()
    return (f"Current date/time: {now.strftime('%A, %B %d, %Y at %I:%M %p')}\n"
            f"ISO format: {now.isoformat()}")


@tool
def format_report(title: str, sections: str, output_format: str = "markdown") -> str:
    """Format a structured report from raw analysis results.

    Args:
        title: Report title.
        sections: JSON string — list of {"heading": "...", "content": "..."}.
        output_format: 'markdown' (default) or 'plain'.
    """
    try:
        section_list = json.loads(sections)
    except json.JSONDecodeError:
        return f"Error: 'sections' must be valid JSON. Received:\n{sections}"

    timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")

    if output_format == "markdown":
        lines = [f"# {title}", f"*Generated: {timestamp}*\n"]
        for sec in section_list:
            lines += [f"## {sec['heading']}\n", sec["content"] + "\n"]
        lines.append("---")
    else:
        lines = [title.upper(), "=" * len(title), f"Generated: {timestamp}\n"]
        for sec in section_list:
            lines += [sec["heading"].upper(), "-" * len(sec["heading"]), sec["content"] + "\n"]
    return "\n".join(lines)


ALL_TOOLS = [web_search, get_current_datetime, format_report]
