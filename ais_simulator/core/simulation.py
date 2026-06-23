"""
AIS Simulation Runner

Handles multiple vessel classes with correct ITU-R reporting intervals:
  Class A    — Type 1 every 10s, Type 5 every 6 min
  Class B    — Type 18 every 30s, Type 24 every 6 min
  Base       — Type 4 every 10s
  AtoN       — Type 21 every 3 min
"""

import asyncio
import time
import logging

from ais_simulator.core.vessel import (
    Vessel,
    VESSEL_CLASS_A, VESSEL_CLASS_B,
    VESSEL_CLASS_BASE, VESSEL_CLASS_ATON
)
from ais_simulator.core.movement import (
    move_vessel, update_heading, bearing_to, distance_metres
)
from ais_simulator.protocol.encoder import (
    encode_type1, encode_type4, encode_type5,
    encode_type18, encode_type21,
    encode_type24a, encode_type24b
)
from ais_simulator.core.alerts import AlertSystem

logger = logging.getLogger(__name__)

INTERVAL_CLASS_A_POSITION = 10
INTERVAL_CLASS_A_STATIC   = 360
INTERVAL_CLASS_B_POSITION = 30
INTERVAL_CLASS_B_STATIC   = 360
INTERVAL_BASE_STATION     = 10
INTERVAL_ATON             = 180


