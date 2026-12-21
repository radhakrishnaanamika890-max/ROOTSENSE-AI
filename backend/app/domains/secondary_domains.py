from typing import Dict
from app.domains.base import (
    DependencyEdge,
    DomainAdapter,
    KnowledgePattern,
    MetricSpec,
    ScenarioSpec,
)


def build_secondary_adapters() -> Dict[str, DomainAdapter]:
    adapters = [
        DomainAdapter(
            key="healthcare",
            name="Healthcare Operations",
            tier="secondary",
            description="Operational infrastructure monitoring for ICU equipment availability, lab queues, and facility systems. Never performs patient diagnosis or treatment.",
            overview="Monitors ICU equipment availability, laboratory processing delays, hospital queue delays, and medical equipment downtime.",
            read_only_notice="OPERATIONAL INFRASTRUCTURE ONLY: Never diagnoses patients or recommends medical treatments.",
            components=["icu-equipment-pool", "lab-analyzer-queue", "ehs-intake-queue", "imaging-mri-unit"],
            dependencies=[
                DependencyEdge("ehs-intake-queue", "lab-analyzer-queue", "submits_to", 0.9),
                DependencyEdge("icu-equipment-pool", "imaging-mri-unit", "relies_on", 0.8),
            ],
            metrics_spec=[
                MetricSpec("icu_equipment_availability_pct", "icu-equipment-pool", "%", 97.5, 0.8, 92.0, 85.0, False, 0.0, 100.0),
                MetricSpec("lab_processing_delay_min", "lab-analyzer-queue", "min", 18.0, 3.0, 40.0, 75.0, True),
                MetricSpec("hospital_queue_delay_min", "ehs-intake-queue", "min", 14.0, 2.5, 35.0, 60.0, True),
                MetricSpec("medical_equipment_downtime_min", "imaging-mri-unit", "min/day", 4.0, 1.5, 25.0, 60.0, True),
            ],
            scenarios={
                "lab_queue_bottleneck": ScenarioSpec(
                    key="lab_queue_bottleneck",
                    name="Laboratory Processing & Intake Queue Delay",
                    description="Lab analyzer backlog increases turnaround and intake queue wait times.",
                    severity="high",
                    root_cause_hint="Automated lab analyzer queue saturation and sample routing delay",
                    first_abnormal_component="lab-analyzer-queue",
                    metric_shifts={"lab_processing_delay_min": {"mult": 3.8}, "hospital_queue_delay_min": {"mult": 2.9}},
                    log_templates=[{"component": "lab-analyzer-queue", "level": "ERROR", "error_code": "LAB_QUEUE_FULL", "message": "Sample conveyor buffer at 94% capacity"}],
                    event_templates=[{"component": "lab-analyzer-queue", "event_type": "queue_delay", "title": "Lab turnaround exceeded 65 minutes"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("HLT-KB-001", "Automated lab analyzer queue saturation and sample routing delay", "Facility Operations", ["lab_processing_delay_min", "hospital_queue_delay_min"], ["lab-analyzer-queue"], ["LAB_QUEUE_FULL"], "Sample intake outpaces analyzer throughput, backing up hospital queues.", ["Inspect analyzer conveyor status and biomedical engineering ticket log."]),
            ],
        ),
        DomainAdapter(
            key="agriculture",
            name="Agriculture Operations",
            tier="secondary",
            description="Precision agriculture telemetry for soil moisture, irrigation valves, water usage, and crop sensors.",
            overview="Monitors soil moisture abnormalities, irrigation failures, water usage anomalies, and crop monitoring telemetry.",
            components=["soil-sensor-grid", "irrigation-pump-01", "water-flow-meter", "crop-telemetry-hub"],
            dependencies=[
                DependencyEdge("irrigation-pump-01", "water-flow-meter", "monitored_by", 0.9),
                DependencyEdge("soil-sensor-grid", "irrigation-pump-01", "triggers", 0.85),
            ],
            metrics_spec=[
                MetricSpec("soil_moisture_pct", "soil-sensor-grid", "%", 42.0, 3.0, 28.0, 18.0, False, 0.0, 100.0),
                MetricSpec("irrigation_flow_lpm", "irrigation-pump-01", "L/min", 120.0, 8.0, 75.0, 40.0, False),
                MetricSpec("water_usage_anomaly_idx", "water-flow-meter", "idx", 0.1, 0.05, 0.55, 0.8, True, 0.0, 1.0),
            ],
            scenarios={
                "irrigation_pump_failure": ScenarioSpec(
                    key="irrigation_pump_failure",
                    name="Irrigation Pump Pressure Drop",
                    description="Irrigation flow drops and soil moisture declines across Sector B.",
                    severity="high",
                    root_cause_hint="Irrigation pump intake blockage or valve actuator failure",
                    first_abnormal_component="irrigation-pump-01",
                    metric_shifts={"irrigation_flow_lpm": {"mult": 0.25}, "soil_moisture_pct": {"mult": 0.52}, "water_usage_anomaly_idx": {"mult": 7.5}},
                    log_templates=[{"component": "irrigation-pump-01", "level": "ERROR", "error_code": "PUMP_LOW_FLOW", "message": "Mainline irrigation flow dropped 75%"}],
                    event_templates=[{"component": "irrigation-pump-01", "event_type": "equipment_fault", "title": "Irrigation pump flow anomaly"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("AGR-KB-001", "Irrigation pump intake blockage or valve actuator failure", "Irrigation Fault", ["irrigation_flow_lpm", "soil_moisture_pct"], ["irrigation-pump-01"], ["PUMP_LOW_FLOW"], "Loss of mainline flow prevents scheduled watering, reducing soil moisture.", ["Inspect pump intake strainer and valve actuator telemetry."]),
            ],
        ),
        DomainAdapter(
            key="energy",
            name="Energy & Utilities",
            tier="secondary",
            description="Grid and substation telemetry for power spikes, voltage fluctuations, transformer temperature, and load balance.",
            overview="Monitors power consumption spikes, voltage fluctuations, transformer temperature anomalies, and load imbalance.",
            components=["substation-transformer-01", "grid-feeder-line", "voltage-regulator", "smart-meter-gateway"],
            dependencies=[
                DependencyEdge("substation-transformer-01", "grid-feeder-line", "supplies", 0.98),
                DependencyEdge("grid-feeder-line", "voltage-regulator", "stabilized_by", 0.9),
            ],
            metrics_spec=[
                MetricSpec("power_consumption_mw", "grid-feeder-line", "MW", 48.0, 2.5, 65.0, 82.0, True),
                MetricSpec("voltage_fluctuation_pct", "voltage-regulator", "%", 1.1, 0.3, 4.5, 8.0, True),
                MetricSpec("transformer_temp_c", "substation-transformer-01", "°C", 62.0, 2.0, 82.0, 95.0, True),
                MetricSpec("load_imbalance_pct", "grid-feeder-line", "%", 3.5, 0.8, 10.0, 18.0, True),
            ],
            scenarios={
                "transformer_thermal_overload": ScenarioSpec(
                    key="transformer_thermal_overload",
                    name="Substation Transformer Thermal & Load Spike",
                    description="Power surge drives transformer temperature and voltage fluctuation upward.",
                    severity="critical",
                    root_cause_hint="Substation transformer phase overload and cooling fan degradation",
                    first_abnormal_component="substation-transformer-01",
                    metric_shifts={"power_consumption_mw": {"mult": 1.65}, "transformer_temp_c": {"mult": 1.52}, "voltage_fluctuation_pct": {"mult": 6.5}, "load_imbalance_pct": {"mult": 4.2}},
                    log_templates=[{"component": "substation-transformer-01", "level": "CRITICAL", "error_code": "XFMR_OVERTEMP", "message": "Winding temperature 96°C with 15% phase load imbalance"}],
                    event_templates=[{"component": "substation-transformer-01", "event_type": "grid_alert", "title": "Substation transformer thermal threshold breached"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("ENG-KB-001", "Substation transformer phase overload and cooling fan degradation", "Grid Overload", ["transformer_temp_c", "power_consumption_mw", "voltage_fluctuation_pct"], ["substation-transformer-01"], ["XFMR_OVERTEMP"], "Unbalanced feeder demand overheats transformer windings and destabilizes bus voltage.", ["Review SCADA phase current logs and transformer cooling bank status."]),
            ],
        ),
        DomainAdapter(
            key="logistics",
            name="Logistics & Supply Chain",
            tier="secondary",
            description="Supply chain monitoring for delivery delays, inventory mismatch, route deviations, and order backlogs.",
            overview="Monitors delivery delays, inventory mismatch, vehicle route deviations, and order backlogs.",
            components=["wms-inventory-core", "fleet-routing-engine", "order-fulfillment-hub", "carrier-gateway"],
            dependencies=[
                DependencyEdge("order-fulfillment-hub", "wms-inventory-core", "allocates_from", 0.92),
                DependencyEdge("order-fulfillment-hub", "fleet-routing-engine", "dispatches_via", 0.88),
            ],
            metrics_spec=[
                MetricSpec("delivery_delay_min", "fleet-routing-engine", "min", 12.0, 4.0, 45.0, 90.0, True),
                MetricSpec("inventory_mismatch_pct", "wms-inventory-core", "%", 0.5, 0.2, 3.0, 7.0, True),
                MetricSpec("order_backlog_count", "order-fulfillment-hub", "orders", 40.0, 10.0, 180.0, 350.0, True),
            ],
            scenarios={
                "fulfillment_backlog": ScenarioSpec(
                    key="fulfillment_backlog",
                    name="Warehouse Sync & Fulfillment Backlog",
                    description="Inventory sync mismatch stalls order allocation and delays dispatch.",
                    severity="high",
                    root_cause_hint="WMS inventory synchronization lag causing order allocation backlog",
                    first_abnormal_component="wms-inventory-core",
                    metric_shifts={"inventory_mismatch_pct": {"mult": 12.0}, "order_backlog_count": {"mult": 7.5}, "delivery_delay_min": {"mult": 5.0}},
                    log_templates=[{"component": "wms-inventory-core", "level": "ERROR", "error_code": "WMS_SYNC_LAG", "message": "Inventory reconciliation delta 6.4% blocking wave release"}],
                    event_templates=[{"component": "order-fulfillment-hub", "event_type": "backlog_alert", "title": "Order backlog exceeded 300 pending shipments"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("LOG-KB-001", "WMS inventory synchronization lag causing order allocation backlog", "Inventory Sync", ["inventory_mismatch_pct", "order_backlog_count"], ["wms-inventory-core"], ["WMS_SYNC_LAG"], "Stale stock counts prevent automated pick-wave generation.", ["Compare WMS cycle count feed against ERP ledger."]),
            ],
        ),
        DomainAdapter(
            key="telecom",
            name="Telecom Operations",
            tier="secondary",
            description="Radio access and core telecom monitoring for signal degradation, tower downtime, call failures, and congestion.",
            overview="Monitors network signal degradation, tower downtime, call failure rates, and network congestion.",
            components=["cell-tower-north", "core-packet-gateway", "sip-call-router", "backhaul-fiber"],
            dependencies=[
                DependencyEdge("cell-tower-north", "backhaul-fiber", "uplinks_via", 0.95),
                DependencyEdge("sip-call-router", "core-packet-gateway", "routes_through", 0.9),
            ],
            metrics_spec=[
                MetricSpec("signal_snr_db", "cell-tower-north", "dB", 24.0, 2.0, 14.0, 8.0, False),
                MetricSpec("call_failure_rate_pct", "sip-call-router", "%", 0.4, 0.15, 2.5, 6.0, True),
                MetricSpec("network_congestion_pct", "core-packet-gateway", "%", 35.0, 5.0, 75.0, 90.0, True),
            ],
            scenarios={
                "backhaul_congestion": ScenarioSpec(
                    key="backhaul_congestion",
                    name="Backhaul Congestion & Call Drop Surge",
                    description="Backhaul congestion degrades SNR and increases call failure rates.",
                    severity="high",
                    root_cause_hint="Cell tower backhaul fiber congestion and packet loss",
                    first_abnormal_component="backhaul-fiber",
                    metric_shifts={"network_congestion_pct": {"mult": 2.5}, "call_failure_rate_pct": {"mult": 14.0}, "signal_snr_db": {"mult": 0.45}},
                    log_templates=[{"component": "core-packet-gateway", "level": "ERROR", "error_code": "GTP_CONGESTION", "message": "Packet gateway buffer utilization 93%"}],
                    event_templates=[{"component": "cell-tower-north", "event_type": "rf_alert", "title": "Call drop rate breached 5%"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("TEL-KB-001", "Cell tower backhaul fiber congestion and packet loss", "Backhaul Congestion", ["network_congestion_pct", "call_failure_rate_pct"], ["backhaul-fiber", "core-packet-gateway"], ["GTP_CONGESTION"], "Saturated backhaul links drop SIP/RTP packets, causing call setup failures.", ["Inspect optical interface utilization on backhaul-fiber."]),
            ],
        ),
        DomainAdapter(
            key="smart_cities",
            name="Smart Cities",
            tier="secondary",
            description="Urban infrastructure telemetry for traffic signals, congestion, streetlights, and public utilities.",
            overview="Monitors traffic congestion, streetlight failures, public infrastructure disruptions, and traffic signal abnormalities.",
            components=["traffic-signal-controller", "corridor-sensors", "streetlight-mesh", "city-ops-broker"],
            dependencies=[
                DependencyEdge("traffic-signal-controller", "city-ops-broker", "syncs_with", 0.85),
                DependencyEdge("corridor-sensors", "traffic-signal-controller", "feeds", 0.9),
            ],
            metrics_spec=[
                MetricSpec("traffic_congestion_idx", "corridor-sensors", "idx", 0.32, 0.06, 0.7, 0.88, True, 0.0, 1.0),
                MetricSpec("streetlight_uptime_pct", "streetlight-mesh", "%", 99.1, 0.4, 95.0, 90.0, False, 0.0, 100.0),
                MetricSpec("signal_timing_drift_ms", "traffic-signal-controller", "ms", 15.0, 4.0, 120.0, 300.0, True),
            ],
            scenarios={
                "signal_controller_desync": ScenarioSpec(
                    key="signal_controller_desync",
                    name="Traffic Signal Timing Desynchronization",
                    description="Signal controller clock drift causes corridor-wide congestion.",
                    severity="high",
                    root_cause_hint="Traffic signal controller NTP/PTP sync loss",
                    first_abnormal_component="traffic-signal-controller",
                    metric_shifts={"signal_timing_drift_ms": {"mult": 18.0}, "traffic_congestion_idx": {"mult": 2.6}},
                    log_templates=[{"component": "traffic-signal-controller", "level": "WARN", "error_code": "SIGNAL_DESYNC", "message": "Intersection phase offset exceeded 280ms"}],
                    event_templates=[{"component": "corridor-sensors", "event_type": "traffic_alert", "title": "Main corridor congestion index > 0.85"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("CIT-KB-001", "Traffic signal controller NTP/PTP sync loss", "Control Sync", ["signal_timing_drift_ms", "traffic_congestion_idx"], ["traffic-signal-controller"], ["SIGNAL_DESYNC"], "Loss of green-wave synchronization creates cascading intersection queues.", ["Check NTP/PTP time sync status on corridor controllers."]),
            ],
        ),
        DomainAdapter(
            key="water",
            name="Water Management",
            tier="secondary",
            description="Municipal water distribution monitoring for pipeline pressure, leak indicators, quality sensors, and consumption.",
            overview="Monitors pipeline pressure drops, leakage indicators, water quality sensor anomalies, and unexpected consumption.",
            components=["main-trunk-pipeline", "pressure-sensor-zone4", "water-quality-probe", "booster-station"],
            dependencies=[
                DependencyEdge("booster-station", "main-trunk-pipeline", "pressurizes", 0.95),
                DependencyEdge("main-trunk-pipeline", "pressure-sensor-zone4", "monitored_by", 0.9),
            ],
            metrics_spec=[
                MetricSpec("pipeline_pressure_psi", "pressure-sensor-zone4", "PSI", 62.0, 2.0, 45.0, 32.0, False),
                MetricSpec("leakage_acoustic_idx", "main-trunk-pipeline", "idx", 0.1, 0.04, 0.55, 0.8, True, 0.0, 1.0),
                MetricSpec("turbidity_ntu", "water-quality-probe", "NTU", 0.4, 0.1, 1.5, 3.0, True),
            ],
            scenarios={
                "main_trunk_leak": ScenarioSpec(
                    key="main_trunk_leak",
                    name="Zone 4 Pipeline Pressure Drop & Leak Indicator",
                    description="Sudden pressure drop paired with elevated acoustic leak index.",
                    severity="critical",
                    root_cause_hint="Zone 4 main trunk pipeline joint rupture / leakage",
                    first_abnormal_component="main-trunk-pipeline",
                    metric_shifts={"pipeline_pressure_psi": {"mult": 0.48}, "leakage_acoustic_idx": {"mult": 8.2}},
                    log_templates=[{"component": "pressure-sensor-zone4", "level": "CRITICAL", "error_code": "PRESSURE_DROP", "message": "Zone 4 pressure fell to 29 PSI with acoustic anomaly 0.86"}],
                    event_templates=[{"component": "main-trunk-pipeline", "event_type": "leak_alert", "title": "Probable pipeline leak in Zone 4"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("WTR-KB-001", "Zone 4 main trunk pipeline joint rupture / leakage", "Pipeline Leak", ["pipeline_pressure_psi", "leakage_acoustic_idx"], ["main-trunk-pipeline", "pressure-sensor-zone4"], ["PRESSURE_DROP"], "Structural leak reduces downstream pressure and generates acoustic noise.", ["Dispatch field crew to inspect Zone 4 valve chamber."]),
            ],
        ),
        DomainAdapter(
            key="buildings",
            name="Smart Buildings",
            tier="secondary",
            description="Building management system (BMS) telemetry for HVAC, elevators, energy draw, and facility equipment.",
            overview="Monitors HVAC abnormalities, elevator downtime, abnormal energy consumption, and building equipment failures.",
            components=["hvac-chiller-plant", "elevator-bank-east", "bms-controller", "smart-meter-main"],
            dependencies=[
                DependencyEdge("bms-controller", "hvac-chiller-plant", "schedules", 0.9),
                DependencyEdge("smart-meter-main", "hvac-chiller-plant", "meters", 0.85),
            ],
            metrics_spec=[
                MetricSpec("hvac_supply_temp_c", "hvac-chiller-plant", "°C", 13.5, 0.8, 18.0, 22.0, True),
                MetricSpec("elevator_uptime_pct", "elevator-bank-east", "%", 99.5, 0.3, 95.0, 88.0, False, 0.0, 100.0),
                MetricSpec("building_energy_kw", "smart-meter-main", "kW", 240.0, 12.0, 320.0, 390.0, True),
            ],
            scenarios={
                "hvac_chiller_fault": ScenarioSpec(
                    key="hvac_chiller_fault",
                    name="HVAC Chiller Plant Efficiency Loss",
                    description="Chiller supply temperature rises while building energy draw spikes.",
                    severity="high",
                    root_cause_hint="HVAC chiller compressor fouling or refrigerant pressure loss",
                    first_abnormal_component="hvac-chiller-plant",
                    metric_shifts={"hvac_supply_temp_c": {"mult": 1.65}, "building_energy_kw": {"mult": 1.55}},
                    log_templates=[{"component": "hvac-chiller-plant", "level": "ERROR", "error_code": "CHILLER_HIGH_TEMP", "message": "Supply air temp 22.4°C despite 100% compressor load"}],
                    event_templates=[{"component": "hvac-chiller-plant", "event_type": "hvac_alert", "title": "Chiller plant thermal efficiency degraded"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("BLD-KB-001", "HVAC chiller compressor fouling or refrigerant pressure loss", "HVAC Fault", ["hvac_supply_temp_c", "building_energy_kw"], ["hvac-chiller-plant"], ["CHILLER_HIGH_TEMP"], "Reduced heat exchange forces compressors to run continuously at high wattage.", ["Inspect chiller condenser coils and refrigerant pressure gauges."]),
            ],
        ),
        DomainAdapter(
            key="education",
            name="Education Systems",
            tier="secondary",
            description="Digital learning infrastructure monitoring for LMS availability, exam portals, and attendance sync.",
            overview="Monitors LMS downtime, examination portal failures, attendance synchronization problems, and learning infrastructure.",
            components=["lms-web-cluster", "exam-portal-api", "attendance-sync-worker", "student-db"],
            dependencies=[
                DependencyEdge("exam-portal-api", "student-db", "reads_from", 0.95),
                DependencyEdge("lms-web-cluster", "student-db", "reads_from", 0.9),
                DependencyEdge("attendance-sync-worker", "student-db", "syncs_to", 0.85),
            ],
            metrics_spec=[
                MetricSpec("lms_availability_pct", "lms-web-cluster", "%", 99.8, 0.1, 98.0, 94.0, False, 0.0, 100.0),
                MetricSpec("exam_portal_error_pct", "exam-portal-api", "%", 0.2, 0.1, 2.0, 5.0, True),
                MetricSpec("attendance_sync_lag_sec", "attendance-sync-worker", "s", 8.0, 3.0, 60.0, 180.0, True),
            ],
            scenarios={
                "exam_portal_overload": ScenarioSpec(
                    key="exam_portal_overload",
                    name="Exam Portal Concurrent Submission Spike",
                    description="Exam portal errors surge and attendance sync lags during peak assessment.",
                    severity="critical",
                    root_cause_hint="Student DB lock contention during concurrent exam submissions",
                    first_abnormal_component="student-db",
                    metric_shifts={"exam_portal_error_pct": {"mult": 22.0, "offset": 2.0}, "attendance_sync_lag_sec": {"mult": 20.0}, "lms_availability_pct": {"mult": 0.93}},
                    log_templates=[{"component": "exam-portal-api", "level": "ERROR", "error_code": "EXAM_SUBMIT_503", "message": "Deadlock detected on student_submissions table"}],
                    event_templates=[{"component": "exam-portal-api", "event_type": "portal_alert", "title": "Exam portal error rate exceeded 5%"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("EDU-KB-001", "Student DB lock contention during concurrent exam submissions", "Database Contention", ["exam_portal_error_pct", "attendance_sync_lag_sec"], ["student-db", "exam-portal-api"], ["EXAM_SUBMIT_503"], "Simultaneous exam writes lock shared tables, stalling both exam APIs and attendance sync.", ["Review database lock waits and connection pool metrics."]),
            ],
        ),
        DomainAdapter(
            key="aviation",
            name="Aviation Operations",
            tier="secondary",
            description="Airport ground operations monitoring for flight scheduling delays, baggage handling, and ground service turnaround.",
            overview="Monitors flight scheduling delays, baggage handling failures, airport operational bottlenecks, and ground service delays.",
            components=["flight-schedule-engine", "baggage-carousel-system", "ground-crew-dispatch", "gate-allocation-hub"],
            dependencies=[
                DependencyEdge("flight-schedule-engine", "gate-allocation-hub", "assigns", 0.95),
                DependencyEdge("gate-allocation-hub", "ground-crew-dispatch", "coordinates", 0.9),
                DependencyEdge("gate-allocation-hub", "baggage-carousel-system", "routes_to", 0.85),
            ],
            metrics_spec=[
                MetricSpec("flight_delay_avg_min", "flight-schedule-engine", "min", 9.0, 3.0, 25.0, 45.0, True),
                MetricSpec("baggage_sort_error_pct", "baggage-carousel-system", "%", 0.4, 0.15, 2.5, 5.0, True),
                MetricSpec("ground_turnaround_min", "ground-crew-dispatch", "min", 32.0, 4.0, 50.0, 70.0, True),
            ],
            scenarios={
                "baggage_sort_bottleneck": ScenarioSpec(
                    key="baggage_sort_bottleneck",
                    name="Baggage Handling & Turnaround Bottleneck",
                    description="Baggage sorting errors cascade into ground turnaround and flight delays.",
                    severity="high",
                    root_cause_hint="Baggage carousel RFID scanner fault causing manual sort turnaround delays",
                    first_abnormal_component="baggage-carousel-system",
                    metric_shifts={"baggage_sort_error_pct": {"mult": 14.0}, "ground_turnaround_min": {"mult": 2.1}, "flight_delay_avg_min": {"mult": 4.5}},
                    log_templates=[{"component": "baggage-carousel-system", "level": "ERROR", "error_code": "RFID_SORT_FAIL", "message": "Terminal 2 diverter RFID read failure rate 6.1%"}],
                    event_templates=[{"component": "baggage-carousel-system", "event_type": "ops_alert", "title": "Baggage sort error rate exceeded 5%"}],
                ),
            },
            knowledge_base=[
                KnowledgePattern("AVN-KB-001", "Baggage carousel RFID scanner fault causing manual sort turnaround delays", "Ground Bottleneck", ["baggage_sort_error_pct", "ground_turnaround_min", "flight_delay_avg_min"], ["baggage-carousel-system"], ["RFID_SORT_FAIL"], "Misrouted bags require manual handling, extending aircraft gate turnaround.", ["Inspect Terminal 2 diverter RFID reader diagnostics."]),
            ],
        ),
    ]
    return {a.key: a for a in adapters}
