from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CATALOG_FIXTURE = PROJECT_ROOT / "contracts" / "demo-catalog.json"


class Restaurant(BaseModel):
    id: str
    name: str
    synthetic: Literal[True]


class Table(BaseModel):
    id: str
    label: str


class MenuModifier(BaseModel):
    id: str
    label: str
    price_paise: int = Field(ge=0)


class MenuItem(BaseModel):
    id: str
    name: str
    aliases: list[str]
    description: str
    price_paise: int = Field(ge=0)
    available: bool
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


class DemoCatalog(BaseModel):
    restaurant: Restaurant
    currency: Literal["INR"]
    tables: list[Table]
    items: list[MenuItem]
    sample_feedback: list[SeededFeedback]


def load_fixture() -> DemoCatalog:
    return DemoCatalog.model_validate_json(CATALOG_FIXTURE.read_text(encoding="utf-8"))
