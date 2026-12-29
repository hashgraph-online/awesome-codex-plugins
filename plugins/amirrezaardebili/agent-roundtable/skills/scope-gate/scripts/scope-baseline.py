#!/usr/bin/env python3
"""Private, read-only Git dirty-worktree comparison; never stages or restores."""
import argparse, hashlib, json, os, pathlib, stat, subprocess, sys
MAX_FILE=128*1024*1024
MAX_BASELINE=8*1024*1024
MAX_TOTAL=512*1024*1024
LIMITS="Git-visible tracked and nonignored untracked net changes only; Git filters/config can hide differences; ignored files, external state, transient changes, concurrent attribution and actual behavior are not verified."
def fail():
    raise ValueError("unverified")
def git(root,*args):
    env={**{k:v for k,v in os.environ.items() if not k.startswith("GIT_")},"GIT_OPTIONAL_LOCKS":"0","GIT_LITERAL_PATHSPECS":"1"}
    p=subprocess.run(["git","--no-optional-locks","-c","core.fsmonitor=false","-C",str(root),*args],env=env,capture_output=True,timeout=30)
    if p.returncode: fail()
    return p.stdout
def valid_path(path):
    if not isinstance(path,str) or not path or path.startswith("/") or any(x in ("",".","..") for x in path.split("/")) or "\x00" in path: fail()
    return path
def physical(root):
    p=pathlib.Path(root).resolve(strict=True)
    if p==pathlib.Path.home().resolve() or p in pathlib.Path.home().resolve().parents: fail()
    if not p.is_dir() or pathlib.Path(os.fsdecode(git(p,"rev-parse","--show-toplevel")).strip()).resolve()!=p: fail()
    return p
def identity(root):
    # HEAD symbolic and object identity, plus physical per-worktree git directory.
    gd=pathlib.Path(os.fsdecode(git(root,"rev-parse","--absolute-git-dir")).strip()).resolve()
    env={**{k:v for k,v in os.environ.items() if not k.startswith("GIT_")},"GIT_OPTIONAL_LOCKS":"0"}
    symbolic=subprocess.run(["git","--no-optional-locks","-C",str(root),"symbolic-ref","-q","HEAD"],env=env,capture_output=True,timeout=30)
    rev=subprocess.run(["git","--no-optional-locks","-C",str(root),"rev-parse","--verify","HEAD"],env=env,capture_output=True,timeout=30)
    if symbolic.returncode not in (0,1) or (rev.returncode and symbolic.returncode): fail()
    return {"root":str(root),"gitdir":str(gd),"head":rev.stdout.decode().strip() if rev.returncode==0 else "UNBORN","branch":symbolic.stdout.decode().strip() if symbolic.returncode==0 else "DETACHED"}
def status(root):
    entries={}
    for record in git(root,"status","--porcelain=v1","-z","--untracked-files=all","--no-renames","--ignore-submodules=none").split(b"\0"):
        if not record: continue
        if len(record)<4 or record[2:3]!=b" ": fail()
        path=valid_path(os.fsdecode(record[3:])); flag=record[:2].decode("ascii")
        if path in entries or "R" in flag or "C" in flag or "U" in flag or flag in ("AA","DD"): fail()
        entries[path]=flag
    return entries
def safe_file(root,path, remaining):
    p=root
    for part in path.split("/")[:-1]:
        p=p/part
        try: s=p.lstat()
        except FileNotFoundError: return {"type":"absent"},0
        if not stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode): fail()
    p=p/path.split("/")[-1]
    try: before=p.lstat()
    except FileNotFoundError: return {"type":"absent"},0
    mode=stat.S_IMODE(before.st_mode)
    if stat.S_ISLNK(before.st_mode):
        data=os.fsencode(os.readlink(p)); return {"type":"symlink","mode":mode,"sha256":hashlib.sha256(data).hexdigest()},0
    if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size>min(MAX_FILE,remaining): fail()
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|getattr(os,"O_NONBLOCK",0))
    hashed=hashlib.sha256(); total=0
    with os.fdopen(fd,"rb") as stream:
        first=os.fstat(stream.fileno())
        if not stat.S_ISREG(first.st_mode) or first.st_nlink!=1 or (first.st_dev,first.st_ino)!=(before.st_dev,before.st_ino): fail()
        while True:
            b=stream.read(1024*1024)
            if not b: break
            total+=len(b)
            if total>min(MAX_FILE,remaining): fail()
            hashed.update(b)
        last=os.fstat(stream.fileno())
    end=p.lstat()
    if any((x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_mode,x.st_nlink)!=(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns,before.st_mode,before.st_nlink) for x in (first,last,end)): fail()
    return {"type":"file","mode":mode,"sha256":hashed.hexdigest()},total