class Simulation:

    TICK_SECONDS = 1

    def __init__(self):
        self._vessels:     list[Vessel] = []
        self._transports:  list        = []
        self._running:     bool        = False
        self._paused:      bool        = False
        self._tick_count:  int         = 0
        self._alert_system = AlertSystem(
            max_range_nm    = 20.0,
            update_interval = 10.0
        )
        self._start_time: float = 0.0

    def add_vessel(self, vessel: Vessel) -> None:
        self._vessels.append(vessel)
        logger.info(
            f"Added {vessel.vessel_class} vessel: "
            f"{vessel.mmsi} '{vessel.vessel_name}'"
        )

    def add_transport(self, transport) -> None:
        self._transports.append(transport)

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    async def run(self) -> None:
        self._running    = True
        self._start_time = time.time()

        for i, vessel in enumerate(self._vessels):
            vessel.last_tx_time = self._start_time - (i * 2.0)

        print(f"[SIM] Starting with {len(self._vessels)} vessels.")
        print(
            f"[SIM] Classes: "
            f"{sum(1 for v in self._vessels if v.vessel_class == VESSEL_CLASS_A)} Class A, "
            f"{sum(1 for v in self._vessels if v.vessel_class == VESSEL_CLASS_B)} Class B, "
            f"{sum(1 for v in self._vessels if v.vessel_class == VESSEL_CLASS_BASE)} Base, "
            f"{sum(1 for v in self._vessels if v.vessel_class == VESSEL_CLASS_ATON)} AtoN"
        )

        static_counter = {}
        for vessel in self._vessels:
            static_counter[vessel.mmsi] = 0

        while self._running:
            self._tick_count += 1

            # ── Pause support ─────────────────────────────────────
            if self._paused:
                await asyncio.sleep(self.TICK_SECONDS)
                continue

            tick_start = time.time()
            dt = self.TICK_SECONDS

            # ── Process every vessel ──────────────────────────────
            for vessel in self._vessels:

                # Initialise counter for new vessels added mid-run
                if vessel.mmsi not in static_counter:
                    static_counter[vessel.mmsi] = 0

                static_counter[vessel.mmsi] += dt

                # ── Move vessel if underway ───────────────────────
                if vessel.vessel_class in (VESSEL_CLASS_A, VESSEL_CLASS_B):
                    await self._update_movement(vessel, dt)

                # ── Position report scheduling ────────────────────
                elapsed = tick_start - vessel.last_tx_time

                if vessel.vessel_class == VESSEL_CLASS_A:
                    if elapsed >= INTERVAL_CLASS_A_POSITION:
                        await self._send(encode_type1(
                            mmsi       = vessel.mmsi,
                            lat        = vessel.lat,
                            lon        = vessel.lon,
                            sog        = vessel.sog,
                            cog        = vessel.cog,
                            heading    = vessel.heading,
                            nav_status = vessel.nav_status,
                            rot        = vessel.rot,
                            channel    = vessel.channel
                        ))
                        vessel.last_tx_time = tick_start

                elif vessel.vessel_class == VESSEL_CLASS_B:
                    if elapsed >= INTERVAL_CLASS_B_POSITION:
                        await self._send(encode_type18(
                            mmsi    = vessel.mmsi,
                            lat     = vessel.lat,
                            lon     = vessel.lon,
                            sog     = vessel.sog,
                            cog     = vessel.cog,
                            heading = vessel.heading,
                            channel = vessel.channel
                        ))
                        vessel.last_tx_time = tick_start

                elif vessel.vessel_class == VESSEL_CLASS_BASE:
                    if elapsed >= INTERVAL_BASE_STATION:
                        await self._send(encode_type4(
                            mmsi    = vessel.mmsi,
                            lat     = vessel.lat,
                            lon     = vessel.lon,
                            channel = vessel.channel
                        ))
                        vessel.last_tx_time = tick_start

                elif vessel.vessel_class == VESSEL_CLASS_ATON:
                    if elapsed >= INTERVAL_ATON:
                        await self._send(encode_type21(
                            mmsi         = vessel.mmsi,
                            name         = vessel.vessel_name,
                            lat          = vessel.lat,
                            lon          = vessel.lon,
                            aton_type    = vessel.aton_type,
                            off_position = vessel.off_position,
                            virtual      = vessel.virtual_aton,
                            channel      = vessel.channel
                        ))
                        vessel.last_tx_time = tick_start

                # ── Static data every 6 minutes ───────────────────
                if static_counter[vessel.mmsi] >= INTERVAL_CLASS_A_STATIC:
                    static_counter[vessel.mmsi] = 0

                    if vessel.vessel_class == VESSEL_CLASS_A:
                        s1, s2 = encode_type5(vessel)
                        await self._send(s1)
                        await self._send(s2)

                    elif vessel.vessel_class == VESSEL_CLASS_B:
                        await self._send(encode_type24a(
                            mmsi        = vessel.mmsi,
                            vessel_name = vessel.vessel_name,
                            channel     = vessel.channel
                        ))
                        await self._send(encode_type24b(
                            mmsi          = vessel.mmsi,
                            call_sign     = vessel.call_sign,
                            ship_type     = vessel.ship_type,
                            dim_bow       = vessel.dim_bow,
                            dim_stern     = vessel.dim_stern,
                            dim_port      = vessel.dim_port,
                            dim_starboard = vessel.dim_starboard,
                            channel       = vessel.channel
                        ))

            # ── CPA/TCPA Alert monitoring ─────────────────────────
            alerts = self._alert_system.update(self._vessels)
            if alerts and self._tick_count % 10 == 0:
                for alert in alerts:
                    print(f"[ALERT] {alert}")

            # ── Status every 60 ticks ─────────────────────────────
            if self._tick_count % 60 == 0:
                minutes = self._tick_count // 60
                print(
                    f"[SIM] {minutes} min | "
                    f"{len(self._vessels)} vessels | "
                    f"tick {self._tick_count}"
                )

            # ── Compensate for processing time ────────────────────
            elapsed_time = time.time() - tick_start
            sleep_time = max(0.0, self.TICK_SECONDS - elapsed_time)
            await asyncio.sleep(sleep_time)

    async def stop(self) -> None:
        self._running = False
        print("[SIM] Stopped.")

    async def _update_movement(self, vessel: Vessel, dt: float) -> None:
        wp = vessel.current_waypoint()
        if wp is not None:
            wp_lat, wp_lon = wp
            dist = distance_metres(
                vessel.lat, vessel.lon, wp_lat, wp_lon
            )
            if dist < vessel.arrival_radius:
                vessel.advance_waypoint()
                wp = vessel.current_waypoint()

            if wp is not None:
                vessel.cog = bearing_to(
                    vessel.lat, vessel.lon,
                    wp[0], wp[1]
                )

        if vessel.heading != 511:
            new_heading, rot = update_heading(
                current_heading            = vessel.heading,
                target_heading             = int(vessel.cog),
                max_rot_degrees_per_minute = vessel.max_rot,
                dt_seconds                 = dt
            )
            vessel.heading = new_heading
            vessel.rot     = rot

        new_lat, new_lon = move_vessel(
            lat        = vessel.lat,
            lon        = vessel.lon,
            sog        = vessel.sog,
            cog        = vessel.cog,
            dt_seconds = dt
        )
        vessel.lat = new_lat
        vessel.lon = new_lon

    async def _send(self, sentence: str) -> None:
        for transport in self._transports:
            await transport.broadcast(sentence)