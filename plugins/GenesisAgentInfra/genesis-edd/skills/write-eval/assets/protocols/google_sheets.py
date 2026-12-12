"""Bounded Sheets v4 text/number grids. Values and metadata mutate atomically."""
import copy
import itertools
import json
import math
import re


def error(code,message):
    return code,{"error":{"code":code,"message":message,"status":"NOT_FOUND" if code==404 else "INVALID_ARGUMENT"}},{}


def letters(n):
    result=""
    while n:
        n,d=divmod(n-1,26)
        result=chr(65+d)+result
    return result


def address(sheet,x,y,w,h):
    title=sheet["properties"]["title"]
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",title):
        title="'"+title.replace("'","''")+"'"
    return f"{title}!{letters(x+1)}{y+1}:{letters(x+w)}{y+h}"


def select(book,ref):
    if not isinstance(ref,str) or not ref:
        raise ValueError()
    sheets=book["sheets"]
    name,bang,area=ref.rpartition("!")
    if not bang and any(s["properties"]["title"]==ref for s in sheets):
        name,bang,area=ref,"!",""
    if name.startswith("'") and name.endswith("'"):
        name=name[1:-1].replace("''","'")
    sheet=next((s for s in sheets if s["properties"]["title"]==name),None) if bang else sheets[0]
    if not sheet:
        raise ValueError()
    grid=sheet["properties"]["gridProperties"]
    width,height=grid["columnCount"],grid["rowCount"]
    def coord(token,default_x,default_y):
        match=re.fullmatch(r"\$?([A-Za-z]{0,3})\$?([1-9][0-9]{0,5})?",token)
        if not match or not token:
            raise ValueError()
        col=0
        for letter in match[1].upper():
            col=26*col+ord(letter)-64
        return (col-1 if col else default_x,int(match[2])-1 if match[2] else default_y)
    if area:
        left,colon,right=area.partition(":")
        x,y=coord(left,0,0)
        if not colon and not re.fullmatch(r"\$?[A-Za-z]{1,3}\$?[0-9]+",left):
            raise ValueError()
        last_x,last_y=coord(right,width-1,height-1) if colon else (x,y)
    else:
        x,y,last_x,last_y=0,0,width-1,height-1
    if not (0<=x<=last_x<width and 0<=y<=last_y<height):
        raise ValueError()
    return sheet,x,y,last_x+1,last_y+1


def columnar(values):
    return [list(c) for c in itertools.zip_longest(*values,fillvalue=None)]


def trim(matrix):
    for row in matrix:
        while row and row[-1] in ("",None):
            row.pop()
        for i,cell in enumerate(row):
            if cell is None:
                row[i]=""
    while matrix and not matrix[-1]:
        matrix.pop()
    return matrix


def read(book,ref,dim="ROWS",render="FORMATTED_VALUE"):
    if dim not in ("ROWS","COLUMNS") or render not in ("FORMATTED_VALUE","UNFORMATTED_VALUE","FORMULA"):
        raise ValueError()
    sheet,x,y,x2,y2=select(book,ref)
    rows=[r[x:x2] for r in sheet["values"][y:y2]]
    if render=="FORMATTED_VALUE":
        def fmt(v):
            return "" if v is None else str(v).upper() if type(v) is bool else str(v)
        rows=[[fmt(v) for v in r] for r in rows]
    rows=trim(columnar(rows) if dim=="COLUMNS" else rows)
    value=dict(range=address(sheet,x,y,x2-x,y2-y),majorDimension=dim)
    if rows:
        value["values"]=rows
    return value


def parse(cell,mode):
    if cell is None or type(cell) in (int,float,bool):
        if type(cell) is float and not math.isfinite(cell):
            raise ValueError()
        return cell
    if not isinstance(cell,str):
        raise ValueError()
    if mode=="RAW":
        return cell
    if cell.startswith("="):
        raise ValueError("formula evaluation is unavailable")
    if cell.startswith("'"):
        return cell[1:]
    if cell.upper() in ("TRUE","FALSE"):
        return cell.upper()=="TRUE"
    if re.fullmatch(r"[-+]?\d{1,15}(?:\.\d{1,12})?",cell):
        return float(cell) if "." in cell else int(cell)
    return cell


