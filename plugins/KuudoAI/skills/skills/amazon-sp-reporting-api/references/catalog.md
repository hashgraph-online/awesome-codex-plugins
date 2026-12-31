# Report type catalog

This December 2026 snapshot indexes 111 report identifiers, including inactive entries for lookup only. Check the relevant `report_types.json` entry for roles and rules. The optional `scripts/report_request.py show <TYPE>` example prints one entry. Verify unclear requirements in [Amazon's report index](https://developer-docs.amazon/sp-api/docs/report-type-values).

The table shows only the main constraints. The JSON entry's `notes` hold the rest, so read them before requesting. TSV means tab-delimited text. Restriction flags indicate access requirements. Minimize personal data for every report, including general orders.

Contents: [Brand Analytics and seller retail analytics](#brand-analytics-and-seller-retail-analytics), [Vendor retail analytics (vendors only)](#vendor-retail-analytics-vendors-only), [Listings and inventory (seller)](#listings-and-inventory-seller), [Orders](#orders), [Fulfillment by Amazon](#fulfillment-by-amazon), [Returns (seller-fulfilled)](#returns-seller-fulfilled), [Settlement and payments](#settlement-and-payments), [Tax and invoice data](#tax-and-invoice-data), [Performance, promotions and coupons](#performance-promotions-and-coupons), [Browse tree](#browse-tree), [Easy Ship](#easy-ship), [Amazon Business and B2B](#amazon-business-and-b2b), [Regulatory compliance](#regulatory-compliance)

## Brand Analytics and seller retail analytics

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_BRAND_ANALYTICS_SEARCH_CATALOG_PERFORMANCE_REPORT` | Search Catalog Performance | seller | request | json | `reportPeriod` (req: WEEK/MONTH/QUARTER); `asins` (opt: asin_list) | 18 stores (see entry); dates align to period; one period per request; Brand Registry required; Omit asins to get every brand ASIN with impressions |
| `GET_BRAND_ANALYTICS_SEARCH_QUERY_PERFORMANCE_REPORT` | Search Query Performance | seller | request | json | `reportPeriod` (req: WEEK/MONTH/QUARTER); `asin` (req: asin_list) | 18 stores (see entry); dates align to period; one period per request; Brand Registry required; Shares and rates are percentages (0-100) in the JSON |
| `GET_BRAND_ANALYTICS_MARKET_BASKET_REPORT` | Market Basket Analysis | both | request | json | `reportPeriod` (req: DAY/WEEK/MONTH/QUARTER) | 18 stores (see entry); dates align to period; Brand Registry required |
| `GET_BRAND_ANALYTICS_SEARCH_TERMS_REPORT` | Amazon Search Terms | both | request | json | `reportPeriod` (req: DAY/WEEK/MONTH/QUARTER) | dates align to period; one period per request; Brand Registry and brand representative required; Very large: about 12 million items; stream it |
| `GET_BRAND_ANALYTICS_REPEAT_PURCHASE_REPORT` | Repeat Purchase | both | request | json | `reportPeriod` (req: WEEK/MONTH/QUARTER) | 18 stores (see entry); dates align to period; Brand Registry required |
| `GET_SALES_AND_TRAFFIC_REPORT` | Sales and Traffic Business Report | seller | request or schedule | json | `dateGranularity` (opt: DAY/WEEK/MONTH); `asinGranularity` (opt: PARENT/CHILD/SKU) | lookback 2 years; Rate limit specific to this type: 3 requests per 5 minutes; ASIN rows are aggregated over the whole window; daily rows are portfolio totals |

## Vendor retail analytics (vendors only)

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_VENDOR_REAL_TIME_INVENTORY_REPORT` | Rapid Retail Analytics Inventory | vendor | request | json | — | Pacific Standard Time; max window 7 days; lookback 30 days; about 5 minutes after the hour; Also pushed as ITEM_INVENTORY_EVENT_CHANGE notification |
| `GET_VENDOR_REAL_TIME_TRAFFIC_REPORT` | Rapid Retail Analytics Traffic | vendor | request | json | — | Pacific Standard Time; max window 14 days; lookback 30 days; 65-115 minutes after the hour; Also pushed as DETAIL_PAGE_TRAFFIC_EVENT notification |
| `GET_VENDOR_REAL_TIME_SALES_REPORT` | Rapid Retail Analytics Sales | vendor | request | json | — | Pacific Standard Time; max window 14 days; lookback 30 days; about 5 minutes after the hour; Also pushed as ITEM_SALES_EVENT_CHANGE notification |
| `GET_VENDOR_SALES_REPORT` | Vendor Sales | vendor | request | json | `reportPeriod` (req: DAY/WEEK/MONTH/QUARTER/YEAR); `distributorView` (req: MANUFACTURING/SOURCING); `sellingProgram` (req: RETAIL/BUSINESS/FRESH) | Pacific Standard Time; FATAL if the period isn't ready; dates align to period; lookback and max periods vary by period (show); Weekly data due by end of Monday; daily data 72 hours after close |
| `GET_VENDOR_NET_PURE_PRODUCT_MARGIN_REPORT` | Net Pure Product Margin | vendor | request | json | `reportPeriod` (req: DAY/WEEK/MONTH/QUARTER/YEAR) | Pacific Standard Time; FATAL if the period isn't ready; dates align to period; lookback and max periods vary by period (show) |
| `GET_VENDOR_TRAFFIC_REPORT` | Vendor Traffic | vendor | request | json | `reportPeriod` (req: DAY/WEEK/MONTH/QUARTER/YEAR) | Pacific Standard Time; FATAL if the period isn't ready; dates align to period; lookback and max periods vary by period (show) |
| `GET_VENDOR_FORECASTING_REPORT` | Vendor Forecasting | vendor | request | json | `sellingProgram` (opt: RETAIL/FRESH) | Pacific Standard Time; Latest forecast only; history cannot be requested; One marketplace per request |
| `GET_VENDOR_INVENTORY_REPORT` | Vendor Inventory | vendor | request | json | `reportPeriod` (req: DAY/WEEK/MONTH/QUARTER/YEAR); `distributorView` (req: MANUFACTURING/SOURCING); `sellingProgram` (req: RETAIL/FRESH) | Pacific Standard Time; dates align to period; lookback and max periods vary by period (show); Data available 72 hours after period close |

## Listings and inventory (seller)

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_FLAT_FILE_OPEN_LISTINGS_DATA` | Inventory Report | seller | request | tsv | `custom` (opt: boolean); `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)** |
| `GET_MERCHANT_LISTINGS_ALL_DATA` | All Listings Report | seller | request | tsv | `custom` (opt: boolean); `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)** |
| `GET_MERCHANT_LISTINGS_DATA` | Active Listings Report | seller | request | tsv | `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)** |
| `GET_MERCHANT_LISTINGS_INACTIVE_DATA` | Inactive Listings Report | seller | request | tsv | `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)** |
| `GET_MERCHANT_LISTINGS_DATA_BACK_COMPAT` | Open Listings Report | seller | request | tsv | `custom` (opt: boolean); `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)** |
| `GET_MERCHANT_LISTINGS_DATA_LITE` | Open Listings Report Lite | seller | request | tsv | `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)**; Quantity above zero only |
| `GET_MERCHANT_LISTINGS_DATA_LITER` | Open Listings Report Liter | seller | request | tsv | `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)**; SKU and quantity only |
| `GET_MERCHANT_CANCELLED_LISTINGS_DATA` | Canceled Listings Report | seller | request | tsv | `custom` (opt: boolean); `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)** |
| `GET_MERCHANTS_LISTINGS_FYP_REPORT` | Suppressed Listings Report | seller | request or schedule | tsv | `preferredReportDocumentLocale` (opt: string) | **one store per report (first ID only)**; One row per issue with its reason and fix steps, so a SKU can repeat |
| `GET_PAN_EU_OFFER_STATUS` | Pan-European Eligibility: FBA ASINs | seller | request | tsv | — | stores: ES, UK, FR, DE, IT |
| `GET_MFN_PANEU_OFFER_STATUS` | Pan-European Eligibility: Self-fulfilled ASINs | seller | request | tsv | — | stores: ES, UK, FR, DE, IT |
| `GET_REFERRAL_FEE_PREVIEW_REPORT` | Referral Fee Preview | seller | request | tsv | — | Up to 24 hours old; request at most once per 24 hours |

## Orders

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_FLAT_FILE_ACTIONABLE_ORDER_DATA_SHIPPING` | Unshipped Orders | seller | request or schedule | tsv | `ShowSalesChannel` (opt: boolean) | seller-fulfilled only; CANCELLED when no orders match; lookback 38 days; **restricted: RDT + PII**; Orders under two years old; Window is by fulfillable time (about 30 min after creation) |
| `GET_ORDER_REPORT_DATA_INVOICING` | Scheduled XML Order Report (Invoicing) | seller | schedule only | xml | — | seller-fulfilled only; CANCELLED when no orders match; one schedule across the XML and flat versions; new orders since last run; first run 38 days; **restricted: RDT + PII**; stores: EU; Orders under two years old; Window is by fulfillable time (about 30 min after creation) |
| `GET_ORDER_REPORT_DATA_TAX` | Scheduled XML Order Report (Tax) | seller | schedule only | xml | — | seller-fulfilled only; CANCELLED when no orders match; one schedule across the XML and flat versions; new orders since last run; first run 38 days; **restricted: RDT + PII**; stores: NA; Orders under two years old; Window is by fulfillable time (about 30 min after creation) |
| `GET_ORDER_REPORT_DATA_SHIPPING` | Scheduled XML Order Report (Shipping) | seller | schedule only | xml | — | seller-fulfilled only; CANCELLED when no orders match; one schedule across the XML and flat versions; new orders since last run; first run 38 days; **restricted: RDT + PII**; Orders under two years old; Window is by fulfillable time (about 30 min after creation) |
| `GET_FLAT_FILE_ORDER_REPORT_DATA_INVOICING` | Flat File Order Report (Invoicing) | seller | request or schedule | tsv | `ShowSalesChannel` (opt: boolean) | seller-fulfilled only; CANCELLED when no orders match; one schedule across the XML and flat versions; lookback 60 days; **restricted: RDT + PII**; stores: EU; Orders under two years old; Window is by fulfillable time (about 30 min after creation) |
| `GET_FLAT_FILE_ORDER_REPORT_DATA_SHIPPING` | Flat File Order Report (Shipping) | seller | request or schedule | tsv | `ShowSalesChannel` (opt: boolean) | seller-fulfilled only; CANCELLED when no orders match; one schedule across the XML and flat versions; lookback 60 days; **restricted: RDT + PII**; Orders under two years old; Window is by fulfillable time (about 30 min after creation) |
| `GET_FLAT_FILE_ORDER_REPORT_DATA_TAX` | Flat File Order Report (Tax) | seller | request or schedule | tsv | `ShowSalesChannel` (opt: boolean) | seller-fulfilled only; CANCELLED when no orders match; one schedule across the XML and flat versions; lookback 60 days; **restricted: RDT + PII**; stores: NA; Orders under two years old; Window is by fulfillable time (about 30 min after creation) |
| `GET_FLAT_FILE_ALL_ORDERS_DATA_BY_LAST_UPDATE_GENERAL` | All Orders by Last Update (flat) | seller | request | tsv | — | max window 30 days; All channels and statuses; no names or street addresses, but ship city/state/postal code, buyer-company-name and cpf columns; Tracking only |
| `GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL` | All Orders by Order Date (flat) | seller | request | tsv | — | max window 30 days; All channels and statuses; no names or street addresses, but ship city/state/postal code, buyer-company-name and cpf columns; Tracking only |
| `GET_FLAT_FILE_ARCHIVED_ORDERS_DATA_BY_ORDER_DATE` | Archived Orders by Order Date | seller | request | tsv | — | max window 30 days; All channels and statuses; no names or street addresses, but ship city/state/postal code, buyer-company-name and cpf columns; Tracking only |
| `GET_XML_ALL_ORDERS_DATA_BY_LAST_UPDATE_GENERAL` | All Orders by Last Update (XML) | seller | request | xml | — | max window 30 days; All channels and statuses; no names or street addresses, but ship city/state/postal code, buyer-company-name and cpf columns; Tracking only |
| `GET_XML_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL` | All Orders by Order Date (XML) | seller | request | xml | — | max window 30 days; All channels and statuses; no names or street addresses, but ship city/state/postal code, buyer-company-name and cpf columns; Tracking only |
| `GET_FLAT_FILE_PENDING_ORDERS_DATA` | Pending Orders (flat) | seller | request or schedule | tsv | — | seller-fulfilled only; lookback 38 days; stores: JP |
| `GET_PENDING_ORDERS_DATA` | Pending Orders (XML) | seller | schedule only | xml | — | seller-fulfilled only; lookback 38 days; stores: JP |
| `GET_CONVERGED_FLAT_FILE_PENDING_ORDERS_DATA` | Converged Pending Orders | seller | request or schedule | tsv | — | seller-fulfilled only; lookback 38 days; stores: JP |

