"""Lines no test guards: the mistakes made in each language, and what a run says about the tests."""

import codecs
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

import pytest

from forge_test_helpers import SCRIPT, installing, run_raw
from runtime_support import load_runtime
from test_mutation_gate import symlinks_work
from test_undo import disk, git, write
from test_verification_symlinks import symlink

CART = """FREE_FROM = 50


def total(prices, member=False):
    subtotal = sum(prices)
    if member and subtotal > FREE_FROM:
        subtotal = subtotal * 90 / 100
    return subtotal


def add(items, price):
    if price < 0:
        raise ValueError("negative")
    items.append(price)
    return len(items)
"""
TESTS = """import unittest
from cart import add, total


class CartTest(unittest.TestCase):
    def test_cart(self):
        self.assertEqual(total([10, 20]), 30)
        self.assertEqual(total([100], member=True), 90)
        self.assertEqual(add([], 3), 1)
"""
UNITTEST = (sys.executable, "-m", "unittest")


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "shop").resolve()
    write(root, {"cart.py": CART, "test_cart.py": TESTS})
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    return root


def gaps(root, *options, command=UNITTEST, exit_code=0):
    result = run_raw("test-gaps", "--target-dir", str(root), *options, "--", *command)
    assert result.returncode == exit_code, result.stdout + result.stderr
    return json.loads(result.stdout)


def tried(forge, suffix, text, line=None):
    """What each mistake makes of the line, in the order they are tried."""
    number = line or 1
    found = forge.line_mutants.mistakes(text, suffix, {number}).get(number, [])
    return [(what, (text[:start] + new + text[end:]).split("\n")[number - 1].strip()) for what, (start, end, new) in found]


def broken(forge, suffix, text):
    """What each mistake makes of the first line that it changes, for each line of a file and in the order they are tried."""
    found, _ = forge.mutation_gaps._broken(f"a{suffix}", forge.mutation_gaps._source(text.encode()), set(range(1, text.count("\n") + 2)))
    return {line: [(what, (text[:start] + new + text[end:]).split("\n")[line - 1].strip()) for what, (start, end, new) in made] for line, made in found.items()}


GONE, TURNED = "this line is gone", "the condition is turned around"


@pytest.mark.parametrize("suffix,line,mistake", [
    (".ts", "this.items.push(item);", (GONE, ";")),
    (".tsx", "await store.save({ id, name });", (GONE, ";")),
    (".js", "this.saved = false;", (GONE, ";")),
    (".js", "throw new Error('no (stock');", (GONE, ";")),
    (".go", "c.items = append(c.items, price)", (GONE, ";")),
    (".go", "defer file.Close()", (GONE, ";")),
    (".rb", "raise ArgumentError, \"negative\" if price < 0", (GONE, "nil")),
    (".rb", "@saved = true", (GONE, "nil")),
    (".swift", "items.append(price)", (GONE, "_ = 0")),
    (".java", "this.items.add(price);", (GONE, ";")),
    (".php", "$this->items[] = $price;", (GONE, ";")),
    (".ts", "if (total > 50 && member) {", (TURNED, "if (!(total > 50 && member)) {")),
    (".ts", "} else if (isEmpty(list)) return 0;", (TURNED, "} else if (!(isEmpty(list))) return 0;")),
    (".go", "if err := save(a, b); err != nil {", (TURNED, "if err := save(a, b); !(err != nil) {")),
    (".rs", "x if x < 10 => small(),", (TURNED, "x if !(x < 10) => small(),")),
    (".swift", "guard count == 1, let first = items.first else { return }", (TURNED, "guard !(count == 1), let first = items.first else { return }")),
    (".swift", "guard fits(a, b), c else { return }", (TURNED, "guard !(fits(a, b)), c else { return }")),
    (".go", "for i := range items { if ready { run() } }", (TURNED, "for i := range items { if !(ready) { run() } }")),
    (".rb", "return 0 if prices.empty?", (TURNED, "return 0 if !(prices.empty?)")),
    (".rb", "while left > 0 do", (TURNED, "while !(left > 0) do")),
    (".ts", "return total;", ("it returns null", "return null;")),
    (".js", "export const all = () => db.get('items').value();", ("it returns null", "export const all = () => null;")),
    (".js", "export default async (id) => load(id)", ("it returns null", "export default async (id) => null")),
    (".js", "const add = (a) => (b) => a + b;", ("it returns null", "const add = (a) => null;")),
    (".js", "  total: (items) => items.length,", ("it returns null", "total: (items) => null,")),
    (".js", "module.exports = id => ({ id, name: 'a;b' });", ("it returns null", "module.exports = id => null;")),
    (".ts", "const add: (a: Item) => string = (a) => save(a);", ("it returns null", "const add: (a: Item) => string = (a) => null;")),
    (".ts", "}: Props): Total => count(items);", ("it returns null", "}: Props): Total => null;")),
    (".ts", "const same = a === b;", ("“===” is “!==”", "const same = a !== b;")),
    (".kt", "val old = age >= 18", ("“>=” is “>”", "val old = age > 18")),
    (".kt", "val old = age >= 18", ("“18” is “19”", "val old = age >= 19")),
    (".ts", "const price = net + tax;", ("“+” is “-”", "const price = net - tax;")),
    (".cs", "var open = true;", ("“true” is “false”", "var open = false;")),
])
def test_mistakes_in_other_languages(forge, suffix, line, mistake):
    assert mistake in tried(forge, suffix, line)


@pytest.mark.parametrize("suffix,text,line", [
    (".ts", "// total(1 > 2);", 1), (".ts", "/*\nsave(item);\n*/", 2), (".rb", "# save(item)", 1), (".php", "# save($item);", 1),
    (".ts", "console.log(total);", 1), (".go", 'fmt.Println("done")', 1), (".rs", 'println!("{}", total);', 1), (".rb", "puts total", 1),
    (".ts", "import * as path from 'node:path';", 1), (".rb", "class Cart < Base", 1), (".ts", "const label = 'a > b && c';", 1),
    (".ts", "const text = `\n  save(item);\n`;", 2), (".ts", "const link = /a > b && c/;", 1), (".ts", "function save(item) {", 1), (".ts", "x".join(["save(", ");"]) * 80, 1),
    (".ts", "while (left(\n  a)) {", 1), (".ts", "const all = [\n  'load(1)'\n];", 2), (".ts", "items\n  .map(save);", 2), (".go", "\treturn nil", 1), (".swift", "guard let first = items.first else {", 1),
    (".ts", "import {\n  add,\n  clear,\n} from './cart';", 2), (".ts", "export {\n  add,\n};", 2), (".ts", "function add(\n  id,\n  count\n) {", 2), (".ts", "const {\n  id,\n} = item;", 2), (".ts", "enum Kind {\n  Paid,\n}", 2),
    (".go", "//go:build linux && !cgo\n\npackage db", 1), (".go", "//go:embed pages/*.html", 1),
    (".ts", "const all = load(\n  1,\n  null,\n);", 3), (".ts", "const all = load(\n  first\n);", 1), (".js", "console.log(\n  total,\n);", 1), (".go", "all := load(\n\tfirst,\n)", 2),
    (".ts", "const add = (a) =>\n  save(a);", 1), (".ts", "let done: (item: Item) => void;", 1), (".ts", "  private done: (item: Item) => Promise<void>;", 1), (".ts", "function run(\n  done: (item: Item) => void,\n) {", 2),
    (".tsx", "<i\n  onClick={() =>\n    save(1)\n  }\n/>", 3), (".tsx", "<p>{' '}</p>", 1), (".tsx", "<i {...all} />", 1), (".tsx", "<i>\n  {...all}\n</i>", 2), (".tsx", "const all = [\n  { id }\n];", 2),
    (".tsx", "class Page extends Component<Props> {", 1), (".tsx", "function all(): Promise<void> { return }", 1), (".ts", "const all = one<Item> {total}", 1),
    (".ts", "const add = (a) => {", 1), (".js", "const none = () => null;", 1), (".php", "$all = ['a' => load($b)];", 1), (".rs", "Some(a) => load(b),", 1)])
