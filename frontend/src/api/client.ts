export interface HouseholdUser {
  id: number;
  display_label: string;
  role_tag: string;
}

export interface CircuitBreaker {
  id: number;
  name: string;
  max_watts: number;
  is_backup_backed: boolean;
  active_watts: number;
}

export interface Appliance {
  id: number;
  circuit_id: number;
  circuit_name: string;
  name: string;
  power_watts: number;
  cycle_minutes: number;
  is_preemptible: boolean;
  priority_tier: string;
  is_running: boolean;
}

export interface TariffWindow {
  id: number;
  slot_label: string;
  start_hour: number;
  end_hour: number;
  tier_name: string;
  rate_per_kwh: number;
}

export interface BatteryBank {
  id: number;
  label: string;
  capacity_kwh: number;
  current_kwh: number;
  max_discharge_watts: number;
  soc_percent: number;
}

export interface RunLog {
  id: number;
  actor_label: string;
  appliance_name: string;
  tariff_tier: string;
  energy_kwh: number;
  estimated_cost: number;
  summary: string;
  logged_at: string;
}

export interface HomeEnergyOverview {
  users: HouseholdUser[];
  circuits: CircuitBreaker[];
  appliances: Appliance[];
  tariffs: TariffWindow[];
  battery: BatteryBank;
  recent_logs: RunLog[];
  total_active_watts: number;
}

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  getOverview: () => requestJson<HomeEnergyOverview>("/api/overview"),
  createAppliance: (payload: {
    circuit_id: number;
    name: string;
    power_watts: number;
    cycle_minutes: number;
    is_preemptible: boolean;
    priority_tier: string;
  }) => requestJson<Appliance>("/api/appliances", { method: "POST", body: JSON.stringify(payload) }),
  toggleAppliance: (applianceId: number, actor_label: string, tariff_tier: string) =>
    requestJson<Appliance>(`/api/appliances/${applianceId}/toggle`, {
      method: "POST",
      body: JSON.stringify({ actor_label, tariff_tier }),
    }),
  adjustBattery: (delta_kwh: number) =>
    requestJson<BatteryBank>("/api/battery", {
      method: "PATCH",
      body: JSON.stringify({ delta_kwh }),
    }),
};