## Fulfillment by Amazon

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_AMAZON_FULFILLED_SHIPMENTS_DATA_GENERAL` | Amazon Fulfilled Shipments | seller | request | tsv | — | **12 requests per 8 hours, Seller Central included**; max window 1 month; near real-time: regenerated at most every 30 minutes; 1-3 hour delay |
| `GET_AMAZON_FULFILLED_SHIPMENTS_DATA_INVOICING` | Amazon Fulfilled Shipments (EU invoicing) | seller | request | tsv | — | max window 1 month; **restricted: RDT + PII**; stores: EU |
| `GET_AMAZON_FULFILLED_SHIPMENTS_DATA_TAX` | Amazon Fulfilled Shipments (NA tax) | seller | request | tsv | — | max window 1 month; **restricted: RDT + PII**; stores: NA |
| `GET_FBA_FULFILLMENT_CUSTOMER_SHIPMENT_SALES_DATA` | FBA Customer Shipment Sales | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes |
| `GET_FBA_FULFILLMENT_CUSTOMER_SHIPMENT_PROMOTION_DATA` | FBA Customer Shipment Promotions | seller | request | tsv | — | stores: NA; daily: regenerated at most every 4 hours |
| `GET_FBA_FULFILLMENT_CUSTOMER_TAXES_DATA` | FBA Customer Taxes (legacy) | seller | request | tsv | — | **legacy**; Data only through 2013-02-28; use GET_FLAT_FILE_SALES_TAX_DATA |
| `GET_REMOTE_FULFILLMENT_ELIGIBILITY` | Remote Fulfillment Eligibility (NARF) | seller | request | tsv | — | stores: US; Can take up to 24 hours to generate |
| `GET_AFN_INVENTORY_DATA` | FBA Amazon Fulfilled Inventory | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes |
| `GET_AFN_INVENTORY_DATA_BY_COUNTRY` | FBA Inventory by Country | seller | request | tsv | — | stores: EU; near real-time: regenerated at most every 30 minutes |
| `GET_LEDGER_SUMMARY_VIEW_DATA` | Inventory Ledger Summary | seller | request | tsv | `aggregateByLocation` (opt: COUNTRY/FC); `aggregatedByTimePeriod` (opt: MONTHLY/WEEKLY/DAILY); `FNSKU` (opt: string); `MSKU` (opt: string); `ASIN` (opt: string) | dates align to period; dates must match the aggregation period or the report can come back empty |
| `GET_LEDGER_DETAIL_VIEW_DATA` | Inventory Ledger Detail | seller | request | tsv | `eventType` (opt: Adjustments/CustomerReturns/Receipts/Shipments/VendorReturns/WhseTransfers); `FNSKU` (opt: string); `MSKU` (opt: string); `ASIN` (opt: string) | lookback 18 months |
| `GET_RESERVED_INVENTORY_DATA` | Reserved Inventory | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes |
| `GET_FBA_MYI_UNSUPPRESSED_INVENTORY_DATA` | Manage FBA Inventory (active) | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes |
| `GET_FBA_MYI_ALL_INVENTORY_DATA` | Manage FBA Inventory (incl. archived) | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes |
| `GET_RESTOCK_INVENTORY_RECOMMENDATIONS_REPORT` | Restock Inventory | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes; All stores except IN |
| `GET_FBA_FULFILLMENT_INBOUND_NONCOMPLIANCE_DATA` | FBA Inbound Performance | seller | request | tsv | — | daily: regenerated at most every 4 hours |
| `GET_STRANDED_INVENTORY_UI_DATA` | Stranded Inventory | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes |
| `GET_STRANDED_INVENTORY_LOADER_DATA` | Stranded Inventory Loader | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes; Edit and submit back through the POST_FLAT_FILE_INVLOADER_DATA feed |
| `GET_FBA_STORAGE_FEE_CHARGES_DATA` | FBA Storage Fees | seller | request or schedule | tsv | — | Estimated monthly storage fee per ASIN |
| `GET_FBA_OVERAGE_FEE_CHARGES_DATA` | FBA Overage Fees | seller | request | tsv | — | — |
| `GET_FBA_INVENTORY_PLANNING_DATA` | FBA Manage Inventory Health | seller | request | tsv | — | Not in NL, PL, SE, BE; BR has fewer columns |
| `GET_FBA_ESTIMATED_FBA_FEES_TXT_DATA` | FBA Fee Preview | seller | request | tsv | — | dataStartTime at least 72 hours before now; dataEndTime = now; Once per day per seller; Refreshed at least every 72 hours |
| `GET_FBA_REIMBURSEMENTS_DATA` | FBA Reimbursements | seller | request | tsv | — | daily: regenerated at most every 4 hours |
| `GET_FBA_FULFILLMENT_LONGTERM_STORAGE_FEE_CHARGES_DATA` | FBA Long-Term Storage Fees | seller | request | tsv | — | exactly one month; window one month |
| `GET_FBA_FULFILLMENT_CUSTOMER_RETURNS_DATA` | FBA Customer Returns | seller | request | tsv | — | daily: regenerated at most every 4 hours |
| `GET_FBA_FULFILLMENT_CUSTOMER_SHIPMENT_REPLACEMENT_DATA` | FBA Replacements | seller | request | tsv | — | stores: NA, IN; daily: regenerated at most every 4 hours |
| `GET_FBA_RECOMMENDED_REMOVAL_DATA` | FBA Recommended Removal | seller | request | tsv | — | daily: regenerated at most every 4 hours; Meaningful only within six weeks of the long-term storage cleanup |
| `GET_FBA_FULFILLMENT_REMOVAL_ORDER_DETAIL_DATA` | FBA Removal Order Detail | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes |
| `GET_FBA_FULFILLMENT_REMOVAL_SHIPMENT_DETAIL_DATA` | FBA Removal Shipment Detail | seller | request | tsv | — | near real-time: regenerated at most every 30 minutes; Excludes canceled and disposed items |
| `GET_FBA_SNS_FORECAST_DATA` | Subscribe and Save Forecast | seller | request | tsv | — | No longer in Amazon's index; confirm it still works |
| `GET_FBA_SNS_PERFORMANCE_DATA` | Subscribe and Save Performance | seller | request | tsv | — | No longer in Amazon's index; confirm it still works |

## Returns (seller-fulfilled)

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_XML_RETURNS_DATA_BY_RETURN_DATE` | Returns by Return Date (XML) | seller | request or schedule | xml | — | excludes FBA returns and returnless refunds; max window 60 days |
| `GET_FLAT_FILE_RETURNS_DATA_BY_RETURN_DATE` | Returns by Return Date (flat) | seller | request or schedule | tsv | — | excludes FBA returns and returnless refunds; max window 60 days |
| `GET_XML_MFN_PRIME_RETURNS_REPORT` | Seller Fulfilled Prime Returns (XML) | seller | request or schedule | xml | — | excludes FBA returns and returnless refunds; max window 60 days |
| `GET_CSV_MFN_PRIME_RETURNS_REPORT` | Seller Fulfilled Prime Returns (CSV) | seller | request or schedule | csv | — | excludes FBA returns and returnless refunds; max window 60 days |
| `GET_XML_MFN_SKU_RETURN_ATTRIBUTES_REPORT` | Return Attributes by SKU (XML) | seller | request or schedule | xml | — | excludes FBA returns and returnless refunds; max window 60 days |
| `GET_FLAT_FILE_MFN_SKU_RETURN_ATTRIBUTES_REPORT` | Return Attributes by SKU (flat) | seller | request or schedule | tsv | — | excludes FBA returns and returnless refunds; max window 60 days |

