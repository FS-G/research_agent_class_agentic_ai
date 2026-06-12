import json

from langchain_core.messages import AIMessage

from schemas.models import GapRequest, HandoffMessage


class CriticAgent:
    """Scores evidence completeness and gates progress (reflection loop)."""

    def __init__(self, llm, threshold=0.75, max_loop_depth=2):
        self.__llm = llm
        self.__threshold = threshold
        self.__max_depth = max_loop_depth

    def run(self, state):
        score, missing = self.__evaluate(state)
        loop_depth = state.get("loop_depth", 0)
        approved = (score >= self.__threshold) or (loop_depth >= self.__max_depth)
        routes = {True: self.__approve, False: self.__request_gap}
        return routes[approved](score, missing, loop_depth)

    def __evaluate(self, state):
        research = state["research_result"]
        analysis = state["analysis"]
        prompt = (
            "You are the Critic Agent. Score evidence completeness from 0 to 1 for "
            "this solar investment analysis, then list specific missing facts that "
            "would raise confidence.\n"
            f"Research summary: {research.summary}\n"
            f"Assumptions: {research.assumptions}\n"
            f"Source count: {len(research.sources)}\n"
            f"Finance: NPV={analysis.npv}, IRR={analysis.irr}, "
            f"payback={analysis.payback_years}\n"
            "Return JSON: {\"score\": float, \"missing_facts\": [str]}"
        )
        data = json.loads(self.__llm.generate(prompt, as_json=True))
        return float(data.get("score", 0.0)), data.get("missing_facts", [])

    def __approve(self, score, missing, loop_depth):
        handoff = HandoffMessage(
            target_node="reporter",
            reason=f"Evidence sufficient (score={score:.2f}). Routing to Reporter.",
            payload={"score": score},
            loop_depth=loop_depth,
        )
        return {
            "handoff": handoff,
            "gap_request": None,
            "loop_depth": loop_depth,
            "messages": [AIMessage(content=f"[Critic] Approved at score {score:.2f}.")],
        }

    def __request_gap(self, score, missing, loop_depth):
        new_depth = loop_depth + 1
        gap = GapRequest(
            missing_facts=missing, note=f"Score {score:.2f} below {self.__threshold}."
        )
        handoff = HandoffMessage(
            target_node="research",
            reason=(
                f"Evidence incomplete (score={score:.2f}). "
                f"Requesting {len(missing)} missing facts (loop {new_depth})."
            ),
            payload={"score": score, "missing": missing},
            loop_depth=new_depth,
        )
        return {
            "handoff": handoff,
            "gap_request": gap,
            "loop_depth": new_depth,
            "messages": [AIMessage(content=f"[Critic] Gap found, looping back.")],
        }
