from pydantic import BaseModel, Field
from typing import List, Optional


class Prediction(BaseModel):
    class_: str = Field(alias="class")
    score: float
    box: Optional[list[int]] = None  # [x1,y1,x2,y2]

    class Config:
        allow_population_by_field_name = True


class ClassifyResponse(BaseModel):
    request_id: str
    model_version: str
    predictions: List[Prediction]
    top_class: str
    top_score: float


class HealthResponse(BaseModel):
    status: str
    model_version: str


class LabelItem(BaseModel):
    id: str
    display_name_zh: str
    bin_category: str


class LabelsResponse(BaseModel):
    labels: List[LabelItem]
    version: str = "v1"

