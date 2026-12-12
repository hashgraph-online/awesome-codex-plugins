"""Small Graph workbooks with bounded cell evaluation and portable XLSX files."""
import base64
import copy
import io
import json
import math
import re
import uuid
import zipfile
from xml.sax.saxutils import escape, quoteattr

ROWS, COLS, CELLS = 1000, 128, 4096
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"


class Invalid(ValueError):
    def __init__(self,code="InvalidArgument",status=400):
        super().__init__(code)
        self.status=status


def require(ok, code="InvalidArgument", status=400):
    if not ok:
        raise Invalid(code,status)


def uid():
    return uuid.uuid4().hex


def cell(column,row):
    result=""
    while column:
        column,d=divmod(column-1,26)
        result=chr(65+d)+result
    return result+str(row)


def point(ref):
    match=re.fullmatch(r"\$?([A-Z]{1,3})\$?([1-9][0-9]{0,4})",ref.upper())
    require(match)
    col=0
    for letter in match[1]:
        col=col*26+ord(letter)-64
    row=int(match[2])
    require(col<=COLS and row<=ROWS)
    return col,row


def bounds(ref):
    first,_,last=ref.partition(":")
    x,y=point(first)
    right,bottom=point(last or first)
    require(right>=x and bottom>=y and (right-x+1)*(bottom-y+1)<=CELLS)
    return x,y,right,bottom


def refs(area):
    a,b,c,d=bounds(area)
    return [[cell(x,y) for x in range(a,c+1)] for y in range(b,d+1)]


def scalar(value):
    require(value is None or type(value) in (bool,str,int,float))
    if isinstance(value,str):
        require(len(value)<=8192 and not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]",value))
    if type(value) in (int,float):
        require(math.isfinite(value))
    return value


def calculate(sheet):
    # No expression evaluation or host callbacks. The grammar accepts numbers,
    # local A1 references, arithmetic and a small set of aggregate functions.
    values={}
    pending=set()
    budget=[50000]
    def compute(key):
        if key in values:
            return values[key]
        if key in pending or len(pending)>64:
            raise Invalid("CircularReference")
        pending.add(key)
        entry=sheet["cells"].get(key,{})
        value=entry.get("value")
        if "formula" in entry:
            value=expression(entry["formula"])
        pending.remove(key)
        values[key]=scalar(value)
        return value
    def expression(formula):
        require(formula.startswith("=") and len(formula)<=512)
        tokens=re.findall(r"\$?[A-Z]{1,3}\$?[0-9]+|[A-Z]+|\d+(?:\.\d+)?|[^\s]",formula[1:].upper())
        require(0<len(tokens)<=150)
        index=[0]
        def peek():
            return tokens[index[0]] if index[0]<len(tokens) else ""
        def take():
            result=peek()
            require(result)
            index[0]+=1
            budget[0]-=1
            require(budget[0]>=0)
            return result
        def atom():
            token=take()
            if token in ("+","-"):
                return atom()*(1 if token=="+" else -1)
            if token=="(":
                v=parse(0)
                require(take()==")")
                return v
            if token in ("SUM","AVERAGE","COUNT","MIN","MAX"):
                require(take()=="(")
                numbers=[]
                while True:
                    if index[0]+1<len(tokens) and tokens[index[0]+1]==":":
                        a=take()
                        take()
                        area=a+":"+take()
                        for line in refs(area):
                            budget[0]-=len(line)
                            require(budget[0]>=0)
                            for key in line:
                                value=compute(key)
                                if type(value) in (float,int):
                                    numbers.append(value)
                    else:
                        numbers.append(parse(0))
                    if peek()!=",":
                        break
                    take()
                require(take()==")")
                if token=="COUNT":
                    return len(numbers)
                if token=="AVERAGE":
                    require(numbers,"DivisionByZero")
                    return sum(numbers)/len(numbers)
                if token=="SUM":
                    return sum(numbers)
                return (min if token=="MIN" else max)(numbers or [0])
            if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",token):
                return float(token) if "." in token else int(token)
            value=compute(cell(*point(token)))
            require(value is None or type(value) in (float,int,bool))
            return value or 0
        def parse(priority):
            left=atom()
            while peek() in ("+","-","*","/"):
                rank=1 if peek() in ("+","-") else 2
                if rank<priority:
                    break
                operator=take()
                right=parse(rank+1)
                if operator=="+":
                    left+=right
                elif operator=="-":
                    left-=right
                elif operator=="*":
                    left*=right
                else:
                    require(right!=0,"DivisionByZero")
                    left/=right
                scalar(left)
            return left
        result=parse(0)
        require(not peek(),"UnsupportedFormula")
        return result
    for key in sheet["cells"]:
        compute(key)
    return values


