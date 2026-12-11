# Evidence in a receipt

Read this when an item carries an `Evidence:` line.

An item with an `Evidence:` line also gets an `## Evidence` section after Verification. Short
evidence goes inline; screenshots, recordings and data go in a folder named after the receipt,
beside it, linked relatively (`./<receipt-base>/before.png`). Evidence the item asked for and that
could not be produced is written as `unavailable — <reason>`, never left out. check off leaves the tick alone, report names a missing file, and block keeps the stop open. When it cannot be produced at all, `ns evidence-unavailable --item "<label>" --reason "<why>"` applies the item's `unavailable` setting: hold closes it as stopped, park records the decision and keeps working, and note ticks it with the reason.
Archive files the folder with its receipt, and a renamed receipt takes its folder along.
