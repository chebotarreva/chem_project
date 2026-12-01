from types import SimpleNamespace

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

import src.api.main as api


@pytest.fixture
def engine(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'molecules.db'}"
    engine = create_engine(url)
    monkeypatch.setattr("src.config.settings.DATABASE_URL", url)
    monkeypatch.setattr("src.db.session.engine", engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(engine, monkeypatch):
    command.upgrade(Config("alembic.ini"), "head")

    def get_test_db():
        with Session(engine) as db:
            yield db

    # для тестов поиска храним значения Redis в словаре
    values = {}

    def increment(key):
        values[key] = str(int(values.get(key, b"0")) + 1).encode()

    def set_with_ttl(key, ttl, value):
        values[key] = value.encode()

    monkeypatch.setattr(api.cache.client, "get", values.get)
    monkeypatch.setattr(api.cache.client, "incr", increment)
    monkeypatch.setattr(api.cache.client, "setex", set_with_ttl)
    monkeypatch.setitem(api.app.dependency_overrides, api.get_db, get_test_db)
    with TestClient(api.app) as client:
        yield client


def test_crud_and_filtered_pagination(client):
    response = client.post("/molecules/", json={"smiles": "CCO", "name": "этанол"})
    assert response.status_code == 201
    molecule_id = response.json()["id"]
    client.post("/molecules/", json={"smiles": "CO", "name": "метанол"})

    response = client.get("/molecules/", params={"search": "танол", "page_size": 1})
    assert response.json()["total"] == 2
    assert response.json()["total_pages"] == 2
    response = client.get("/molecules/", params={"search": "метанол", "page_size": 1})
    assert response.json()["total_pages"] == 1
    assert response.json()["molecules"][0]["name"] == "метанол"

    path = f"/molecules/{molecule_id}"
    assert client.put(path, json={"smiles": "CCCO"}).json()["name"] == "этанол"
    assert client.get(path).json()["smiles"] == "CCCO"
    assert client.delete(path).status_code == 200
    assert client.get(path).status_code == 404


def test_search_cache_updates_after_insert(client):
    query = {"substructure": "c1ccccc1"}
    assert client.post("/search/", json=query).json()["found_count"] == 0
    assert client.post("/search/", json=query).json()["cached"] is True

    client.post("/molecules/", json={"smiles": "Cc1ccccc1", "name": "толуол"})
    result = client.post("/search/", json=query).json()
    assert result["cached"] is False
    assert [molecule["smiles"] for molecule in result["results"]] == ["Cc1ccccc1"]


@pytest.mark.parametrize("path", ["/search/", "/tasks/search/async"])
def test_invalid_query(client, path):
    response = client.post(path, json={"substructure": ""})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("некорректный SMILES")


def test_task_progress_preserves_status(client, monkeypatch):
    task = SimpleNamespace(status="PROGRESS", info={"status": "поиск", "current": 3, "total": 10})
    monkeypatch.setattr(api, "AsyncResult", lambda task_id, app: task)
    response = client.get("/tasks/example/status")
    assert response.json() == {
        "task_id": "example", "status": "PROGRESS", "message": "поиск", "current": 3, "total": 10,
    }


def test_upgrade_preserves_existing_molecules(engine):
    config = Config("alembic.ini")
    command.upgrade(config, "ea94da5d9cce")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE molecules (id INTEGER PRIMARY KEY, smiles VARCHAR(1000) NOT NULL, name VARCHAR(255))"
        ))
        connection.execute(text("INSERT INTO molecules VALUES (9, 'CCO', 'этанол')"))

    command.upgrade(config, "head")
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT name FROM molecules WHERE id = 9")) == "этанол"
