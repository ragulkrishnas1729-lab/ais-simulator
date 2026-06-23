"""
AIS Simulator REST API

Provides HTTP control interface for the simulator.
Built with FastAPI — automatic OpenAPI docs at /docs
"""

import time
import logging
import random
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Import the core physics blueprint so we can spawn new ships
from ais_simulator.core.vessel import (
    Vessel, 
    SHIP_TYPE_CARGO, 
    NAV_UNDERWAY_ENGINE, 
    VESSEL_CLASS_A
)

logger = logging.getLogger(__name__)

# ── Request/Response models ───────────────────────────────────────

class ScenarioLoadRequest(BaseModel):
    file: str

class APIResponse(BaseModel):
    success: bool
    message: str

# ── API Factory ───────────────────────────────────────────────────

def create_api(simulation, alert_system, transport_manager,
               scenario_loader) -> FastAPI:
    """
    Create and configure the FastAPI application.
    """
    app = FastAPI(
        title       = "AIS Simulator API",
        description = "Control interface for the AIS Simulator",
        version     = "1.0.0"
    )

    start_time = time.time()

    # ── GET / ─────────────────────────────────────────────────────
    @app.get("/")
    async def root():
        return {
            "name":    "AIS Simulator API",
            "version": "1.0.0",
            "docs":    "/docs",
            "status":  "/status"
        }

    # ── GET /status ───────────────────────────────────────────────
    @app.get("/status")
    async def get_status():
        uptime = time.time() - start_time
        vessels = simulation._vessels

        return {
            "status":          "running" if simulation._running else "stopped",
            "uptime_seconds":  round(uptime, 1),
            "uptime_human":    _format_uptime(uptime),
            "scenario":        "loaded",
            "vessel_count":    len(vessels),
            "tick_count":      simulation._tick_count,
            "active_alerts":   alert_system.active_alert_count,
            "tcp_clients":     transport_manager._transports[0].client_count
                               if transport_manager._transports else 0,
            "sentences_sent":  transport_manager.sentence_count,
            "messages_per_second": round(
                transport_manager.sentence_count / max(uptime, 1), 1
            ),
            "alert_efficiency": f"{alert_system.efficiency:.0f}%"
        }

    # ── GET /vessels ──────────────────────────────────────────────
    @app.get("/vessels")
    async def get_vessels():
        result = []
        for v in simulation._vessels:
            result.append({
                "mmsi":         v.mmsi,
                "vessel_name":  v.vessel_name,
                "call_sign":    v.call_sign,
                "vessel_class": v.vessel_class,
                "ship_type":    v.ship_type,
                "lat":          round(v.lat, 6),
                "lon":          round(v.lon, 6),
                "sog":          round(v.sog, 1),
                "cog":          round(v.cog, 1),
                "heading":      v.heading,
                "nav_status":   v.nav_status,
                "destination":  v.destination,
                "is_moving":    v.is_moving()
            })
        return {"vessels": result, "count": len(result)}

    # ── GET /vessels/{mmsi} ───────────────────────────────────────
    @app.get("/vessels/{mmsi}")
    async def get_vessel(mmsi: int):
        for v in simulation._vessels:
            if v.mmsi == mmsi:
                return {
                    "mmsi":         v.mmsi,
                    "vessel_name":  v.vessel_name,
                    "call_sign":    v.call_sign,
                    "vessel_class": v.vessel_class,
                    "ship_type":    v.ship_type,
                    "lat":          round(v.lat, 6),
                    "lon":          round(v.lon, 6),
                    "sog":          round(v.sog, 1),
                    "cog":          round(v.cog, 1),
                    "heading":      v.heading,
                    "nav_status":   v.nav_status,
                    "rot":          v.rot,
                    "destination":  v.destination,
                    "imo_number":   v.imo_number,
                    "draught":      v.draught
                }
        raise HTTPException(
            status_code=404,
            detail=f"Vessel with MMSI {mmsi} not found"
        )

    # ── POST /vessels/spawn ───────────────────────────────────────
    @app.post("/vessels/spawn")
    async def spawn_random_vessel():
        """Spawns a new random vessel directly into the simulation."""
        new_mmsi = random.randint(200000000, 799999999)
        names = [
            "MAERSK MC-KINNEY", "CMA CGM ANTOINE", "HAPAG-LLOYD EXPRESS", 
            "OOCL HONG KONG", "MSC GULSUN", "COSCO UNIVERSE", "SEASPAN ZAMBEZI",
            "MOL TRIUMPH", "MADRID MAERSK", "EVER GOLDEN"
        ]
        
        # Create a new ship with random physics near the Thames Estuary
        new_vessel = Vessel(
            mmsi=new_mmsi,
            vessel_name=random.choice(names),
            call_sign=f"W{random.randint(1000,9999)}",
            vessel_class=VESSEL_CLASS_A,
            ship_type=SHIP_TYPE_CARGO,
            lat=round(random.uniform(51.40, 51.55), 4),
            lon=round(random.uniform(0.80, 1.10), 4),
            sog=round(random.uniform(8.0, 15.0), 1),
            cog=round(random.uniform(0, 359), 1),
            heading=random.randint(0, 359),
            nav_status=NAV_UNDERWAY_ENGINE,
            channel="A"
        )
        
        # Inject it into the live physics engine
        simulation.add_vessel(new_vessel)
        logger.info(f"Spawned random vessel: {new_vessel.vessel_name} ({new_mmsi})")
        
        return {"success": True, "message": f"Spawned {new_vessel.vessel_name}"}

    # ── GET /alerts ───────────────────────────────────────────────
    @app.get("/alerts")
    async def get_alerts():
        alerts = list(alert_system._active_alerts.values())
        result = []
        for a in alerts:
            result.append({
                "mmsi_a":   a.mmsi_a,
                "mmsi_b":   a.mmsi_b,
                "name_a":   a.name_a,
                "name_b":   a.name_b,
                "cpa_nm":   round(a.cpa_nm, 3),
                "tcpa_min": round(a.tcpa_min, 1),
                "level":    a.level,
                "age_seconds": round(time.time() - a.timestamp, 0)
            })
        return {
            "alerts": result,
            "count":  len(result),
            "has_critical": any(
                a["level"] == "CRITICAL" for a in result
            )
        }
        # ── POST /vessels/spawn ───────────────────────────────────────
    @app.post("/vessels/spawn")
    async def spawn_vessel(request: dict = None):
        """
        Dynamically inject a new vessel into the running simulation.
        If no body provided, spawns a random vessel.
        """
        import random
        from ais_simulator.core.vessel import (
            Vessel, SHIP_TYPE_CARGO, SHIP_TYPE_TANKER,
            SHIP_TYPE_PASSENGER, NAV_UNDERWAY_ENGINE,
            VESSEL_CLASS_A
        )

        if request is None:
            request = {}

        # Use provided values or generate random ones
        # Random position near Chennai if no position given
        base_lat = request.get("lat", 13.0 + random.uniform(-0.3, 0.5))
        base_lon = request.get("lon", 80.2 + random.uniform(-0.2, 0.3))

        mmsi = request.get("mmsi",
            random.randint(200000000, 299999999))
        name = request.get("vessel_name",
            random.choice([
                "CHENNAI GLORY", "BAY TRADER", "MARINA STAR",
                "COROMANDEL", "KAVERI", "GODAVARI",
                "PALK PRIDE", "GULF RUNNER", "INDIA SPIRIT",
                "CHENNAI EXPRESS", "MADRAS PIONEER"
            ]))

        new_vessel = Vessel(
            mmsi         = mmsi,
            vessel_name  = name[:20],
            call_sign    = f"VU{random.randint(1000,9999)}",
            vessel_class = VESSEL_CLASS_A,
            ship_type    = random.choice([
                SHIP_TYPE_CARGO,
                SHIP_TYPE_TANKER,
                SHIP_TYPE_PASSENGER
            ]),
            lat          = base_lat,
            lon          = base_lon,
            sog          = request.get("sog",
                           round(random.uniform(3.0, 14.0), 1)),
            cog          = request.get("cog",
                           round(random.uniform(0, 359), 1)),
            heading      = request.get("heading",
                           random.randint(0, 359)),
            nav_status   = NAV_UNDERWAY_ENGINE,
            channel      = random.choice(["A", "B"])
        )

        simulation.add_vessel(new_vessel)

        return {
            "success": True,
            "message": f"Vessel {name} added to simulation",
            "mmsi":    new_vessel.mmsi,
            "lat":     new_vessel.lat,
            "lon":     new_vessel.lon
        }

    # ── POST /scenario/load ───────────────────────────────────────
    @app.post("/scenario/load")
    async def load_scenario(request: ScenarioLoadRequest):
        try:
            new_vessels = scenario_loader.load(request.file)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to load scenario: {e}"
            )
        simulation._vessels.clear()
        for vessel in new_vessels:
            simulation.add_vessel(vessel)
        alert_system._active_alerts.clear()
        logger.info(f"Scenario loaded via API: {request.file}")
        return APIResponse(
            success=True,
            message=f"Loaded {len(new_vessels)} vessels from {request.file}"
        )

    # ── POST /simulation/pause ────────────────────────────────────
    @app.post("/simulation/pause")
    async def pause_simulation():
        simulation._paused = True
        return APIResponse(success=True, message="Simulation paused")

    # ── POST /simulation/resume ───────────────────────────────────
    @app.post("/simulation/resume")
    async def resume_simulation():
        simulation._paused = False
        return APIResponse(success=True, message="Simulation resumed")

    # ── POST /simulation/reset ────────────────────────────────────
    @app.post("/simulation/reset")
    async def reset_simulation():
        simulation._tick_count = 0
        alert_system._active_alerts.clear()
        alert_system._alert_history.clear()
        return APIResponse(success=True, message="Simulation reset")

    # ── GET /dashboard ────────────────────────────────────────────
    @app.get("/dashboard")
    async def dashboard():
        """Serves the interactive Leaflet map dashboard."""
        return FileResponse("ais_simulator/api/dashboard.html")

    return app

def _format_uptime(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"