def test_lines_with_nothing_to_break(forge, suffix, text, line):
    assert tried(forge, suffix, text, line) == []


@pytest.mark.parametrize("suffix,text,line,mistake,after", [
    (".ts", "res.status(401).send({\n  error: 'no',\n});\nnext();\n", 1, "this statement is gone", ";;\nnext();\n"),
    (".ts", "if (a) {\n  await db.items\n    .where({ id })\n    .delete();\n}\n", 2, "this statement is gone", "if (a) {\n  ;;\n}\n"),
    (".js", "this.total = sum(\n  items\n)\nsave()\n", 1, "this statement is gone", ";\nsave()\n"),
    (".js", "throw new Error(\n  `no ${id}`,\n);\n", 1, "this statement is gone", ";;\n"),
    (".go", "\tctx.JSON(401, gin.H{\n\t\t\"error\": \"no\",\n\t})\n\treturn\n", 1, "this statement is gone", "\t;\n\treturn\n"),
    (".rb", "client.charge(\n  total,\n  card\n)\nsave\n", 1, "this statement is gone", "nil\nsave\n"),
    (".ts", "router.get(\n  '/:id',\n  ensureAuthenticated,\n  validate(rules),\n  (req, res) => {}\n);\n", 3, "this line is gone", "router.get(\n  '/:id',\n  \n  validate(rules),\n  (req, res) => {}\n);\n"),
    (".ts", "router.get(\n  '/:id',\n  ensureAuthenticated,\n  validate(rules),\n  (req, res) => {}\n);\n", 4, "this line is gone", "router.get(\n  '/:id',\n  ensureAuthenticated,\n  \n  (req, res) => {}\n);\n"),
    (".ts", "return {\n  id,\n  total: 1,\n};\n", 2, "this line is gone", "return {\n  \n  total: 1,\n};\n"),
    (".js", "const steps = [\n  first,\n  second\n];\n", 3, "this line is gone", "const steps = [\n  first,\n  \n];\n"),
    (".tsx", "<button onClick={() => pick('a')}>Go</button>\n", 1, "without “onClick”", "<button >Go</button>\n"),
    (".jsx", "<Form\n  onSubmit={async (all) => {\n    save({ all });\n  }}\n  full\n>\n", 2, "without “onSubmit”", "<Form\n  \n  full\n>\n"),
    (".tsx", "<td>{money(total)}</td>\n", 1, "this value is not shown", "<td>{null}</td>\n"),
    (".tsx", "<p>\n  Due\n  {first} {last}\n</p>\n", 3, "this value is not shown", "<p>\n  Due\n  {null} {last}\n</p>\n"),
    (".tsx", "<ul>\n  {all.map((one) => (\n    <li>{one}</li>\n  ))}\n</ul>\n", 2, "this value is not shown", "<ul>\n  {null}\n</ul>\n")])
def test_statements_over_several_lines_and_parts_of_a_list_can_go(forge, suffix, text, line, mistake, after):
    (what, (start, end, new)), *_ = forge.line_mutants.mistakes(text, suffix, {line})[line]
    assert (what, text[:start] + new + text[end:]) == (mistake, after)


@pytest.mark.parametrize("text,line,after", [
    ("const add = (a) =>\n  save(a);\nrun();\n", 2, "const add = (a) =>\n  null;\nrun();\n"),
    ("const unread = (id) =>\n  flow(\n    first, // (one\n    second,\n  )(all(id));\nrun();\n", 2, "const unread = (id) =>\n  null;\nrun();\n"),
    ("const unread = (id) =>\n  db.get(id)\n\n    .filter(open)\n    .value()\n\nconst b = 1\n", 2, "const unread = (id) =>\n  null\n\nconst b = 1\n"),
    ("const paid = (one) =>\n  one.paid &&\n  // and\n  one.sent;\n", 2, "const paid = (one) =>\n  null;\n"),
    ("items.map((one) =>\n  one.id\n);\n", 2, "items.map((one) =>\n  null\n);\n"),
    ("const add = (a) => pipe(\n  a,\n  b\n);\nrun();\n", 1, "const add = (a) => null;\nrun();\n")])
def test_what_an_arrow_function_returns_can_span_lines(forge, text, line, after):
    what, (start, end, new) = next(one for one in forge.line_mutants.mistakes(text, ".js", {line})[line] if one[0] == "it returns null")
    assert text[:start] + new + text[end:] == after


