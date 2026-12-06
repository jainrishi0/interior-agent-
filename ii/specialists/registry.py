import re

from .contracts import CONTRACTS

SPECIALISTS = {c.name: c for c in CONTRACTS}
ORDER = [c.name for c in CONTRACTS]  # already a valid topological order
COMMERCIAL = re.compile(r"\b(restaurant|cafe|café|hotel|retail|kitchen|dining|bar|canteen)\b", re.I)


def select_specialists(brief):
    """Ordered contract names for a brief. Commercial F&B / hospitality / retail adds kitchen + MEP."""
    names = ["brief_analyst", "space_programming", "interior_design", "materials", "cost_analyst"]
    if COMMERCIAL.search(brief or ""):
        names += ["kitchen_planning", "mep_coordination"]
    return [n for n in ORDER if n in names]


def dependencies(name, selected):
    return [d for d in SPECIALISTS[name].depends_on if d in selected]