def write(book,ref,body,mode,append=False,include=False):
    values=body["values"]
    dim=body.get("majorDimension","ROWS")
    if (mode not in ("USER_ENTERED","RAW") or dim not in ("ROWS","COLUMNS")
            or not isinstance(values,list) or not values or not all(isinstance(r,list) for r in values)):
        raise ValueError()
    if len(values)*max(map(len,values))>25000:
        raise ValueError()
    rows=columnar(values) if dim=="COLUMNS" else values
    h,w=len(rows),max(map(len,rows))
    if not w:
        raise ValueError()
    sheet,x,y,x2,y2=select(book,ref)
    data,grid=sheet["values"],sheet["properties"]["gridProperties"]
    table=""
    if append:
        first=y
        while y<min(len(data),y2) and any(v not in (None,"") for v in data[y][x:x2]):
            y+=1
        if y>first:
            used=max((i+1 for row in data[first:y] for i,v in enumerate(row[x:x2]) if v not in ("",None)),default=1)
            table=address(sheet,x,first,used,y-first)
    elif ":" in ref.rsplit("!",1)[-1] and (x+w>x2 or y+h>y2):
        raise ValueError()
    if x+w>grid["columnCount"] or y+h>grid["rowCount"] or (x+w)*h>25000:
        raise ValueError()
    while len(data)<y+h:
        data.append([])
    count=0
    for i,row in enumerate(rows):
        dest=data[y+i]
        for j,raw in enumerate(row):
            if raw is None:
                continue
            if x+j>=len(dest):
                dest.extend([None]*(x+j+1-len(dest)))
            dest[x+j]=parse(raw,mode)
            count+=1
    updated=address(sheet,x,y,w,h)
    result=dict(spreadsheetId=book["spreadsheetId"],updatedRange=updated,updatedRows=h,updatedColumns=w,updatedCells=count)
    if include:
        result["updatedData"]=read(book,updated)
    if append:
        return dict(spreadsheetId=book["spreadsheetId"],tableRange=table,updates=result)
    return result


def add_sheet(book,props):
    sheets=book["sheets"]
    used=[s["properties"] for s in sheets]
    sid=props.get("sheetId",max((p["sheetId"] for p in used),default=-1)+1)
    title=props.get("title","Sheet"+str(len(sheets)+1))
    if (not isinstance(title,str) or not title or type(sid) is not int or sid<0 or len(sheets)>=20
            or any(p["title"].casefold()==title.casefold() or p["sheetId"]==sid for p in used)):
        raise ValueError()
    grid=props.get("gridProperties",{})
    height,width=grid.get("rowCount",1000),grid.get("columnCount",26)
    if type(height) is not int or type(width) is not int or not 1<=height<=10000 or not 1<=width<=1000:
        raise ValueError()
    sheet=dict(sheetId=sid,title=title,index=len(sheets),sheetType="GRID",gridProperties=dict(rowCount=height,columnCount=width))
    sheets.append(dict(properties=sheet,values=[]))
    return sheet


def metadata(book,include=False):
    items=[]
    for sheet in book["sheets"]:
        out=dict(properties=copy.deepcopy(sheet["properties"]))
        if include:
            def cell(value):
                if value is None:
                    return {}
                kind="boolValue" if type(value) is bool else "numberValue" if type(value) in (int,float) else "stringValue"
                return dict(userEnteredValue={kind:value},effectiveValue={kind:value},formattedValue=str(value))
            out["data"]=[dict(rowData=[dict(values=[cell(v) for v in row]) for row in sheet["values"]])]
        items.append(out)
    return dict(spreadsheetId=book["spreadsheetId"],properties=book["properties"],sheets=items)


