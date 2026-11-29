from contextlib import closing
from pathlib import Path
import sqlite3

from .catalog import DemoCatalog, load_fixture


SCHEMA_VERSION = 1


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        (version,) = connection.execute("PRAGMA user_version").fetchone()
        if version == SCHEMA_VERSION:
            return
        if version != 0:
            raise RuntimeError(f"Unsupported FoodA schema version: {version}")

        connection.execute(
            "CREATE TABLE demo_catalog (singleton INTEGER PRIMARY KEY CHECK (singleton = 1),"
            " payload TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO demo_catalog (singleton, payload) VALUES (1, ?)",
            (load_fixture().model_dump_json(),),
        )
        connection.execute("PRAGMA user_version = 1")


def read_catalog(path: Path) -> DemoCatalog:
    database_uri = f"{path.as_uri()}?mode=ro"
    with closing(sqlite3.connect(database_uri, uri=True)) as connection:
        row = connection.execute(
            "SELECT payload FROM demo_catalog WHERE singleton = 1"
        ).fetchone()

    if row is None:
        raise sqlite3.DatabaseError("The demo catalog is missing")
    return DemoCatalog.model_validate_json(row[0])