## Settlement and payments

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE_V2` | Settlement Report V2 | seller | automatic (getReports) | tsv | — | Amazon generates it each settlement period; find it with getReports; One per marketplace cycle, but the listing shows every marketplace in the region; the file's currency tells them apart |
| `GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE` | Settlement Report (flat, deprecated) | seller | automatic (getReports) | tsv | — | **deprecated** |
| `GET_V2_SETTLEMENT_REPORT_DATA_XML` | Settlement Report (XML, deprecated) | seller | automatic (getReports) | xml | — | **deprecated** |
| `GET_DATE_RANGE_FINANCIAL_HOLDS_DATA` | Deferred Transactions | seller | Seller Central first, then getReports | csv | — | max window 10 years; Seller requests it in the Payments Reports Repository first; then find it with getReports |

## Tax and invoice data

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GST_MTR_STOCK_TRANSFER_REPORT` | GST Stock Transfer | seller | not stated | csv | — | **restricted: RDT + PII**; stores: IN |
| `GST_MTR_B2B` | GST Merchant Tax Report B2B | seller | schedule only | csv | — | **restricted: RDT + PII**; stores: IN |
| `GST_MTR_B2C` | GST Merchant Tax Report B2C | seller | schedule only | csv | — | **restricted: RDT + PII**; stores: IN |
| `GET_FLAT_FILE_SALES_TAX_DATA` | Sales Tax Report | seller | Seller Central first, then getReports | tsv | — | **restricted: RDT + PII**; stores: US; Seller generates it in the Tax Document Library; then find it with getReports |
| `SC_VAT_TAX_REPORT` | Amazon VAT Calculation | seller | request | csv | — | **restricted: RDT + PII**; stores: IE, ES, UK, FR, BE, NL, DE, IT, SE, PL |
| `GET_VAT_TRANSACTION_DATA` | Amazon VAT Transactions | seller | request | tsv | — | dataEndTime no later than 3 days before the request (UTC); **restricted: RDT + PII**; stores: IE, ES, UK, FR, BE, NL, DE, IT, SE, PL; Ignores marketplaceIds; returns all stores; Re-requests can return updated rows; use transaction_update_date |
| `GET_GST_MTR_B2B_CUSTOM` | On Demand GST MTR B2B | seller | request | tsv | — | **restricted: RDT + PII**; stores: IN |
| `GET_GST_MTR_B2C_CUSTOM` | On Demand GST MTR B2C | seller | request | tsv | — | lookback 45 days; **restricted: RDT + PII**; stores: IN |
| `GET_GST_STR_ADHOC` | On Demand Stock Transfer | seller | request | csv | — | stores: IN |
| `GET_FLAT_FILE_VAT_INVOICE_DATA_REPORT` | VAT Invoice Data Report (flat) | seller | request or schedule | tsv | `pendingInvoices` (opt: boolean); `all` (opt: boolean) | max window 30 days; **restricted: RDT + PII**; stores: IE, ES, UK, FR, BE, NL, DE, IT, SE, PL; VCS sellers who upload their own invoices; Amazon suggests scheduling at least twice a day |
| `GET_XML_VAT_INVOICE_DATA_REPORT` | VAT Invoice Data Report (XML) | seller | request or schedule | xml | `pendingInvoices` (opt: boolean); `all` (opt: boolean) | max window 30 days; **restricted: RDT + PII**; stores: IE, ES, UK, FR, BE, NL, DE, IT, SE, PL |