COSTLY = [
    (".ts", "router.get('/', ensureAuthenticated, (req, res) => {", "ensureAuthenticated", "router.get('/', (req, res) => {"),
    (".js", "router.post('/login', passport.authenticate('local'), (req, res) => {});", "passport.authenticate", "router.post('/login', (req, res) => {});"),
    (".ts", "const password = bcrypt.hashSync(user.password!, 10);", "bcrypt.hashSync", "const password = user.password!;"),
    (".ts", "if (!(await bcrypt.compare(given, user.password))) return null;", "bcrypt.compare", "if (!(await given)) return null;"),
    (".ts", "const note = await db.note.findFirst({ where: { id, ownerId: user.id }, take: 1 });", "ownerId: user.id", "const note = await db.note.findFirst({ where: { id }, take: 1 });"),
    (".ts", "const notes = await db.note.findMany({ where: { ownerId: user.id }, take: 9 });", "where", "const notes = await db.note.findMany({  take: 9 });"),
    (".js", "const mine = notes.filter((one) => one.userId === me).map(show);", ".filter", "const mine = notes.map(show);"),
    (".ts", "const { data } = await db.from('notes').select().eq('user_id', id);", ".eq", "const { data } = await db.from('notes').select();"),
    (".ts", "if (note && note.ownerId === user.id) {", "note.ownerId === user.id", "if (note) {"),
    (".ts", "if (!user || user.role !== 'admin') return deny();", "user.role !== 'admin'", "if (!user) return deny();"),
    (".tsx", "  return <p>{user.isAdmin && <Remove id={id} />} text && more</p>;", "user.isAdmin", "return <p>{<Remove id={id} />} text && more</p>;"),
    (".go", "\tif app != nil && app.UserID == auth.GetUserID(ctx) {", "app.UserID == auth.GetUserID(ctx)", "if app != nil {"),
    (".go", 'db.Where("user_id = ?", id).Find(&all)', ".Where", "db.Find(&all)"),
    (".go", 'g.POST("/user", auth.RequireAdmin(), api.Create)', "auth.RequireAdmin", 'g.POST("/user", api.Create)'),
    (".go", "hashed := hash(given)", "hash", "hashed := given"),
    (".py", "@login_required\ndef edit(): pass", "@login_required", ""),
    (".py", "@method_decorator(login_required, name='dispatch')\nclass Edit: pass", "@method_decorator", ""),
    (".py", "class Orders(Titled, LoginRequiredMixin, View): pass", "LoginRequiredMixin", "class Orders(Titled, View): pass"),
    (".py", "class Orders(LoginRequiredMixin): pass", "LoginRequiredMixin", "class Orders(): pass"),
    (".py", "order = get_object_or_404(Order, pk=pk, user=request.user)", "user=request.user", "order = get_object_or_404(Order, pk=pk)"),
    (".py", "rows = Order.objects.filter(user=request.user)", ".filter", "rows = Order.objects.filter()"),
    (".py", "seen = product.is_public or request.user.is_staff", "product.is_public", "seen = request.user.is_staff"),
    (".py", "user.password = make_password(given)", "make_password", "user.password = given"),
    (".py", "total = round(total * rate, 2)", "round", "total = total * rate"),
    (".rb", "  before_action :authenticate_user!, only: [:edit]", "before_action", ""),
    (".rb", "@note = Note.find_by(id: id, user: current_user)", "user: current_user", "@note = Note.find_by(id: id)"),
    (".rb", "@notes = Note.where(user: current_user)", ".where", "@notes = Note.all"),
    (".rb", "go if user && user.role == :admin", "user.role == :admin", "go if user"),
    (".java", '@PreAuthorize("isAuthenticated()")', "@PreAuthorize", ""),
    (".java", "user.setPassword(encoder.encode(given));", "encoder.encode", "user.setPassword(given);"),
    (".kt", "if (note.ownerId != me && !user.isAdmin) throw Denied()", "note.ownerId != me", "if (!user.isAdmin) throw Denied()"),
    (".cs", '[Authorize(Roles = "Admin")]', "Authorize", ""),
    (".cs", "app.MapGet(path, Get).RequireAuthorization();", ".RequireAuthorization", "app.MapGet(path, Get);"),
    (".php", "#[IsGranted('ROLE_ADMIN')]", "IsGranted", ""),
    (".php", "$user = User::where('id', $id)->first();", ".where", "$user = User::query()->first();"),
    (".php", "Route::get('/x', [Home::class, 'show'])->middleware('auth');", ".middleware", "Route::get('/x', [Home::class, 'show']);"),
    (".rs", "let app = Router::new().route(path, get(home)).layer(signed_in());", ".layer", "let app = Router::new().route(path, get(home));"),
    (".rs", "    .any(|one| one.owner == user.id && one.open)", "one.owner == user.id", ".any(|one| one.open)"),
]


@pytest.mark.parametrize("suffix,line,name,after", COSTLY)
def test_the_mistake_that_costs_most_comes_first(forge, suffix, line, name, after):
    assert broken(forge, suffix, line)[1][0] == (f"without “{name}”", after)


@pytest.mark.parametrize("suffix,text,line,name,after", [
    (".ts", "router.get(\n  '/:id',\n  ensureAuthenticated,\n  validate(rules),\n  (req, res) => {}\n);\n", 3, "ensureAuthenticated", "router.get(\n  '/:id',\n  \n  validate(rules),\n  (req, res) => {}\n);\n"),
    (".js", f"router.get('/', signedIn, (req, res) => {{\n{'  add(1);' * 300}\n}});\n", 1, "signedIn", f"router.get('/', (req, res) => {{\n{'  add(1);' * 300}\n}});\n"),
    (".js", "if (\n  note &&\n  note.owner === me\n) {\n  go();\n}\n", 3, "note.owner === me", "if (\n  note\n) {\n  go();\n}\n"),
    (".js", "const open = note.public\n  || note.owner === me\ngo()\n", 1, "note.public", "const open = note.owner === me\ngo()\n"),
    (".py", "found = Order.objects.filter(\n    paid=True,\n    user=user,\n)\n", 3, "user=user", "found = Order.objects.filter(\n    paid=True,\n    \n)\n"),
    (".py", "found = (note.public\n         or note.owner == me)\n", 2, "note.owner == me", "found = (note.public)\n")])
def test_what_costs_most_can_span_lines(forge, suffix, text, line, name, after):
    what, (start, end, new) = forge.mutation_gaps._broken(f"a{suffix}", forge.mutation_gaps._source(text.encode()), {line})[0][line][0]
    assert (what, text[:start] + new + text[end:]) == (f"without “{name}”", after)


@pytest.mark.parametrize("suffix,line", [
    (".js", "const auth = require('./auth');"), (".js", "setAdmin(on);"), (".js", "const role = getRole(user);"), (".js", "function validateUser(user) {"), (".js", "// requireAdmin(user);"),
    (".js", "validate(order);"), (".js", "await validate(order);"), (".js", "const name = escape(text).trim();"), (".js", "const both = cart && total;"), (".js", "const text = 'user && admin';"),
    (".tsx", "  return <p>{open && <User id={id} />}</p>;"), (".go", "func (a *Auth) Validate(token string) error {"), (".go", "\tstate, err := check(client)"), (".java", "public boolean isValid(User user) {"),
    (".py", "result = super().form_valid(form)"), (".py", "@csrf_exempt\ndef hook(): pass"), (".py", "class NoteAdmin(admin.ModelAdmin): pass"), (".py", "page = requests.get(url, timeout=5)"), (".cs", "[HttpGet]")])
def test_names_that_only_look_costly(forge, suffix, line):
    assert forge.risky_mutants.mistakes(line, suffix, {1}) == {}


@pytest.mark.parametrize("suffix,text,after", [
    (".ts", "if (count > 10) return null;", "if (false) return null;"),
    (".js", "if (count > 10) {\n  return res.status(409).end();\n}", "if (false) {"),
    (".py", "if count > 10: raise ValueError", "if False: raise ValueError"),
    (".py", "for one in all:\n    if count > 10:\n        continue", "if False:"),
    (".rb", "raise Full if count > 10", "raise Full if false"),
    (".rb", "raise Full unless count < 10", "raise Full unless true"),
    (".swift", "guard count < 10 else { throw Full() }", "guard true else { throw Full() }"),
    (".go", "if count > 10 {\n\treturn full\n}", "if false {")])
def test_a_check_can_stop_nothing(forge, suffix, text, after):
    names, made = zip(*broken(forge, suffix, text)[2 if text.startswith("for") else 1])
    assert made[names.index("the condition is turned around") + 1] == after and names.count("the check never stops anything") == 1


@pytest.mark.parametrize("suffix,text", [(".ts", "if (count > 10) {\n  add(count);\n}"), (".go", "if err != nil {\n\treturn err\n}"), (".py", "if count > 10:\n    add(count)"),
                                         (".js", "if (count > 10) {\n  throw new Error('full');\n}"), (".py", "if count > 10:\n    raise ValueError")])  # The line below can go, which is the same.
def test_only_a_check_that_leaves_can_stop_something(forge, suffix, text):
    assert "the check never stops anything" not in [what for what, _ in broken(forge, suffix, text)[1]]


