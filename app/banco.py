from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3


@contextmanager
def banco():
    pasta = Path(os.environ.get("PASTA_PEDIDOS", "var"))
    pasta.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(pasta / "pedidos.sqlite", timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS pedido (
            id TEXT PRIMARY KEY, pdf BLOB NOT NULL, extraido TEXT NOT NULL, estado TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS revisao (
            id INTEGER PRIMARY KEY, pedido_id TEXT UNIQUE NOT NULL REFERENCES pedido(id),
            anterior INTEGER, novo INTEGER NOT NULL, motivo TEXT NOT NULL,
            instante TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    """)
    try:
        with db:
            yield db
    finally:
        db.close()
