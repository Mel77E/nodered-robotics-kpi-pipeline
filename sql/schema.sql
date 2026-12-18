-- MySQL 8.0+ Schema for Automated Industrial Robotics KPI Pipeline

CREATE TABLE IF NOT EXISTS market_segments (
    segment_id INT PRIMARY KEY AUTO_INCREMENT,
    category VARCHAR(64) NOT NULL,
    segment_name VARCHAR(64) NOT NULL UNIQUE,
    display_label VARCHAR(128) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS robotics_kpi_series (
    record_id INT PRIMARY KEY AUTO_INCREMENT,
    segment_id INT NOT NULL,
    region VARCHAR(16) NOT NULL,
    report_year INT NOT NULL,
    installed_units INT NULL,
    uptime_pct DECIMAL(5,2) NULL,
    cycle_efficiency_pct DECIMAL(5,2) NULL,
    avg_maintenance_usd DECIMAL(10,2) NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_kpi_segment FOREIGN KEY (segment_id) REFERENCES market_segments(segment_id),
    CONSTRAINT uq_segment_region_year UNIQUE (segment_id, region, report_year)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pipeline_audit_log (
    run_id INT PRIMARY KEY AUTO_INCREMENT,
    triggered_by VARCHAR(64) NOT NULL,
    category_filter VARCHAR(64) NOT NULL,
    rows_extracted INT NOT NULL,
    exceptions_found INT NOT NULL,
    publish_status VARCHAR(32) NOT NULL,
    output_filename VARCHAR(255) NOT NULL,
    executed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE OR REPLACE VIEW vw_robotics_kpi_extract AS
SELECT
    ms.category,
    ms.segment_name,
    ms.display_label,
    kpi.region,
    kpi.report_year,
    kpi.installed_units,
    kpi.uptime_pct,
    kpi.cycle_efficiency_pct,
    kpi.avg_maintenance_usd
FROM robotics_kpi_series kpi
INNER JOIN market_segments ms ON ms.segment_id = kpi.segment_id
WHERE ms.is_active = 1
ORDER BY ms.segment_name, kpi.region, kpi.report_year;
