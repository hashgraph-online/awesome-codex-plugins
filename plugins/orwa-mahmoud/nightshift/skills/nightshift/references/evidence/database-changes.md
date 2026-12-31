# Database changes in a receipt

Read this when an item changes a database: a migration, a schema or model file, structural SQL in
code or seeds, or a data-only migration. An item that changes no database gets no section and no
facts file.

## The facts file

Write `database.md` in the folder named after the receipt, `<receipt-base>/database.md`. It holds
one Markdown table with these seven columns, in this order, and nothing else is read from it:

```markdown
| Database | Table | Change | Column | Type | Detail | References |
| --- | --- | --- | --- | --- | --- | --- |
| app | customers | context | | | | |
| app | customers | kept | id | bigint | primary key | |
| app | orders | new | | | | |
| app | orders | | id | bigint | primary key | |
| app | orders | | customer_id | bigint | | customers.id |
| app | invoices | changed | | | | |
| app | invoices | added | currency | text | not null, default 'USD' | |
| app | invoices | changed | total | numeric(12,2) | integer → numeric(12,2) | |
| app | invoices | removed | legacy_code | text | | |
| app | invoices | renamed from order_ref | order_id | bigint | | orders.id |
```

- **A row with no Column is about the table.** Change is `new`, `removed`, `changed`, `context` (an
  existing table shown because a changed one refers to it) or `renamed from <old name>`.
- **A row with a Column is about that column.** Change is `added`, `removed`, `changed`,
  `renamed from <old name>`, or `kept` (an unchanged column worth showing, such as the key another
  table refers to). The columns of a new table leave Change empty.
- **Detail** says what changed in a few words: `integer → numeric(12,2)`, `null → not null`,
  `default → 'x'`, `＋ unique`, `＋ in primary key`.
- **References** names the column this one points at, `table.column`.
- **Database** names the database, and its engine when the shift touches more than one:
  `app (Postgres)`. Use one name for it in every item: look at the shift's earlier `database.md` files
  first, since two names draw the same table twice. A document store lists each collection as a table and its fields as columns.
- A split or merge is the old tables `removed` and the new ones `new`, each new one with
  `from <table>` in a Detail on its key column.

Describe the schema against how it stood before the item started.

## The item's receipt

Add `## Database changes` after Verification. It holds, in this order:

1. The item's picture: an image of `./<receipt-base>/database.svg`, which Nightshift draws from the
   facts file, or of your own as below.
2. Under it, one line for each change a table diagram cannot show: indexes, enum values, views,
   triggers and functions, each marked `＋`, `－` or `～`.
3. Then a `⚠` line for each risk: a dropped table or column (its data goes with it), a narrowed
   type, a not-null column added to a table that has rows and no default, a migration with no down
   step, and a schema file changed with no migration to apply it.

A data-only migration writes no facts file and gets no diagram: one line in the section says what
data moved and roughly how many rows. A migration written but not applied to any database says so
under Not verified.

A receipt with a Database changes section and no facts file is listed in the index with
`no database.md, so no diagram`, and the clock-out evidence check counts the file as missing.

## Your own picture

With `receipts.evidence.ownPictures` on, run `ns pages` once the facts file is written, then open the
item's `database.svg` and look at it as the owner will. When it shows the change well, use it. When it
does not (what matters is lost among many tables, or the change is about how data moves), draw your own:

- Save it as `database-picture.svg` in the item's receipt folder, and never edit `database.svg`:
  Nightshift draws that one again. For the whole shift, save it as `receipts/database-picture.svg`; the
  index shows it until a later item changes the database.
- Put your picture first in the section, and under it a link to the other:
  `[Every table and column](./<receipt-base>/database.svg)`.
- Draw only what the facts file says. One self-contained SVG with a `viewBox`, a white background,
  text of 12 px or more, no script and nothing loaded from elsewhere. Lines go around boxes.
- Open it and look before you link it.

With the setting off, always use Nightshift's drawing.

## The shift's diagram

Nightshift draws `receipts/database.svg`, the whole shift's net change, from every item's facts
file in punch-list order. A table added in the shift is drawn as new with every column it has now;
a mark on an existing table names the item that made it (`＋ item 7`). A table or column that one
item added and a later item removed is left out, and the item that removed it says so in its own
receipt. The index shows this diagram and links every receipt with a Database changes section.
