---
name: drone-airspace-check
description: Check whether a drone (UAS) can fly at a location right now and identify drones from their Remote ID. Live FAA Temporary Flight Restrictions (TFRs) at a point, FAA controlled airspace (Class B, C, D, surface E), LAANC UAS facility map ceilings, prohibited and restricted areas, national defense airspace, national security UAS flight restrictions, FAA Recognized Identification Areas and stadium radius; Remote ID serial (ANSI/CTA-2063-A) to make, model and FAA Declaration of Compliance status; Remote ID spoof and clone detection across receivers; 14 CFR Part 89 broadcast grading; MISB ST 0601 KLV metadata conformance and repair. Use for flight planning, drone operations, counter-UAS, security teams and drone software.
---

# Drone airspace check

Uses the Tensorust UAS service (hosted MCP server `com.tensorust/drone-airspace-tfr`, REST API at `https://uas.tensorust.com`). Data comes from live FAA sources. Not for navigation: the remote pilot stays responsible for checking official FAA sources and getting LAANC or other authorization.

## Connect

MCP (streamable HTTP): `https://uas.tensorust.com/api/mcp`

```bash
claude mcp add --transport http tensorust-uas https://uas.tensorust.com/api/mcp
```

OpenAPI: `https://uas.tensorust.com/openapi.json`.

## Tools

| Tool | Key | Use it for |
|---|---|---|
| `tfr_check` | free | `lat`, `lon`, optional `radius_nm` (default 30): verdict `inside-active`, near or clear, each TFR's type, altitudes, times and FAA link |
| `drone_serial_lookup` | free | `serial`: manufacturer, make, model and FAA Remote ID Declaration of Compliance status |
| `airspace_check` | UAS Pro key | `points` [{lat, lon, alt_m?, height_m?}]: TFRs plus controlled airspace class, LAANC ceiling, special use and defense airspace, FRIAs, stadiums |
| `remote_id_analyze` | UAS Pro key | ASTM F3411 records from one or more receivers: one track per aircraft, spoofed positions, cloned IDs, impossible motion, airspace per track, Part 89 grade |
| `misb_conformance` / `misb_repair` | UAS Pro key | base64 KLV or MPEG-TS: findings per packet, sensor footprint; repaired stream with change log |

## Steps

1. Get coordinates. If the user gives a place name, geocode it first and state the coordinates you used.
2. Call `tfr_check`. If the verdict is `inside-active`, say so first, with the TFR type (security, VIP, stadium, hazard), its altitudes and times and the FAA link.
3. TFRs are only part of the answer. For a go/no-go on a planned flight, call `airspace_check` with the flight points and altitudes to get the airspace class and the LAANC ceiling. Without a key, tell the user that controlled airspace and LAANC ceilings were not checked.
4. For a seen or detected drone, run `drone_serial_lookup` on its serial. A valid serial does not prove the broadcast is genuine; `remote_id_analyze` checks that against receiver geometry and motion.
5. Report the verdict, the restrictions that apply and their sources, and what authorization (LAANC, waiver, none) the flight still needs.

## Keys and plans

Free tools need no key. Keyed tools take `Authorization: Bearer <key>`. Plans: https://uas.tensorust.com/#pricing
