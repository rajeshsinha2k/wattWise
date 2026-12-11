from sqlalchemy.orm import Session
from .models import Appliance, ApplianceRunLog, BatteryBank, CircuitBreaker, HouseholdUser, TariffWindow

def seed_initial_energy(db: Session) -> None:
    if db.query(HouseholdUser).count() > 0:
        return

    db.add_all([
        HouseholdUser(display_label="Papa", role_tag="senior"),
        HouseholdUser(display_label="Mummy", role_tag="adult"),
        HouseholdUser(display_label="Brother1", role_tag="adult"),
        HouseholdUser(display_label="Sister1", role_tag="youth"),
    ])
    db.flush()

    c_utility = CircuitBreaker(name="Utility & Laundry Line", max_watts=3500, is_backup_backed=False)
    c_kitchen = CircuitBreaker(name="Kitchen & Hot Water Line", max_watts=4000, is_backup_backed=True)
    c_living = CircuitBreaker(name="Living & Study Backup Line", max_watts=2200, is_backup_backed=True)
    db.add_all([c_utility, c_kitchen, c_living])
    db.flush()

    db.add_all([
        Appliance(circuit_id=c_utility.id, name="Front-Load Washing Machine", power_watts=1800, cycle_minutes=60, is_preemptible=False, priority_tier="deadline", is_running=False),
        Appliance(circuit_id=c_utility.id, name="Heat-Pump Clothes Dryer", power_watts=1400, cycle_minutes=90, is_preemptible=True, priority_tier="flexible", is_running=False),
        Appliance(circuit_id=c_kitchen.id, name="Electric Storage Water Heater", power_watts=2200, cycle_minutes=45, is_preemptible=True, priority_tier="essential", is_running=False),
        Appliance(circuit_id=c_kitchen.id, name="Countertop Dishwasher", power_watts=1500, cycle_minutes=75, is_preemptible=False, priority_tier="flexible", is_running=False),
        Appliance(circuit_id=c_living.id, name="E-Bike & Study Battery Charger", power_watts=450, cycle_minutes=120, is_preemptible=True, priority_tier="flexible", is_running=True),
        Appliance(circuit_id=c_living.id, name="Home Router & Essential Lights", power_watts=180, cycle_minutes=1440, is_preemptible=False, priority_tier="essential", is_running=True),
    ])

    db.add_all([
        TariffWindow(slot_label="Night Off-Peak (00:00-06:00)", start_hour=0, end_hour=6, tier_name="off_peak", rate_per_kwh=0.10),
        TariffWindow(slot_label="Morning Mid-Peak (06:00-17:00)", start_hour=6, end_hour=17, tier_name="mid_peak", rate_per_kwh=0.18),
        TariffWindow(slot_label="Evening Peak (17:00-22:00)", start_hour=17, end_hour=22, tier_name="peak", rate_per_kwh=0.34),
        TariffWindow(slot_label="Late Off-Peak (22:00-24:00)", start_hour=22, end_hour=24, tier_name="off_peak", rate_per_kwh=0.10),
    ])

    db.add(BatteryBank(label="Home Inverter LiFePO4 Bank", capacity_kwh=5.0, current_kwh=3.8, max_discharge_watts=3000))
    db.add(
        ApplianceRunLog(
            actor_label="Mummy",
            appliance_name="Electric Storage Water Heater",
            tariff_tier="off_peak",
            energy_kwh=1.65,
            estimated_cost=0.17,
            summary="Mummy ran Electric Storage Water Heater during off_peak (1.65 kWh, $0.17)",
        )
    )
    db.commit()
