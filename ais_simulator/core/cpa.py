"""
CPA/TCPA Calculator

Computes Closest Point of Approach (CPA) and
Time to Closest Point of Approach (TCPA) for two vessels.

All mathematics uses relative velocity vectors.
Positions converted to metres for calculation accuracy.

Reference: Bowditch 'The American Practical Navigator' Chapter 22
"""

import math
from dataclasses import dataclass


METRES_PER_NM = 1852.0


@dataclass
class CPAResult:
    """
    Result of a CPA/TCPA calculation.

    Attributes:
        cpa_nm:      Closest Point of Approach in nautical miles.
                     Zero means collision course.
        tcpa_min:    Time to CPA in minutes.
                     Negative means vessels already past CPA (diverging).
        vessel_a_mmsi: MMSI of first vessel.
        vessel_b_mmsi: MMSI of second vessel.
        is_dangerous:  True if CPA and TCPA exceed alert thresholds.
    """
    cpa_nm:          float
    tcpa_min:        float
    vessel_a_mmsi:   int
    vessel_b_mmsi:   int
    is_dangerous:    bool = False

    def __str__(self) -> str:
        status = "ALERT" if self.is_dangerous else "safe"
        return (
            f"CPA({self.vessel_a_mmsi}↔{self.vessel_b_mmsi}): "
            f"CPA={self.cpa_nm:.2f}nm "
            f"TCPA={self.tcpa_min:.1f}min [{status}]"
        )


def _metres_per_degree_lon(lat_degrees: float) -> float:
    """Metres per degree of longitude at given latitude."""
    return 111320.0 * math.cos(math.radians(lat_degrees))


def _course_to_velocity(sog_knots: float,
                         cog_degrees: float) -> tuple[float, float]:
    """
    Convert speed and course to velocity vector in metres/second.

    Course 0°   = north = positive Y
    Course 90°  = east  = positive X
    Course 180° = south = negative Y
    Course 270° = west  = negative X

    Returns:
        (vx, vy) velocity in metres/second
    """
    sog_mps = sog_knots * METRES_PER_NM / 3600.0
    vx = sog_mps * math.sin(math.radians(cog_degrees))
    vy = sog_mps * math.cos(math.radians(cog_degrees))
    return vx, vy


def compute_cpa(
    mmsi_a: int, lat_a: float, lon_a: float,
    sog_a: float, cog_a: float,
    mmsi_b: int, lat_b: float, lon_b: float,
    sog_b: float, cog_b: float,
    cpa_threshold_nm:  float = 0.5,
    tcpa_threshold_min: float = 15.0
) -> CPAResult:
    """
    Compute CPA and TCPA between two vessels.

    Uses flat-earth approximation — accurate for distances
    under 50 nautical miles which covers all collision scenarios.

    Args:
        mmsi_a, lat_a, lon_a, sog_a, cog_a: Vessel A state
        mmsi_b, lat_b, lon_b, sog_b, cog_b: Vessel B state
        cpa_threshold_nm:   Alert if CPA below this (default 0.5nm)
        tcpa_threshold_min: Alert if TCPA below this (default 15min)

    Returns:
        CPAResult with CPA, TCPA, and danger flag.
    """
    # ── Step 1: Relative position (metres) ───────────────────────
    # Use vessel A as the origin
    m_per_deg_lon = _metres_per_degree_lon(lat_a)

    rel_x = (lon_b - lon_a) * m_per_deg_lon   # east-west
    rel_y = (lat_b - lat_a) * 111320.0         # north-south

    # ── Step 2: Velocity vectors (metres/second) ──────────────────
    vax, vay = _course_to_velocity(sog_a, cog_a)
    vbx, vby = _course_to_velocity(sog_b, cog_b)

    # ── Step 3: Relative velocity ─────────────────────────────────
    rel_vx = vbx - vax
    rel_vy = vby - vay

    # ── Step 4: Time of CPA ───────────────────────────────────────
    # TCPA = -(rel_pos · rel_vel) / |rel_vel|²
    # This is the time when d/dt(distance²) = 0
    vel_sq = rel_vx**2 + rel_vy**2

    if vel_sq < 1e-6:
        # Vessels moving at identical velocity — parallel formation
        # CPA = current distance, TCPA = infinite (use 0)
        tcpa_seconds = 0.0
    else:
        dot = rel_x * rel_vx + rel_y * rel_vy
        tcpa_seconds = -dot / vel_sq

    # ── Step 5: Position at CPA ───────────────────────────────────
    if tcpa_seconds < 0:
        # Already past CPA — use current separation as CPA
        cpa_x = rel_x
        cpa_y = rel_y
    else:
        cpa_x = rel_x + rel_vx * tcpa_seconds
        cpa_y = rel_y + rel_vy * tcpa_seconds

    # ── Step 6: CPA distance ──────────────────────────────────────
    cpa_metres = math.sqrt(cpa_x**2 + cpa_y**2)
    cpa_nm     = cpa_metres / METRES_PER_NM
    tcpa_min   = tcpa_seconds / 60.0

    # ── Step 7: Danger assessment ─────────────────────────────────
    is_dangerous = (
        cpa_nm    < cpa_threshold_nm and
        tcpa_min  > 0 and                    # must be in the future
        tcpa_min  < tcpa_threshold_min
    )

    return CPAResult(
        cpa_nm        = cpa_nm,
        tcpa_min      = tcpa_min,
        vessel_a_mmsi = mmsi_a,
        vessel_b_mmsi = mmsi_b,
        is_dangerous  = is_dangerous
    )


def compute_cpa_for_vessels(vessel_a, vessel_b,
                             cpa_threshold_nm: float = 0.5,
                             tcpa_threshold_min: float = 15.0
                             ) -> CPAResult:
    """
    Convenience wrapper — takes Vessel objects directly.

    Args:
        vessel_a: Vessel object with mmsi, lat, lon, sog, cog
        vessel_b: Vessel object with mmsi, lat, lon, sog, cog

    Returns:
        CPAResult
    """
    return compute_cpa(
        mmsi_a = vessel_a.mmsi,
        lat_a  = vessel_a.lat,
        lon_a  = vessel_a.lon,
        sog_a  = vessel_a.sog,
        cog_a  = vessel_a.cog,
        mmsi_b = vessel_b.mmsi,
        lat_b  = vessel_b.lat,
        lon_b  = vessel_b.lon,
        sog_b  = vessel_b.sog,
        cog_b  = vessel_b.cog,
        cpa_threshold_nm   = cpa_threshold_nm,
        tcpa_threshold_min = tcpa_threshold_min
    )


def current_distance_nm(lat_a: float, lon_a: float,
                         lat_b: float, lon_b: float) -> float:
    """
    Compute current distance between two positions in nautical miles.
    Used as a pre-filter before full CPA computation.

    Args:
        lat_a, lon_a: First position in decimal degrees.
        lat_b, lon_b: Second position in decimal degrees.

    Returns:
        Distance in nautical miles.
    """
    m_per_deg_lon = _metres_per_degree_lon(lat_a)
    dx = (lon_b - lon_a) * m_per_deg_lon
    dy = (lat_b - lat_a) * 111320.0
    dist_m = math.sqrt(dx**2 + dy**2)
    return dist_m / METRES_PER_NM