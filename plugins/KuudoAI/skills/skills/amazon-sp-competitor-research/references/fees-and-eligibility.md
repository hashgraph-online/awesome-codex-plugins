# Market entry for the researching seller

Run only the checks the seller requests. For a barcode or variation family, [resolve the product](product-research.md) before choosing a pack or child. Confirm the account, marketplace, ASIN, condition and fulfillment scenario needed for each live check. For supplied figures, calculate what they support immediately and label unknown assumptions. Re-establish the same scope in each execution. Keep these findings separate from the competitor's observed offers.

## Can this account list or fulfill the product?

Check listing restrictions first when several checks are requested. If the account is blocked, say so at the top, then still give any fee figure the seller asked for, labeled hypothetical. Default to New and zero buyer shipping when they are not given and say so. One catalog read supplies the product name and confirms the ASIN is a child. FBA inbound can report a product as eligible while the same account is not approved to list it, so never read inbound eligibility as permission to sell.

- **Listing restrictions.** Use `getListingsRestrictions` with the confirmed seller's `sellerId`, `asin`, one `marketplaceIds` entry and the intended `conditionType` when known. For an all-condition response, separate the requested condition from others. Report the returned reason and message. `APPROVAL_REQUIRED` leaves a route to apply. `NOT_ELIGIBLE` may state that applications are closed. `ASIN_NOT_FOUND` is a catalog issue. An empty list means no restrictions were returned for that check. It cannot guarantee successful publication, brand authorization or compliance. Never apply for approval.
- **Listing requirements.** When requested, confirm the product type and marketplace before reading `getDefinitionsProductType` for listing requirements. Identify required and conditional attributes only from a verified schema. Do not submit a listing.
- **FBA inbound.** For each shortlisted ASIN use `getItemEligibilityPreview` with `program: INBOUND` and the marketplace. Keep `isEligibleForProgram` and `ineligibilityReasonList` separate from listing restrictions. A failed lookup gives unknown eligibility.
- **Preparation.** Use `getPrepInstructions` with `ASINList` (up to 50) and `ShipToCountryCode` for the actual inbound destination. Ask if that destination is unclear. Report invalid ASINs separately from any barcode, labeling and prep guidance. The selling marketplace alone may not identify the shipping destination.

## What would this seller pay?

Use `getMyFeesEstimates` for up to 20 scenarios per request. A scenario is one ASIN, marketplace, listing price, shipping charge, currency and fulfillment channel. Start with the seller's specified scenario or a clearly labeled observed price. Do not invent a price if no comparable offer is visible.

1. Build each member with `IdType: ASIN`, `IdValue` and a `FeesEstimateRequest`. Include `MarketplaceId`, a unique `Identifier`, `IsAmazonFulfilled` and `PriceToEstimateFees`. Use the verified local `CurrencyCode` and `Amount` for `ListingPrice` and any applicable `Shipping`. Keep shipping separate from the item price. Exclude scenarios with unknown material inputs or flag explicit assumptions.
2. Match returned estimates to requests by `SellerInputIdentifier`, which echoes the `Identifier` sent. Verify status and currency before using `FeesEstimate.TotalFeesEstimate`. Show relevant components from `FeeDetailList` without adding them again to the total. Label any missing scenario.
3. Report buyer payment minus estimated Amazon fees, before other costs. For example, GBP 18 item price + GBP 2 buyer shipping − GBP 4 estimated fees leaves GBP 16 before product cost, outbound shipping expense, storage, taxes and other adjustments. Do not label this profit or attribute it to the competing seller.

Keep FBA and merchant-fulfilled scenarios separate. Report assumptions, eligibility and remaining unknowns. Do not recommend a price or infer margins for Amazon retail.
