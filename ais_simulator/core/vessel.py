from dataclasses import dataclass, field


# ── Ship type codes (ITU-R M.1371-5 Table 22) ────────────────────
SHIP_TYPE_UNKNOWN        = 0
SHIP_TYPE_WIG            = 20
SHIP_TYPE_FISHING        = 30
SHIP_TYPE_TOWING         = 31
SHIP_TYPE_DREDGING       = 33
SHIP_TYPE_DIVING         = 34
SHIP_TYPE_MILITARY       = 35
SHIP_TYPE_SAILING        = 36
SHIP_TYPE_PLEASURE       = 37
SHIP_TYPE_HSC            = 40
SHIP_TYPE_PILOT          = 50
SHIP_TYPE_SAR            = 51
SHIP_TYPE_TUG            = 52
SHIP_TYPE_PORT_TENDER    = 53
SHIP_TYPE_ANTI_POLLUTION = 54
SHIP_TYPE_LAW_ENFORCE    = 55
SHIP_TYPE_MEDICAL        = 58
SHIP_TYPE_PASSENGER      = 60
SHIP_TYPE_CARGO          = 70
SHIP_TYPE_TANKER         = 80
SHIP_TYPE_OTHER          = 90


# ── Navigation status codes (ITU-R M.1371-5 Table 14) ────────────
NAV_UNDERWAY_ENGINE   = 0
NAV_AT_ANCHOR         = 1
NAV_NOT_UNDER_COMMAND = 2
NAV_RESTRICTED        = 3
NAV_CONSTRAINED       = 4
NAV_MOORED            = 5
NAV_AGROUND           = 6
NAV_FISHING           = 7
NAV_UNDER_SAIL        = 8
NAV_UNDEFINED         = 15
# ── Vessel class ──────────────────────────────────────────────────
VESSEL_CLASS_A    = "A"      # Class A transponder
VESSEL_CLASS_B    = "B"      # Class B transponder
VESSEL_CLASS_BASE = "BASE"   # Shore base station
VESSEL_CLASS_ATON = "ATON"   # Aid to Navigation


@dataclass
class Vessel:
    """
    Represents one simulated AIS vessel.

    Contains both static data (never changes) and dynamic
    navigation state (updated every simulation tick).

    All position values in decimal degrees.
    All speed values in knots.
    All angular values in degrees.
    """

    # ── Static data (required fields first) ──────────────────────
    mmsi:          int
    vessel_name:   str
    call_sign:     str

    # ── Static data (optional with defaults) ─────────────────────
    ship_type:     int   = SHIP_TYPE_CARGO
    imo_number:    int   = 0
    dim_bow:       int   = 0
    dim_stern:     int   = 0
    dim_port:      int   = 0
    dim_starboard: int   = 0
    draught:       float = 0.0
    destination:   str   = ""

    # ── Dynamic navigation state ──────────────────────────────────
    lat:           float = 0.0
    lon:           float = 0.0
    sog:           float = 0.0
    cog:           float = 0.0
    heading:       int   = 511
    nav_status:    int   = NAV_UNDEFINED
    rot:           int   = -128

    # ── AIS transmission state ────────────────────────────────────
    channel:       str   = "A"

    # ── Waypoint navigation ───────────────────────────────────────
    waypoints:      list  = None
    waypoint_index: int   = 0
    arrival_radius: float = 200.0

    # ── Kinematic constraints ─────────────────────────────────────
    max_rot:       float = 3.0
# ── Vessel class and transmission schedule ────────────────────
    vessel_class:    str   = VESSEL_CLASS_A
    type1_interval:  float = 10.0   # seconds between position reports
    last_tx_time:    float = 0.0    # last transmission time
    aton_type:       int   = 1      # AtoN type (Type 21 only)
    off_position:    int   = 0      # AtoN off position flag
    virtual_aton:    int   = 0      # 1 = virtual AtoN
    def __post_init__(self):
        if self.waypoints is None:
            self.waypoints = []
        self._validate()

    def _validate(self):
        # Base stations (00xxxxxxx) and AtoNs (99xxxxxxx)
        # have different MMSI ranges than vessels
        if self.vessel_class in (VESSEL_CLASS_BASE, VESSEL_CLASS_ATON):
            if not (100000 <= self.mmsi <= 999999999):
                raise ValueError(
                    f"MMSI {self.mmsi} is invalid for "
                    f"{self.vessel_class} station."
                )
        else:
            if not (100000000 <= self.mmsi <= 999999999):
                raise ValueError(
                    f"MMSI {self.mmsi} is invalid. "
                    f"Must be 9 digits (100000000-999999999)."
                )
        if len(self.vessel_name) > 20:
            raise ValueError(
                f"Vessel name '{self.vessel_name}' exceeds 20 characters."
            )
        if len(self.call_sign) > 7:
            raise ValueError(
                f"Call sign '{self.call_sign}' exceeds 7 characters."
            )
        if not (-90.0 <= self.lat <= 90.0):
            raise ValueError(
                f"Latitude {self.lat} out of range [-90, 90]."
            )
        if not (-180.0 <= self.lon <= 180.0):
            raise ValueError(
                f"Longitude {self.lon} out of range [-180, 180]."
            )

    def current_waypoint(self):
        """Return current target waypoint or None."""
        if not self.waypoints:
            return None
        if self.waypoint_index >= len(self.waypoints):
            self.waypoint_index = 0
        return self.waypoints[self.waypoint_index]

    def advance_waypoint(self):
        """Move to next waypoint. Loops back to start."""
        if self.waypoints:
            self.waypoint_index = (
                (self.waypoint_index + 1) % len(self.waypoints)
            )

    def update_position(self, lat: float, lon: float,
                        sog: float, cog: float, heading: int) -> None:
        self.lat     = lat
        self.lon     = lon
        self.sog     = sog
        self.cog     = cog
        self.heading = heading

    def is_moving(self) -> bool:
        return self.sog > 0.1

    def __str__(self) -> str:
        return (
            f"Vessel({self.mmsi} '{self.vessel_name}' "
            f"lat={self.lat:.4f} lon={self.lon:.4f} "
            f"sog={self.sog:.1f}kn cog={self.cog:.1f}°)"
        )