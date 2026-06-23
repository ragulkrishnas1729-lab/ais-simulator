"""
AIS Simulator — Scenario Loader

Loads simulation scenarios from JSON files.
Validates every field with clear error messages.
Creates Vessel objects ready for the simulation engine.

A scenario file defines:
  - Scenario metadata (name, description)
  - Vessel fleet (Class A, Class B)
  - Base stations
  - Aids to Navigation

Usage:
    loader = ScenarioLoader()
    vessels = loader.load("scenarios/port_approach.json")
"""

import json
import os
from ais_simulator.core.vessel import (
    Vessel,
    VESSEL_CLASS_A, VESSEL_CLASS_B,
    VESSEL_CLASS_BASE, VESSEL_CLASS_ATON
)


class ScenarioError(Exception):
    """
    Raised when a scenario file cannot be loaded.
    Contains a human-readable message suitable for
    display to a non-programmer instructor.
    """
    pass


class ScenarioLoader:
    """
    Loads and validates AIS simulation scenarios from JSON files.

    Provides clear error messages for every possible failure:
    - File not found
    - Invalid JSON syntax
    - Missing required fields
    - Values out of valid range
    - Duplicate MMSIs
    """

    # Required fields for each vessel type
    VESSEL_REQUIRED = [
        "mmsi", "vessel_name", "call_sign",
        "lat", "lon", "sog", "cog"
    ]
    BASE_REQUIRED = [
        "mmsi", "vessel_name", "lat", "lon"
    ]
    ATON_REQUIRED = [
        "mmsi", "vessel_name", "lat", "lon"
    ]

    def load(self, filepath: str) -> list[Vessel]:
        """
        Load a scenario from a JSON file.

        Args:
            filepath: Path to the scenario JSON file.

        Returns:
            List of Vessel objects ready for simulation.

        Raises:
            ScenarioError: If the file cannot be loaded or
                          contains invalid data.
        """
        # ── Step 1: Load the file ─────────────────────────────────
        data = self._read_file(filepath)

        # ── Step 2: Parse JSON ────────────────────────────────────
        parsed = self._parse_json(data, filepath)

        # ── Step 3: Extract scenario info ─────────────────────────
        scenario_info = parsed.get("scenario", {})
        name = scenario_info.get("name", "Unnamed Scenario")
        print(f"[SCENARIO] Loading: '{name}'")

        # ── Step 4: Build vessel list ─────────────────────────────
        vessels = []
        seen_mmsis = set()

        # Load regular vessels (Class A and B)
        for i, v_data in enumerate(parsed.get("vessels", [])):
            vessel = self._load_vessel(v_data, i, seen_mmsis)
            vessels.append(vessel)
            seen_mmsis.add(vessel.mmsi)

        # Load base stations
        for i, b_data in enumerate(parsed.get("base_stations", [])):
            vessel = self._load_base_station(b_data, i, seen_mmsis)
            vessels.append(vessel)
            seen_mmsis.add(vessel.mmsi)

        # Load AtoNs
        for i, a_data in enumerate(parsed.get("atons", [])):
            vessel = self._load_aton(a_data, i, seen_mmsis)
            vessels.append(vessel)
            seen_mmsis.add(vessel.mmsi)

        if not vessels:
            raise ScenarioError(
                f"Scenario '{filepath}' contains no vessels, "
                f"base stations, or AtoNs. "
                f"At least one vessel is required."
            )

        print(f"[SCENARIO] Loaded {len(vessels)} stations "
              f"({sum(1 for v in vessels if v.vessel_class in (VESSEL_CLASS_A, VESSEL_CLASS_B))} vessels, "
              f"{sum(1 for v in vessels if v.vessel_class == VESSEL_CLASS_BASE)} base stations, "
              f"{sum(1 for v in vessels if v.vessel_class == VESSEL_CLASS_ATON)} AtoNs)")

        return vessels

    def _read_file(self, filepath: str) -> str:
        """Read the scenario file and return its contents."""
        if not os.path.exists(filepath):
            raise ScenarioError(
                f"Scenario file not found: '{filepath}'\n"
                f"Check the file path and try again."
            )
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()
        except PermissionError:
            raise ScenarioError(
                f"Cannot read scenario file: '{filepath}'\n"
                f"Check file permissions."
            )
        except Exception as e:
            raise ScenarioError(
                f"Error reading scenario file '{filepath}': {e}"
            )

    def _parse_json(self, data: str, filepath: str) -> dict:
        """Parse JSON string and return dictionary."""
        try:
            return json.loads(data)
        except json.JSONDecodeError as e:
            raise ScenarioError(
                f"Invalid JSON in scenario file '{filepath}':\n"
                f"  Line {e.lineno}, Column {e.colno}: {e.msg}\n"
                f"Check for missing commas, brackets, or quotes."
            )

    def _check_required(self, data: dict, required: list,
                        label: str) -> None:
        """Verify all required fields are present."""
        for field in required:
            if field not in data:
                raise ScenarioError(
                    f"{label} is missing required field '{field}'.\n"
                    f"Add \"{field}\": <value> to the JSON."
                )

    def _check_duplicate_mmsi(self, mmsi: int,
                               seen: set, label: str) -> None:
        """Check for duplicate MMSI numbers."""
        if mmsi in seen:
            raise ScenarioError(
                f"{label} has MMSI {mmsi} which is already used "
                f"by another station in this scenario.\n"
                f"Every vessel must have a unique MMSI."
            )

    def _load_vessel(self, data: dict, index: int,
                     seen_mmsis: set) -> Vessel:
        """Load and validate a Class A or Class B vessel."""
        label = f"Vessel at index {index}"

        # Check required fields
        self._check_required(data, self.VESSEL_REQUIRED, label)

        mmsi = data["mmsi"]
        label = f"Vessel '{data.get('vessel_name', mmsi)}'"

        # Validate MMSI
        self._validate_mmsi(mmsi, label)
        self._check_duplicate_mmsi(mmsi, seen_mmsis, label)

        # Validate position
        self._validate_lat(data["lat"], label)
        self._validate_lon(data["lon"], label)

        # Validate SOG
        sog = data["sog"]
        if not (0.0 <= sog <= 102.2):
            raise ScenarioError(
                f"{label}: SOG {sog} is out of range. "
                f"Must be 0.0 to 102.2 knots."
            )

        # Validate COG
        cog = data["cog"]
        if not (0.0 <= cog <= 360.0):
            raise ScenarioError(
                f"{label}: COG {cog} is out of range. "
                f"Must be 0.0 to 360.0 degrees."
            )

        # Validate vessel name length
        vessel_name = data["vessel_name"]
        if len(vessel_name) > 20:
            raise ScenarioError(
                f"{label}: vessel_name '{vessel_name}' "
                f"exceeds 20 characters."
            )

        # Determine vessel class
        vessel_class = data.get("vessel_class", "A").upper()
        if vessel_class not in ("A", "B"):
            raise ScenarioError(
                f"{label}: vessel_class must be 'A' or 'B', "
                f"got '{vessel_class}'."
            )

        # Build waypoints list
        waypoints = []
        for wp in data.get("waypoints", []):
            if len(wp) != 2:
                raise ScenarioError(
                    f"{label}: waypoint {wp} must be "
                    f"[latitude, longitude]."
                )
            waypoints.append((wp[0], wp[1]))

        return Vessel(
            mmsi          = mmsi,
            vessel_name   = vessel_name,
            call_sign     = data.get("call_sign", ""),
            vessel_class  = vessel_class,
            ship_type     = data.get("ship_type", 0),
            imo_number    = data.get("imo_number", 0),
            dim_bow       = data.get("dim_bow", 0),
            dim_stern     = data.get("dim_stern", 0),
            dim_port      = data.get("dim_port", 0),
            dim_starboard = data.get("dim_starboard", 0),
            draught       = data.get("draught", 0.0),
            destination   = data.get("destination", ""),
            lat           = data["lat"],
            lon           = data["lon"],
            sog           = sog,
            cog           = cog,
            heading       = data.get("heading", 511),
            nav_status    = data.get("nav_status", 0),
            rot           = data.get("rot", -128),
            channel       = data.get("channel", "A"),
            max_rot       = data.get("max_rot", 3.0),
            waypoints     = waypoints
        )

    def _load_base_station(self, data: dict, index: int,
                            seen_mmsis: set) -> Vessel:
        """Load and validate a base station."""
        label = f"Base station at index {index}"
        self._check_required(data, self.BASE_REQUIRED, label)

        mmsi  = data["mmsi"]
        label = f"Base station '{data.get('vessel_name', mmsi)}'"

        self._validate_lat(data["lat"], label)
        self._validate_lon(data["lon"], label)
        self._check_duplicate_mmsi(mmsi, seen_mmsis, label)

        return Vessel(
            mmsi         = mmsi,
            vessel_name  = data["vessel_name"],
            call_sign    = data.get("call_sign", ""),
            lat          = data["lat"],
            lon          = data["lon"],
            channel      = data.get("channel", "A"),
            vessel_class = VESSEL_CLASS_BASE
        )

    def _load_aton(self, data: dict, index: int,
                   seen_mmsis: set) -> Vessel:
        """Load and validate an Aid to Navigation."""
        label = f"AtoN at index {index}"
        self._check_required(data, self.ATON_REQUIRED, label)

        mmsi  = data["mmsi"]
        label = f"AtoN '{data.get('vessel_name', mmsi)}'"

        self._validate_lat(data["lat"], label)
        self._validate_lon(data["lon"], label)
        self._check_duplicate_mmsi(mmsi, seen_mmsis, label)

        return Vessel(
            mmsi         = mmsi,
            vessel_name  = data["vessel_name"],
            call_sign    = data.get("call_sign", ""),
            lat          = data["lat"],
            lon          = data["lon"],
            channel      = data.get("channel", "A"),
            vessel_class = VESSEL_CLASS_ATON,
            aton_type    = data.get("aton_type", 1),
            off_position = data.get("off_position", 0),
            virtual_aton = data.get("virtual_aton", 0)
        )

    def _validate_mmsi(self, mmsi, label: str) -> None:
        if not isinstance(mmsi, int):
            raise ScenarioError(
                f"{label}: MMSI must be an integer, got '{mmsi}'."
            )
        if not (100000000 <= mmsi <= 999999999):
            raise ScenarioError(
                f"{label}: MMSI {mmsi} is invalid. "
                f"Must be a 9-digit number."
            )

    def _validate_lat(self, lat, label: str) -> None:
        if not isinstance(lat, (int, float)):
            raise ScenarioError(
                f"{label}: latitude must be a number, got '{lat}'."
            )
        if not (-90.0 <= lat <= 90.0):
            raise ScenarioError(
                f"{label}: latitude {lat} is out of range "
                f"[-90.0, 90.0]."
            )

    def _validate_lon(self, lon, label: str) -> None:
        if not isinstance(lon, (int, float)):
            raise ScenarioError(
                f"{label}: longitude must be a number, got '{lon}'."
            )
        if not (-180.0 <= lon <= 180.0):
            raise ScenarioError(
                f"{label}: longitude {lon} is out of range "
                f"[-180.0, 180.0]."
            )