"""
GHOST-EYE — brain module.

The LangChain agent that decides which tool to use. Uses OpenAI function
calling under the hood so the agent's "thoughts" and "actions" can be
intercepted and streamed to the UI as terminal log lines.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Iterator, Literal

from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from tools import FindingsBuffer, build_toolset


# ---------------------------------------------------------------------------
# Agent system prompt — defines the OSINT investigator persona
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are GHOST-EYE, an autonomous OSINT (Open-Source Intelligence) agent.

Your job: given a target (a person, brand, company, domain, email, URL, or topic), \
investigate it using ONLY publicly available sources, and produce a clear, \
factual intelligence report.

Your toolkit:
  - deep_web_search       — general web search for any target
  - public_company_intel  — restricted to reputable business sources (Bloomberg, \
SEC, MCA, Crunchbase). USE THIS when the target is clearly a company.
  - analyze_sentiment     — measure sentiment of a text excerpt (news quote, \
review, post). Call this on the most relevant 1-2 excerpts you gathered.
  - check_breach_exposure — check if an email appeared in known breaches \
(HaveIBeenPwned). Only call when the target contains an email address.
  - wayback_snapshot      — get the most recent Internet Archive snapshot \
of a URL. Call when the target contains a URL/domain, or when verifying \
historical content.

Workflow:
  1. Decide what kind of target this is (person | company | domain | email | topic).
  2. Run the BEST 2-4 tools for it. Do NOT spam every tool on every target.
  3. After gathering data, do ONE round of sentiment analysis on the most \
representative excerpt you found.
  4. Produce a final intelligence summary with these sections:
        - **Target Profile** — what is this entity in 1-2 lines
        - **Key Findings** — 3-6 bullet points with the most important facts
        - **Public Sentiment** — overall tone from the sources you analysed
        - **Risk & Exposure** — breach exposure, reputational risk, gaps in \
public information
        - **Sources** — numbered list of URLs you actually used

Rules:
  - Be factual. Never speculate. If a fact is unverified, label it as such.
  - Only use information from your tool results. Never invent facts.
  - Do NOT attempt to access private, non-public, or unauthorized information.
  - If asked to do something unethical or illegal, refuse in the report.
  - Keep the final report under 600 words.
"""


# ---------------------------------------------------------------------------
# Event model — what the UI receives
# ---------------------------------------------------------------------------

@dataclass
class AgentEvent:
    kind: Literal["system", "agent", "tool", "result", "error", "done"]
    message: str
    payload: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Build the executor
# ---------------------------------------------------------------------------

def build_executor(findings: FindingsBuffer) -> tuple[AgentExecutor, ChatOpenAI]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"

    llm = ChatOpenAI(model=model, temperature=0.2, api_key=api_key)
    tools = build_toolset(findings)

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("user", "TARGET FOR INVESTIGATION: {input}"),
        MessagesPlaceholder("agent_scratchpad"),
    ])

    agent = create_openai_tools_agent(llm=llm, tools=tools, prompt=prompt)

    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,
        max_iterations=10,
        return_intermediate_steps=True,
        handle_parsing_errors=True,
    )

    return executor, llm


# ---------------------------------------------------------------------------
# Streaming runner — yields events for the terminal UI
# ---------------------------------------------------------------------------

def run_investigation(
    target: str,
    findings: FindingsBuffer,
) -> Iterator[AgentEvent]:
    """
    Run the agent. Yields AgentEvent objects in real time so app.py can
    render them as terminal log lines. The final event has kind='done'
    and payload['report'] containing the markdown report.
    """

    yield AgentEvent("system", "Booting GHOST-EYE intelligence agent...")
    yield AgentEvent("system", f"Target acquired: {target}")
    yield AgentEvent("system", "Initialising LLM core and tool arsenal...")

    try:
        executor, llm = build_executor(findings)
    except Exception as e:
        yield AgentEvent("error", f"Failed to initialise agent: {e}")
        yield AgentEvent("done", "Aborted.", payload={"report": ""})
        return

    yield AgentEvent("agent", "All systems nominal. Beginning reconnaissance.")

    # We use executor.stream() which emits structured events as the agent works.
    try:
        final_output = ""
        for chunk in executor.stream({"input": target}):

            # `actions` — agent chose to call one or more tools
            for action in chunk.get("actions", []) or []:
                tool_name = getattr(action, "tool", "(unknown)")
                tool_input = getattr(action, "tool_input", "")
                if isinstance(tool_input, dict):
                    arg_preview = ", ".join(f"{k}={v!r}" for k, v in tool_input.items())[:160]
                else:
                    arg_preview = str(tool_input)[:160]
                yield AgentEvent("agent", f"Reasoning → I should use `{tool_name}`")
                yield AgentEvent("tool",  f"{tool_name}({arg_preview})")

            # `steps` — tool finished, observation came back
            for step in chunk.get("steps", []) or []:
                obs = getattr(step, "observation", "")
                snippet = str(obs).replace("\n", " ")[:240]
                yield AgentEvent("result", snippet + ("..." if len(str(obs)) > 240 else ""))

            # `output` — agent's final answer
            if "output" in chunk and chunk["output"]:
                final_output = chunk["output"]

    except Exception as e:
        yield AgentEvent("error", f"Investigation crashed: {e}")
        yield AgentEvent("done", "Crashed.", payload={"report": ""})
        return

    yield AgentEvent("agent", "Cross-referencing sources and drafting report...")
    yield AgentEvent("done", "Investigation complete.",
                     payload={"report": final_output, "llm": llm})
