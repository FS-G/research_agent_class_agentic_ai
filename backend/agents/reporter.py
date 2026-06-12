from langchain_core.messages import AIMessage

from schemas.models import HandoffMessage


class ReporterAgent:
    """Terminal agent: writes the Markdown report and persists it."""

    def __init__(self, llm, store):
        self.__llm = llm
        self.__store = store

    def run(self, state):
        report = self.__write(state)
        self.__store.save({"query": state["query"], "report": report})
        handoff = HandoffMessage(
            target_node="end",
            reason="Final structured report generated and persisted.",
            payload={"length": len(report)},
        )
        return {
            "report": report,
            "handoff": handoff,
            "messages": [AIMessage(content="[Reporter] Report ready.")],
        }

    def __write(self, state):
        research = state["research_result"]
        analysis = state["analysis"]
        prompt = (
            "You are the Reporter Agent. Write a structured Markdown investment report "
            "with these sections: '## Executive Summary', '## Financial Model' (a "
            "Markdown table of NPV, IRR, payback, CO2 offset, annual savings), "
            "'## Risk Matrix' (a Markdown table of risk, severity, mitigation), and "
            "'## Verdict' with a clear GO / NO-GO recommendation.\n\n"
            f"Decision question: {state['query']}\n"
            f"Research summary: {research.summary}\n"
            f"Assumptions: {research.assumptions}\n"
            f"Analysis: {analysis.model_dump()}\n"
            f"Sources: {research.sources}"
        )
        return self.__llm.generate(prompt)