def sheet_xml(sheet):
    values=calculate(sheet)
    groups={}
    for key,entry in sheet["cells"].items():
        col,row=point(key)
        value=values[key]
        body=""
        if "formula" in entry:
            body="<f>"+escape(entry["formula"][1:])+"</f>"
        if type(value) is bool:
            kind="b"
            body+="<v>"+str(int(value))+"</v>"
        elif isinstance(value,str):
            kind="inlineStr"
            body+='<is><t xml:space="preserve">'+escape(value)+'</t></is>'
        else:
            kind="n"
            body+="<v>"+str(value)+"</v>"
        groups.setdefault(row,[]).append((col,f'<c r="{key}" t="{kind}">{body}</c>'))
    rows=[]
    for row in sorted(groups):
        cells="".join(text for _,text in sorted(groups[row]))
        rows.append(f'<row r="{row}">{cells}</row>')
    return f'<worksheet xmlns="{MAIN}"><sheetData>'+"".join(rows)+'</sheetData></worksheet>'


def export(book):
    out=io.BytesIO()
    # Stable zip metadata keeps the same file bytes across read-only requests.
    with zipfile.ZipFile(out,"w") as archive:
        def write(key,text):
            archive.writestr(zipfile.ZipInfo(key),text.encode("utf-8"),compress_type=zipfile.ZIP_DEFLATED)
        types='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        types+='<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        types+='<Default Extension="xml" ContentType="application/xml"/>'
        types+='<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        rels=f'<Relationships xmlns="{PACKAGE}">'
        write("_rels/.rels",rels+f'<Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        xml=f'<workbook xmlns="{MAIN}" xmlns:r="{REL}"><sheets>'
        for i,sheet in enumerate(book["sheets"],1):
            name="worksheets/sheet"+str(i)+".xml"
            xml+=f'<sheet name={quoteattr(sheet["name"])} sheetId="{i}" r:id="rId{i}"/>'
            rels+=f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="{name}"/>'
            types+=f'<Override PartName="/xl/{name}" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            write("xl/"+name,sheet_xml(sheet))
        write("xl/workbook.xml",xml+"</sheets></workbook>")
        write("xl/_rels/workbook.xml.rels",rels+"</Relationships>")
        write("[Content_Types].xml",types+"</Types>")
    require(len(out.getvalue())<=65536,"MaxFileSizeExceeded",413)
    return base64.b64encode(out.getvalue()).decode("ascii")


def assign(sheet,key,value,formulas):
    if value is None:
        return
    if value=="":
        sheet["cells"].pop(key,None)
    elif formulas and isinstance(value,str) and value.startswith("="):
        sheet["cells"][key]={"formula":scalar(value)}
    else:
        sheet["cells"][key]={"value":scalar(value)}
    require(len(sheet["cells"])<=CELLS)


def title(book,name,exclude=None):
    require(isinstance(scalar(name),str) and name.strip() and len(name)<=31 and not re.search(r"[:\\/?*\[\]]",name))
    require(not any(r is not exclude and r["name"].casefold()==name.casefold() for r in book["sheets"]),"ItemAlreadyExists",409)
    return name


def add(book,name,rows):
    require(isinstance(rows,list) and len(rows)<=ROWS and len(book["sheets"])<20)
    sheet=dict(id=uid(),name=title(book,name),cells={})
    for y,line in enumerate(rows,1):
        require(isinstance(line,list) and len(line)<=COLS)
        for x,v in enumerate(line,1):
            assign(sheet,cell(x,y),v,True)
    book["sheets"].append(sheet)
    return sheet


def seed(state):
    files=state["files"]
    state.update(files=[],sessions=[])
    require(len(state["identity"])<=1 and len(files)<=50)
    if not state["identity"]:
        state["identity"]=[{"id":"user-1"}]
    actor=state["identity"][0]["id"]
    require(isinstance(actor,str) and actor)
    for f in files:
        name=f["name"]
        require(name.lower().endswith(".xlsx") and len(name)<=255)
        key=f.get("id") or uid()
        require(re.fullmatch("[A-Za-z0-9!_.-]{1,160}",key) and key not in (".","..","root"))
        require(not any(b["id"]==key or b["name"].casefold()==name.casefold() for b in state["files"]))
        book=dict(id=key,name=name,owner_id=f.get("owner_id") or actor,sheets=[])
        for key,values in f.get("worksheets",{"Sheet1":[]}).items():
            add(book,key,values)
        require(book["sheets"])
        # Validate formulas and export limits before admitting the fixture.
        export(book)
        state["files"].append(book)


def info(book,sheet):
    return dict(id=sheet["id"],name=sheet["name"],position=book["sheets"].index(sheet),visibility="Visible")


def render(sheet,area):
    x,y,right,bottom=bounds(area)
    cells=refs(area)
    calculated=calculate(sheet)
    def grid(fn):
        return [[fn(k,calculated.get(k)) for k in row] for row in cells]
    def kind(key,v):
        return {type(None):"Empty",bool:"Boolean",int:"Integer",float:"Double",str:"String"}[type(v)]
    name=sheet["name"]
    if re.search("[^a-zA-Z0-9_]",name):
        name="'"+name.replace("'","''")+"'"
    address=name+"!"+cell(x,y)+(":"+cell(right,bottom) if (right,bottom)!=(x,y) else "")
    return dict(address=address,addressLocal=address,rowCount=bottom-y+1,columnCount=right-x+1,
                rowIndex=y-1,columnIndex=x-1,cellCount=(bottom-y+1)*(right-x+1),
                values=grid(lambda k,v:"" if v is None else v),
                formulas=grid(lambda k,v:sheet["cells"].get(k,{}).get("formula","" if v is None else v)),
                valueTypes=grid(kind),text=grid(lambda k,v:"" if v is None else str(v)))


def edit(sheet,area,data):
    require(data and set(data)<={"values","formulas"})
    cells=refs(area)
    for name,rows in data.items():
        require(isinstance(rows,list) and len(rows)==len(cells))
        for keys,line in zip(cells,rows):
            require(isinstance(line,list) and len(keys)==len(line))
            for key,value in zip(keys,line):
                assign(sheet,key,value,name=="formulas")


def execute(state,req):
    params=req["path_params"]
    method=req["method"]
    data=req["body"] if req["body"] is not None else {}
    require(isinstance(data,dict))
    stored=next((b for b in state["files"] if b["id"]==params["itemId"]),None)
    require(stored,"ItemNotFound",404)
    require(stored.get("canEdit",stored["owner_id"]==state["identity"][0]["id"]),"AccessDenied",403)
    session_id=req["headers"].get("workbook-session-id")
    session=None
    book=stored
    if session_id is not None:
        session=next((r for r in state["sessions"] if r["id"]==session_id and r["itemId"]==stored["id"]),None)
        require(session,"InvalidSession",404)
        book=session.get("workingCopy",stored)
    path=req["path"]
    if path.endswith("/createSession"):
        require(session is None and type(data["persistChanges"]) is bool)
        require(len(state["sessions"])<16,"TooManySessions",429)
        info_row=dict(id=uid(),persistChanges=data["persistChanges"])
        record=dict(info_row,itemId=stored["id"])
        if not data["persistChanges"]:
            record["workingCopy"]=copy.deepcopy(stored)
        state["sessions"].append(record)
        return 201,info_row
    if path.endswith("/closeSession"):
        require(session)
        state["sessions"].remove(session)
        return 204,None
    if "sheet" not in params:
        if method=="GET":
            return 200,{"value":[info(book,r) for r in book["sheets"]]}
        name=data.get("name") or "Sheet"+str(len(book["sheets"])+1)
        sheet=add(book,name,[])
        return 201,info(book,sheet)
    key=params["sheet"]
    sheet=next((r for r in book["sheets"] if key==r["id"] or key.casefold()==r["name"].casefold()),None)
    require(sheet,"ItemNotFound",404)
    if "range" not in params:
        if method=="DELETE":
            require(len(book["sheets"])>1,"CannotDeleteLastWorksheet")
            book["sheets"].remove(sheet)
            return 204,None
        if method=="PATCH":
            require(data and data.keys()<={"name","position"})
            if "name" in data:
                sheet["name"]=title(book,data["name"],sheet)
            if "position" in data:
                position=data["position"]
                require(type(position) is int and 0<=position<len(book["sheets"]))
                book["sheets"].remove(sheet)
                book["sheets"].insert(position,sheet)
        return 200,info(book,sheet)
    expression=params["range"]
    match=re.fullmatch(r"range\(address='([^']+)'\)",expression,re.I)
    if match:
        area=match[1]
    elif expression in ("usedRange","usedRange()") and method=="GET":
        points=[point(k) for k in sheet["cells"]] or [(1,1)]
        xs,ys=zip(*points)
        area=cell(min(xs),min(ys))+":"+cell(max(xs),max(ys))
    else:
        raise Invalid("UnsupportedRange")
    if method=="POST":
        require(path.endswith("/clear") and data.get("applyTo","All") in ("All","Contents"))
        for line in refs(area):
            for key in line:
                sheet["cells"].pop(key,None)
        calculate(sheet)
        return 204,None
    if method=="PATCH":
        edit(sheet,area,data)
    return 200,render(sheet,area)


def respond(service,route,request):
    writing=request["method"]!="GET"
    state=copy.deepcopy(service.state) if writing else service.state
    try:
        code,data=execute(state,request)
        if writing:
            require(len(json.dumps(state,allow_nan=False))<=500000,"MaxWorkbookSizeExceeded",413)
            for file in state["files"]:
                if file["id"]==request["path_params"]["itemId"]:
                    export(file)
            service.state=state
        return code,data,{}
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,ArithmeticError) as exc:
        err=exc if isinstance(exc,Invalid) else Invalid()
        return err.status,{"error":{"code":str(err),"message":str(err)}},{}


respond.seed=seed
respond.export=export
