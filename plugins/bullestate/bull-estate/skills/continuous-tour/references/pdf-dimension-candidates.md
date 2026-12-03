# pdf-dimension-candidates.py

Save this as `pdf-dimension-candidates.py` and run it with Python 3 and PyMuPDF. It is reference code for the steps in SKILL.md, not something the plugin runs.

```python
"""Candidate extraction from orthogonal vector dimension lines, not a universal parser.
Run: python pdf_dimension_candidates.py plan.pdf --page 1
All outputs require visual/semantic review; centimetres must be confirmed from the sheet.
No Blender dependency. Use on an authorized PDF-reading runtime, then send reviewed data to hosted Blender.
"""
import argparse, json, math, re
import fitz

def extract(page):
    lines=[[],[]]
    for path in page.get_drawings():
        for item in path['items']:
            if item[0]!='l': continue
            a,b=item[1:3]; dx,dy=b.x-a.x,b.y-a.y
            if abs(dy)<.08 and abs(dx)>.5: lines[0].append((a.y,min(a.x,b.x),max(a.x,b.x)))
            elif abs(dx)<.08 and abs(dy)>.5: lines[1].append((a.x,min(a.y,b.y),max(a.y,b.y)))
    lines=[sorted(set(tuple(round(v,3) for v in x) for x in l)) for l in lines]
    result=[]
    for block in page.get_text('dict')['blocks']:
        for line in block.get('lines',[]):
            direction=line['dir']; ax=0 if abs(direction[0])>.99 else 1 if abs(direction[1])>.99 else None
            if ax is None: continue
            for span in line['spans']:
                label=span['text'].strip()
                if not re.fullmatch(r'\d{2,4}',label): continue
                value=int(label)
                if not 50<=value<=5000: continue
                x0,y0,x1,y1=span['bbox']; along=(x0+x1)/2 if ax==0 else (y0+y1)/2; cross=y1 if ax==0 else x1
                opts=[]
                for c,a,b in lines[ax]:
                    if abs(c-cross)>1.0 or b-a<15 or not a<along<b: continue
                    if abs((a+b)/2-along)>max(8,.05*(b-a)): continue
                    ticks=[]
                    for end in (a,b):
                        cand=[(abs(u-end),u) for u,l,h in lines[1-ax] if abs(u-end)<=5 and l<c<h and 3<=h-l<=8]
                        ticks.append(min(cand)[1] if cand else None)
                    if None in ticks or ticks[1]<=ticks[0]: continue
                    length=ticks[1]-ticks[0]
                    opts.append((abs(c-cross)+abs((a+b)/2-along)/10,{'text':label,'axis':'XY'[ax],'label_bbox_pt':[round(v,3) for v in span['bbox']],'line_cross_pt':c,'endpoints_pt':ticks,'span_pt':round(length,3),'candidate_m_per_pt_if_cm':value/100/length,'status':'candidate_requires_review'}))
                if opts: result.append(min(opts,key=lambda x:x[0])[1])
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pdf');p.add_argument('--page',type=int,default=1);args=p.parse_args()
    with fitz.open(args.pdf) as d:
        print(json.dumps({'page':args.page,'candidates':extract(d[args.page-1])},indent=2))
```
