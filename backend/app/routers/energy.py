from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Appliance, ApplianceRunLog, BatteryBank, CircuitBreaker, HouseholdUser, TariffWindow
from ..schemas import (
    ApplianceCreate,
    ApplianceOut,
    BatteryAdjust,
    BatteryOut,
    CircuitOut,
    HomeEnergyOverview,
    ToggleApplianceRequest,
)

router = APIRouter(prefix="/api", tags=["energy"])

def serialize_battery(b: BatteryBank) -> BatteryOut:
    pct = round((b.current_kwh / b.capacity_kwh) * 100.0, 1) if b.capacity_kwh > 0 else 0.0
    return BatteryOut(
        id=b.id,
        label=b.label,
        capacity_kwh=b.capacity_kwh,
        current_kwh=b.current_kwh,
        max_discharge_watts=b.max_discharge_watts,
        soc_percent=pct,
    )

def serialize_appliance(a: Appliance) -> ApplianceOut:
    return ApplianceOut(
        id=a.id,
        circuit_id=a.circuit_id,
        circuit_name=a.circuit.name,
        name=a.name,
        power_watts=a.power_watts,
        cycle_minutes=a.cycle_minutes,
        is_preemptible=a.is_preemptible,
        priority_tier=a.priority_tier,
        is_running=a.is_running,
    )

@router.get("/health")
def health_check():
    return {"status": "ok", "app": "wattWise", "version": "1.0.0", "mode": "local-first"}

@router.get("/overview", response_model=HomeEnergyOverview)
def get_energy_overview(db: Session = Depends(get_db)):
    users = db.query(HouseholdUser).order_by(HouseholdUser.id).all()
    circuits = db.query(CircuitBreaker).order_by(CircuitBreaker.id).all()
    appliances = db.query(Appliance).order_by(Appliance.circuit_id, Appliance.id).all()
    tariffs = db.query(TariffWindow).order_by(TariffWindow.start_hour).all()
    battery = db.query(BatteryBank).first()
    logs = db.query(ApplianceRunLog).order_by(ApplianceRunLog.id.desc()).limit(12).all()

    circuit_outs: list[CircuitOut] = []
    total_active = 0
    for c in circuits:
        active = sum(a.power_watts for a in c.appliances if a.is_running)
        total_active += active
        circuit_outs.append(
            CircuitOut(
                id=c.id,
                name=c.name,
                max_watts=c.max_watts,
                is_backup_backed=c.is_backup_backed,
                active_watts=active,
            )
        )

    return HomeEnergyOverview(
        users=users,
        circuits=circuit_outs,
        appliances=[serialize_appliance(a) for a in appliances],
        tariffs=tariffs,
        battery=serialize_battery(battery),
        recent_logs=logs,
        total_active_watts=total_active,
    )

@router.post("/appliances", response_model=ApplianceOut, status_code=201)
def create_appliance(payload: ApplianceCreate, db: Session = Depends(get_db)):
    circuit = db.query(CircuitBreaker).filter(CircuitBreaker.id == payload.circuit_id).first()
    if not circuit:
        raise HTTPException(status_code=404, detail="Circuit breaker not found")
    if payload.power_watts > circuit.max_watts:
        raise HTTPException(status_code=400, detail="Appliance wattage exceeds circuit breaker rating")
    existing = db.query(Appliance).filter(Appliance.name == payload.name.strip()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Appliance name already exists")

    app_obj = Appliance(
        circuit_id=payload.circuit_id,
        name=payload.name.strip(),
        power_watts=payload.power_watts,
        cycle_minutes=payload.cycle_minutes,
        is_preemptible=payload.is_preemptible,
        priority_tier=payload.priority_tier,
        is_running=False,
    )
    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)
    return serialize_appliance(app_obj)

@router.post("/appliances/{appliance_id}/toggle", response_model=ApplianceOut)
def toggle_appliance(appliance_id: int, payload: ToggleApplianceRequest, db: Session = Depends(get_db)):
    app_obj = db.query(Appliance).filter(Appliance.id == appliance_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Appliance not found")

    circuit = app_obj.circuit
    if not app_obj.is_running:
        current_circuit_watts = sum(a.power_watts for a in circuit.appliances if a.is_running)
        if current_circuit_watts + app_obj.power_watts > circuit.max_watts:
            raise HTTPException(
                status_code=400,
                detail=f"Breaker limit exceeded on {circuit.name}: {current_circuit_watts + app_obj.power_watts}W > {circuit.max_watts}W",
            )
        app_obj.is_running = True
        tariff = db.query(TariffWindow).filter(TariffWindow.tier_name == payload.tariff_tier).first()
        rate = tariff.rate_per_kwh if tariff else 0.15
        energy_kwh = round((app_obj.power_watts / 1000.0) * (app_obj.cycle_minutes / 60.0), 3)
        cost = round(energy_kwh * rate, 2)
        db.add(
            ApplianceRunLog(
                actor_label=payload.actor_label,
                appliance_name=app_obj.name,
                tariff_tier=payload.tariff_tier,
                energy_kwh=energy_kwh,
                estimated_cost=cost,
                summary=f"{payload.actor_label} started {app_obj.name} ({payload.tariff_tier}: {energy_kwh} kWh, ${cost:.2f})",
            )
        )
    else:
        app_obj.is_running = False
        db.add(
            ApplianceRunLog(
                actor_label=payload.actor_label,
                appliance_name=app_obj.name,
                tariff_tier=payload.tariff_tier,
                energy_kwh=0.0,
                estimated_cost=0.0,
                summary=f"{payload.actor_label} stopped {app_obj.name}",
            )
        )

    db.commit()
    db.refresh(app_obj)
    return serialize_appliance(app_obj)

@router.patch("/battery", response_model=BatteryOut)
def adjust_battery(payload: BatteryAdjust, db: Session = Depends(get_db)):
    battery = db.query(BatteryBank).first()
    if not battery:
        raise HTTPException(status_code=404, detail="Battery bank not configured")
    battery.current_kwh = max(0.0, min(battery.capacity_kwh, round(battery.current_kwh + payload.delta_kwh, 3)))
    db.commit()
    db.refresh(battery)
    return serialize_battery(battery)
