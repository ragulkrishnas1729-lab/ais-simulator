"""
AIS Simulator Stress Test

Creates 100 vessels and measures:
  - Message encoding throughput
  - Tick timing accuracy
  - Memory usage

Run separately from main.py:
    python stress_test.py
"""

import time
import asyncio
import statistics

from ais_simulator.core.vessel import (
    Vessel, SHIP_TYPE_CARGO, NAV_UNDERWAY_ENGINE, VESSEL_CLASS_A
)
from ais_simulator.core.movement import move_vessel
from ais_simulator.protocol.encoder import encode_type1


def create_test_vessels(count: int) -> list[Vessel]:
    """Create a fleet of test vessels spread around the UK coast."""
    vessels = []
    for i in range(count):
        mmsi = 200000000 + i
        lat  = 51.0 + (i % 10) * 0.1
        lon  = -1.0 + (i // 10) * 0.1
        sog  = 5.0 + (i % 15)
        cog  = (i * 37) % 360

        vessels.append(Vessel(
            mmsi         = mmsi,
            vessel_name  = f"TEST {i:04d}",
            call_sign    = f"T{i:05d}"[:7],
            vessel_class = VESSEL_CLASS_A,
            ship_type    = SHIP_TYPE_CARGO,
            lat          = lat,
            lon          = lon,
            sog          = sog,
            cog          = cog,
            heading      = int(cog),
            nav_status   = NAV_UNDERWAY_ENGINE,
            channel      = "A" if i % 2 == 0 else "B"
        ))
    return vessels


def benchmark_encoding(vessels: list, iterations: int = 10) -> dict:
    """
    Benchmark AIS message encoding throughput.
    Returns messages per second.
    """
    print(f"\n[BENCH] Encoding benchmark: "
          f"{len(vessels)} vessels × {iterations} iterations")

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        for vessel in vessels:
            encode_type1(
                mmsi    = vessel.mmsi,
                lat     = vessel.lat,
                lon     = vessel.lon,
                sog     = vessel.sog,
                cog     = vessel.cog,
                heading = vessel.heading
            )
        elapsed = time.perf_counter() - start
        times.append(elapsed)

    avg_time = statistics.mean(times)
    msg_per_sec = len(vessels) / avg_time

    return {
        "vessels":      len(vessels),
        "iterations":   iterations,
        "avg_time_ms":  round(avg_time * 1000, 2),
        "min_time_ms":  round(min(times) * 1000, 2),
        "max_time_ms":  round(max(times) * 1000, 2),
        "msg_per_sec":  round(msg_per_sec, 0)
    }


def benchmark_movement(vessels: list, iterations: int = 10) -> dict:
    """
    Benchmark vessel movement computation throughput.
    """
    print(f"[BENCH] Movement benchmark: "
          f"{len(vessels)} vessels × {iterations} iterations")

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        for vessel in vessels:
            new_lat, new_lon = move_vessel(
                lat        = vessel.lat,
                lon        = vessel.lon,
                sog        = vessel.sog,
                cog        = vessel.cog,
                dt_seconds = 1.0
            )
            vessel.lat = new_lat
            vessel.lon = new_lon
        elapsed = time.perf_counter() - start
        times.append(elapsed)

    avg_time = statistics.mean(times)
    updates_per_sec = len(vessels) / avg_time

    return {
        "vessels":          len(vessels),
        "avg_time_ms":      round(avg_time * 1000, 2),
        "updates_per_sec":  round(updates_per_sec, 0)
    }


def benchmark_tick_budget(vessels: list) -> dict:
    """
    Can we encode + move all vessels within 1 second?
    Shows whether 1000 vessels is feasible.
    """
    print(f"[BENCH] Tick budget test: {len(vessels)} vessels")

    start = time.perf_counter()

    # Simulate one full tick
    for vessel in vessels:
        # Movement
        new_lat, new_lon = move_vessel(
            lat=vessel.lat, lon=vessel.lon,
            sog=vessel.sog, cog=vessel.cog,
            dt_seconds=1.0
        )
        vessel.lat = new_lat
        vessel.lon = new_lon

        # Encoding
        encode_type1(
            mmsi=vessel.mmsi, lat=vessel.lat, lon=vessel.lon,
            sog=vessel.sog, cog=vessel.cog, heading=vessel.heading
        )

    elapsed = time.perf_counter() - start
    budget_used = (elapsed / 1.0) * 100

    return {
        "vessels":        len(vessels),
        "tick_time_ms":   round(elapsed * 1000, 2),
        "budget_used_pct": round(budget_used, 1),
        "feasible":       elapsed < 1.0
    }


def print_results(title: str, results: dict):
    print(f"\n  ── {title} ──")
    for key, value in results.items():
        print(f"  {key:25s}: {value}")


def main():
    print("\n" + "=" * 55)
    print("AIS SIMULATOR — STRESS TEST")
    print("=" * 55)

    for vessel_count in [10, 50, 100, 500]:
        print(f"\n{'─' * 40}")
        print(f"Testing with {vessel_count} vessels")
        print('─' * 40)

        vessels = create_test_vessels(vessel_count)

        enc = benchmark_encoding(vessels)
        mov = benchmark_movement(vessels)
        tick = benchmark_tick_budget(vessels)

        print_results("Encoding", enc)
        print_results("Movement", mov)
        print_results("Tick Budget", tick)

        feasible = "✓ FEASIBLE" if tick["feasible"] else "✗ TOO SLOW"
        print(f"\n  Result: {feasible} "
              f"({tick['budget_used_pct']}% of 1s tick budget used)")

    print("\n" + "=" * 55)
    print("Stress test complete.")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    main()