## Performance, promotions and coupons

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_SELLER_FEEDBACK_DATA` | Seller Feedback (1-3 star) | seller | request | tsv | — | 1-3 star feedback only; Rater Email is always no-reply@amazon.com |
| `GET_V1_SELLER_PERFORMANCE_REPORT` | Customer Metrics (XML) | seller | request | xml | — | — |
| `GET_V2_SELLER_PERFORMANCE_REPORT` | Account Health | seller | request | json | — | warningStates is always empty |
| `GET_PROMOTION_PERFORMANCE_REPORT` | Promotions Performance | both | request | json | `promotionStartDateFrom` (req: datetime); `promotionStartDateTo` (req: datetime) | lookback 2 years; complete only one day after the promotion ends |
| `GET_COUPON_PERFORMANCE_REPORT` | Coupon Performance | both | request | json | `couponStartDateFrom` (req for sellers: datetime); `couponStartDateTo` (req for sellers: datetime); `campaignStartDateFrom` (req for vendors: datetime); `campaignStartDateTo` (req for vendors: datetime) | lookback 2 years; Same type for sellers (coupon dates) and vendors (campaign dates) |

## Browse tree

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_XML_BROWSE_TREE_DATA` | Browse Tree | seller | request or schedule | xml | `MarketplaceId` (opt: string); `RootNodesOnly` (opt: true/false); `BrowseNodeId` (opt: string) | set the store in reportOptions.MarketplaceId; reportOptions.MarketplaceId wins over marketplaceIds; Whole tree is very large; scope with BrowseNodeId or RootNodesOnly |

