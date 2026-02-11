import os
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from deepagents import create_deep_agent

from tools import ALL_TOOLS
from utilities.skills import scan_skills
from utilities.prompt import build_system_prompt
from utilities.streaming import stream_agent_response

load_dotenv()

llm = AzureChatOpenAI(
    azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview"),
    temperature=0.1,
    timeout=120,
    max_retries=3,
)

scan_skills()


agent = create_deep_agent(
    model=llm,
    system_prompt=build_system_prompt(tools=ALL_TOOLS),
    tools=ALL_TOOLS,
    skills=["./skills/"],
)


def stream_response(messages: list[dict]):
    return stream_agent_response(agent, messages)
