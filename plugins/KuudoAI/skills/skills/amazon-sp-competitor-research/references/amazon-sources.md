# Amazon operation references

Use the connected provider's current schemas for operation names, request wrappers and supported parameters. The defaults below were checked on 2026-12-20. Applied quotas can differ by account and application.

| Decision | Primary source |
| --- | --- |
| Marketplace scope | [Amazon store identifiers](https://developer-docs.amazon/sp-api/docs/store-identifiers) |
| Identifier batches, catalog pages and estimated counts | [Catalog search](https://developer-docs.amazon/sp-api/reference/searchcatalogitems) and [Catalog Items 2022-04-01 model](https://github.com/amzn/selling-partner-api-models/blob/main/models/catalog-items-api-model/catalogItems_2022-04-01.json) |
| Product type suggestions and requirements | [Type search](https://developer-docs.amazon/sp-api/reference/searchdefinitionsproducttypes) and [product type definition](https://developer-docs.amazon/sp-api/reference/getdefinitionsproducttype) |
| Lowest-priced offers and segmented Featured Offers | [Item offer batches](https://developer-docs.amazon/sp-api/reference/getitemoffersbatch), [competitive summary](https://developer-docs.amazon/sp-api/reference/getcompetitivesummary) and [featured offers by ASIN](https://developer-docs.amazon/sp-api/docs/retrieve-featured-offers-batch-asins) |
| Eligible markets, roles, child ASINs and topic metrics | [Customer Feedback](https://developer-docs.amazon/sp-api/docs/customer-feedback-api), [item review topics](https://developer-docs.amazon/sp-api/reference/getitemreviewtopics), [feedback model](https://github.com/amzn/selling-partner-api-models/blob/main/models/customer-feedback-api-model/customerFeedback_2024-06-01.json) and [rate limits](https://developer-docs.amazon/sp-api/docs/customer-feedback-api-rate-limits) |
| Account-specific fees | [Product Fees](https://developer-docs.amazon/sp-api/docs/product-fees-api) and [batch estimates](https://developer-docs.amazon/sp-api/reference/getmyfeesestimates) |
| Ability to list and fulfill | [Listing restrictions](https://developer-docs.amazon/sp-api/reference/getlistingsrestrictions), [FBA eligibility](https://developer-docs.amazon/sp-api/reference/getitemeligibilitypreview) and [prep instructions](https://developer-docs.amazon/sp-api/reference/getprepinstructions) |