## Easy Ship

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `GET_EASYSHIP_DOCUMENTS` | Easy Ship documents | seller | request | pdf | — | **restricted: RDT + PII** |
| `GET_EASYSHIP_PICKEDUP` | Easy Ship picked up | seller | request | tsv | — | Retained 30 days |
| `GET_EASYSHIP_WAITING_FOR_PICKUP` | Easy Ship waiting for pickup | seller | request | tsv | — | Retained 30 days |

## Amazon Business and B2B

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `FEE_DISCOUNTS_REPORT` | Referral Fee Discounts | seller | request or schedule | xlsx | — | Amazon Business sellers; At most once per 24 hours |
| `GET_B2B_PRODUCT_OPPORTUNITIES_RECOMMENDED_FOR_YOU` | B2B Opportunities: Recommended | seller | request | json | `categories` (opt: string); `depersonalized` (opt: boolean); `filterMode` (opt: include/exclude); `subCategories` (opt: string) | stores: US, ES, UK, FR, DE, IT, IN, JP; Weekly refresh; up to 10,000 rows |
| `GET_B2B_PRODUCT_OPPORTUNITIES_NOT_YET_ON_AMAZON` | B2B Opportunities: Not Yet on Amazon | seller | request | json | `categories` (opt: string); `depersonalized` (opt: boolean); `filterMode` (opt: include/exclude) | stores: US, ES, UK, FR, DE, IT, IN, JP; subCategories not supported |

