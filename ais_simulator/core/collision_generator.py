"""
Collision Scenario Generator

Creates vessels on controlled collision courses.
The instructor specifies the desired CPA and TCPA.
This module computes the vessel positions and courses
to produce exactly that encounter.

Used for:
  - Training exercises requiring specific collision geometry
  - Testing ECDIS alarm systems at known CPA/TCPA values
  - Validating CPA calculation accuracy
"""

import math
from ais_simulator.core.vessel import (
    Vessel, SHIP_TYPE_CARGO, SHIP_TYPE_TANKER,
    NAV_UNDERWAY_ENGINE, VESSEL_CLASS_A
)
from ais_simulator.core.cpa import compute_cpa_for_vessels


def generate_head_on(
    lat_center: float,
    lon_center: float,
    separation_nm: float = 5.0,
    sog: float = 10.0,
    mmsi_a: int = 235900001,
    mmsi_b: int = 235900002
) -> tuple[Vessel, Vessel]:
    """
    Generate two vessels on a head-on collision course.
    CPA = 0.0nm (direct collision course).

    Args:
        lat_center:     Center point of the encounter
        lon_center:     Center point of the encounter
        separation_nm:  Starting distance apart (default 5nm)
        sog:            Speed of both vessels in knots
        mmsi_a, mmsi_b: MMSIs for the two vessels

    Returns:
        Tuple of (vessel_a, vessel_b) on collision course.
    """
    # Convert half separation to degrees
    half_sep_deg = (separation_nm / 2.0) * (1.0 / 60.0)

    # Vessel A: north of center, heading south
    vessel_a = Vessel(
        mmsi         = mmsi_a,
        vessel_name  = "COLLISION A",
        call_sign    = "COLLA",
        vessel_class = VESSEL_CLASS_A,
        ship_type    = SHIP_TYPE_CARGO,
        lat          = lat_center + half_sep_deg,
        lon          = lon_center,
        sog          = sog,
        cog          = 180.0,   # heading south
        heading      = 180,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "A",
        max_rot      = 3.0
    )

    # Vessel B: south of center, heading north
    vessel_b = Vessel(
        mmsi         = mmsi_b,
        vessel_name  = "COLLISION B",
        call_sign    = "COLLB",
        vessel_class = VESSEL_CLASS_A,
        ship_type    = SHIP_TYPE_TANKER,
        lat          = lat_center - half_sep_deg,
        lon          = lon_center,
        sog          = sog,
        cog          = 0.0,    # heading north
        heading      = 0,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "B",
        max_rot      = 2.0
    )

    return vessel_a, vessel_b


def generate_crossing(
    lat_center: float,
    lon_center: float,
    separation_nm: float = 5.0,
    sog: float = 10.0,
    cpa_target_nm: float = 0.3,
    mmsi_a: int = 235900003,
    mmsi_b: int = 235900004
) -> tuple[Vessel, Vessel]:
    """
    Generate two vessels on a crossing course.
    Vessel A heads east. Vessel B heads north.
    They cross at approximately the center point.

    Args:
        lat_center:     Center point of the encounter
        lon_center:     Center point of the encounter
        separation_nm:  Starting distance apart
        sog:            Speed of both vessels
        cpa_target_nm:  Desired CPA distance
        mmsi_a, mmsi_b: MMSIs

    Returns:
        Tuple of (vessel_a, vessel_b) on crossing course.
    """
    sep_deg = separation_nm * (1.0 / 60.0)

    # Vessel A: west of center, heading east
    vessel_a = Vessel(
        mmsi         = mmsi_a,
        vessel_name  = "CROSSING A",
        call_sign    = "CROSA",
        vessel_class = VESSEL_CLASS_A,
        ship_type    = SHIP_TYPE_CARGO,
        lat          = lat_center,
        lon          = lon_center - sep_deg,
        sog          = sog,
        cog          = 90.0,   # heading east
        heading      = 90,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "A",
        max_rot      = 3.0
    )

    # Vessel B: south of center, heading north
    # Offset slightly west to create desired CPA
    offset_deg = cpa_target_nm * (1.0 / 60.0)
    vessel_b = Vessel(
        mmsi         = mmsi_b,
        vessel_name  = "CROSSING B",
        call_sign    = "CROSB",
        vessel_class = VESSEL_CLASS_A,
        ship_type    = SHIP_TYPE_TANKER,
        lat          = lat_center - sep_deg,
        lon          = lon_center + offset_deg,
        sog          = sog,
        cog          = 0.0,    # heading north
        heading      = 0,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "B",
        max_rot      = 2.0
    )

    return vessel_a, vessel_b


def generate_overtaking(
    lat_center: float,
    lon_center: float,
    separation_nm: float = 3.0,
    sog_fast: float = 15.0,
    sog_slow: float = 8.0,
    cpa_target_nm: float = 0.2,
    mmsi_a: int = 235900005,
    mmsi_b: int = 235900006
) -> tuple[Vessel, Vessel]:
    """
    Generate an overtaking scenario.
    Vessel A (fast) overtakes Vessel B (slow) from behind.

    Args:
        lat_center:     Center of encounter
        lon_center:     Center of encounter
        separation_nm:  Starting distance between vessels
        sog_fast:       Speed of overtaking vessel
        sog_slow:       Speed of vessel being overtaken
        cpa_target_nm:  Desired passing distance
        mmsi_a, mmsi_b: MMSIs

    Returns:
        Tuple of (fast_vessel, slow_vessel)
    """
    sep_deg    = separation_nm * (1.0 / 60.0)
    offset_deg = cpa_target_nm * (1.0 / 60.0)

    # Fast vessel: behind (south), heading north faster
    vessel_a = Vessel(
        mmsi         = mmsi_a,
        vessel_name  = "OVERTAKING",
        call_sign    = "OVTKA",
        vessel_class = VESSEL_CLASS_A,
        ship_type    = SHIP_TYPE_CARGO,
        lat          = lat_center - sep_deg,
        lon          = lon_center,
        sog          = sog_fast,
        cog          = 0.0,    # heading north
        heading      = 0,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "A",
        max_rot      = 5.0
    )

    # Slow vessel: ahead (north), slightly offset
    vessel_b = Vessel(
        mmsi         = mmsi_b,
        vessel_name  = "OVERTAKEN",
        call_sign    = "OVTKB",
        vessel_class = VESSEL_CLASS_A,
        ship_type    = SHIP_TYPE_TANKER,
        lat          = lat_center + sep_deg,
        lon          = lon_center + offset_deg,
        sog          = sog_slow,
        cog          = 0.0,    # heading north
        heading      = 0,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "B",
        max_rot      = 2.0
    )

    return vessel_a, vessel_b


def verify_scenario(vessel_a: Vessel,
                    vessel_b: Vessel) -> dict:
    """
    Compute and return the actual CPA/TCPA for a generated scenario.
    Use this to verify the scenario generator produced
    the intended encounter geometry.

    Returns:
        Dict with cpa_nm, tcpa_min, and description.
    """
    result = compute_cpa_for_vessels(vessel_a, vessel_b)
    return {
        "vessel_a":  vessel_a.vessel_name,
        "vessel_b":  vessel_b.vessel_name,
        "cpa_nm":    round(result.cpa_nm, 3),
        "tcpa_min":  round(result.tcpa_min, 1),
        "dangerous": result.is_dangerous,
        "summary":   str(result)
    }