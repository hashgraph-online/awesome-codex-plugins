# pdf-layer-vectors.py

Save this as `pdf-layer-vectors.py` and run it with Python 3 and PyMuPDF. It is reference code for the steps in SKILL.md, not something the plugin runs.

```python
"""Extract native PDF linework in page points with layer provenance. No semantic wall detection.
Usage: python pdf-layer-vectors.py input.pdf 1 output.json
Requires PyMuPDF. Page number is 1-based; output coordinates are PyMuPDF page space.
"""
import sys, json, hashlib, collections, fitz
from pathlib import Path
src=Path(sys.argv[1]); page_number=int(sys.argv[2]); output=Path(sys.argv[3])
doc=fitz.open(src); p=doc[page_number-1]; paths=p.get_drawings(); counts=collections.Counter(d.get('layer','') for d in paths)
lines=[]
for d in paths:
    for item in d['items']:
        if item[0]!='l': continue
        a,b=item[1:]; lines.append({'a_pt':[a.x,a.y],'b_pt':[b.x,b.y],'layer':d.get('layer',''),'stroke_width_pt':d.get('width'),'path_type':d['type'],'seqno':d.get('seqno')})
result={'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'page':page_number,'page_size_pt':list(p.rect),'rotation':p.rotation,'path_layer_counts':dict(counts),'lines':lines,'words':p.get_text('words')}
output.write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
```