## Regulatory compliance

| Report type | What it is | Who | How | Format | reportOptions | Constraints |
|---|---|---|---|---|---|---|
| `END_USER_DATA_REPORT` | End User Data | seller | request or schedule | json | `reportPeriod` (req: DAY/WEEK/MONTH) | stores: IE, ES, FR, BE, NL, DE, IT, SE, PL; Can take up to an hour; Contains customer contact data |
| `FBA_BULK_INVOICE` | FBA Bulk Invoices | seller | request | tar.gz of PDFs | `orderIds` (opt: string); `shipmentIds` (opt: string); `transactionTypes` (opt: string); `invoiceTypes` (opt: string) | **restricted: RDT + PII**; Default: all SHIPMENT and MCF_SHIPMENT invoices in the date range |
| `MARKETPLACE_ASIN_PAGE_VIEW_METRICS` | ASIN Page View Metrics | seller | request or schedule | json | `productType` (req: string) | lookback 7 days; stores: DE, FR, IT, ES, NL, PL, SE, BE, UK, IE; No data where the seller sold fewer than 40 units |
| `GET_EPR_MONTHLY_REPORTS` | EPR Monthly Report | seller | request | csv | — | — |
| `GET_EPR_QUARTERLY_REPORTS` | EPR Quarterly Report | seller | request | csv | — | — |
| `GET_EPR_ANNUAL_REPORTS` | EPR Annual Report | seller | request | csv | — | — |
