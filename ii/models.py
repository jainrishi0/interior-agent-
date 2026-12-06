from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ProjectState(str, Enum):
    planned = "planned"
    running = "running"
    cancelled = "cancelled"
    failed = "failed"
    partial = "partial"
    complete = "complete"


class TaskState(str, Enum):
    pending = "pending"
    running = "running"
    selfcheck = "selfcheck"
    review = "review"
    correction = "correction"
    done = "done"
    failed = "failed"
    cancelled = "cancelled"


class Point(BaseModel):
    x: float
    y: float


class Opening(BaseModel):
    id: str
    room_id: str
    kind: str = "door"
    width_mm: float = Field(gt=0)
    accessible: bool = False


class Room(BaseModel):
    id: str
    name: str
    use: str = "general"
    polygon: List[Point] = Field(min_length=3)  # metres
    required_area_m2: Optional[float] = None


class FurnitureItem(BaseModel):
    id: str
    room_id: str
    kind: str
    x: float  # min corner, metres
    y: float
    width: float = Field(gt=0)
    depth: float = Field(gt=0)


class SpatialModel(BaseModel):
    name: str = "model"
    unit: str = "m"
    rooms: List[Room]
    openings: List[Opening] = []
    furniture: List[FurnitureItem] = []


class ReviewFinding(BaseModel):
    severity: str  # block | warn | info
    message: str
    field: Optional[str] = None
