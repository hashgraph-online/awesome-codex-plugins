# Database changes in a receipt

Read this when an item changes a database: a migration, a schema or model file, structural SQL in
code or seeds, or a data-only migration. An item that changes no database gets no section.

## The item's receipt

Add `## Database changes` after Verification. It holds, in this order:

1. The item's diagram, an image of `./<receipt-base>/database.svg` in the folder named after the
   receipt, drawn against the schema as it stood before the item started.
2. Under it, one line for each change a table diagram cannot show: indexes, enum values, views,
   triggers and functions, each marked `＋`, `－` or `～`.
3. Then a `⚠` line for each risk: a dropped table or column (its data goes with it), a narrowed
   type, a not-null column added to a table that has rows and no default, a migration with no down
   step, and a schema file changed with no migration to apply it.

A data-only migration gets no diagram: one line says what data moved and roughly how many rows.
A migration written but not applied to any database says so under Not verified.

## The shift's diagram

`receipts/database.svg` is the whole shift's net change, against the schema as it stood when the
shift started. Each item that changes a database redraws it before its tick. A change that a later
item undid is left out of it, and the item that undid it says so in its own receipt. A table added
in the shift is drawn as new with every column it has now; a mark on an existing table names the
item that made it (`＋ item 7`). The index shows this file and links every receipt with a Database
changes section.

## Drawing

One SVG, UTF-8, `viewBox` set, no script and no external reference.

- **Table:** a box 250 wide, a 30-high header with the table name, then one 22-high row per column:
  the name on the left in a monospace face, the type on the right. Corner radius 8.
- **New table:** green border `#1a7f37`, header `#e6f4ea`, `＋` before the name, and its columns carry
  no marks of their own.
- **Removed table:** red border `#cf222e`, dashed, header `#fde8e8`, `－` before the name, name and
  columns struck through.
- **Changed table:** amber border `#9a6700`, header `#fff8e1`, `～` before the name.
- **Existing table shown for context:** grey border `#8c959f`, dashed, header `#f6f8fa`, only the key
  columns a changed table refers to, then a row `… unchanged columns`.
- **Column rows on a changed table:** added `＋` on `#dafbe1`; removed `－` on `#ffebe9`, struck
  through; changed `～` on `#fff8c5` with `old → new` on the right (type, `null → not null`,
  `default → 'x'`, `＋ unique`, `＋ in primary key`). A rename is two rows: `－ old_name` and
  `＋ new_name` with `was old_name` on the right.
- **Renamed table:** the old box as removed, the new box as new with `renamed from <old>` in its
  header, and an amber arrow between them.
- **Split or merge:** the old tables as removed, the new ones as new with `from <table>` in their
  headers.
- **Relationship:** a curve from the referenced table to the referring one, a bar at the one end and
  a crow's foot at the many end. New: green. Removed: red and dashed, with a short label. Existing:
  grey.
- **Document store:** each collection is a box, its fields and indexes are rows, and there are no
  relationship lines.
- **Several databases:** one heading line per database in the SVG, `app (Postgres)`, with its tables
  below it.

**Layout.** Place boxes in columns 275 apart, left to right in the order the references run: an
existing table first, then what refers to it. Stack boxes in one column 20 apart. Draw a line only
between boxes in neighbouring columns; when two related tables would share a column, move one to
the next. No line may cross a box or a label. Leave 20 around the edge, and size the `viewBox` to
the boxes. When more than about 15 tables changed, draw the changed ones and list the rest by name
under the diagram.
