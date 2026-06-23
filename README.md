# Industrial-Grade AIS Simulator

A production-quality **Automatic Identification System (AIS) simulator** 
built from scratch in Python. Generates real-time maritime traffic using 
ITU-R M.1371-5 compliant NMEA 0183 sentences and broadcasts them over 
multiple simultaneous channels.

## What It Does

- Simulates realistic vessel movement using dead-reckoning physics
- Generates 7 AIS message types (Class A, Class B, Base Station, AtoN)
- Broadcasts to TCP, UDP multicast, and physical RS-422 serial simultaneously
- Detects vessel collisions using CPA/TCPA vector mathematics
- Serves a live VTS radar dashboard in the browser
- Logs all vessel positions permanently to PostgreSQL

## Live Demo

![AIS VTS Dashboard](docs/dashboard.png)