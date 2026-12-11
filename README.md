# wattWise (V1)

A local-first home micro-load, time-of-use electricity tariff, and household appliance peak-shaving web platform (ages 10 to 65).

## Working V1 Capabilities
- **Circuit Breaker & Appliance Registry:** Model home electrical circuits (Main Panel, Kitchen & Laundry, Water Heating) with amp limits, appliance wattage ratings, run durations, and interruptibility rules.
- **Time-of-Use Tariff & Inverter Battery Tracker:** Track off-peak, mid-peak, and peak electricity rate windows alongside home backup battery capacity and state-of-charge.
- **Breaker-Safe Appliance Run Logging:** Start and log household appliance cycles with real-time circuit load checks, tariff cost calculations, and family member attribution (`Papa`, `Mummy`, `Brother1`, `Sister1`).
- **Dual-Mode Interface:** Switch between Standard View and High-Clarity Large-Type Utility Mode for readable household status across all ages.

## Quick Start

1. Run backend tests & verify frontend build:
   make test && make build

2. Start backend + frontend together:
   make dev
