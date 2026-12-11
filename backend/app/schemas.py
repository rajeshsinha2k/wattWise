from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    display_label: str
    role_tag: str

class CircuitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    max_watts: int
    is_backup_backed: bool
    active_watts: int = 0

class ApplianceCreate(BaseModel):
    circuit_id: int
    name: str = Field(..., min_length=1, max_length=100)
    power_watts: int = Field(..., gt=0, le=15000)
    cycle_minutes: int = Field(default=60, ge=5, le=720)
    is_preemptible: bool = False
    priority_tier: str = Field(default="flexible")

class ApplianceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    circuit_id: int
    circuit_name: str
    name: str
    power_watts: int
    cycle_minutes: int
    is_preemptible: bool
    priority_tier: str
    is_running: bool

class TariffWindowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slot_label: str
    start_hour: int
    end_hour: int
    tier_name: str
    rate_per_kwh: float

class BatteryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
    capacity_kwh: float
    current_kwh: float
    max_discharge_watts: int
    soc_percent: float

class BatteryAdjust(BaseModel):
    delta_kwh: float

class ToggleApplianceRequest(BaseModel):
    actor_label: str = Field(default="Mummy")
    tariff_tier: str = Field(default="off_peak")

class RunLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_label: str
    appliance_name: str
    tariff_tier: str
    energy_kwh: float
    estimated_cost: float
    summary: str
    logged_at: datetime

class HomeEnergyOverview(BaseModel):
    users: list[UserOut]
    circuits: list[CircuitOut]
    appliances: list[ApplianceOut]
    tariffs: list[TariffWindowOut]
    battery: BatteryOut
    recent_logs: list[RunLogOut]
    total_active_watts: int
