from dataclasses import dataclass, field
from typing import List

from .. import evidence


@dataclass(frozen=True)
class Contract:
    name: str
    discipline: str
    tier: str
    needs_vision: bool
    capabilities: List[str]
    artifact: str
    schema: dict
    depends_on: List[str] = field(default_factory=list)
    reviewer: str = "independent_reviewer"
    default_evidence: str = evidence.MODEL_SUGGESTION


def schema(title, strings=(), arrays=()):
    props = {k: {"type": "string"} for k in strings}
    props.update({k: {"type": "array", "items": {"type": "string"}, "minItems": 1} for k in arrays})
    return {"title": title, "type": "object", "properties": props, "required": list(strings) + list(arrays)}


CONTRACTS = [
    Contract("brief_analyst", "strategy", "reasoning", False, ["brief_analysis", "requirements"], "brief_summary",
             schema("Brief analysis", ["summary"], ["requirements", "constraints", "open_questions"])),
    Contract("space_programming", "planning", "reasoning", False, ["space_programme", "adjacency"], "space_programme",
             schema("Space programme", ["summary"], ["zones", "adjacencies", "assumptions"]), ["brief_analyst"]),
    Contract("interior_design", "interior design", "balanced", False, ["concept", "layout_intent"], "design_concept",
             schema("Interior design", ["concept"], ["key_moves", "zones_treatment", "risks"]), ["space_programming"]),
    Contract("kitchen_planning", "food service", "reasoning", False, ["boh_planning", "kitchen_flow"], "kitchen_plan",
             schema("Kitchen planning", ["summary"], ["stations", "flow", "equipment", "open_questions"]),
             ["space_programming"], default_evidence=evidence.REQUIRES_PROFESSIONAL_VALIDATION),
    Contract("materials", "materials", "balanced", False, ["finishes", "specification_intent"], "materials_schedule",
             schema("Materials", ["summary"], ["finishes", "maintenance", "assumptions"]), ["interior_design"]),
    Contract("cost_analyst", "cost", "cheap_bulk", False, ["cost_plan"], "cost_plan",
             schema("Cost plan", ["summary", "basis"], ["line_items", "exclusions", "assumptions"]),
             ["materials", "kitchen_planning"], default_evidence=evidence.ASSUMPTION),
    Contract("mep_coordination", "MEP", "reasoning", False, ["mep_coordination"], "mep_coordination_notes",
             schema("MEP coordination", ["summary"], ["systems", "interfaces", "open_questions"]),
             ["interior_design", "kitchen_planning"], reviewer="mep_reviewer",
             default_evidence=evidence.REQUIRES_PROFESSIONAL_VALIDATION),
]
