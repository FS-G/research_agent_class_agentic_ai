import json
import math

import numpy_financial as npf
from langchain_core.messages import AIMessage

from schemas.models import AnalysisResult, HandoffMessage


class AnalystAgent:
    """Pure-reasoning agent: financial model, CO2 offset, resilience, risks."""

    def __init__(self, llm):
        self.__llm = llm

    def run(self, state):
        research = state["research_result"]
        finance = self.__finance(research.assumptions)
        analysis = AnalysisResult(
            npv=finance["npv"],
            irr=finance["irr"],
            payback_years=finance["payback_years"],
            co2_offset_tons=finance["co2_offset_tons"],
            resilience_note=finance["resilience_note"],
            risks=self.__risks(research, finance),
            finance=finance,
        )
        handoff = HandoffMessage(
            target_node="critic",
            reason="Built financial model (NPV/IRR/payback) and identified top risks.",
            payload={
                "npv": finance["npv"],
                "irr": finance["irr"],
                "payback_years": finance["payback_years"],
            },
        )
        return {
            "analysis": analysis,
            "handoff": handoff,
            "messages": [AIMessage(content="[Analyst] Financial model complete.")],
        }

    def __finance(self, a):
        capex = float(a.get("capex_pkr", 50_000_000))
        size = float(a.get("system_size_kw", 500))
        annual_gen = float(a.get("annual_generation_kwh", size * 1600))
        tariff = float(a.get("tariff_pkr_per_kwh", 45))
        opex = float(a.get("opex_pkr_per_year", capex * 0.01))
        life = int(a.get("project_life_years", 25))
        rate = float(a.get("discount_rate", 0.12))
        emission = float(a.get("grid_emission_factor_kg_per_kwh", 0.45))

        annual_savings = annual_gen * tariff - opex
        cashflows = [-capex] + [annual_savings] * life
        return {
            "capex_pkr": capex,
            "annual_savings_pkr": round(annual_savings, 2),
            "npv": self.__clean(npf.npv(rate, cashflows)),
            "irr": self.__clean(npf.irr(cashflows)),
            "payback_years": round(capex / max(annual_savings, 1e-9), 2),
            "co2_offset_tons": round(annual_gen * emission * life / 1000.0, 2),
            "resilience_note": (
                f"Self-generates ~{annual_gen:,.0f} kWh/year, cutting load-shedding "
                f"exposure for the factory over a {life}-year horizon."
            ),
        }

    def __clean(self, value):
        invalid = math.isnan(value) or math.isinf(value)
        return {True: None, False: round(float(value), 4)}[invalid]

    def __risks(self, research, finance):
        prompt = (
            "You are the Analyst Agent. Identify exactly the top 3 risks for this "
            "solar investment, prioritising grid instability, capex exposure, and "
            "policy change. Use this data:\n"
            f"Assumptions: {research.assumptions}\n"
            f"Finance: {finance}\n"
            "Return JSON: {\"risks\": [{\"risk\": str, \"severity\": "
            "\"High|Medium|Low\", \"mitigation\": str}]}"
        )
        return json.loads(self.__llm.generate(prompt, as_json=True)).get("risks", [])
