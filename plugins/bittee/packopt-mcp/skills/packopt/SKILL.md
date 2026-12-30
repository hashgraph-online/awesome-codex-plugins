---
name: packopt
description: Use the PackOpt remote Streamable HTTP MCP server (https://packopt.xyz/mcp) for deterministic 3D bin-packing, US/EU carrier DIM-weight comparison, box-fleet optimization, pallet Ti-Hi planning, and EU PPWR Article 24 empty-space compliance audits.
---

# PackOpt 3D Cartonization, DIM-Weight & EU PPWR Skill

Use the `packopt` MCP server (`https://packopt.xyz/mcp`, zero credentials required on the free tier) whenever a user asks to pack items into shipping boxes, minimize carrier dimensional-weight (DIM) charges, plan pallet Ti-Hi layers, or check European Union PPWR Article 24 (`<= 50%` empty-space ratio) compliance.

## Tool Selection

| User Goal | MCP Tool |
| --- | --- |
| Pack a multi-item order into optimal 3D carton(s) with exact `(x, y, z)` coordinates and carrier costs | `pack_order` |
| Compare US (USPS, UPS Ground DIM-139 + 2027 50-lb AHS-Dim, FedEx) or EU/UK parcel rates for a box | `compare_carrier_dim` |
| Audit an EU shipment or box fleet against PPWR Article 24(3) `<= 50%` empty-space limit | `audit_ppwr_compliance` |
| Optimize a `K=2..7` stock box catalog across historical order batches | `optimize_box_fleet` |
| Audit a batch of historical orders for net shipping savings and DIM waste | `audit_order_batch` |
| Look up median retail package dimensions and weight by SKU category | `lookup_sku_dimensions` |
| Compute single-SKU 2D Ti-Hi layers for GMA 48x40 or Euro EPAL pallets | `calculate_pallet_tihi` |
| Plan 3D mixed-SKU pallet or container loads | `pack_mixed_pallet` |

## Best Practices

- Pass dimensions in integer millimeters (`length_mm`, `width_mm`, `height_mm`) and weights in integer grams (`weight_g`) so exact integer geometry checks hold without floating-point rounding drift.
- Never include customer PII, names, or street addresses in `order_id` or `sku` fields.
- For EU shipments, report both the exact empty-space percentage and whether the parcel passes Article 24(3) (`<= 50%` void, counting loose void fill strictly as empty space).
