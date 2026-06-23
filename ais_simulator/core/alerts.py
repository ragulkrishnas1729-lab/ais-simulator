"""
AIS Collision Alert System

Monitors all vessel pairs for dangerous CPA/TCPA situations.
Generates alerts when thresholds are breached.
Uses distance pre-filtering to avoid unnecessary computation.

Alert levels:
  WARNING  — CPA < 1.0nm AND TCPA < 30min
  DANGER   — CPA < 0.5nm AND TCPA < 15min
  CRITICAL — CPA < 0.2nm AND TCPA < 5min
"""

import time
import logging
from dataclasses import dataclass
from ais_simulator.core.cpa import (
    compute_cpa_for_vessels,
    current_distance_nm,
    CPAResult
)

logger = logging.getLogger(__name__)


@dataclass
class CollisionAlert:
    """
    A collision alert between two vessels.

    Attributes:
        mmsi_a, mmsi_b:  MMSIs of the two vessels
        name_a, name_b:  Vessel names
        cpa_nm:          Closest Point of Approach (nautical miles)
        tcpa_min:        Time to CPA (minutes)
        level:           'WARNING', 'DANGER', or 'CRITICAL'
        timestamp:       When this alert was generated
    """
    mmsi_a:    int
    mmsi_b:    int
    name_a:    str
    name_b:    str
    cpa_nm:    float
    tcpa_min:  float
    level:     str
    timestamp: float

    def __str__(self) -> str:
        return (
            f"[{self.level}] {self.name_a} ↔ {self.name_b}: "
            f"CPA={self.cpa_nm:.2f}nm "
            f"TCPA={self.tcpa_min:.1f}min"
        )


class AlertSystem:
    """
    Monitors vessel pairs and generates collision alerts.

    Uses three-tier alerting:
      WARNING  — early awareness
      DANGER   — action recommended
      CRITICAL — immediate action required

    Performance optimizations:
      1. Distance pre-filter: skip pairs > max_range_nm apart
      2. Update interval: only recompute every update_interval seconds
      3. Cache results between updates
    """

    # Alert thresholds
    CRITICAL_CPA_NM   = 0.2
    CRITICAL_TCPA_MIN = 5.0
    DANGER_CPA_NM     = 0.5
    DANGER_TCPA_MIN   = 15.0
    WARNING_CPA_NM    = 1.0
    WARNING_TCPA_MIN  = 30.0

    def __init__(self,
                 max_range_nm: float = 20.0,
                 update_interval: float = 10.0):
        """
        Args:
            max_range_nm:     Skip CPA computation if vessels
                             are more than this far apart.
                             Default 20nm covers all realistic
                             collision scenarios.
            update_interval: Seconds between CPA recalculations.
                            Default 10s matches AIS update rate.
        """
        self.max_range_nm    = max_range_nm
        self.update_interval = update_interval
        self._last_update    = 0.0
        self._active_alerts: dict[tuple, CollisionAlert] = {}
        self._alert_history: list[CollisionAlert] = []
        self._total_checks   = 0
        self._skipped_checks = 0

    def update(self, vessels: list) -> list[CollisionAlert]:
        """
        Check all vessel pairs and return current active alerts.

        Call this every simulation tick. It internally throttles
        to update_interval so expensive computation does not
        run every second.

        Args:
            vessels: List of Vessel objects from simulation.

        Returns:
            List of currently active CollisionAlert objects.
        """
        now = time.time()

        # Throttle: only recompute at update_interval
        if now - self._last_update < self.update_interval:
            return list(self._active_alerts.values())

        self._last_update = now
        new_alerts = {}

        # Only check moving vessels — static vessels cannot collide
        moving = [
            v for v in vessels
            if v.sog > 0.1 and
            hasattr(v, 'vessel_class') and
            v.vessel_class in ('A', 'B')
        ]

        # Check every pair
        for i in range(len(moving)):
            for j in range(i + 1, len(moving)):
                va = moving[i]
                vb = moving[j]
                self._total_checks += 1

                # ── Distance pre-filter ───────────────────────────
                dist = current_distance_nm(
                    va.lat, va.lon, vb.lat, vb.lon
                )
                if dist > self.max_range_nm:
                    self._skipped_checks += 1
                    continue

                # ── Full CPA computation ──────────────────────────
                result = compute_cpa_for_vessels(
                    va, vb,
                    cpa_threshold_nm   = self.DANGER_CPA_NM,
                    tcpa_threshold_min = self.DANGER_TCPA_MIN
                )

                # ── Determine alert level ─────────────────────────
                level = self._assess_level(result)
                if level is None:
                    continue

                # ── Create alert ──────────────────────────────────
                pair_key = (
                    min(va.mmsi, vb.mmsi),
                    max(va.mmsi, vb.mmsi)
                )
                alert = CollisionAlert(
                    mmsi_a    = va.mmsi,
                    mmsi_b    = vb.mmsi,
                    name_a    = va.vessel_name,
                    name_b    = vb.vessel_name,
                    cpa_nm    = result.cpa_nm,
                    tcpa_min  = result.tcpa_min,
                    level     = level,
                    timestamp = now
                )
                new_alerts[pair_key] = alert

                # Log new alerts
                if pair_key not in self._active_alerts:
                    logger.warning(f"NEW ALERT: {alert}")
                    print(f"\n⚠️  {alert}\n")
                    self._alert_history.append(alert)

        # Log resolved alerts
        for key in self._active_alerts:
            if key not in new_alerts:
                old = self._active_alerts[key]
                logger.info(
                    f"RESOLVED: {old.name_a} ↔ {old.name_b}"
                )
                print(
                    f"\n✓ RESOLVED: "
                    f"{old.name_a} ↔ {old.name_b}\n"
                )

        self._active_alerts = new_alerts
        return list(self._active_alerts.values())

    def _assess_level(self, result: CPAResult):
        """
        Determine alert level from CPA result.
        Returns 'CRITICAL', 'DANGER', 'WARNING', or None.
        """
        if result.tcpa_min <= 0:
            return None   # past CPA, diverging

        if (result.cpa_nm   < self.CRITICAL_CPA_NM and
                result.tcpa_min < self.CRITICAL_TCPA_MIN):
            return 'CRITICAL'

        if (result.cpa_nm   < self.DANGER_CPA_NM and
                result.tcpa_min < self.DANGER_TCPA_MIN):
            return 'DANGER'

        if (result.cpa_nm   < self.WARNING_CPA_NM and
                result.tcpa_min < self.WARNING_TCPA_MIN):
            return 'WARNING'

        return None

    @property
    def active_alert_count(self) -> int:
        return len(self._active_alerts)

    @property
    def efficiency(self) -> float:
        """Percentage of checks skipped by distance pre-filter."""
        if self._total_checks == 0:
            return 0.0
        return (self._skipped_checks / self._total_checks) * 100

    def status(self) -> str:
        return (
            f"AlertSystem: {self.active_alert_count} active alerts | "
            f"checks={self._total_checks} "
            f"skipped={self._skipped_checks} "
            f"({self.efficiency:.0f}% filtered)"
        )