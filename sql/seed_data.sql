-- Synthetic Robotics KPI Data (2021-2026) with deliberate QA anomalies for exception-based testing

INSERT INTO market_segments (segment_id, category, segment_name, display_label, is_active) VALUES
    (1, 'Industrial Robotics', 'Cobots', 'Collaborative Robots (Cobots)', 1),
    (2, 'Industrial Robotics', 'AMRs', 'Autonomous Mobile Robots (AMRs)', 1),
    (3, 'Industrial Robotics', 'Articulated_Arms', '6-Axis Articulated Arms', 1);

-- Segment 1: Cobots (Clean series -> READY_TO_PUBLISH)
INSERT INTO robotics_kpi_series (segment_id, region, report_year, installed_units, uptime_pct, cycle_efficiency_pct, avg_maintenance_usd) VALUES
    (1, 'DACH', 2021, 14200, 96.40, 88.20, 1850.00),
    (1, 'DACH', 2022, 16100, 96.80, 89.50, 1810.00),
    (1, 'DACH', 2023, 18350, 97.10, 90.40, 1790.00),
    (1, 'DACH', 2024, 20900, 97.50, 91.20, 1740.00),
    (1, 'DACH', 2025, 23600, 97.90, 92.00, 1700.00),
    (1, 'DACH', 2026, 26400, 98.10, 92.60, 1680.00);

-- Segment 2: AMRs (Contains NULL metric in 2024 + YoY spike > 35% in 2026 -> NEEDS_REVIEW)
INSERT INTO robotics_kpi_series (segment_id, region, report_year, installed_units, uptime_pct, cycle_efficiency_pct, avg_maintenance_usd) VALUES
    (2, 'DACH', 2021, 8200,  94.50, 84.00, 2400.00),
    (2, 'DACH', 2022, 9600,  95.10, 85.40, 2350.00),
    (2, 'DACH', 2023, 11100, 95.60, 86.20, 2290.00),
    (2, 'DACH', 2024, NULL,  96.00, 87.10, 2250.00),
    (2, 'DACH', 2025, 13400, 96.40, 88.00, 2210.00),
    (2, 'DACH', 2026, 23800, 96.90, 89.20, 2180.00);

-- Segment 3: Articulated_Arms (Missing year 2023 + invalid uptime_pct 104.50 in 2025 -> NEEDS_REVIEW)
INSERT INTO robotics_kpi_series (segment_id, region, report_year, installed_units, uptime_pct, cycle_efficiency_pct, avg_maintenance_usd) VALUES
    (3, 'DACH', 2021, 31000, 98.10, 91.50, 3200.00),
    (3, 'DACH', 2022, 33400, 98.20, 91.90, 3150.00),
    (3, 'DACH', 2024, 37800, 98.40, 92.70, 3080.00),
    (3, 'DACH', 2025, 40200, 104.50, 93.10, 3050.00),
    (3, 'DACH', 2026, 43100, 98.60, 93.40, 3010.00);
