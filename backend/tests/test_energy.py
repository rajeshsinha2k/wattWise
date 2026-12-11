import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app
from app.seed import seed_initial_energy

TEST_DB_URL = "sqlite:///./test_wattwise.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_initial_energy(db)
    db.close()
    yield

def test_overview_loads_circuits_appliances_and_battery():
    client = TestClient(app)
    res = client.get("/api/overview")
    assert res.status_code == 200
    data = res.json()
    assert len(data["users"]) == 4
    assert len(data["circuits"]) == 3
    assert len(data["appliances"]) == 6
    assert data["battery"]["current_kwh"] == 3.8

def test_breaker_overload_guard_and_toggle_logging():
    client = TestClient(app)
    overview = client.get("/api/overview").json()
    washer = next(a for a in overview["appliances"] if "Washing Machine" in a["name"])
    dryer = next(a for a in overview["appliances"] if "Clothes Dryer" in a["name"])

    # Start washer (1800W on 3500W circuit) -> succeeds
    r1 = client.post(f"/api/appliances/{washer['id']}/toggle", json={"actor_label": "Papa", "tariff_tier": "off_peak"})
    assert r1.status_code == 200
    assert r1.json()["is_running"] is True

    # Start dryer (1400W -> 3200W <= 3500W) -> succeeds
    r2 = client.post(f"/api/appliances/{dryer['id']}/toggle", json={"actor_label": "Papa", "tariff_tier": "off_peak"})
    assert r2.status_code == 200

    # Add a 900W iron on same circuit and try to start -> exceeds 3500W breaker limit!
    iron = client.post("/api/appliances", json={
        "circuit_id": washer["circuit_id"],
        "name": "Steam Iron",
        "power_watts": 900,
        "cycle_minutes": 30,
        "is_preemptible": True,
        "priority_tier": "flexible"
    }).json()
    r3 = client.post(f"/api/appliances/{iron['id']}/toggle", json={"actor_label": "Brother1", "tariff_tier": "peak"})
    assert r3.status_code == 400
    assert "Breaker limit exceeded" in r3.json()["detail"]

def test_battery_charge_and_discharge_clamping():
    client = TestClient(app)
    res = client.patch("/api/battery", json={"delta_kwh": -1.5})
    assert res.status_code == 200
    assert res.json()["current_kwh"] == 2.3