def execute(book,op,p,query,body):
    def arg(k,default=None):
        return query.get(k,[default])[0]
    if op=="metadata":
        return metadata(book,arg("includeGridData")=="true")
    if op=="batchUpdate":
        replies=[]
        if not isinstance(body.get("requests"),list) or not body["requests"]:
            raise ValueError()
        for req in body["requests"]:
            if not isinstance(req,dict) or len(req)!=1:
                raise ValueError()
            cmd,params=next(iter(req.items()))
            reply={}
            if cmd=="addSheet":
                props=add_sheet(book,params.get("properties",{}))
                reply={"addSheet":{"properties":copy.deepcopy(props)}}
            elif cmd=="deleteSheet":
                matches=[s for s in book["sheets"] if s["properties"]["sheetId"]==params["sheetId"]]
                if not matches or len(book["sheets"])<=1:
                    raise ValueError()
                book["sheets"].remove(matches[0])
                for i,s in enumerate(book["sheets"]):
                    s["properties"]["index"]=i
            elif cmd in ("updateSheetProperties","updateSpreadsheetProperties") and params["fields"]=="title":
                props=params["properties"]
                if not isinstance(props["title"],str) or not props["title"]:
                    raise ValueError()
                if cmd=="updateSheetProperties":
                    if any(s["properties"]["title"]==props["title"] and s["properties"]["sheetId"]!=props["sheetId"] for s in book["sheets"]):
                        raise ValueError()
                    dest=next(s["properties"] for s in book["sheets"] if s["properties"]["sheetId"]==props["sheetId"])
                else:
                    dest=book["properties"]
                dest["title"]=props["title"]
            else:
                raise ValueError()
            replies.append(reply)
        return dict(spreadsheetId=book["spreadsheetId"],replies=replies)
    if op in ("read","batchGet"):
        refs=[p["range"]] if op=="read" else query["ranges"]
        if len(refs)>50:
            raise ValueError()
        data=[read(book,ref,arg("majorDimension","ROWS"),arg("valueRenderOption","FORMATTED_VALUE")) for ref in refs]
        return data[0] if op=="read" else dict(spreadsheetId=book["spreadsheetId"],valueRanges=data)
    if op=="postRange":
        ref,_,op=p["range"].rpartition(":")
        if op not in ("append","clear"):
            raise ValueError()
    if op in ("append","write"):
        if op=="append" and arg("insertDataOption","OVERWRITE")!="OVERWRITE":
            raise ValueError()
        return write(book,ref if op=="append" else p["range"],body,arg("valueInputOption"),op=="append",arg("includeValuesInResponse")=="true")
    if op=="batchWrite":
        if not isinstance(body.get("data"),list) or not 1<=len(body["data"])<=50:
            raise ValueError()
        responses=[write(book,v["range"],v,body["valueInputOption"],include=body.get("includeValuesInResponse")) for v in body["data"]]
        return dict(spreadsheetId=book["spreadsheetId"],responses=responses,
                    totalUpdatedCells=sum(v["updatedCells"] for v in responses),
                    totalUpdatedRows=sum(v["updatedRows"] for v in responses),
                    totalUpdatedColumns=sum(v["updatedColumns"] for v in responses),
                    totalUpdatedSheets=len({v["updatedRange"].rsplit("!",1)[0] for v in responses}))
    if op in ("clear","batchClear"):
        refs=[ref] if op=="clear" else body["ranges"]
        if not isinstance(refs,list) or not 1<=len(refs)<=50:
            raise ValueError()
        cleared=[]
        for ref in refs:
            s,x,y,x2,y2=select(book,ref)
            for r in s["values"][y:y2]:
                for j in range(x,min(x2,len(r))):
                    r[j]=None
            cleared.append(address(s,x,y,x2-x,y2-y))
        result={"clearedRange":cleared[0]} if op=="clear" else {"clearedRanges":cleared}
        return dict(result,spreadsheetId=book["spreadsheetId"])
    raise ValueError()


def respond(service, route, request):
    books=service.state["spreadsheets"]
    p,op=request["path_params"],route["operation"]
    body=request["body"] if request["body"] is not None else {}
    if not isinstance(body,dict):
        return error(400,"Expected a JSON object")
    try:
        if op=="create":
            serial=service.counters.get("spreadsheets",0)+1
            while any(b.get("spreadsheetId")=="sheet-%08d"%serial for b in books):
                serial+=1
            title=body.get("properties",{}).get("title","Untitled spreadsheet")
            if not isinstance(title,str):
                raise ValueError()
            book=dict(spreadsheetId="sheet-%08d"%serial,properties={"title":title},sheets=[])
            for spec in body.get("sheets") or [{}]:
                if set(spec)-{"properties"}:
                    raise ValueError()
                add_sheet(book,spec.get("properties",{}))
            answer=metadata(book)
            books.append(book)
            service.counters["spreadsheets"]=serial
            return 200,answer,{}
        identifier=p["spreadsheetId"]
        if op=="batchUpdate":
            if not identifier.endswith(":batchUpdate"):
                return error(404,"Unknown operation")
            identifier=identifier[:-len(":batchUpdate")]
        current=next((b for b in books if b.get("spreadsheetId")==identifier),None)
        if current is None:
            return error(404,"Spreadsheet not found")
        book=copy.deepcopy(current)
        result=execute(book,op,p,request["query"],body)
        if len(json.dumps(book))>440000 or len(json.dumps(result))>500000:
            return error(400,"Grid or response too large")
        if route["action"]=="update":
            books[books.index(current)]=book
        return 200,result,{}
    except (KeyError,ValueError,TypeError,IndexError,AttributeError,OverflowError,StopIteration):
        return error(400,"Invalid or unsupported Sheets request")
