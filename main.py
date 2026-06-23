"""
AIS Simulator — Main Entry Point

Runs simultaneously:
  - AIS TCP server on port 10110
  - AIS UDP multicast on 239.192.0.1:10110
  - Physical RS-232/RS-422 Serial Port on COM3 (38400 Baud)
  - REST API on port 8080
  - Web dashboard at http://127.0.0.1:8080/dashboard
  - PostgreSQL Database Logger (optional, requires Docker)

Usage:
    python main.py
    python main.py scenarios\thames_collision.json
"""

import asyncio
import logging
import sys

import uvicorn

from ais_simulator.core.scenario import ScenarioLoader, ScenarioError
from ais_simulator.core.simulation import Simulation
from ais_simulator.transport.tcp_server import TCPServerTransport
from ais_simulator.transport.udp_transport import UDPMulticastTransport
from ais_simulator.transport.serial_transport import SerialTransport
from ais_simulator.transport.manager import TransportManager
from ais_simulator.api.rest_api import create_api
from ais_simulator.core.database import DatabaseLogger

logging.basicConfig(
    level  = logging.INFO,
    format = '%(asctime)s %(levelname)s %(name)s: %(message)s'
)

DEFAULT_SCENARIO  = "scenarios\\thames_collision.json"
PHYSICAL_COM_PORT = "COM3"


async def database_logging_loop(sim, db):
    """
    Background task that wakes up every 5 seconds to log
    ship positions to PostgreSQL.
    Only runs if database connection succeeded at startup.
    """
    logger = logging.getLogger(__name__)
    logger.info("Database logging loop started.")
    while sim._running:
        if not sim._paused:
            db.log_vessels(sim._vessels)
        await asyncio.sleep(5)


async def main():
    # ── Determine scenario file ───────────────────────────────────
    scenario_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SCENARIO

    # ── Load scenario ─────────────────────────────────────────────
    print(f"\n[MAIN] Loading scenario: {scenario_file}")
    loader = ScenarioLoader()
    try:
        vessels = loader.load(scenario_file)
    except ScenarioError as e:
        print(f"\n[ERROR] {e}")
        sys.exit(1)

    # ── Create transports ─────────────────────────────────────────
    tcp       = TCPServerTransport(host='0.0.0.0', port=10110)
    multicast = UDPMulticastTransport()
    hardware  = SerialTransport(port=PHYSICAL_COM_PORT, baudrate=38400)

    await tcp.start()
    multicast.start()
    hardware_active = hardware.connect()

    manager = TransportManager()
    manager.add(tcp)
    manager.add(multicast)
    if hardware_active:
        manager.add(hardware)

    # ── Create simulation ─────────────────────────────────────────
    sim = Simulation()
    for vessel in vessels:
        sim.add_vessel(vessel)
    sim.add_transport(manager)

    # ── Create REST API ───────────────────────────────────────────
    app = create_api(
        simulation        = sim,
        alert_system      = sim._alert_system,
        transport_manager = manager,
        scenario_loader   = loader
    )

    config = uvicorn.Config(
        app       = app,
        host      = "0.0.0.0",
        port      = 8080,
        log_level = "warning"
    )
    api_server = uvicorn.Server(config)

    # ── Print startup banner ──────────────────────────────────────
    print("\n" + "=" * 55)
    print("AIS SIMULATOR RUNNING")
    print("=" * 55)
    print(f"Scenario:  {scenario_file}")
    print(f"Vessels:   {len(vessels)}")
    print(f"AIS TCP  → 127.0.0.1:10110")
    print(f"AIS UDP  → 239.192.0.1:10110")
    if hardware_active:
        print(f"AIS RS422→ {PHYSICAL_COM_PORT} (38400 8N1) [ACTIVE]")
    else:
        print(f"AIS RS422→ {PHYSICAL_COM_PORT} [OFFLINE]")
    print(f"REST API → http://127.0.0.1:8080")
    print(f"Dashboard→ http://127.0.0.1:8080/dashboard")
    print(f"API Docs → http://127.0.0.1:8080/docs")
    print("\nPress Ctrl+C to stop.")
    print("=" * 55 + "\n")

    # ── Database — optional ───────────────────────────────────────
    db = DatabaseLogger()
    db_available = db.connect()

    if db_available:
        print("[DB]  PostgreSQL logging active.")
    else:
        print("[DB]  PostgreSQL offline — running without logging.")
        print("[DB]  To enable: docker-compose up -d")

    # ── Build task list ───────────────────────────────────────────
    tasks = [
        tcp._server.serve_forever(),
        sim.run(),
        api_server.serve(),
    ]

    # Only add database loop if connection succeeded
    if db_available:
        tasks.append(database_logging_loop(sim, db))

    # ── Run everything concurrently ───────────────────────────────
    try:
        await asyncio.gather(*tasks)
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n[MAIN] Shutting down...")
    finally:
        await sim.stop()
        await tcp.stop()
        multicast.stop()
        hardware.close()
        if db_available:
            db.conn.close()


if __name__ == "__main__":
    asyncio.run(main())