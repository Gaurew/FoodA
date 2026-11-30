from contextlib import closing
from pathlib import Path
import json
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from fooda.catalog import load_fixture
from fooda.database import SCHEMA_VERSION, initialize_database, read_catalog


class CatalogDatabaseTests(unittest.TestCase):
    def test_fresh_database_seeds_izipizi(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fooda.sqlite3"
            initialize_database(path)
            self.assertEqual(read_catalog(path), load_fixture())

    def test_legacy_catalog_is_replaced_and_unrelated_data_survives(self):
        for version in (1, 2):
            with self.subTest(version=version), TemporaryDirectory() as directory:
                path = Path(directory) / "fooda.sqlite3"
                with closing(sqlite3.connect(path)) as connection, connection:
                    connection.execute(f"PRAGMA user_version = {version}")
                    connection.execute("CREATE TABLE demo_catalog (singleton INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
                    connection.execute("INSERT INTO demo_catalog VALUES (1, ?)", (
                        json.dumps({"restaurant": {"id": "demo_cafe"}}),
                    ))
                    connection.execute("CREATE TABLE marker (value TEXT)")
                    connection.execute("INSERT INTO marker VALUES ('keep')")

                initialize_database(path)
                initialize_database(path)
                self.assertEqual(read_catalog(path), load_fixture())
                with closing(sqlite3.connect(path)) as connection:
                    self.assertEqual(connection.execute("PRAGMA user_version").fetchone(), (SCHEMA_VERSION,))
                    self.assertEqual(connection.execute("SELECT value FROM marker").fetchone(), ("keep",))

    def test_migration_keeps_existing_izipizi_edits(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fooda.sqlite3"
            initialize_database(path)
            modified = load_fixture()
            modified.items[0].available = False
            with closing(sqlite3.connect(path)) as connection, connection:
                connection.execute("PRAGMA user_version = 2")
                connection.execute("UPDATE demo_catalog SET payload = ? WHERE singleton = 1", (
                    modified.model_dump_json(exclude_unset=True),
                ))

            initialize_database(path)
            initialize_database(path)
            self.assertEqual(read_catalog(path), modified)
