# Export Formats

## BibTeX

Set `limit` in the same `add_parameters` call and call `top()` or `items()` without arguments. A keyword argument on the
call (`zot.top(limit=50)`) replaces the parameters set before it, so the format is dropped and you get the normal JSON
items instead of BibTeX.

```python
zot.add_parameters(format='bibtex', limit=50)
bibtex = zot.top()

# Entries as a list of dicts
for entry in bibtex.entries:
    print(entry.get('title'), entry.get('author'))

# Write to .bib file (pyzotero 1.18+ returns its own BibTeX object with the text Zotero sent)
with open('library.bib', 'w', encoding='utf-8') as f:
    f.write(bibtex.text)
```

Older pyzotero versions (1.13) return a bibtexparser 1.x `BibDatabase` instead; write it with
`bibtexparser.dump(bibtex, f)`. For more than 100 items, follow the pages with `bibtex = zot.everything(zot.top())`.

## CSL-JSON

```python
zot.add_parameters(content='csljson', limit=50)
csl_items = zot.items()
# Returns a list of dicts in CSL-JSON format
```

## Bibliography HTML (formatted citations)

```python
# APA style bibliography
zot.add_parameters(content='bib', style='apa', limit=50)
bib_entries = zot.items()
# Returns list of HTML <div> strings

for entry in bib_entries:
    print(entry)  # e.g. '<div>Smith, J. (2024). Title. <i>Journal</i>...</div>'
```

**Note**: `format='bib'` removes the `limit` parameter. The API enforces a max of 150 items.

### Available Citation Styles

Pass any valid CSL style name from the [Zotero style repository](https://www.zotero.org/styles):
- `'apa'`
- `'chicago-author-date'`
- `'chicago-note-bibliography'`
- `'mla'`
- `'vancouver'`
- `'ieee'`
- `'harvard-cite-them-right'`
- `'nature'`

## In-Text Citations

```python
zot.add_parameters(content='citation', style='apa', limit=50)
citations = zot.items()
# Returns list of HTML <span> elements: ['<span>(Smith, 2024)</span>', ...]
```

## Other Formats

Set `content` to any Zotero export format:

| Format | `content` value | Returns |
|--------|----------------|---------|
| BibTeX | `'bibtex'` | via `format='bibtex'` |
| CSL-JSON | `'csljson'` | list of dicts |
| RIS | `'ris'` | list of unicode strings |
| RDF (Dublin Core) | `'rdf_dc'` | list of unicode strings |
| Zotero RDF | `'rdf_zotero'` | list of unicode strings |
| BibLaTeX | `'biblatex'` | list of unicode strings |
| Wikipedia Citation Templates | `'wikipedia'` | list of unicode strings |

**Note**: When using an export format as `content`, you must provide a `limit` parameter. Multiple simultaneous export formats are not supported.

```python
# Export as RIS
zot.add_parameters(content='ris', limit=50)
ris_data = zot.items()
with open('library.ris', 'w', encoding='utf-8') as f:
    f.write('\n'.join(ris_data))
```

## Keys Only

```python
# Get item keys as a newline-delimited string
zot.add_parameters(format='keys')
keys_str = zot.items()
keys = keys_str.strip().split('\n')
```

## Version Information (for syncing)

```python
# Dict of {key: version} for all items
zot.add_parameters(format='versions')
versions = zot.items()
```
