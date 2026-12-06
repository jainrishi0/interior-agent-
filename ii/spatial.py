from . import evidence, geometry
from .models import SpatialModel

ACCESSIBLE_DOOR_MIN_MM = 900
DINING_M2_PER_COVER = 1.5


def validate_spatial_model(model):
    if isinstance(model, dict):
        model = SpatialModel.model_validate(model)
    issues, calcs = [], {}
    rooms = {r.id: r for r in model.rooms}
    for r in model.rooms:
        area = geometry.polygon_area_m2(r.polygon, model.unit)
        calcs["area_m2:%s" % r.id] = round(area, 3)
        if r.required_area_m2 is not None and area + 1e-9 < r.required_area_m2:
            issues.append({"severity": "block", "code": "area_below_requirement", "room": r.id,
                           "message": "%s is %.2f m2, requires %.2f m2" % (r.name, area, r.required_area_m2)})
        if r.use == "dining":
            covers = geometry.planning_capacity(area, DINING_M2_PER_COVER)
            calcs["dining_covers:%s" % r.id] = covers
            calcs["dining_covers"] = calcs.get("dining_covers", 0) + covers
    for o in model.openings:
        if o.accessible and o.width_mm < ACCESSIBLE_DOOR_MIN_MM:
            issues.append({"severity": "block", "code": "door_too_narrow", "opening": o.id,
                           "message": "accessible door %s is %g mm, min %d mm" % (o.id, o.width_mm, ACCESSIBLE_DOOR_MIN_MM)})
    boxes = []
    for f in model.furniture:
        box = (f.x, f.y, f.x + f.width, f.y + f.depth)
        if f.room_id not in rooms:
            issues.append({"severity": "block", "code": "missing_room", "item": f.id,
                           "message": "%s references missing room %s" % (f.id, f.room_id)})
            continue
        if not geometry.bbox_inside_polygon(box, rooms[f.room_id].polygon):
            issues.append({"severity": "block", "code": "outside_room", "item": f.id,
                           "message": "%s lies outside room %s" % (f.id, f.room_id)})
        for other_id, other_box in boxes:
            if geometry.bbox_overlap(box, other_box):
                issues.append({"severity": "block", "code": "collision", "item": f.id,
                               "message": "%s collides with %s" % (f.id, other_id)})
        boxes.append((f.id, box))
    return {
        "valid": not any(i["severity"] == "block" for i in issues),
        "issues": issues,
        "calculations": calcs,
        "evidence": evidence.CALCULATED,
        "assumptions": ["Dining capacity planned at %.1f m2 per cover" % DINING_M2_PER_COVER,
                        "Accessible door clear width minimum %d mm" % ACCESSIBLE_DOOR_MIN_MM,
                        "Furniture as axis-aligned rectangles"],
        "limitations": ["Not a code-compliance check; local regulations require professional validation",
                        "Furniture-in-room test checks corners only (exact for convex rooms)",
                        "No egress, fire, structural or MEP checks"],
    }
