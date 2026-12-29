# jq -se -f assets/runtime/check-steps.jq < receipt.json
# The caller checks the actual files and domain verdict before supplying this receipt.
def text: type == "string" and test("\\S") and (test("^(TODO|TBD|N/A|done|ok|pass|skip|완료|생략)$"; "i") | not);
def require($test; $msg): if $test then . else error($msg) end;
["target", "identity", "commands", "matrix", "reviewer", "verdict", "recheck", "report"] as $keys |
require(length == 1; "expected one receipt") | .[0] |
require(.skill == "hyper-review" and (.target | text) and (.mode | text); "skill, target or mode") |
require((.steps | type) == "array" and (.steps | length) == ($keys | length); "expected steps: \($keys)") |
reduce range(0; $keys | length) as $i (.;
  .steps[$i] as $row |
  require($row.key == $keys[$i] and ($row.evidence | text); "check \($keys[$i]) at index \($i)")
) |
require((.steps | map(.evidence) | unique | length) == ($keys | length); "repeated evidence") |
require((.outputs | type) == "array" and (.outputs | length) > 0 and all(.outputs[];
  (.path | text) and (.check | text)); "missing output or check") |
require(([.outputs[].path] | unique | length) == (.outputs | length); "duplicate output") |
{skill, target, checked: $keys, outputs: [.outputs[].path]}
