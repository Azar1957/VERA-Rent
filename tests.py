"""Tests for VERA-Rent API."""
import json
import pytest
from unittest.mock import patch, MagicMock
from app import create_app


@pytest.fixture
def client():
    """Create test client with mocked IRIS connection."""
    # Mock the db module to avoid needing real IRIS connection
    with patch("db.get_connection") as mock_conn:
        mock_conn.return_value = MagicMock()
        app = create_app()
        app.config["TESTING"] = True
        with app.test_client() as client:
            yield client


@pytest.fixture
def mock_globals():
    """Mock globals storage as in-memory dict."""
    storage = {}

    def mock_gset(global_name, subscripts, value):
        key = (global_name,) + subscripts
        storage[key] = value

    def mock_gget(global_name, subscripts):
        key = (global_name,) + subscripts
        return storage.get(key)

    def mock_giter(global_name, prefix=()):
        gname = global_name
        results = []
        for key, val in storage.items():
            if key[0] == gname and key[1:len(prefix)+1] == prefix:
                if len(key) > len(prefix) + 1:
                    sub = key[len(prefix)+1]
                    if sub not in results:
                        results.append(sub)
        return iter(results)

    def mock_next_id(global_name):
        seq_key = (global_name, "__seq")
        current = int(storage.get(seq_key, 0))
        current += 1
        storage[seq_key] = str(current)
        return current

    with patch("db.gset", side_effect=mock_gset), \
         patch("db.gget", side_effect=mock_gget), \
         patch("db.giter", side_effect=mock_giter), \
         patch("db.gkill", side_effect=lambda g, s: storage.pop((g,)+s, None)), \
         patch("db.next_id", side_effect=mock_next_id), \
         patch("models.gset", side_effect=mock_gset), \
         patch("models.gget", side_effect=mock_gget), \
         patch("models.giter", side_effect=mock_giter), \
         patch("models.gkill", side_effect=lambda g, s: storage.pop((g,)+s, None)), \
         patch("models.next_id", side_effect=mock_next_id):
        yield storage


class TestHealth:
    def test_health_endpoint(self, client):
        with patch("db.get_connection") as mock:
            mock_cursor = MagicMock()
            mock_cursor.fetchone.return_value = (1,)
            mock.return_value.cursor.return_value = mock_cursor
            resp = client.get("/health")
            assert resp.status_code == 200
            data = resp.get_json()
            assert data["status"] == "healthy"


class TestAuth:
    def test_register(self, client, mock_globals):
        resp = client.post("/api/auth/register", json={
            "email": "test@example.com",
            "password": "secret123",
            "role": "renter"
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "token" in data
        assert data["user"]["email"] == "test@example.com"

    def test_register_duplicate(self, client, mock_globals):
        client.post("/api/auth/register", json={
            "email": "dup@example.com", "password": "pass123", "role": "renter"
        })
        resp = client.post("/api/auth/register", json={
            "email": "dup@example.com", "password": "pass456", "role": "renter"
        })
        assert resp.status_code == 409

    def test_login(self, client, mock_globals):
        client.post("/api/auth/register", json={
            "email": "login@example.com", "password": "pass123", "role": "owner"
        })
        resp = client.post("/api/auth/login", json={
            "email": "login@example.com", "password": "pass123"
        })
        assert resp.status_code == 200
        assert "token" in resp.get_json()

    def test_login_wrong_password(self, client, mock_globals):
        client.post("/api/auth/register", json={
            "email": "wrong@example.com", "password": "pass123", "role": "renter"
        })
        resp = client.post("/api/auth/login", json={
            "email": "wrong@example.com", "password": "wrong"
        })
        assert resp.status_code == 401


class TestEquipment:
    def _get_owner_token(self, client, mock_globals):
        resp = client.post("/api/auth/register", json={
            "email": "owner@test.com", "password": "pass123", "role": "owner"
        })
        return resp.get_json()["token"]

    def test_create_equipment(self, client, mock_globals):
        token = self._get_owner_token(client, mock_globals)
        resp = client.post("/api/equipment", json={
            "title": "Excavator CAT 320",
            "type": "excavator",
            "daily_rate": 500,
            "location": "Berlin"
        }, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 201
        assert resp.get_json()["title"] == "Excavator CAT 320"

    def test_list_equipment(self, client, mock_globals):
        token = self._get_owner_token(client, mock_globals)
        client.post("/api/equipment", json={
            "title": "Crane", "type": "crane", "daily_rate": 1000, "location": "Paris"
        }, headers={"Authorization": f"Bearer {token}"})
        resp = client.get("/api/equipment")
        assert resp.status_code == 200


class TestIndex:
    def test_root(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["service"] == "VERA-Rent Portal"
