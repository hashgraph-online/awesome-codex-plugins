# Carrier detection and routing

Normalize first: trim, remove inner spaces and hyphens, uppercase. Then test the rules in order; the first match wins. "Actor" is the Actor slug; its full name is `muhammadafzal/<slug>`, and the skill's section "How to start an Actor" says which tool starts it.

| # | Pattern (regex) | Carrier | Actor | Notes |
|---|---|---|---|---|
| 1 | `^(KOT\|PRO)\d{4}[A-Z]{2}\d{11}$` | FedEx International Connect | multi-carrier-package-tracking (`carrier: "FedEx"`) | the only Actor that tracks these numbers |
| 2 | `^1Z[A-Z0-9]{16}$` | UPS | ups-package-tracking-scraper | |
| 3 | `^TB[ACM]\d{12}$` | Amazon Shipping / Amazon Logistics (TBA US, TBC Canada, TBM Mexico) | amazon-shipping-tracking-scraper | works for Amazon Shipping and Multi-Channel Fulfillment parcels; orders bought on Amazon itself come back `NOT_FOUND` (free) and are only visible in Your Orders |
| 4 | `^UK\d{10}$` | Amazon Shipping UK | amazon-shipping-tracking-scraper | |
| 5 | `^GF[A-Z]{2}\d{10,}$` or `^CR\d{12}$` | GOFO / GOFO Express (GOFO bought Cirro's parcel business) | gofo-package-tracking-scraper | `GFUS…` is the waybill, `CR…` the reference for the same parcel |
| 6 | `^SPX(PH\|MY\|ID\|VN\|SG)[A-Z0-9]{8,}$` or `^(PH\|MY\|BR)\d{10,}[A-Z0-9]?$` | SPX Express (Shopee Express) | spx-express-package-tracking-scraper (`country: "auto"`) | `SPXTH…` (Thailand) and Taiwan numbers are not supported by this Actor; send those to 17TRACK |
| 7 | `^(MAEU\|MSKU\|MRKU\|MRSU\|MNBU)\d{7}$` | Maersk container | maersk-container-tracking-scraper | see "Ocean freight" below for other container prefixes and bills of lading |
| 8 | `^T\d{10}$` | UPS freight or Mail Innovations reference | ups-package-tracking-scraper | rare; confirm with the user |
| 9 | `^DT\d{12}$` | FedEx door tag | none at the moment | give the user FedEx's own page, see "FedEx: which Actor" below |
| 10 | `^\d{12}$` | FedEx (default) or UPS InfoNotice | 17track-package-tracking-scraper (`carrier: 100003`) | if the user says "InfoNotice" or "UPS", use the UPS Actor |
| 11 | `^\d{15}$` | FedEx | 17track-package-tracking-scraper (`carrier: 100003`) | |
| 12 | `^96\d{18,20}$` | FedEx SmartPost / Ground Economy | 17track-package-tracking-scraper (`carrier: 100003`) | 20 or 22 digits starting 96 |
| 13 | `^(92\|93\|94\|95\|82)\d{18,22}$` | USPS (also UPS Mail Innovations, DHL eCommerce last mile) | none by default | see "USPS: no dependable tracker" below |
| 14 | `^[A-Z]{2}\d{9}US$` | USPS international | none by default | as rule 13 |
| 15 | `^\d{26}$` | USPS | none by default | as rule 13 |
| 16 | `^\d{10}$` | DHL Express waybill (default) or Aramex | dhl-package-tracking-scraper | Aramex shipment numbers are often 10 digits too; use the Aramex Actor when the user names Aramex. 17TRACK's public demo number 7777777770 is also 10 digits; DHL's demo is the same number |
| 17 | `^(JD\|JJD)\d{14,20}$` or `^GM\d{16,20}$` or `^\d{20}$` starting with `00340434` | DHL eCommerce / DHL Paket / DHL Parcel | dhl-package-tracking-scraper | |
| 18 | `^[A-Z]{2}\d{9}[A-Z]{2}$` | Universal postal (China Post `…CN`, Royal Mail `…GB`, Deutsche Post `…DE`, Correos `…ES`, Japan Post `…JP`, and others) | 17track-package-tracking-scraper | includes `R…CN`, `L…CN`, `C…CN` registered and ePacket |
| 19 | `^YT\d{16}$` | YunExpress | 17track-package-tracking-scraper | common for AliExpress, Temu, Shein |
| 20 | `^LP\d{14,16}$` | Cainiao (AliExpress Standard Shipping) | 17track-package-tracking-scraper | |
| 21 | `^4PX\d{12,}$` or `^UA\d{9}YP$` or `^[A-Z]{2}\d{9}YP$` | 4PX / Yanwen / YunExpress postal | 17track-package-tracking-scraper | |
| 22 | `^JT\d{10,}$` or `^JNT\w+$` | J&T Express | 17track-package-tracking-scraper | |
| 23 | `^[A-Z]{3}U\d{7}$` | Ocean container of unknown carrier | see "Ocean freight" | |
| 24 | `^\d{9}$` | UPS reference or Maersk bill of lading / booking | ask | 9 digits is ambiguous; use the user's wording (container, B/L, booking, vessel, Maersk → Maersk; otherwise UPS) or ask |
| 25 | `^M[PSX]\d{10}$` | Aramex Australia (`MP` parcel, `MS` satchel) or Aramex New Zealand (`MX`), formerly Fastway | aramex-australia-nz-tracking-scraper (`country: "auto"`) | a label with no scans is not charged |
| 26 | anything else, 4 to 80 alphanumerics | unknown | 17track-package-tracking-scraper (`carrier: 0`, auto-detect) | an 11-digit number may be an Aramex shipment: use the Aramex Actor when the user names Aramex, otherwise let 17TRACK detect it. If 17TRACK reports "cannot auto-detect", ask the user for the carrier and rerun with its 17TRACK carrier code |

When the user explicitly names the carrier, route to that carrier's Actor even if the format does not match, except for FedEx and USPS. USPS numbers get no run by default (see below). Standard FedEx goes to 17TRACK with `carrier: 100003`, never to multi-carrier, and `KOT…` and `PRO…` numbers go to multi-carrier only. Words that name a carrier: "Amazon", "TBA", "MCF" → Amazon Shipping; "GOFO", "Cirro" → GOFO; "SPX", "Shopee", "Shopee Express" → SPX Express; "Maersk", "container", "bill of lading", "B/L", "booking" → Maersk; "Aramex", "AWB" with Aramex → Aramex; "Fastway", "Aramex Australia", "Aramex New Zealand", or Aramex with an Australian or New Zealand address → Aramex Australia and New Zealand; "TCS", "Leopards", "M&P", "Trax", "Blue-Ex", "PostEx", "Call Courier", "Pakistan Post", "DEX", "Daraz", "Speedaf", or a "CN" (consignment number) from a Pakistani shop → Pakistan couriers.

## Ocean freight (Maersk)

The Maersk Actor is the only ocean-freight tracker in this plugin. It accepts:

- **Container numbers**: 4 letters and 7 digits. Maersk's own prefixes are MAEU, MSKU, MRKU, MRSU and MNBU, but a Maersk shipment can also travel in a container with another prefix, so when the user says the cargo ships with Maersk, send any container number.
- **Bill of lading or booking numbers**: 9 characters, letters or digits.
- **7-digit reference numbers**, only when the user says it is a Maersk reference.

A container number with a non-Maersk prefix and no mention of Maersk (rule 23): tell the user it looks like an ocean container, that only Maersk shipments can be tracked here, and offer to try it on Maersk. Do not send containers of MSC, CMA CGM, Hapag-Lloyd, COSCO, ONE, Evergreen or other lines unless the user asks to try; a miss costs nothing but takes about 3 minutes to confirm.

## FedEx: which Actor

| Situation | Actor | Why |
|---|---|---|
| default for FedEx numbers (12 or 15 digits, or 96…) | 17track-package-tracking-scraper with `carrier: 100003`, up to 10 FedEx numbers per run and no other carrier in it | USD 0.012. On 24 December 2026 it returned a real delivered FedEx parcel in 6 of 6 lookups |
| `KOT…` and `PRO…` numbers (FedEx International Connect) | multi-carrier-package-tracking with `carrier: "FedEx"` | the only Actor that tracks them, USD 0.040 |
| door tags (`DT` and 12 digits), and numbers 17TRACK does not find | none: give `https://www.fedex.com/fedextrack/?trknbr=<number>` | FedEx's own page is free |
| the user insists on FedEx's own data | fedex-package-tracking-scraper | say first that FedEx refuses this Actor at the moment (it answered 1 of 13 lookups on 24 December 2026) and that a run costs the USD 0.005 start fee even when it finds nothing |

17TRACK gives the FedEx status, the time and place of the last scan, and the origin and destination country. It does not give the FedEx service name, the ship date or the cities the parcel left from and goes to. For an older parcel the scan list can hold only the last scan. Say so when the user asks for the full FedEx history.

## USPS: no dependable tracker

USPS turns automated lookups away: on 28 December 2026 it refused every lookup we tried on its own tracking page. 17TRACK limits USPS as well: that day it showed 2 of the 12 USPS numbers we tried and refused the other 10, also when asked again.

| Situation | What to do |
|---|---|
| default for USPS numbers | no run. Show the number as "not attempted" and give USPS's own free page: `https://tools.usps.com/go/TrackConfirmAction?tLabels=<number>` |
| the user wants a try anyway, after hearing that most are refused | 17track-package-tracking-scraper with `carrier: 0`, up to 10 USPS numbers in a run of their own, once. The run costs the USD 0.005 start fee, each number it shows USD 0.012, and a refused number nothing more |
| a list with other carriers in it | track the others as usual and keep the USPS numbers in the answer with their links |

Do not ask 17TRACK again for a number it has refused, and never send USPS numbers to multi-carrier: it reports them as blocked.

## UPS: one Actor

Use `ups-package-tracking-scraper` for every UPS number (USD 0.030). It returns the dated scan history in `events[]`, newest first. The multi-carrier Actor returns UPS status only, without scans, at USD 0.040, so never send UPS numbers there.

## Aramex: which Actor

| Situation | Actor | Why |
|---|---|---|
| Aramex shipment (AWB) number, usually 10 or 11 digits, anywhere outside Australia and New Zealand | aramex-tracking-scraper | reads Aramex's own tracking service, USD 0.010 |
| Aramex Australia or Aramex New Zealand label (`MP…`, `MS…`, `MX…`), or a Fastway label such as `3A0000253492` | aramex-australia-nz-tracking-scraper | those parcels are tracked on separate national sites, USD 0.010 |
| the user says Aramex but not the country, and the number is not an `MP`, `MS` or `MX` label | aramex-tracking-scraper first | if it is not found there and the parcel could be Australian or New Zealand, try the other Actor; a miss costs only the start fee |

## Pakistan couriers

`pakistan-courier-tracking` covers TCS, Leopards Courier, M&P, Trax, Blue-Ex, PostEx, Call Courier, Pakistan Post, DEX (Daraz Express) and Speedaf. The listing publishes no number formats for these couriers, only examples (`KI0646202929` Leopards, `VPL13688853` Pakistan Post, `556656610052013` M&P, `779412326902` TCS), so do not route to it by format. Route to it when the user names one of the couriers, says the parcel is a domestic Pakistani shipment, or gives CN numbers from a Pakistani shop or order export. This matters because a 12-digit TCS number and a 15-digit M&P number also match the FedEx rules above; the user's wording decides.

Leave `courier` at `auto` for a mixed list; the Actor reads each number's shape and asks the most likely courier first. When the user names the courier of a number, send it as `courier:number`, for example `tcs:779412326902`.

## 17TRACK carrier codes (for the `carrier` input when auto-detect fails)

Codes confirmed in the Actor's input schema: FedEx `100003`, DHL Paket `7041`. For any other carrier, ask the user to look up the numeric code on 17TRACK's carrier list (https://www.17track.net/en/carriers) and send it as `carrier`. One code applies to the whole run, so group numbers by carrier before using a code. Auto-detect (`carrier: 0`) handles the large majority of postal and e-commerce numbers and already retries the two most likely carriers for an ambiguous number, so only fall back to a code when the Actor reports that it cannot auto-detect.

17TRACK also aggregates many carriers that have a dedicated Actor here (GOFO, SPX, UPS, DHL, Aramex). Except for FedEx, prefer the dedicated Actor, which is more detailed, and use 17TRACK as the second try when the dedicated Actor reports the number as blocked or unsupported. The dedicated Actor is also cheaper for GOFO, SPX and Aramex. For DHL and UPS it costs more per record than 17TRACK (USD 0.020 and 0.030 against USD 0.012), so when the user asks for the lowest cost, offer 17TRACK for those numbers and say what they give up: 17TRACK returns countries instead of origin and destination places, its delivery estimate is often empty, and it takes 10 numbers per run.