def capture(root):
    ident=identity(root)
    # If Git may suppress tracked paths via assume-unchanged/skip-worktree, fail closed.
    for record in git(root,"ls-files","-v","-z").split(b"\0"):
        if record and (record[:1]==b"S" or record[:1].islower()): fail()
    initial=status(root); result={}; remaining=MAX_TOTAL
    for p in sorted(initial):
        idx=git(root,"ls-files","--stage","-z","--",p)
        fingerprint,used=safe_file(root,p,remaining); remaining-=used
        result[p]={"status":initial[p],"index":hashlib.sha256(idx).hexdigest(),"worktree":fingerprint}
    if status(root)!=initial or identity(root)!=ident: fail()
    return {"format":1,"identity":ident,"dirty":result}
def baseline_path(raw,root):
    p=pathlib.Path(raw).absolute(); parent=p.parent.resolve(strict=True)
    info=parent.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)&0o077: fail()
    p=parent/p.name
    if p==root or root in p.parents or p.is_symlink(): fail()
    return p
def save(p,obj):
    data=(json.dumps(obj,ensure_ascii=True,sort_keys=True)+"\n").encode()
    if len(data)>MAX_BASELINE: fail()
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,"wb") as f: f.write(data)
    except BaseException:
        try: p.unlink()
        except OSError: pass
        raise
def load(p):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|getattr(os,"O_NONBLOCK",0))
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)&0o077 or s.st_size>MAX_BASELINE: fail()
        data=f.read(MAX_BASELINE+1)
    if len(data)>MAX_BASELINE: fail()
    x=json.loads(data)
    if not isinstance(x,dict) or set(x)!={"format","identity","dirty"} or x["format"]!=1 or not isinstance(x["dirty"],dict): fail()
    for p,v in x["dirty"].items():
        valid_path(p)
        if not isinstance(v,dict) or set(v)!={"status","index","worktree"}: fail()
    return x
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("command",choices=["snapshot","check"]); p.add_argument("--project",required=True); p.add_argument("--baseline",required=True); p.add_argument("--allow",action="append",default=[]); a=p.parse_args()
    try:
        if os.name!="posix" or not hasattr(os,"O_NOFOLLOW"): fail()
        root=physical(a.project); path=baseline_path(a.baseline,root)
        if a.command=="snapshot":
            if a.allow: fail()
            state=capture(root); save(path,state); print(json.dumps({"status":"RECORDED","dirty_count":len(state["dirty"]),"limitations":LIMITS})); return 0
        if not a.allow: fail()
        allowed={valid_path(x) for x in a.allow}; old=load(path); new=capture(root)
        if old["identity"]!=new["identity"]: fail()
        before,after=old["dirty"],new["dirty"]; changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
        outside=sorted(set(changed)-allowed); preserved=sum(1 for k in before if before[k]==after.get(k))
        print(json.dumps({"status":"HOLD" if outside else "PASS_SCOPE_ONLY","changed":changed,"outside_scope":outside,"preserved_dirty":preserved,"limitations":LIMITS},ensure_ascii=True)); return 10 if outside else 0
    except (OSError,ValueError,UnicodeError,subprocess.SubprocessError,KeyError,TypeError,RecursionError):
        print(json.dumps({"status":"INCOMPLETE","reason":"Missing, mismatched, unsafe or unavailable baseline/worktree evidence; do not infer PASS.","limitations":LIMITS})); return 2
if __name__=="__main__": sys.exit(main())
