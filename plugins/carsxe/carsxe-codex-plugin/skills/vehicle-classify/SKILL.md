---
name: vehicle-classify
description: Get a vehicle's measurements, parking category, and weight class from a photo of its US license plate using the CarsXE Classify API. Use this when a user shares a plate photo and wants the vehicle's size or class.
license: MIT
version: 1.0.0
author: CarsXE
---

When the user shares an image containing a US license plate and wants the vehicle's size, parking category, or weight class:

1. Make an HTTP **POST** request to the CarsXE Classify API. A successful request costs 9 credits:
   - **URL:** `https://api.carsxe.com/v1/vehicle/classify?key={CARSXE_API_KEY}&source=codex_plugin`
   - **Headers:** `Content-Type: application/json`
   - **Body:**
     ```json
     {
       "upload_url": "{IMAGE_URL}"
     }
     ```
   The image must be a publicly accessible HTTP or HTTPS URL and show exactly one US plate.
2. Present the vehicle, `dimensions`, and `classification` as in the `vehicle-dimensions` skill, and skip null values.
3. HTTP 422 means the image is unavailable or does not have exactly one readable US plate; it is not charged. Suggest a clearer photo. After HTTP 429, wait for the `Retry-After` time.
4. If the user already has the VIN or plate, use the `vehicle-dimensions` skill. To only read the plate number, use `plate-image-recognition`.
5. If the API key is missing, tell the user to set the `CARSXE_API_KEY` environment variable (see AGENTS.md).
