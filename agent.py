import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent

from tools import web_search, get_current_datetime, format_report
from utilities.skills import scan_skills
from utilities.prompt import build_system_prompt
from utilities.streaming import stream_agent_response

load_dotenv()

ALL_TOOLS = [web_search, get_current_datetime, format_report]


llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0.1,
    api_key=os.getenv("CHAT_OPENAI_API_KEY"),  
)

scan_skills()

SYSTEM_PROMPT = build_system_prompt(tools=ALL_TOOLS)


agent = create_deep_agent(
    model=llm,
    system_prompt=SYSTEM_PROMPT,
    tools=ALL_TOOLS,
    skills=["./skills/"],
)


def stream_response(messages: list[dict]):
    return stream_agent_response(agent, messages)
