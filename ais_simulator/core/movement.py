"""
AIS Simulator — Vessel Movement Engine

Pure physics calculations for vessel movement.
No I/O, no networking, no AIS encoding.
Just mathematics.

All positions in decimal degrees.
All speeds in knots.
All angles in degrees (converted to radians internally).
All times in seconds.
"""

import math


# ── Constants ─────────────────────────────────────────────────────
METRES_PER_NAUTICAL_MILE = 1852.0
METRES_PER_DEGREE_LAT    = 111320.0   # approximately constant


def knots_to_metres_per_second(knots: float) -> float:
    """
    Convert speed from knots to metres per second.

    1 knot = 1 nautical mile per hour
           = 1852 metres per hour
           = 1852/3600 metres per second
           = 0.5144 metres per second

    Args:
        knots: Speed in knots.

    Returns:
        Speed in metres per second.
    """
    return knots * METRES_PER_NAUTICAL_MILE / 3600.0


def metres_per_degree_lon(lat_degrees: float) -> float:
    """
    How many metres in one degree of longitude at a given latitude.

    Longitude degrees get smaller as you move toward the poles.
    At the equator 1° longitude = 111320 metres.
    At 60°N       1° longitude = 111320 × cos(60°) = 55660 metres.
    At the poles  1° longitude = 0 metres.

    Args:
        lat_degrees: Current latitude in decimal degrees.

    Returns:
        Metres per degree of longitude at that latitude.
    """
    return METRES_PER_DEGREE_LAT * math.cos(math.radians(lat_degrees))


def move_vessel(lat: float, lon: float, sog: float,
                cog: float, dt_seconds: float) -> tuple[float, float]:
    """
    Compute new vessel position after dt_seconds of movement.

    Uses flat-earth approximation — accurate to 0.01% for
    distances under 100 nautical miles.

    Args:
        lat:        Current latitude in decimal degrees.
        lon:        Current longitude in decimal degrees.
        sog:        Speed over ground in knots.
        cog:        Course over ground in degrees (0-360).
        dt_seconds: Time elapsed in seconds.

    Returns:
        Tuple of (new_latitude, new_longitude) in decimal degrees.
    """
    if sog < 0.01:
        return lat, lon

    # Step 1: compute distance travelled in metres
    speed_mps       = knots_to_metres_per_second(sog)
    distance_metres = speed_mps * dt_seconds

    # Step 2: convert course to radians
    cog_rad = math.radians(cog)

    # Step 3: split distance into north and east components
    # cos gives the north-south component
    # sin gives the east-west component
    delta_north = distance_metres * math.cos(cog_rad)
    delta_east  = distance_metres * math.sin(cog_rad)

    # Step 4: convert metre deltas to degree deltas
    delta_lat = delta_north / METRES_PER_DEGREE_LAT
    delta_lon = delta_east  / metres_per_degree_lon(lat)

    # Step 5: compute new position
    new_lat = lat + delta_lat
    new_lon = lon + delta_lon

    # Step 6: clamp and wrap
    new_lat, new_lon = clamp_position(new_lat, new_lon)

    return new_lat, new_lon


def clamp_position(lat: float, lon: float) -> tuple[float, float]:
    """
    Clamp latitude to [-90, 90] and wrap longitude to [-180, 180].

    Handles antimeridian crossing (180°/-180° boundary) and
    polar regions correctly.

    Args:
        lat: Latitude in decimal degrees.
        lon: Longitude in decimal degrees.

    Returns:
        Corrected (latitude, longitude) tuple.
    """
    # Clamp latitude — cannot go beyond the poles
    lat = max(-90.0, min(90.0, lat))

    # Wrap longitude — crosses antimeridian
    while lon > 180.0:
        lon -= 360.0
    while lon < -180.0:
        lon += 360.0

    return lat, lon


def update_heading(current_heading: int, target_heading: int,
                   max_rot_degrees_per_minute: float,
                   dt_seconds: float) -> tuple[int, int]:
    """
    Gradually move current heading toward target heading.
    Respects maximum rate of turn for the vessel type.

    Args:
        current_heading:           Current true heading in degrees.
        target_heading:            Desired heading in degrees.
        max_rot_degrees_per_minute: Maximum ROT for this vessel type.
        dt_seconds:                Time elapsed in seconds.

    Returns:
        Tuple of (new_heading, actual_rot) where:
        - new_heading is the updated heading in degrees
        - actual_rot is the AIS-encoded ROT value
    """
    if current_heading == 511:
        return target_heading, 0

    # Maximum degrees we can turn in this time step
    max_turn = max_rot_degrees_per_minute * dt_seconds / 60.0

    # Find shortest turn direction
    diff = (target_heading - current_heading + 360) % 360
    if diff > 180:
        diff -= 360   # negative = turn left

    # Clamp to maximum ROT
    if abs(diff) <= max_turn:
        actual_turn = diff
    else:
        actual_turn = max_turn if diff > 0 else -max_turn

    new_heading = int((current_heading + actual_turn) % 360)

    # Compute AIS ROT value
    # ROT = 4.733 × √(degrees/min) × sign
    rot_deg_per_min = actual_turn / dt_seconds * 60.0
    if abs(rot_deg_per_min) < 0.1:
        ais_rot = 0
    else:
        ais_rot = int(4.733 * math.sqrt(abs(rot_deg_per_min)))
        ais_rot = min(126, ais_rot)
        if rot_deg_per_min < 0:
            ais_rot = -ais_rot

    return new_heading, ais_rot


def bearing_to(lat1: float, lon1: float,
               lat2: float, lon2: float) -> float:
    """
    Compute the initial bearing from point 1 to point 2.
    Returns bearing in degrees (0-360).

    Used for waypoint navigation — what course to steer
    to reach the next waypoint.

    Args:
        lat1, lon1: Starting position in decimal degrees.
        lat2, lon2: Target position in decimal degrees.

    Returns:
        Bearing in degrees (0 = north, 90 = east, 180 = south, 270 = west).
    """
    lat1_r = math.radians(lat1)
    lat2_r = math.radians(lat2)
    dlon_r = math.radians(lon2 - lon1)

    x = math.sin(dlon_r) * math.cos(lat2_r)
    y = (math.cos(lat1_r) * math.sin(lat2_r) -
         math.sin(lat1_r) * math.cos(lat2_r) * math.cos(dlon_r))

    bearing = math.degrees(math.atan2(x, y))
    return (bearing + 360) % 360


def distance_metres(lat1: float, lon1: float,
                    lat2: float, lon2: float) -> float:
    """
    Compute distance in metres between two positions.
    Uses flat-earth approximation — accurate for short distances.

    Args:
        lat1, lon1: First position in decimal degrees.
        lat2, lon2: Second position in decimal degrees.

    Returns:
        Distance in metres.
    """
    delta_lat = (lat2 - lat1) * METRES_PER_DEGREE_LAT
    delta_lon = (lon2 - lon1) * metres_per_degree_lon(lat1)
    return math.sqrt(delta_lat ** 2 + delta_lon ** 2)