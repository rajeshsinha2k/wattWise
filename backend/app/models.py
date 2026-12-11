from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from .database import Base

def utc_now():
    return datetime.now(timezone.utc)

class HouseholdUser(Base):
    __tablename__ = "household_users"

    id = Column(Integer, primary_key=True, index=True)
    display_label = Column(String(64), unique=True, nullable=False)  # Papa, Mummy, Brother1, Sister1
    role_tag = Column(String(32), nullable=False, default="adult")    # senior, adult, youth

class CircuitBreaker(Base):
    __tablename__ = "circuit_breakers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    max_watts = Column(Integer, nullable=False, default=3600)
    is_backup_backed = Column(Boolean, default=True)

    appliances = relationship("Appliance", back_populates="circuit", cascade="all, delete-orphan")

class Appliance(Base):
    __tablename__ = "appliances"

    id = Column(Integer, primary_key=True, index=True)
    circuit_id = Column(Integer, ForeignKey("circuit_breakers.id"), nullable=False)
    name = Column(String(100), unique=True, nullable=False)
    power_watts = Column(Integer, nullable=False, default=1000)
    cycle_minutes = Column(Integer, nullable=False, default=60)
    is_preemptible = Column(Boolean, default=False)
    priority_tier = Column(String(32), nullable=False, default="flexible")  # essential, deadline, flexible
    is_running = Column(Boolean, default=False)

    circuit = relationship("CircuitBreaker", back_populates="appliances")

class TariffWindow(Base):
    __tablename__ = "tariff_windows"

    id = Column(Integer, primary_key=True, index=True)
    slot_label = Column(String(64), unique=True, nullable=False)
    start_hour = Column(Integer, nullable=False)
    end_hour = Column(Integer, nullable=False)
    tier_name = Column(String(32), nullable=False)  # off_peak, mid_peak, peak
    rate_per_kwh = Column(Float, nullable=False, default=0.12)

class BatteryBank(Base):
    __tablename__ = "battery_banks"

    id = Column(Integer, primary_key=True, index=True)
    label = Column(String(80), unique=True, nullable=False)
    capacity_kwh = Column(Float, nullable=False, default=5.0)
    current_kwh = Column(Float, nullable=False, default=3.5)
    max_discharge_watts = Column(Integer, nullable=False, default=3000)

class ApplianceRunLog(Base):
    __tablename__ = "appliance_run_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_label = Column(String(64), nullable=False, default="Mummy")
    appliance_name = Column(String(100), nullable=False)
    tariff_tier = Column(String(32), nullable=False, default="off_peak")
    energy_kwh = Column(Float, nullable=False, default=0.0)
    estimated_cost = Column(Float, nullable=False, default=0.0)
    summary = Column(String(240), nullable=False)
    logged_at = Column(DateTime, default=utc_now)
