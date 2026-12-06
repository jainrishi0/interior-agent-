from ii.scenario import restaurant_spatial_model
from ii.spatial import validate_spatial_model


def test_restaurant_validates_to_120_covers():
    r = validate_spatial_model(restaurant_spatial_model())
    assert r["valid"], r["issues"]
    assert r["calculations"]["dining_covers"] == 120
    assert not [i for i in r["issues"] if i["severity"] == "block"]
    assert r["assumptions"] and r["limitations"]


def test_collision_blocks():
    m = restaurant_spatial_model().model_dump()
    m["furniture"].append({"id": "X", "room_id": "dining", "kind": "table_4", "x": 1.5, "y": 1.5, "width": 1, "depth": 1})
    r = validate_spatial_model(m)
    assert not r["valid"] and any(i["code"] == "collision" for i in r["issues"])


def test_other_blocking_checks():
    m = restaurant_spatial_model().model_dump()
    m["openings"][0]["width_mm"] = 800
    m["furniture"].append({"id": "Y", "room_id": "nowhere", "kind": "chair", "x": 0, "y": 0, "width": 1, "depth": 1})
    m["furniture"].append({"id": "Z", "room_id": "dining", "kind": "chair", "x": 14.5, "y": 11.5, "width": 1, "depth": 1})
    m["rooms"][2]["required_area_m2"] = 100
    codes = {i["code"] for i in validate_spatial_model(m)["issues"]}
    assert {"door_too_narrow", "missing_room", "outside_room", "area_below_requirement"} <= codes
