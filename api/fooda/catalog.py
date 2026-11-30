from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter, model_validator


PROJECT_ROOT = Path(__file__).resolve().parents[2]
IZIPIZI_FIXTURE = PROJECT_ROOT / "contracts" / "izipizi-catalog.json"
IZIPIZI_FEEDBACK_FIXTURE = PROJECT_ROOT / "contracts" / "izipizi-feedback.json"
# Older clients still send "demo". Both accepted values address the same catalog.
CatalogName = Literal["demo", "izipizi"]


class Restaurant(BaseModel):
    id: str
    name: str
    synthetic: bool
    location: str | None = None


class Table(BaseModel):
    id: str
    label: str


class MenuModifier(BaseModel):
    id: str
    label: str
    price_rupees: Decimal = Field(ge=0, decimal_places=2)


class MenuItem(BaseModel):
    id: str
    name: str
    aliases: list[str]
    description: str
    price_rupees: Decimal | None = Field(ge=0, decimal_places=2)
    available: bool | None
    category: str | None = None
    portion: str
    attributes: list[str]
    chef_specialty: bool
    ingredients: list[str]
    preparation_notes: str | None
    modifiers: list[MenuModifier]


class SeededFeedback(BaseModel):
    id: str
    item_id: str
    kind: Literal["seeded_feedback"]
    label: str
    text: str


class SampleRecommendation(BaseModel):
    item_id: str
    responses: int = Field(gt=0)
    would_recommend: int = Field(ge=0)
    text: str

    @model_validator(mode="after")
    def validate_count(self):
        if self.would_recommend > self.responses:
            raise ValueError("Recommendations cannot exceed response count")
        return self


@lru_cache(maxsize=1)
def izipizi_sample_recommendations() -> dict[str, SampleRecommendation]:
    samples = TypeAdapter(list[SampleRecommendation]).validate_json(IZIPIZI_FEEDBACK_FIXTURE.read_bytes())
    return {sample.item_id: sample for sample in samples}


class DemoCatalog(BaseModel):
    restaurant: Restaurant
    currency: Literal["INR"]
    tables: list[Table]
    items: list[MenuItem]
    sample_feedback: list[SeededFeedback]


def load_fixture() -> DemoCatalog:
    catalog = DemoCatalog.model_validate_json(IZIPIZI_FIXTURE.read_bytes())
    catalog.sample_feedback = [SeededFeedback(
        id=f"sample_{sample.item_id}", item_id=sample.item_id, kind="seeded_feedback",
        label=f"Sample feedback · {sample.would_recommend} of {sample.responses} would recommend",
        text=sample.text,
    ) for sample in izipizi_sample_recommendations().values()]
    return catalog
