"""
AIS Simulator — Demo Script
Generates real AIS sentences for two vessels and prints them.
Copy any sentence and paste it into https://www.maritec.co.za/tools/aisvdmvdodecoding/
to verify it decodes correctly.
"""

from ais_simulator.core.vessel import Vessel, SHIP_TYPE_CARGO, SHIP_TYPE_TANKER
from ais_simulator.core.vessel import NAV_UNDERWAY_ENGINE, NAV_MOORED
from ais_simulator.protocol.encoder import encode_type1, encode_type5


def main():

    # ── Create Vessel 1 — Container ship underway near London ─────
    vessel1 = Vessel(
        mmsi         = 235000001,
        vessel_name  = "EVER GIVEN",
        call_sign    = "H3RC",
        ship_type    = SHIP_TYPE_CARGO,
        imo_number   = 9811000,
        dim_bow      = 320,
        dim_stern    = 20,
        dim_port     = 20,
        dim_starboard= 38,
        draught      = 14.5,
        destination  = "ROTTERDAM",
        lat          = 51.5074,
        lon          = -0.1278,
        sog          = 12.3,
        cog          = 275.5,
        heading      = 277,
        nav_status   = NAV_UNDERWAY_ENGINE,
        channel      = "A"
    )

    # ── Create Vessel 2 — Tanker moored at Singapore ──────────────
    vessel2 = Vessel(
        mmsi         = 563000002,
        vessel_name  = "OCEAN PIONEER",
        call_sign    = "9V2345",
        ship_type    = SHIP_TYPE_TANKER,
        imo_number   = 9456789,
        dim_bow      = 250,
        dim_stern    = 15,
        dim_port     = 15,
        dim_starboard= 28,
        draught      = 11.2,
        destination  = "SINGAPORE",
        lat          = 1.2897,
        lon          = 103.8501,
        sog          = 0.0,
        cog          = 0.0,
        heading      = 135,
        nav_status   = NAV_MOORED,
        channel      = "B"
    )

    print("=" * 60)
    print("AIS SIMULATOR — DEMO OUTPUT")
    print("=" * 60)

    for vessel in [vessel1, vessel2]:
        print(f"\n{vessel}")
        print("-" * 60)

        # Generate Type 1 — Position Report
        type1 = encode_type1(
            mmsi       = vessel.mmsi,
            lat        = vessel.lat,
            lon        = vessel.lon,
            sog        = vessel.sog,
            cog        = vessel.cog,
            heading    = vessel.heading,
            nav_status = vessel.nav_status,
            rot        = vessel.rot,
            channel    = vessel.channel
        )
        print(f"Type 1 (Position):")
        print(f"  {type1.strip()}")

        # Generate Type 5 — Static Data (2 sentences)
        s1, s2 = encode_type5(vessel)
        print(f"Type 5 (Static) Part 1:")
        print(f"  {s1.strip()}")
        print(f"Type 5 (Static) Part 2:")
        print(f"  {s2.strip()}")

    print("\n" + "=" * 60)
    print("Paste any sentence into:")
    print("https://www.maritec.co.za/tools/aisvdmvdodecoding/")
    print("=" * 60)


if __name__ == "__main__":
    main()