def test_nothing_is_tried_that_can_only_crash(forge):
    """A value of another type, or a call that is not there, would fail whatever the tests ask."""
    for suffix, line in [(".go", "\tif err := validateOrder(order); err != nil {"), (".go", "\terr := checkOwner(user)"), (".java", "    boolean fine = verifyToken(token);"),
                         (".py", "picked = np.where(prices > 10, prices, 0)"), (".py", "picked = torch.where(prices > 10)")]:
        assert forge.risky_mutants.mistakes(line, suffix, {1}) == {}, line
    [(_, edit)] = forge.risky_mutants.mistakes("    @orders.filter(&:paid).map(&:id)", ".rb", {1})[1]
    assert edit[2] == ".itself"
    choice = "return strict\n  ? (row) => row.id === wanted\n  : (row) => row.name;\n"
    [(start, end, new)] = [edit for what, edit in forge.line_mutants.mistakes(choice, ".js", {2})[2] if what == "it returns null"]
    assert choice[:start] + new + choice[end:] == "return strict\n  ? (row) => null\n  : (row) => row.name;\n"


@pytest.mark.parametrize("piece", ["_", "(", "a.", "a::", "@", " ", "\n", "a(", ".where(", "a && ", "@Auth(", "a = b(", "app.get('/', ", '"'])
def test_a_long_line_takes_no_long_time(forge, piece):
    """A picture that a file holds as text is one word for whoever looks for names."""
    text = f'export const LOGO = "{piece * 20_000}";\nexport const PLAIN = {piece * 20_000}\n'
    started = time.process_time()
    for suffix in (".js", ".py", ".rb", ".go"):
        forge.risky_mutants.mistakes(text, suffix, {1, 2})
    assert time.process_time() - started < 15  # It takes 2 seconds at most, and minutes where a pattern looks at the rest of the line again and again.


def test_lines_where_a_mistake_costs_most_are_tried_first(forge, tmp_path):
    write(tmp_path / "run/shop", {"shop.py": "".join(f"rate{number} = {number} * 2\n" for number in range(40)) + "mine = note.public or note.owner == me\n"})
    place = forge.mutation_workspace.Workspace(tmp_path / "run/shop", tmp_path / "run/shop")
    assert [line for _, line, _ in forge.mutation_gaps._mistakes(place, {"shop.py": set(range(1, 42))}, float("inf"))[0]][:2] == [41, 1]


VUE = """<template>
  <p v-if="total > 50 && member">{{ total * 90 / 100 }}</p>
  <Row @add="save(item)" :full="true" />
</template>
<script setup lang="ts">
const props = defineProps<{ limit: 10 }>();
type Kind = "a" | {
  limit: 10;
  on: true;
};
save(props.limit);
</script>
<style scoped>
.row > .cell { margin: 0 10px; }
</style>
"""
SVELTE = """<script>
  export let total = 5;
  save(total);
</script>
{#if total > 50 && member}<b>{total * 2}</b>{/if}
<script type="application/ld+json">
save(total);
</script>
"""
ASTRO = """---
import Page from "./Page.astro";
save(total);
---
<Page full={true}>{total > 50 && member}</Page>
"""
TYPES = """export type Result = { ok: true } | { ok: false; code: 404 };
interface Store<T = 1> {
  save(item: T): void;
  limit: 10;
}
declare module "shop" {
  export const open: true;
}
type Name<T> =
  | "a"
  | (T extends 1 ? true : false);
const type = 5, typed = type > 4;
"""
PAGE = """export const Page = ({ total }) => (
  <p className="a">
    Free above 50 / month - or true for all
    {total > 50 && <b>5 + 5 is 10</b>}
  </p>
);
"""


@pytest.mark.parametrize("suffix,text,lines", [
    (".vue", VUE, [11]), (".svelte", SVELTE, [2, 3]), (".astro", ASTRO, [3]), (".ts", TYPES, [12]), (".tsx", PAGE, [1, 4]),
    (".php", "<p>5 > 4 && save(1);</p>\n<?php\nsave($a);\n?>\n<p>true</p>\n", [3]), (".php", "<?php\n$head = '<?xml version=\"1.0\"?' . \">\\n\";\nsave($head);\nsave('a');\n", [3, 4]),
    (".php", "<?php @session_start();\n$head = '<?xml version=\"1.0\"?>';\nsave($head); // it's\nsave(1);\n?>\n<p>1 > 0</p>\n", [3, 4])])
def test_only_code_that_runs_is_broken(forge, suffix, text, lines):
    """A page's text, a style and a type can't fail a test: a mistake there would be a gap that nobody can close."""
    assert list(forge.line_mutants.mistakes(text, suffix, set(range(1, 20)))) == lines


def test_only_the_line_changes_and_the_grossest_mistake_comes_first(forge):
    text = 'const quote = "it\'s // not a comment";\r\nif (a > 1 && b) { /* a > 1 */ save(a); }\r\nconst after = 3;\r\n'
    made = forge.line_mutants.mistakes(text, ".ts", {2})[2]
    assert [what for what, _ in made] == ["the condition is turned around", "“>” is “>=”", "“&&” is “||”", "“1” is “2”"]
    for _, (start, end, new) in made:
        before, after = text.split("\r\n"), (text[:start] + new + text[end:]).split("\r\n")
        assert [index for index in range(4) if before[index] != after[index]] == [1] and "/* a > 1 */ save(a); }" in after[1]


def test_lines_no_test_guards(repo):
    report = gaps(repo, "--file", "cart.py")
    assert [(item["line"], item["when"]) for item in report["unnoticed"]] == [
        (1, "“50” is “51”"), (4, "“False” is “True”"), (6, "without “member”"), (12, "“<” is “<=”"), (13, "this line is gone")]
    assert report["unnoticed"][-1]["code"] == 'raise ValueError("negative")'
    assert report["tried"] == report["noticed"] + 5 and report["tests"]["passed"] == 1
    assert report["not_loaded"] == report["cannot_change"] == [] and report["lines_left"] == 0
    assert git(repo, "status", "--porcelain") == ""


def test_better_tests_close_the_gap(repo):
    write(repo, {"test_cart.py": TESTS + """        self.assertEqual(add([], 0), 1)
        with self.assertRaises(ValueError):
            add([], -1)
"""})
    assert {item["line"] for item in gaps(repo, "--file", "cart.py")["unnoticed"]} == {1, 4, 6}


