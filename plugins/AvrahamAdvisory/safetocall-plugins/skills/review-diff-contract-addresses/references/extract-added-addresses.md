# Listing the addresses a branch adds

Each command prints one line per match, `file:line:address`, for:

- every added line of `git diff` between the merge base and the working tree (committed, staged and unstaged
  edits), and
- every line of untracked files that are not ignored (new files not yet added to git).

The match rule is the same in all three: `0x` followed by exactly 40 hex characters, with no hex character
directly before or after it. A 32-byte hash, a selector or a bytecode string is therefore not read as an address.
The line number is the line in the new version of the file.

Set the base branch before running (examples use `origin/main`). The commands are read-only: they run
`git merge-base`, `git diff` and `git ls-files` and read files; they change nothing.

## Bash (Linux, macOS, Git Bash on Windows; uses Perl)

```bash
BASE=$(git merge-base HEAD origin/main)
git diff -U0 --no-color --no-ext-diff --src-prefix=a/ --dst-prefix=b/ "$BASE" | perl -ne '
  if (/^\+\+\+ (?:b\/)?(.*)$/) { $f = $1; next }
  if (/^@@ -\S+ \+(\d+)/)     { $n = $1; next }
  if (/^\+/) { print "$f:$n:$1\n" while /(?<![0-9a-fA-F])(0x[0-9a-fA-F]{40})(?![0-9a-fA-F])/g; $n++ }'
git ls-files --others --exclude-standard -z | perl -0ne '
  chomp; my $f = $_; local $/ = "\n"; open(my $h, "<", $f) or next;
  while (<$h>) { print "$f:$.:$1\n" while /(?<![0-9a-fA-F])(0x[0-9a-fA-F]{40})(?![0-9a-fA-F])/g }
  close $h'
```

## PowerShell (Windows PowerShell 5.1 and PowerShell 7)

```powershell
$base = git merge-base HEAD origin/main
$rx = '(?<![0-9a-fA-F])0x[0-9a-fA-F]{40}(?![0-9a-fA-F])'
$file = $null; $n = 0
git diff -U0 --no-color --no-ext-diff --src-prefix=a/ --dst-prefix=b/ $base | ForEach-Object {
  if ($_ -match '^\+\+\+ (?:b/)?(.*)$') { $file = $Matches[1]; return }
  if ($_ -match '^@@ -\S+ \+(\d+)') { $n = [int]$Matches[1]; return }
  if ($_.StartsWith('+')) {
    foreach ($m in [regex]::Matches($_, $rx)) { '{0}:{1}:{2}' -f $file, $n, $m.Value }
    $n++
  }
}
git ls-files --others --exclude-standard | ForEach-Object {
  $f = $_; $i = 0
  Get-Content -LiteralPath $f | ForEach-Object {
    $i++
    foreach ($m in [regex]::Matches($_, $rx)) { '{0}:{1}:{2}' -f $f, $i, $m.Value }
  }
}
```

## Python 3.8+ (standard library)

```bash
python3 - origin/main <<'EOF'
import re, subprocess, sys
run = lambda *a: subprocess.run(a, capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", check=True).stdout
rx = re.compile(r"(?<![0-9a-fA-F])0x[0-9a-fA-F]{40}(?![0-9a-fA-F])")
base = run("git", "merge-base", "HEAD", sys.argv[1]).strip()
f, n = None, 0
for line in run("git", "diff", "-U0", "--no-color", "--no-ext-diff",
                "--src-prefix=a/", "--dst-prefix=b/", base).splitlines():
    if line.startswith("+++ "):
        f = line[6:] if line.startswith("+++ b/") else line[4:]
    elif line.startswith("@@ "):
        n = int(re.match(r"@@ -\S+ \+(\d+)", line).group(1))
    elif line.startswith("+"):
        for m in rx.finditer(line):
            print(f"{f}:{n}:{m.group(0)}")
        n += 1
for f in run("git", "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
    if not f:
        continue
    with open(f, encoding="utf-8", errors="replace") as h:
        for i, line in enumerate(h, 1):
            for m in rx.finditer(line):
                print(f"{f}:{i}:{m.group(0)}")
EOF
```

On Windows use `python` (or `py`) instead of `python3`. From PowerShell, pipe the same code to Python instead of
using a heredoc: `@' ...code... '@ | python - origin/main` (the closing `'@` at the start of its line).

## Notes

- Committed changes alone (ignore local edits and untracked files): use `git diff ... "$BASE" HEAD` and skip the
  `ls-files` part.
- The diff has no context lines (`-U0`). To work out the chain of an address, open the file around the printed
  line: the parent key, the section or a chain id a few lines up is not in the diff.
- Paths with unusual characters are printed the way git quotes them (`core.quotePath`).
- If an address also appears on a removed (`-`) line of the same diff, it was moved or reformatted, not added.
  To see it: `git diff -U0 --no-color "$BASE" | grep '^-' | grep -i <address>`.
