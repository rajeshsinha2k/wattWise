import { FormEvent, useEffect, useState } from "react";
import { Activity, BatteryCharging, Clock, History, Play, Plus, ShieldAlert, Square, Zap } from "lucide-react";
import { api, HomeEnergyOverview } from "./api/client";

type UiMode = "standard" | "high_clarity";

export default function App() {
  const [uiMode, setUiMode] = useState<UiMode>("standard");
  const [activeUser, setActiveUser] = useState<string>("Mummy");
  const [tariffTier, setTariffTier] = useState<string>("off_peak");
  const [circuitFilter, setCircuitFilter] = useState<number | "all">("all");
  const [overview, setOverview] = useState<HomeEnergyOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Add Appliance Form
  const [appName, setAppName] = useState("");
  const [appCircuitId, setAppCircuitId] = useState<number>(1);
  const [appWatts, setAppWatts] = useState("1000");
  const [appMinutes, setAppMinutes] = useState("60");
  const [appPriority, setAppPriority] = useState("flexible");
  const [appPreemptible, setAppPreemptible] = useState(true);

  const refresh = async () => {
    try {
      const data = await api.getOverview();
      setOverview(data);
      if (data.circuits.length > 0 && !data.circuits.some((c) => c.id === appCircuitId)) {
        setAppCircuitId(data.circuits[0].id);
      }
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  useEffect(() => {
    document.documentElement.setAttribute("data-ui-mode", uiMode);
  }, [uiMode]);

  useEffect(() => {
    refresh();
  }, []);

  const handleToggle = async (applianceId: number) => {
    try {
      await api.toggleAppliance(applianceId, activeUser, tariffTier);
      await refresh();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const handleBatteryAdjust = async (delta: number) => {
    try {
      await api.adjustBattery(delta);
      await refresh();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const handleAddAppliance = async (e: FormEvent) => {
    e.preventDefault();
    if (!appName.trim()) return;
    try {
      await api.createAppliance({
        circuit_id: Number(appCircuitId),
        name: appName,
        power_watts: Number(appWatts) || 500,
        cycle_minutes: Number(appMinutes) || 60,
        is_preemptible: appPreemptible,
        priority_tier: appPriority,
      });
      setAppName("");
      await refresh();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  if (!overview && !error) {
    return <div className="app-shell">Loading local home energy panel...</div>;
  }

  const visibleAppliances = (overview?.appliances ?? []).filter(
    (a) => circuitFilter === "all" || a.circuit_id === circuitFilter
  );

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div>
          <h1 style={{ margin: 0 }}>wattWise</h1>
          <small>Local-First Home Micro-Load, Tariff &amp; Appliance Scheduler</small>
        </div>

        <div className="controls-row">
          <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", fontWeight: 600 }}>
            Member:
            <select value={activeUser} onChange={(e) => setActiveUser(e.target.value)}>
              {(overview?.users ?? []).map((u) => (
                <option key={u.id} value={u.display_label}>
                  {u.display_label} ({u.role_tag})
                </option>
              ))}
            </select>
          </label>

          <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", fontWeight: 600 }}>
            Tariff Window:
            <select value={tariffTier} onChange={(e) => setTariffTier(e.target.value)}>
              <option value="off_peak">Off-Peak ($0.10/kWh)</option>
              <option value="mid_peak">Mid-Peak ($0.18/kWh)</option>
              <option value="peak">Evening Peak ($0.34/kWh)</option>
            </select>
          </label>

          <button
            type="button"
            className={uiMode === "standard" ? "active" : ""}
            onClick={() => setUiMode("standard")}
          >
            Standard View
          </button>
          <button
            type="button"
            className={uiMode === "high_clarity" ? "active" : ""}
            onClick={() => setUiMode("high_clarity")}
          >
            High-Clarity Mode (Large Text)
          </button>
        </div>
      </header>

      {error && (
        <div className="card" style={{ borderColor: "var(--warn)", marginBottom: "1rem" }}>
          <strong style={{ color: "var(--warn)" }}>
            <ShieldAlert size={16} /> Notice: {error}
          </strong>
        </div>
      )}

      {overview && (
        <>
          <nav className="circuit-strip" aria-label="Circuit Filter">
            <button
              type="button"
              className={circuitFilter === "all" ? "active" : ""}
              onClick={() => setCircuitFilter("all")}
            >
              All Circuits ({overview.total_active_watts} W Active)
            </button>
            {overview.circuits.map((c) => (
              <button
                key={c.id}
                type="button"
                className={circuitFilter === c.id ? "active" : ""}
                onClick={() => setCircuitFilter(c.id)}
              >
                {c.name} ({c.active_watts}/{c.max_watts} W)
              </button>
            ))}
          </nav>

          <main className="grid-main">
            {/* 1. Circuit Breakers & Backup Battery */}
            <section className="card">
              <h2>
                <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                  <Activity size={20} /> Circuit Breakers
                </span>
                <span className="pill">{overview.total_active_watts} W total</span>
              </h2>
              <ul className="list-clean" style={{ marginBottom: "1rem" }}>
                {overview.circuits.map((c) => {
                  const pct = Math.min(100, Math.round((c.active_watts / c.max_watts) * 100));
                  return (
                    <li key={c.id} className="list-item">
                      <div className="item-row-top">
                        <strong>{c.name}</strong>
                        <span className={`pill ${pct >= 80 ? "pill-warn" : ""}`}>
                          {c.active_watts} / {c.max_watts} W ({pct}%)
                        </span>
                      </div>
                      <div className="meter-bar">
                        <div className={`meter-fill ${pct >= 80 ? "warn" : ""}`} style={{ width: `${pct}%` }} />
                      </div>
                      <small>{c.is_backup_backed ? "Inverter Backup Supported" : "Grid-Only Circuit"}</small>
                    </li>
                  );
                })}
              </ul>

              <h2>
                <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                  <BatteryCharging size={20} /> {overview.battery.label}
                </span>
                <span className="pill">{overview.battery.soc_percent}%</span>
              </h2>
              <div className="list-item">
                <div className="item-row-top">
                  <strong>
                    {overview.battery.current_kwh} / {overview.battery.capacity_kwh} kWh
                  </strong>
                  <small>Max Discharge: {overview.battery.max_discharge_watts} W</small>
                </div>
                <div className="controls-row">
                  <button type="button" className="small" onClick={() => handleBatteryAdjust(-0.5)}>
                    -0.5 kWh Use
                  </button>
                  <button type="button" className="small" onClick={() => handleBatteryAdjust(0.5)}>
                    +0.5 kWh Solar/Grid Charge
                  </button>
                </div>
              </div>
            </section>

            {/* 2. Household Appliances & Load Control */}
            <section className="card">
              <h2>
                <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                  <Zap size={20} /> Household Appliances
                </span>
                <span className="pill">{visibleAppliances.length} loads</span>
              </h2>

              <ul className="list-clean">
                {visibleAppliances.map((a) => (
                  <li key={a.id} className="list-item">
                    <div className="item-row-top">
                      <strong>{a.name}</strong>
                      <span className={`pill ${a.is_running ? "pill-warn" : ""}`}>
                        {a.is_running ? `RUNNING · ${a.power_watts} W` : `IDLE · ${a.power_watts} W`}
                      </span>
                    </div>
                    <div className="item-row-top">
                      <small>
                        {a.circuit_name} · <Clock size={12} /> {a.cycle_minutes} min ·{" "}
                        {a.is_preemptible ? "Interruptible" : "Continuous Cycle"}
                      </small>
                      <button
                        type="button"
                        className={`small ${a.is_running ? "" : "primary"}`}
                        onClick={() => handleToggle(a.id)}
                      >
                        {a.is_running ? (
                          <>
                            <Square size={14} /> Stop
                          </>
                        ) : (
                          <>
                            <Play size={14} /> Run Now
                          </>
                        )}
                      </button>
                    </div>
                  </li>
                ))}
              </ul>

              <form className="inline-form" onSubmit={handleAddAppliance}>
                <strong>Register Household Appliance</strong>
                <input
                  placeholder="Appliance name (e.g., Induction Rice Cooker)"
                  value={appName}
                  onChange={(e) => setAppName(e.target.value)}
                />
                <div className="inline-form-row">
                  <select value={appCircuitId} onChange={(e) => setAppCircuitId(Number(e.target.value))}>
                    {overview.circuits.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                  <select value={appPriority} onChange={(e) => setAppPriority(e.target.value)}>
                    <option value="flexible">Flexible Load</option>
                    <option value="deadline">Deadline Load</option>
                    <option value="essential">Essential Load</option>
                  </select>
                </div>
                <div className="inline-form-row">
                  <input
                    type="number"
                    min="10"
                    max="15000"
                    placeholder="Power (Watts)"
                    value={appWatts}
                    onChange={(e) => setAppWatts(e.target.value)}
                  />
                  <input
                    type="number"
                    min="5"
                    max="720"
                    placeholder="Cycle (Minutes)"
                    value={appMinutes}
                    onChange={(e) => setAppMinutes(e.target.value)}
                  />
                </div>
                <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", fontSize: "0.9em" }}>
                  <input
                    type="checkbox"
                    checked={appPreemptible}
                    onChange={(e) => setAppPreemptible(e.target.checked)}
                  />
                  Can pause mid-cycle during peak tariff or brownout
                </label>
                <button type="submit" className="primary">
                  <Plus size={16} /> Add Appliance
                </button>
              </form>
            </section>

            {/* 3. Tariff Windows & Run History */}
            <section className="card">
              <h2>
                <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                  <Clock size={20} /> Time-of-Use Tariff Windows
                </span>
              </h2>
              <ul className="list-clean" style={{ marginBottom: "1rem" }}>
                {overview.tariffs.map((t) => (
                  <li key={t.id} className="list-item">
                    <div className="item-row-top">
                      <strong>{t.slot_label}</strong>
                      <span className={`pill ${t.tier_name === "peak" ? "pill-warn" : ""}`}>
                        ${t.rate_per_kwh.toFixed(2)} / kWh
                      </span>
                    </div>
                  </li>
                ))}
              </ul>

              <h2>
                <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                  <History size={20} /> Recent Appliance Runs
                </span>
              </h2>
              <ul className="list-clean">
                {overview.recent_logs.slice(0, 6).map((l) => (
                  <li key={l.id} className="list-item">
                    <small>{l.summary}</small>
                  </li>
                ))}
              </ul>
            </section>
          </main>
        </>
      )}
    </div>
  );
}
