from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CATALOG_FIXTURE = PROJECT_ROOT / "contracts" / "demo-catalog.json"
IZIPIZI_FIXTURE = PROJECT_ROOT / "contracts" / "izipizi-catalog.json"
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


class DemoCatalog(BaseModel):
    restaurant: Restaurant
    currency: Literal["INR"]
    tables: list[Table]
    items: list[MenuItem]
    sample_feedback: list[SeededFeedback]


def load_fixture(name: CatalogName = "demo") -> DemoCatalog:
    path = IZIPIZI_FIXTURE if name == "izipizi" else CATALOG_FIXTURE
    return DemoCatalog.model_validate_json(path.read_text(encoding="utf-8"))
