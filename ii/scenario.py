"""Restaurant acceptance scenario: premium modern Indian restaurant, 120 covers."""
from .models import SpatialModel

RESTAURANT_NAME = "Premium modern Indian restaurant"
RESTAURANT_BRIEF = (
    "Premium modern Indian cuisine restaurant, 120 covers, arranged around a central open courtyard with a large "
    "mature tree and a still-water feature. Full back of house (BOH): hot line with tandoor, prep, pastry, "
    "dishwash, cold and dry stores, staff areas. MEP coordination for kitchen extract, make-up air, grease "
    "management, gas and drainage. Fit-out budget constrained to INR 4.5 crore; phasing to protect opening date. "
    "All kitchen, MEP, fire-safety, accessibility and structural items require professional validation.")


def _rect(x0, y0, x1, y1):
    return [{"x": x0, "y": y0}, {"x": x1, "y": y0}, {"x": x1, "y": y1}, {"x": x0, "y": y1}]


def restaurant_spatial_model():
    # dining 15 m x 12 m = 180 m2 / 1.5 m2 per cover = exactly 120 covers
    tables = []
    for i in range(5):
        for j in range(4):
            tables.append({"id": "T%02d" % (i * 4 + j + 1), "room_id": "dining", "kind": "table_4",
                           "x": 1.0 + i * 2.8, "y": 1.0 + j * 2.6, "width": 1.2, "depth": 1.2})
    return SpatialModel.model_validate({
        "name": "restaurant_120_covers",
        "rooms": [
            {"id": "dining", "name": "Dining hall", "use": "dining", "polygon": _rect(0, 0, 15, 12),
             "required_area_m2": 180},
            {"id": "courtyard", "name": "Courtyard (tree + water)", "use": "courtyard", "polygon": _rect(15, 0, 23, 8)},
            {"id": "kitchen", "name": "Kitchen / BOH", "use": "kitchen", "polygon": _rect(15, 8, 23, 16),
             "required_area_m2": 60},
        ],
        "openings": [
            {"id": "D1", "room_id": "dining", "kind": "door", "width_mm": 1200, "accessible": True},
            {"id": "D2", "room_id": "kitchen", "kind": "door", "width_mm": 1000, "accessible": True},
        ],
        "furniture": tables + [
            {"id": "TREE", "room_id": "courtyard", "kind": "tree_planter", "x": 17.5, "y": 2.5, "width": 3, "depth": 3},
            {"id": "POOL", "room_id": "courtyard", "kind": "water_feature", "x": 15.5, "y": 0.5, "width": 1.5, "depth": 6},
        ],
    })


def run_restaurant(conn):
    from .orchestrator import create_project
    from .spatial import validate_spatial_model
    from .worker_loop import run_until_done
    pid = create_project(conn, RESTAURANT_NAME, RESTAURANT_BRIEF)
    result = run_until_done(conn, pid)
    return {"project_id": pid, "state": result["state"], "synthesis": result["synthesis"],
            "spatial_validation": validate_spatial_model(restaurant_spatial_model())}