def test_only_what_changed_since_the_branch_began_is_tried(repo):
    git(repo, "switch", "-qc", "feature")
    write(repo, {"cart.py": CART + "\n\ndef remove(items):\n    items.pop()\n    return len(items)\n", "test_new.py": "x = 1\n", "notes.sql": "select 1;\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "remove")
    write(repo, {"late.py": "def late():\n    return 1\n"})
    report = gaps(repo)
    assert report["base"] == git(repo, "rev-parse", "main").strip() and report["files"] == 3
    assert {(item["path"], item["line"]) for item in report["unnoticed"]} == {("cart.py", 19), ("cart.py", 20)}
    assert report["not_loaded"] == ["late.py"] and [row["path"] for row in report["cannot_change"]] == ["notes.sql"]


def test_a_base_that_is_named_is_the_one(repo):
    write(repo, {"cart.py": CART.replace("price < 0", "price < 1")})
    git(repo, "commit", "-qam", "stricter")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert "note" in gaps(repo) and gaps(repo, "--base", "HEAD~1")["lines"] == 1


def test_a_mistake_that_does_not_compile_is_none(repo):
    """Any test that loads the file would notice, whatever it checks."""
    write(repo, {"late.py": "def outer():\n    def inner():\n        nonlocal value\n        value = 2\n    return (value := inner)\n"})
    assert gaps(repo, "--file", "late.py:5")["tried"] == 0


def test_named_lines(repo):
    assert {item["line"] for item in gaps(repo, "--file", "cart.py:11-12", "--file", "cart.py:4")["unnoticed"]} == {4, 12}


def test_nothing_changed(repo):
    assert "No line of code changed" in gaps(repo)["note"]


@pytest.mark.parametrize("command,code", [
    ((sys.executable, "-m", "unittest", "missing"), "tests-fail-already"),
    ((sys.executable, "-c", "print('Ran 0 tests in 0.000s\\n\\nNO TESTS RAN')"), "no-tests-ran")])
def test_tests_that_cannot_judge(repo, command, code):
    assert gaps(repo, "--file", "cart.py", command=command, exit_code=1)["error_code"] == code


def test_tests_that_install_the_copy_are_refused(repo, tmp_path, monkeypatch):
    report = gaps(repo, "--file", "cart.py", command=installing(tmp_path / "env", monkeypatch), exit_code=1)
    assert f"installed a copy, which is gone now, into {tmp_path / 'env'}" in report["error"], report


def ran_before(place):
    """Tests that fail when they find what their own earlier run left there."""
    return TESTS + f"\n\nif Path({place!r}).exists():\n    raise RuntimeError('again')\nPath({place!r}).write_text('')\n".replace("Path", "__import__('pathlib').Path")


def test_tests_that_depend_on_an_earlier_run(forge, repo):
    write(repo, {"test_cart.py": ran_before("ran")})
    assert len(gaps(repo, "--file", "cart.py")["unnoticed"]) == 5 and not (repo / "ran").exists()
    key = "sk" + "_live_" + "A1b2C3d4E5f6G7h8I9j0"
    write(repo, {"test_cart.py": ran_before(str(repo.parent / "database")).replace("'again'", f"'again with {key}'")})
    report = gaps(repo, "--file", "cart.py", exit_code=1)
    assert report["error_code"] == "tests-unstable" and report["exit_code"] == 1 and "outside it, such as a database" in report["error"]
    assert "RuntimeError: again with [REDACTED]" in forge.mutation_gaps._text(report) and key not in json.dumps(report)


@pytest.mark.parametrize("place", ["'items.json'", "os.path.join(tempfile.gettempdir(), 'items.json')"])
def test_a_file_that_an_earlier_run_saved_hides_nothing(tmp_path, place):
    write(tmp_path, {"store.py": "import json\nfrom pathlib import Path\n\n\ndef save(path, items):\n    Path(path).write_text(json.dumps(items))\n",
                     "test_store.py": "import json, os, tempfile, unittest\nfrom store import save\n\n\nclass StoreTest(unittest.TestCase):\n    def test_saved(self):\n"
                     f"        save({place}, [1])\n        with open({place}) as file:\n            self.assertEqual(json.load(file), [1])\n"})
    report = gaps(tmp_path, "--file", "store.py")
    assert report["unnoticed"] == [] and report["noticed"] == report["tried"] > 0


def test_tests_named_by_their_full_path_run_in_the_copy(repo):
    write(repo, {"test_cart.py": TESTS + "\n\n__import__('pathlib').Path(__file__).with_name('ran').write_text('')\nif __name__ == '__main__':\n    unittest.main()\n"})
    report = gaps(repo, "--file", "cart.py", command=(sys.executable, str(repo / "test_cart.py")))
    assert len(report["unnoticed"]) == 5 and report["not_loaded"] == [] and not (repo / "ran").exists()


def everything(folder):
    """What stands in a folder, without following a link."""
    return {path.relative_to(folder).as_posix(): os.readlink(path) if path.is_symlink() else path.read_bytes() if path.is_file() else None for path in sorted(folder.rglob("*"))}


@pytest.fixture
def place(forge, tmp_path):
    """A project, folders outside it, and the copy that tests may turn upside down."""
    root = tmp_path.resolve()
    write(root, {"project/Cargo.toml": "[package]\n", "project/src/lib.rs": "fn a() {}\n", "project/src/deep/b.rs": "fn b() {}\n", "project/docs/read.txt": "one\n",
                 "project/notes.txt": "one\n", "project/.env.test": "KEY=mine\n", "outside/kept.txt": "kept\n", "outside/same.txt": "two\n"})
    for path in (root / "project").rglob("*"):
        os.utime(path, (1, 1))
    forge.mutation_workspace.copy_folder(root / "project", root / "run/target")
    (root / "run/tmp").mkdir()
    write(root, {"run/target/.env.test": "KEY=\n"})  # As Git holds it.
    return forge.mutation_workspace.Workspace(root / "run/target", root / "project")


def test_the_copy_is_put_back_as_it_was(place):
    copy, outside = place.copy, place.folder.parent / "outside"
    before, rest = everything(place.folder), {name: everything(place.folder.parent / name) for name in ("project", "outside")}
    assert before["target/.env.test"] == b"KEY=\n" and place.read("src/lib.rs") == b"fn a() {}\n"
    place.write("src/lib.rs", b"fn a() {x}\n")
    shutil.rmtree(copy / "src/deep")
    (copy / "docs/read.txt").unlink()
    (copy / "docs").rmdir()
    write(copy, {"docs": "a file now", "notes.txt": "two\n", ".env.test": "KEY=1\n", "new/deep/file": "", "target/tmp/state": "", "target/debug/built": "kept", "Cargo.lock": "kept"})
    write(place.folder, {"tmp/state": "", "tmp/jest_x/cache": "kept", "beside": ""})
    os.unlink(copy / "Cargo.toml")
    (copy / "Cargo.toml").mkdir()
    place.restore()
    kept = {"target/Cargo.lock": b"kept", "target/target": None, "target/target/debug": None, "target/target/debug/built": b"kept", "tmp/jest_x": None, "tmp/jest_x/cache": b"kept"}
    assert everything(place.folder) == {**before, **kept}
    os.unlink(copy / "notes.txt")
    os.link(outside / "same.txt", copy / "notes.txt")
    place.restore()
    assert everything(place.folder) == {**before, **kept} and rest == {name: everything(place.folder.parent / name) for name in rest}


def test_a_link_in_the_copy_is_never_followed(forge, place):
    copy, outside = place.copy, place.folder.parent / "outside"
    symlink(copy / "node_modules", outside)
    place = forge.mutation_workspace.Workspace(copy, place.target)
    before = everything(place.folder)
    symlink(copy / "src/new", outside)
    os.unlink(copy / "node_modules")
    write(copy, {"node_modules/of-its-own": ""})
    place.restore()
    assert everything(place.folder) == before and everything(outside) == {"kept.txt": b"kept\n", "same.txt": b"two\n"}


@pytest.mark.skipif(os.name != "posix", reason="Windows has no such rights")
def test_what_a_run_locked_is_cleared_as_well(place):
    before, copy = everything(place.folder), place.copy
    write(copy, {"new/deep/file": "", "docs/more": ""})
    for folder in (copy / "new/deep", copy / "new", copy / "src/deep", copy / "docs"):
        folder.chmod(0)
    place.restore()
    assert everything(place.folder) == before and os.stat(copy / "docs").st_mode & 0o777 == os.stat(copy / "src").st_mode & 0o777


def test_what_is_written_while_it_is_cleared_away_is_cleared_as_well(forge, place, monkeypatch):
    """A compiler's helper may finish a file when the tests have long ended."""
    workspace, before, late = forge.mutation_workspace, everything(place.folder), []
    remove = workspace._remove

    def busy(path):
        remove(path)
        if late:
            write(path, {late.pop(): ""})
            raise OSError("Directory not empty")

    monkeypatch.setattr(workspace, "_remove", busy)
    monkeypatch.setattr(workspace.time, "sleep", lambda _: None)
    write(place.copy, {"new/file": ""})
    late += ["one", "two"]
    place.restore()
    assert everything(place.folder) == before and not late
    write(place.copy, {"new/file": ""})
    late += ["one"] * 9
    with pytest.raises(forge.sealed.SealError, match="may still be running and writing there: Directory not empty"):
        place.restore()


def test_a_file_the_project_changed_meanwhile_is_no_first_state(forge, place):
    write(place.target, {"notes.txt": "changed by its owner"})
    place.restore()
    write(place.copy, {"notes.txt": "changed by a run"})
    with pytest.raises(forge.sealed.SealError, match="notes.txt changed in your project"):
        place.restore()


@pytest.mark.parametrize("place,command,said", [
    ("nothing.py", UNITTEST, "nothing.py is no file in"), ("../outside.py", UNITTEST, "../outside.py is no file in"), ("cart.py", (), "Pass the test command after --")])
def test_wrong_use(repo, place, command, said):
    write(repo.parent, {"outside.py": "x = 1\n"})
    assert said in gaps(repo, "--file", place, command=command, exit_code=1)["error"]


def test_a_folder_without_git(forge, tmp_path, monkeypatch):
    write(tmp_path, {"cart.py": CART, "test_cart.py": TESTS, ".env": "KEY=1\n", "build/old.py": "x = 1\n", "sub/.nicodeen/state": "", "sub/data.txt": "1"})
    before = disk(tmp_path)
    report = gaps(tmp_path, "--file", "cart.py")
    assert len(report["unnoticed"]) == 5 and report["copy_notes"] == ["Left out of the copy: .env"] and disk(tmp_path) == before
    assert "only Git can say what changed" in gaps(tmp_path, exit_code=1)["error"]
    forge.mutation_workspace.copy_folder(tmp_path, tmp_path.parent / f"{tmp_path.name} copy")
    assert set(disk(tmp_path.parent / f"{tmp_path.name} copy")) == {"cart.py", "test_cart.py", "sub/data.txt"}
    monkeypatch.setattr(forge.mutation_workspace, "MOST_FILES", 2)
    with pytest.raises(ValueError, match="Name a smaller folder"):
        forge.mutation_workspace.copy_folder(tmp_path, tmp_path / "copy")


@pytest.mark.parametrize("lines", ["500", "16", "2-1", "0", "0-3"])
def test_lines_that_a_file_does_not_have(repo, lines):
    assert f"cart.py:{lines} names no line: cart.py has 15 lines" in gaps(repo, "--file", f"cart.py:{lines}", exit_code=1)["error"]


def test_lines_past_the_end_are_left_away(repo):
    assert {item["line"] for item in gaps(repo, "--file", "cart.py:12-900")["unnoticed"]} == {12, 13}


ENCODED = {"mark.py": b"\xef\xbb\xbfx = 1 < 2\ny = 3\n", "latin.py": "# coding: latin-1\nname = 'é'\nx = 1 < 2\n".encode("latin-1"), "windows.py": b"y = 3\r\nx = 1 < 2\r\nz = 4\r\n",
           "wide.cs": codecs.BOM_UTF16_LE + "var name = 'é';\r\nvar open = true;\r\n".encode("utf-16-le"), "other-end.cs": codecs.BOM_UTF16_BE + "var open = true;\n".encode("utf-16-be"),
           "old.js": "const name = 'é';\nsave(name);\n".encode("latin-1"), "windows.go": b"save(a)\r\nif a > 1 {\r\n}\r\n"}


@pytest.mark.parametrize("name", ENCODED)
def test_a_mistake_leaves_every_other_byte_alone(forge, tmp_path, name):
    write(tmp_path, {f"run/target/{name}": ENCODED[name]})
    rows, sources, why, _ = forge.mutation_gaps._mistakes(forge.mutation_workspace.Workspace(tmp_path / "run/target", tmp_path / "project"), {name: set(range(1, 5))}, float("inf"))
    assert rows and why == {} and sources[name].encoded(sources[name].text) == ENCODED[name]
    end = "\n".encode(sources[name].encoding)
    for _, line, made in rows:
        for _, edit in made:
            before, after = ENCODED[name].split(end), sources[name].encoded(sources[name].edited(*edit)).split(end)
            assert [number for number, pair in enumerate(zip(before, after, strict=True), 1) if pair[0] != pair[1]] == [line]


def test_each_file_that_nothing_is_done_with_says_why(repo):
    write(repo, {".gitignore": "made/\n", "made/out.py": "x = 1\n", "old.py": "print 'x'\n", "types.d.ts": "declare const a: number;\n", "style.css": "a {}\n", "data.js": b"\0\1\2",
                 "says.py": '"""Nothing but words."""\n', "strange.py": b"# coding: nowhere\nx = 1\n", "bytes.py": b"name = '\xe9'\n", "empty.py": ""})
    names = ["made/out.py", "old.py", "types.d.ts", "style.css", "data.js", "says.py", "strange.py", "bytes.py", "empty.py"]
    report = gaps(repo, *(part for name in names for part in ("--file", name)))
    why = {row["path"]: row["why"] for row in report["cannot_change"]}
    assert set(why) == set(names) and report["tried"] == 0 and "tests" not in report  # Nothing to try needs no run.
    for name, said in {"made/out.py": "left out of the copy", "old.py": "can't read line 1", "types.d.ts": "only declares types", "style.css": "this kind of file", "data.js": "no text",
                       "says.py": "no ready-made mistake", "strange.py": "unknown encoding", "bytes.py": "encoding declaration", "empty.py": "no ready-made mistake"}.items():
        assert said in why[name], why[name]
    shown = run_raw("test-gaps", "--target-dir", str(repo), "--file", "style.css", "--pretty", "--", *UNITTEST).stdout
    assert shown.splitlines()[0] == "No mistake was tried." and "  style.css: nicodeen can't make mistakes in this kind of file" in shown


def test_no_secret_is_printed(repo):
    key = "sk" + "_live_" + "A1b2C3d4E5f6G7h8I9j0"
    write(repo, {"pay.py": f"KEYS = {{}}\nKEYS['pay'] = '{key}'\n", "test_pay.py": "import unittest\nimport pay\n\n\nclass PayTest(unittest.TestCase):\n    def test_it(self):\n        self.assertTrue(pay)\n"})
    command = (sys.executable, "-m", "unittest", "test_pay")
    found = run_raw("test-gaps", "--target-dir", str(repo), "--file", "pay.py", "--", *command).stdout
    assert json.loads(found)["unnoticed"][-1]["line"] == 2 and key not in found and "[REDACTED]" in found
    write(repo, {"test_pay.py": "import pay\nraise RuntimeError(pay.KEYS)\n"})
    failed = run_raw("test-gaps", "--target-dir", str(repo), "--file", "pay.py", "--", *command).stdout
    assert json.loads(failed)["error_code"] == "tests-fail-already" and "RuntimeError" in failed and key not in failed


@pytest.fixture
def timed(forge, repo, monkeypatch):
    """`test-gaps` with a clock that only its runs move: each takes what `run` says for the text of cart.py, and ends when its time is up."""
    clock = [0.0]
    monkeypatch.setattr(forge.mutation_gaps.time, "monotonic", lambda: clock[0])

    def find(run, budget, changed={"cart.py": set(range(1, 16))}):
        def execute(argv, workspace, *, timeout, **options):
            seconds, passed = run((workspace / "cart.py").read_text())
            write(workspace, {"target/debug/built": ""})
            late = seconds > timeout
            clock[0] += min(seconds, timeout)
            return {"returncode": 124 if late else 0 if passed else 1, "seconds": min(seconds, timeout), "stdout": "", "stderr": "", "timed_out": late}

        clock[0] = 0.0
        monkeypatch.setattr(forge.mutation_gaps._child_process, "execute", execute)
        monkeypatch.setattr(forge.project_copy, "execute", execute)
        return forge.mutation_gaps.find(repo, ["test"], changed, budget=budget, keep=[])

    find.clock = clock
    return find


HANGS = 10_000


@pytest.mark.parametrize("budget,mistake,tried,noticed,gaps,seconds", [
    (30, (5, False), 3, 3, 0, 25),  # The first and the last run change nothing.
    (100, (HANGS, False), 3, 3, 0, 97.8),  # A mistake that never ends is noticed after 25 seconds. The fourth is cut off, so what it does is not known.
    (45, (HANGS, False), 1, 1, 0, 42.8),
    (19, (5, True), 0, 0, 0, 10),  # A gap counts once the whole file was broken as well, for which the time was too short.
    (30, (5, True), 1, 0, 0, 20),  # No test fails when it is: none loads the file.
])
def test_the_budget_is_kept(timed, budget, mistake, tried, noticed, gaps, seconds):
    report = timed(lambda text: (5, True) if text == CART else mistake, budget)
    assert (report["tried"], report["noticed"], len(report["unnoticed"]), report["seconds"]) == (tried, noticed, gaps, seconds)
    assert report["stopped_at_limit"] == (noticed if mistake[0] == HANGS else 0)
    assert report["seconds"] < budget and (report["lines_left"] > 4 or report["not_loaded"]) and "note" not in report


def test_reading_a_long_change_leaves_time_for_the_tests(forge, timed, repo, monkeypatch):
    read = forge.mutation_gaps._source

    def slowly(raw, python=False):
        timed.clock[0] += 60
        return read(raw, python)

    monkeypatch.setattr(forge.mutation_gaps, "_source", slowly)
    write(repo, {"late.py": "x = 1\ny = 2\n"})
    report = timed(lambda text: (5, text == CART), 100, {"cart.py": {6}, "late.py": {1, 2}})
    assert report["noticed"] == report["tried"] == 4 and report["lines_left"] == 2 and report["cannot_change"] == []
    with pytest.raises(forge.sealed.SealError, match="reading the change took 60 of the 50 seconds"):
        timed(lambda text: (5, text == CART), 50)


def test_mistakes_are_made_when_they_are_tried(forge, tmp_path):
    """With a copy of the file for each of them, time and memory would grow with the square of its length."""
    copy = tmp_path / "run/shop"
    write(copy, {"prices.py": "".join(f"def price_{number}(n):\n    return n + 1\n\n\n" for number in range(4000))})
    started = time.perf_counter()
    rows = forge.mutation_gaps._mistakes(forge.mutation_workspace.Workspace(copy, copy), {"prices.py": set(range(1, 16001))}, float("inf"))[0]
    assert len(rows) == 4000 and time.perf_counter() - started < 10  # Half a second here.


def test_only_the_first_run_builds_everything(timed, repo):
    runs = []

    def run(text):
        runs.append(text)
        return 40 if len(runs) == 1 else 6, text.rstrip() == CART.rstrip()

    assert timed(run, 100)["tried"] == 0  # A run after the first takes as long, unless a compiler has kept something.
    write(repo, {"Cargo.toml": ""})
    runs.clear()
    report = timed(run, 100)
    assert report["tried"] == report["noticed"] == 7 and report["seconds"] == 94


def test_tests_that_fail_on_a_later_run(forge, timed, repo):
    runs = []

    def run(then):
        def one(text):
            runs.append(text)
            return then if len(runs) > 1 and text.rstrip() == CART.rstrip() else (5, text == CART)
        runs.clear()
        return one

    for then, said in (((5, False), "failed on a later run"), ((HANGS, True), "stopped after 25 seconds, where 5 is usual")):
        with pytest.raises(forge.sealed.SealError, match=said) as failed:
            timed(run(then), 300)
        assert failed.value.code == "tests-unstable" and failed.value.details["exit_code"] and len(runs) > 9
    write(repo, {"Cargo.toml": ""})
    with pytest.raises(forge.sealed.SealError, match="failed on a later run"):
        timed(run((5, False)), 300)
    assert runs == [CART, CART + "\n", CART]  # Said before any mistake is tried.
    assert timed(lambda text: (5, text == CART), 100)["noticed"] > 9  # Such as a check of the layout, which wants no empty line at the end.


def test_a_first_or_last_run_that_takes_too_long(forge, timed):
    with pytest.raises(forge.sealed.SealError, match="more than the 3 seconds"):
        timed(lambda text: (5, True), 3)
    runs = []

    def slower(text):
        runs.append(text)
        return (HANGS if text == CART and len(runs) > 1 else 5, text == CART)

    report = timed(slower, 30)
    assert report["tried"] == 3 and report["seconds"] < 30 and report["note"].startswith("The time was up before a last run")


def test_the_worst_is_read_first_and_a_cut_list_says_so(forge):
    slips = [{"path": f"a{number:02}.py", "line": 1, "when": "“>” is “>=”", "code": "if a > b:"} for number in range(50)]
    report = {"success": True, "tried": 60, "noticed": 8, "files": 60, "seconds": 9.0, "not_loaded": ["late.py"], "lines_left": 1, "cannot_change": [], "stopped_at_limit": 2,
              "unnoticed": [*slips, {"path": "z.py", "line": 9, "when": "this line is gone", "code": "save(a)"}]}
    shown = forge.mutation_gaps._text(report)
    assert [line for line in shown if line and not line.startswith("  ")][2:] == ["No test loads", "No test notices when", "Not tried to the end"]
    assert shown[1].startswith("2 of these only made the tests run far longer than usual")
    assert "  z.py:9  this line is gone: save(a)" in shown and "  and 11 more" in shown and shown[-1] == "  1 line: the time was up. Give it more with --budget."


def test_what_people_read(repo):
    shown = run_raw("test-gaps", "--target-dir", str(repo), "--file", "cart.py:12-13", "--pretty", "--", *UNITTEST).stdout.splitlines()
    assert shown[0].startswith("3 small mistakes in 1 file, one at a time: the tests noticed 1 (")
    assert shown[1:] == ["", "No test notices when", "  cart.py:12  “<” is “<=”: if price < 0:", "  cart.py:13  this line is gone: raise ValueError(\"negative\")"]


def test_tests_that_install_leave_the_projects_packages_alone(repo):
    write(repo, {".gitignore": "node_modules\n", "node_modules/pad/index.js": "pad\n", "node_modules/@shop/tax/index.js": "tax\n"})
    before = disk(repo)
    install = """import pathlib, shutil, unittest
for entry in pathlib.Path("node_modules").iterdir():
    shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
unittest.main(module=None, argv=["unittest"])"""
    assert gaps(repo, "--file", "cart.py", command=(sys.executable, "-c", install))["noticed"] and disk(repo) == before


PNPM = '#!/bin/sh\nNODE_PATH="{}" exec node "$(dirname "$0")/../../packages/cart/index.js" "$@"\n'  # As it writes a program, cut to what it names.


def packages(tmp_path):
    """A project and a copy of it whose packages came with npm, pnpm, a link to a folder nearby and a workspace."""
    target, copy = (tmp_path / name for name in ("shop", "copy"))
    write(target, {f"node_modules/{name}": f"{name}\n" for name in (
        "pad/index.js", ".pnpm/tax@1/node_modules/tax/index.js", ".deno/fee@1/index.js", ".prisma/client/index.js", ".cache/build/one", ".ignored/pad/index.js", ".package-lock.json")}
        | {"packages/cart/index.js": "the project's\n"})
    write(tmp_path, {"near/index.js": "near\n", "copy/packages/cart/index.js": "the step's\n"})
    for name, to in (("cart", "../packages/cart"), ("@shop/cart", target / "packages/cart"), ("tax", ".pnpm/tax@1/node_modules/tax"), ("near", "../../near"),
                     (".pnpm/node_modules/tax", "../tax@1/node_modules/tax"), (".bin/pad", "../pad/index.js"), ("loop", "loop")):
        link = target / "node_modules" / name
        link.parent.mkdir(exist_ok=True)
        link.symlink_to(Path(to), target_is_directory=not name.startswith(".bin"))
    target, copy = target.resolve(), copy.resolve()
    (target / "node_modules/.bin/cart").write_text(PNPM.format(target / "node_modules/.pnpm/node_modules"))
    return target, copy


@pytest.mark.parametrize("links", [True, False])
def test_where_each_package_in_the_copy_leads(forge, tmp_path, monkeypatch, links):
    if not symlinks_work(tmp_path):
        pytest.skip("Links are unavailable")
    target, copy = packages(tmp_path)
    if not links:  # Windows can refuse them; there a tool in .bin is a file.
        (target / "node_modules/.bin/pad").unlink()
        monkeypatch.setattr(forge.mutation_stryker.Path, "symlink_to", lambda *_args, **_options: (_ for _ in ()).throw(OSError("no right to")))
    forge.mutation_stryker.link_packages(target, copy, [{"package": "."}])
    held = copy / "node_modules"
    assert not held.is_symlink() and not (held / ".cache").exists() and not (held / ".ignored").exists()
    assert (held / ".package-lock.json").read_text() == ".package-lock.json\n"
    assert (held / "pad").is_symlink() == links  # Whole packages are copied only where links are refused.
    said = {name: (held / name / "index.js").read_text().strip() for name in ("pad", "tax", ".pnpm/node_modules/tax", ".prisma/client", "cart", "@shop/cart", "near")}
    assert said == {"pad": "pad/index.js", "tax": ".pnpm/tax@1/node_modules/tax/index.js", ".pnpm/node_modules/tax": ".pnpm/tax@1/node_modules/tax/index.js",
                    ".prisma/client": ".prisma/client/index.js", "cart": "the step's", "@shop/cart": "the step's", "near": "near"}
    assert (held / ".bin/cart").read_text() == PNPM.format(held / ".pnpm/node_modules")
    (held / ".prisma/client/index.js").write_text("generated again")
    assert (target / "node_modules/.prisma/client/index.js").read_text() == ".prisma/client/index.js\n"
    for folder in (".pnpm/node_modules", ".pnpm", ".deno", ".bin", "@shop", "."):  # An install empties the folders of its stores, too.
        for entry in list((held / folder).iterdir()):
            shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
    assert (target / "node_modules/.pnpm/node_modules/tax/index.js").exists() and (tmp_path / "near/index.js").exists()
    assert (target / "node_modules/.deno/fee@1/index.js").exists() and (target / "node_modules/@shop/cart/index.js").exists()


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_a_workspace_package_with_its_own_dependencies(tmp_path):
    root = (tmp_path / "shop").resolve()
    write(root, {".gitignore": "node_modules\n", "package.json": '{"private": true, "workspaces": ["packages/*"]}', "packages/cart/package.json": '{"name": "cart", "type": "module"}',
                 "packages/cart/node_modules/tax/index.js": "export const rate = 2;\n", "packages/cart/node_modules/tax/package.json": '{"name": "tax", "type": "module", "main": "index.js"}',
                 "packages/cart/cart.js": 'import { rate } from "tax";\n\nexport class Cart {\n  items = [];\n  add(price) {\n    this.items.push(price * rate);\n    this.saved = false;\n    return this.items[0];\n  }\n}\n',
                 "packages/cart/cart.test.js": 'import test from "node:test";\nimport assert from "node:assert";\nimport { Cart } from "./cart.js";\ntest("adds", () => assert.equal(new Cart().add(3), 6));\n'})
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    report = gaps(root, "--file", "packages/cart/cart.js", command=("node", "--test", "packages/cart/cart.test.js"))
    assert [(item["line"], item["when"]) for item in report["unnoticed"]] == [(7, "this line is gone")]
    assert report["tests"]["passed"] == 1 and report["noticed"] >= 4


@pytest.mark.skipif(os.name != "nt", reason="only Windows needs a command's full name")
def test_a_windows_command_script(repo, tmp_path, monkeypatch):
    write(tmp_path, {"bin/checkcart.cmd": f'@"{sys.executable}" -m unittest\r\n'})
    monkeypatch.setenv("PATH", str(tmp_path / "bin") + os.pathsep + os.environ["PATH"])
    assert len(gaps(repo, "--file", "cart.py", command=("checkcart",))["unnoticed"]) == 5


@pytest.mark.skipif(os.name != "posix", reason="POSIX signals")
@pytest.mark.parametrize("name", ["SIGTERM", "SIGHUP"])  # Such as when the terminal's window is closed.
def test_a_run_that_is_stopped_leaves_nothing_behind(repo, tmp_path, name):
    write(repo, {"test_cart.py": f"import os, time\nopen({str(tmp_path / 'started')!r}, 'w').write(str(os.getpid()))\ntime.sleep(60)\n"})
    (tmp_path / "temporary").mkdir()
    helper = subprocess.Popen([sys.executable, str(SCRIPT), "test-gaps", "--target-dir", str(repo), "--file", "cart.py", "--", *UNITTEST],
                              env={**os.environ, "TMPDIR": str(tmp_path / "temporary")}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ends = time.monotonic() + 15
        while not (tmp_path / "started").exists() or not (tmp_path / "started").read_text():
            assert helper.poll() is None and time.monotonic() < ends
            time.sleep(.02)
        while helper.poll() is None:  # A terminal says it to the shell and to its commands, so it comes more than once.
            assert time.monotonic() < ends
            helper.send_signal(getattr(signal, name))
            time.sleep(.005)
        assert helper.returncode == 128 + getattr(signal, name) and os.listdir(tmp_path / "temporary") == []
        with pytest.raises(ProcessLookupError):
            os.kill(int((tmp_path / "started").read_text()), 0)
    finally:
        if helper.poll() is None:
            helper.kill()
