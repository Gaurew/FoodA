from contextlib import closing
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

from .catalog import DemoCatalog, load_fixture


SCHEMA_VERSION = 3


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        (version,) = connection.execute("PRAGMA user_version").fetchone()
        if version in (1, 2):
            migrate_catalog(connection, version)
        elif version == 0:
            connection.execute(
                "CREATE TABLE demo_catalog (singleton INTEGER PRIMARY KEY CHECK (singleton = 1),"
                " payload TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO demo_catalog (singleton, payload) VALUES (1, ?)",
                (load_fixture().model_dump_json(exclude_unset=True),),
            )
        elif version != SCHEMA_VERSION:
            raise RuntimeError(f"Unsupported FoodA schema version: {version}")

        if version != SCHEMA_VERSION:
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def migrate_catalog(connection: sqlite3.Connection, version: int) -> None:
    row = connection.execute("SELECT payload FROM demo_catalog WHERE singleton = 1").fetchone()
    if row is None:
        raise sqlite3.DatabaseError("The demo catalog is missing")

    catalog = json.loads(row[0])
    seed = load_fixture()
    if catalog["restaurant"]["id"] != seed.restaurant.id:
        updated = seed
    elif version == 1:
        for item in catalog["items"]:
            for priced in [item, *item["modifiers"]]:
                priced["price_rupees"] = str(Decimal(priced.pop("price_paise")).scaleb(-2))
        updated = DemoCatalog.model_validate(catalog)
    else:
        return
    connection.execute(
        "UPDATE demo_catalog SET payload = ? WHERE singleton = 1",
        (updated.model_dump_json(exclude_unset=True),),
    )


def read_catalog(path: Path) -> DemoCatalog:
    database_uri = f"{path.as_uri()}?mode=ro"
    with closing(sqlite3.connect(database_uri, uri=True)) as connection:
        row = connection.execute(
            "SELECT payload FROM demo_catalog WHERE singleton = 1"
        ).fetchone()

    if row is None:
        raise sqlite3.DatabaseError("The demo catalog is missing")
    return DemoCatalog.model_validate_json(row[0])
