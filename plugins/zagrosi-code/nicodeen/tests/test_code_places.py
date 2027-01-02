"""A citation finds the code it names in any language, and its hash changes with what runs and with nothing else."""

from __future__ import annotations

import re
import subprocess
import sys

import pytest

from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_undo import write

forge = load_runtime(SCRIPT)
places = forge.code_places

TS = '''import { db } from "./db";

export const LIMIT = 10
const other = 2

/** Adds. */
@Audited()
export async function addItem(cart: Cart, id: string): Promise<Cart> {
  if (cart.size > LIMIT) throw new Error("full");
  return db.save(cart, id);
}

export class Cart {
  static empty = () => new Cart();
  @Get("/x")
  async add(id: string): Promise<void> {
    for (const one of this.items) { this.count(one); }
  }

  count(one) { return 1; }
}

export const router = t.router({
  list: publicProcedure.query(async () => {
    return db.all();
  }),
  drop: protectedProcedure
    .input(z.object({ id: z.string() }))
    .mutation(({ input }) => db.drop(input.id)),
});

export const total = (items) =>
  items.reduce((a, b) => a + b, 0)
module.exports.late = function () { return 3; };
'''
PY = '''import os

RATES = {
    "a": 1,
}


@app.route("/cart")
@login_required
def add(item):
    """Add it."""
    if item:
        return save(
            item)
    return None


class Cart:
    limit = 3

    def add(self, item):
        self.items.append(item)

    @property
    def total(self):
        return 1

    @total.setter
    def total(self, value):
        self.x = value
'''
GO = '''package cart

type Cart struct {
	items []string
}

func (c *Cart) Add(id string) error {
	c.items = append(c.items, id)
	return nil
}

func (o *Order) Add(id string) error {
	return nil
}

func TestAdd(t *testing.T) {
	t.Run("adds a product", func(t *testing.T) {
		check(t)
	})
}
'''
RS = '''pub struct Cart {
    items: Vec<String>,
}

impl Cart {
    pub fn add(&mut self, id: String) -> Result<()>
    where
        Self: Sized,
    {
        self.items.push(id);
        Ok(())
    }
}

impl Run for Order {
    fn add(&self) {}
}
'''
RB = '''class Cart < Base
  LIMIT = 3

  def add(item)
    if item
      save(item)
    end
  end

  def full? = items.size > LIMIT

  def self.empty; new; end
end

RSpec.describe Cart do
  it "adds a product" do
    expect(1).to eq(1)
  end
end
'''
JAVA = '''public class Cart {
    private final int limit = 3;

    public Cart(int limit) {
        this.limit = limit;
    }

    @Transactional
    public <T> List<T> add(String id, int count)
            throws CartFull {
        if (count > limit) { throw new CartFull(); }
        return repo.save(id);
    }

    int size() { return add("x", 1).size(); }
}
'''
SQL = '''create table if not exists public.orders (
  id int
);
CREATE OR REPLACE FUNCTION pay(order_id int) returns void language plpgsql as $$
begin
  update orders set paid = true;
  delete from carts;
end; $$;
create table "lines" (id int);
'''


@pytest.mark.parametrize("file,text,name,first,last", [
    ("a.ts", TS, "addItem", '@Audited()', '}'), ("a.ts", TS, "LIMIT", "export const LIMIT = 10", "export const LIMIT = 10"), ("a.ts", TS, "Cart", "export class Cart {", "}"),
    ("a.ts", TS, "Cart.add", '  @Get("/x")', "  }"), ("a.ts", TS, "add", '  @Get("/x")', "  }"), ("a.ts", TS, "count", "  count(one) { return 1; }", "  count(one) { return 1; }"),
    ("a.ts", TS, "empty", "  static empty = () => new Cart();", "  static empty = () => new Cart();"), ("a.ts", TS, "list", "  list: publicProcedure.query(async () => {", "  }),"),
    ("a.ts", TS, "drop", "  drop: protectedProcedure", "    .mutation(({ input }) => db.drop(input.id)),"), ("a.ts", TS, "router.drop", "  drop: protectedProcedure", "    .mutation(({ input }) => db.drop(input.id)),"),
    ("a.ts", TS, "total", "export const total = (items) =>", "  items.reduce((a, b) => a + b, 0)"), ("a.js", TS, "late", "module.exports.late = function () { return 3; };", "module.exports.late = function () { return 3; };"),
    ("a.ts", TS, "L3-L4", "export const LIMIT = 10", "const other = 2"), ("a.ts", TS, "L3", "export const LIMIT = 10", "export const LIMIT = 10"),
    ("a.py", PY, "add", '@app.route("/cart")', "    return None"), ("a.py", PY, "Cart.add", "    def add(self, item):", "        self.items.append(item)"), ("a.py", PY, "RATES", "RATES = {", "}"),
    ("a.py", PY, "Cart", "class Cart:", "        self.x = value"), ("a.py", PY, "limit", "    limit = 3", "    limit = 3"),
    ("a.go", GO, "Cart.Add", "func (c *Cart) Add(id string) error {", "}"), ("a.go", GO, "Order.Add", "func (o *Order) Add(id string) error {", "}"), ("a.go", GO, "Cart", "type Cart struct {", "}"),
    ("a_test.go", GO, "adds a product", '	t.Run("adds a product", func(t *testing.T) {', "	})"),
    ("a.rs", RS, "Cart.add", "    pub fn add(&mut self, id: String) -> Result<()>", "    }"), ("a.rs", RS, "Order.add", "    fn add(&self) {}", "    fn add(&self) {}"), ("a.rs", RS, "Cart", "pub struct Cart {", "}"),
    ("a.rb", RB, "add", "  def add(item)", "  end"), ("a.rb", RB, "Cart.full?", "  def full? = items.size > LIMIT", "  def full? = items.size > LIMIT"), ("a.rb", RB, "empty", "  def self.empty; new; end", "  def self.empty; new; end"),
    ("a_spec.rb", RB, "adds a product", '  it "adds a product" do', "  end"), ("a.rb", RB, "LIMIT", "  LIMIT = 3", "  LIMIT = 3"),
    ("Cart.java", JAVA, "add", "    @Transactional", "    }"), ("Cart.java", JAVA, "Cart", "public class Cart {", "}"), ("Cart.java", JAVA, "size", '    int size() { return add("x", 1).size(); }', '    int size() { return add("x", 1).size(); }'),
    ("a.sql", SQL, "orders", "create table if not exists public.orders (", ");"), ("a.sql", SQL, "pay", "CREATE OR REPLACE FUNCTION pay(order_id int) returns void language plpgsql as $$", "end; $$;"),
    ("a.sql", SQL, "lines", 'create table "lines" (id int);', 'create table "lines" (id int);'),
    ("a.php", "<?php\nclass Cart {\n  public function add(int $id): bool {\n    return true;\n  }\n}\n", "Cart.add", "  public function add(int $id): bool {", "  }"),
    ("a.kt", "class Cart {\n  fun add(id: Int) = items\n    .plus(id)\n  fun size(): Int {\n    return 1\n  }\n}\n", "add", "  fun add(id: Int) = items", "    .plus(id)"),
    ("a.kt", "class CartTest {\n  @Test\n  fun `adds a product`() {\n    check()\n  }\n}\n", "adds a product", "  @Test", "  }"),
    ("a.swift", "struct Cart {\n  func add(_ id: Int) -> Bool {\n    true\n  }\n  var size: Int { 1 }\n}\n", "Cart.add", "  func add(_ id: Int) -> Bool {", "  }"),
    ("a.cs", "class Cart\n{\n    public async Task<int> Add(int id)\n    {\n        return 1;\n    }\n    public int Size() => 1;\n}\n", "Cart.Add", "    public async Task<int> Add(int id)", "    }"),
    ("a.cs", "class Cart\n{\n    public int Size() => items.Count;\n    int x;\n}\n", "Size", "    public int Size() => items.Count;", "    public int Size() => items.Count;"),
    ("a.ex", "defmodule Cart do\n  def add(nil), do: :error\n  def add(id) do\n    {:ok, id}\n  end\nend\n", "add", "  def add(nil), do: :error", "  end"),
    ("a.exs", 'defmodule CartTest do\n  test "adds a product" do\n    assert 1\n  end\nend\n', "adds a product", '  test "adds a product" do', "  end"),
    ("schema.prisma", "model Order {\n  id Int @id\n}\n", "Order", "model Order {", "}"),
    ("a.ts", 'export const edit = (id, held) => {\n  save(id, held);\n};\nexport const pay = (from) => {\n  edit(get("id", from), { paid: true });\n  await edit(get("id", from), { paid: true });\n  return edit(from) ? { ok: true } : null;\n};\n',
     "edit", "export const edit = (id, held) => {", "};"),
    ("a.ts", "class Cart {\n  private async add({ id, count }: { id: string; count: number }): Promise<void> {\n    save(id, count);\n  }\n}\n", "Cart.add", "  private async add({ id, count }: { id: string; count: number }): Promise<void> {", "  }"),
    ("a.test.ts", 'describe("cart", () => {\n  it.each([1, 2])("adds %s", async (one) => {\n    expect(one);\n  });\n  test("adds a product", async () => {});\n});\n', "adds %s", '  it.each([1, 2])("adds %s", async (one) => {', "  });"),
])
def test_a_name_finds_its_code(tmp_path, file, text, name, first, last):
    write(tmp_path, {file: text})
    place = places.find(places.Files(tmp_path), f"{file}#{name}")
    lines = text.split("\n")
    assert (lines[place.first - 1], lines[place.last - 1]) == (first, last)


QUERY = "\n  DELETE FROM carts\n   WHERE age > 10;\n"


@pytest.mark.parametrize("file,held,name,rest", [
    ("a.py", f'QUERY = """{QUERY}"""', "QUERY", "\nrest = 1\n"), ("a.ts", f"export const QUERY = `{QUERY}`;", "QUERY", "\nconst rest = 1;\n"), ("a.ts", f"export const QUERY = sql`{QUERY}`", "QUERY", "\nconst rest = 1\n"),
    ("a.go", f"package a\n\nconst query = `{QUERY}`", "query", "\n\nconst rest = 1\n"), ("a.kt", f'const val QUERY = """{QUERY}"""', "QUERY", "\nval rest = 1\n"), ("a.swift", f'let query = """{QUERY}  """', "query", "\nlet rest = 1\n"),
    ("a.rb", f"QUERY = <<~SQL{QUERY}SQL", "QUERY", "\nREST = 1\n"), ("a.php", f"<?php\nconst QUERY = <<<SQL{QUERY}  SQL;", "QUERY", "\nconst REST = 1;\n"), ("a.sh", f"QUERY='{QUERY}'", "QUERY", "\nREST=1\n"),
    ("a.kt", "class Cart {\n  val total: Int\n    get() = items.sumOf { it.price }", "total", "\n  val rest = 1\n}\n"),
    ("a.rb", 'class Cart\n  def limit=(value)\n    raise "max" if value > 10\n    @limit = value\n  end', "limit=", "\n\n  def rest\n  end\nend\n"),
    ("a.rb", 'CHECK = lambda do |cart|\n  if cart.count > 10\n    raise "full"\n  end\nend', "CHECK", "\nREST = 1\n"),
    ("a.ts", "export const isFull = (cart: Cart): boolean =>\n  cart.items.reduce((sum, item) => sum + item.count, 0) >\n  10;", "isFull", "\nconst rest = 1;\n"),
    ("a.ts", 'export const actions = {\n  add: wrap<Cart, Item>(async (cart, item) => {\n    if (cart.count > 10) throw new Error("full");\n  }),', "add", "\n  drop: 1,\n};\n"),
    ("a.lua", 'local M = {}\nM.add = function(cart, item)\n  if cart.count > 10 then error("full") end\nend', "add", "\nreturn M\n"),
    ("a.ex", "defmodule Cart do\n  def full?(cart),\n    do: cart.count > 10", "full?", "\n\n  def rest, do: 1\nend\n"),
    ("a.cpp", "Cart::Cart(int max) : max_{max}, count_(0) {\n  if (max > 10) throw 1;\n}", "Cart", "\nint rest = 1;\n"),
    ("a.scala", "object Cart:\n  def add(cart: Cart, item: Item): Cart =\n    if cart.count > 10 then\n      throw Full()\n    log(item)\n    cart.copy(item)", "add", "\n\n  val rest = 1\n"),
    ("a.sql", "CREATE TRIGGER hold AFTER INSERT ON items\nBEGIN\n  UPDATE stock SET held = CASE WHEN held > 0 THEN 1 END;\n  DELETE FROM offers;\nEND;", "hold", "\ncreate table rest (id int);\n"),
    ("a.go", "package a\n\nfunc add(dir string) string {\n\tif strings.HasSuffix(dir, `\\`) {\n\t\treturn dir\n\t}\n\treturn full(dir)\n}", "add", "\n\nfunc rest() string { return `x` }\n"),
    ("a.rs", 'fn add() -> String {\n    let close = r#"" }"#;\n    full(close)\n}', "add", '\n\nfn rest() -> &str { "x" }\n'),
    ("a.py", "class Cart:\n" + "    def add(self):\n        return 1\n\n" * 700 + "    def clear(self):\n        self.items.clear()", "Cart.clear", "\n\nrest = 1\n"),
    ("a.ts", "export class Cart {\n" + "  add() { return 1; }\n" * 1200 + "  clear() {\n    this.items = [];\n  }", "Cart.clear", "\n}\n")])
def test_a_definition_goes_on_to_its_end(tmp_path, file, held, name, rest):
    write(tmp_path, {file: f"{held}{rest}"})
    assert places.find(places.Files(tmp_path), f"{file}#{name}").last == held.count("\n") + 1


@pytest.mark.parametrize("file,text,name,line", [
    ("a.rb", "class Cart\n  def receipt\n    total = items.map { |item| line(item) }\n    total.join\n  end\n\n  def total\n    items.sum(&:price)\n  end\nend\n", "Cart.total", 7),
    ("a.ts", "export function receipt(cart) {\n  const total = { items: cart.items };\n  return total;\n}\n\nexport const total = (items) => items.length;\n", "total", 6),
    ("a.ts", "export const schema = {\n  limit: { type: 1 },\n};\nexport const limit = 10;\n", "limit", 4),
    ("a.go", "package a\n\nfunc a() {\n\tlimit := map[string]int{}\n}\n\nconst limit = 10\n", "limit", 7),
    ("a.kt", "class Cart {\n  fun receipt() {\n    val total = items.map { it.name }\n  }\n\n  fun total() = items.sumOf(Item::price)\n}\n", "total", 6)])
def test_a_name_means_the_outermost_that_has_it(tmp_path, file, text, name, line):
    write(tmp_path, {file: text})
    assert places.find(places.Files(tmp_path), f"{file}#{name}").first == line


@pytest.mark.parametrize("cited,error", [
    ("gone.ts#add", "gone.ts is not there."), ("a.ts#nothing", "a.ts defines no nothing."), ("a.py#total", "a.py defines total 2 times (lines 24, 28): cite the lines, as in path#L10-L42."),
    ("a.go#Add", "a.go defines Add 2 times (lines 7, 12): cite a.go#Cart.Add or a.go#Order.Add."), ("b.rs#add", "b.rs defines add 2 times (lines 2, 6): cite b.rs#Store.add or b.rs#tests.add."), ("../a.ts#add", "../a.ts is no path from the project's top."), ("/etc/hosts", "/etc/hosts is no path from the project's top."),
    ("a.test.ts#cart adds a product", "a.test.ts holds nothing called “cart adds a product”. Near it: “adds a product”."), ("a.test.ts#Adds", "a.test.ts defines no Adds. Near it: “adds a product”."),
    ("a.test.ts#takes one out", "a.test.ts holds nothing called “takes one out”."), ("a.ts#L2", "a.ts#L2 holds no code."), ("a.ts#L90-L95", "a.ts has no line 95."), ("a.ts#L9-L3", "a.ts#L9-L3 spans no lines, or more than 400."),
    ("long.txt", "long.txt has more than 400 lines: write long.txt#name or long.txt#L10-L42."), ("", "'' is no citation: write path#name or path#L10-L42.")])
def test_code_that_is_not_clear_is_refused(tmp_path, cited, error):
    write(tmp_path, {"a.ts": TS, "a.py": PY, "a.go": GO, "a.test.ts": 'describe("cart", () => {\n  it("adds a product", () => {});\n});\n', "long.txt": "x\n" * 401, "b.rs": "impl<'a> Store<'a> {\n    fn add(&self) {}\n}\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn add() {}\n}\n"})
    with pytest.raises(ValueError) as raised:
        places.find(places.Files(tmp_path), cited)
    assert str(raised.value) == error


def test_a_link_out_of_the_project_is_not_followed(tmp_path):
    write(tmp_path, {"in/a.ts": TS, "out/b.ts": TS})
    (tmp_path / "in/link.ts").symlink_to(tmp_path / "out/b.ts")
    with pytest.raises(ValueError, match="leads out of the project"):
        places.find(places.Files(tmp_path / "in"), "link.ts#addItem")


def sha(tmp_path, file, text, name="add"):
    write(tmp_path, {file: text})
    return places.find(places.Files(tmp_path), f"{file}#{name}").sha


@pytest.mark.parametrize("file,text,same,other", [
    ("a.ts", "function add(a, b) {\n  return a + b;\n}\n",
     ["function add(a,b){return a+b;}\n", "// new\nfunction add(\n  a, // one\n  b,\n) {\n\n  /* sum */\n  return a + b;\n}\n", "const x = 1;\r\n\r\nfunction add(a, b) {\r\n\treturn a + b;\r\n}\r\n"],
     ["function add(a, b) {\n  return a - b;\n}\n", "async function add(a, b) {\n  return a + b;\n}\n", "function add(a, b) {\n  return ab;\n}\n"]),
    ("a.ts", 'function add() {\n  say("a b");\n}\n', ['function add() { say( "a b" ); }\n'], ['function add() {\n  say("ab");\n}\n', 'function add() {\n  say("a  b");\n}\n', 'function add() {\n  // say("a b");\n}\n']),
    ("a.py", "def add(a):\n    if a:\n        log(a, 1)\n    return a\n",
     ['def add(a):\n  """Add."""\n  if a:  # why\n\n    log(\n        a,\n      1,\n    )\n  return a\n'],
     ["def add(a):\n    if a:\n        log(a, 1)\n        return a\n", "@cache\ndef add(a):\n    if a:\n        log(a, 1)\n    return a\n"]),
    ("a.py", "def add(a):\n    return (a,)\n", ["def add(a):\n    return (a, )\n"], ["def add(a):\n    return (a)\n"]),
    ("a.py", "def add(a):\n    return f(a)\n", ["def add(a):\n    return f(\n        a,\n    )\n"], ["def add(a):\n    return f(a, a)\n"]),
    ("a.go", "package a\n\nfunc add(a int) int {\n\treturn a\n}\n", ["package a\n\n// Add.\nfunc add(\n\ta int,\n) int {\n\treturn a // same\n}\n"], ["package a\n\nfunc add(a int) int {\n\treturn a + 1\n}\n"]),
    ("a.py", 'def add():\n    run(\n        """\n        age > 30\n        """\n    )\n', ['def add():\n    """Say what."""\n    # Why.\n    run("""\n        age > 30\n        """)\n'], ['def add():\n    run(\n        """\n        age > 0\n        """\n    )\n']),
    ("a.ts", "export const add = (href, host) => /^https?:\\/\\//.test(href) && !href.includes(host);\n", [], ["export const add = (href, host) => /^https?:\\/\\//.test(href);\n"]),
    ("a.rb", "def add(name)\n  name !~ /[#%]/ && name !~ %r{#x} && !banned?(name)\nend\n", [], ["def add(name)\n  name !~ /[#%]/ && name !~ %r{#x}\nend\n", "def add(name)\n  name !~ /[#%]/\nend\n"]),
    ("a.tsx", "function add() {\n  try { go(); } catch {}\n  return <div><b>{total}</b>{left}</div>;\n}\n",
     ["function add() {\n  try { go(); } catch {/* never */}\n  return <div>{/* sum */}<b>{total}</b>{/* rest */}{left}</div>;\n}\n", "function add() {\n  try { go(); } catch {}\n  return <div>\n    {/* sum\n        of all */}\n    <b>{total}</b>{left}</div>;\n}\n"], []),
    ("a.py", "@guarded\n@app.delete('/cart')\ndef add():\n    pass\n", ["@guarded\n# Called by the kiosk.\n\n@app.delete('/cart')\ndef add():\n    pass\n"], ["# Called by the kiosk.\n@app.delete('/cart')\ndef add():\n    pass\n"]),
    ("A.java", "class Cart {\n  @Guarded(1)\n  // Called by the kiosk.\n  @Delete\n  int add() {\n    return 1;\n  }\n}\n", ["class Cart {\n  @Guarded(1)\n  @Delete\n  int add() {\n    return 1;\n  }\n}\n"], ["class Cart {\n  // Called by the kiosk.\n  @Delete\n  int add() {\n    return 1;\n  }\n}\n"]),
    ("A.cs", 'class Cart {\n  [Authorize(Roles = "Admin")]\n  [HttpDelete]\n  int add() {\n    return 1;\n  }\n}\n', [], ["class Cart {\n  [HttpDelete]\n  int add() {\n    return 1;\n  }\n}\n"]),
    ("a.ts", 'class Cart {\n  @UseGuards(Admin)\n  @ApiOperation({\n    summary: "Adds",\n  })\n  @Post()\n  add() {\n    return 1;\n  }\n}\n', [], ['class Cart {\n  @ApiOperation({\n    summary: "Adds",\n  })\n  @Post()\n  add() {\n    return 1;\n  }\n}\n', 'class Cart {\n  @UseGuards(Admin)\n  @ApiOperation({\n    summary: "Puts",\n  })\n  @Post()\n  add() {\n    return 1;\n  }\n}\n']),  # A page of the API shows its summary.
    ("a.py", '@permission_required("cart",\n                     raise_exception=True)\ndef add():\n    return 1\n', ['@permission_required("cart", raise_exception=True)\ndef add():\n    return 1\n'], ["def add():\n    return 1\n"]),
    ("a.go", "package a\n\n//go:embed public/*\nvar add embed.FS\n", ["package a\n\n// What anyone may read.\n//go:embed public/*\nvar add embed.FS // all of it\n"], ["package a\n\n//go:embed public/* private/*\nvar add embed.FS\n"]),
    ("a.py", 'def add(user):\n    if user.is_superuser:\n        sql = """\ndelete\n"""\n        run(sql)\n', [], ['def add(user):\n    if user.is_superuser:\n        sql = """\ndelete\n"""\n    run(sql)\n']),
    ("a.py", "def add(a: int = 0):\n    x: int = 1\n    if a > {1: 2}[1]:\n        return a\n    elif (b := x):\n        a = b\n        x = 2\n    else:\n        a = 1\n    return a\n",
     ["def add(a: int = 0):\n    x: int = 1\n    if a > {1: 2}[1]: return a\n    elif (b := x): a = b; x = 2;\n    else: a = 1\n    return a\n"], ["def add(a: int = 0):\n    x: int = 1\n    if a > {1: 2}[1]: return a\n    elif (b := x): a = b\n    x = 2\n    if not b: a = 1\n    return a\n"]),
    ("a.ts", "const add = () => `a\nb`;\n", ["const add = () =>\n  // Two lines.\n  `a\nb`;\n", "const add = () => `a\r\nb`;\r\n"], ["const add = () => `a b`;\n", "const add = () => `a\n\nb`;\n", "const add = () => `a\n b`;\n"]),
    ("a.py", 'def add():\n    say("""a\nb""")\n', ['def add():\n    say(\n        """a\nb""",\n    )\n'], ['def add():\n    say("""a b""")\n', 'def add():\n    say("""a\n\nb""")\n']),
    ("a.go", "package a\n\nfunc add() string { return `a\nb` }\n", ["package a\n\nfunc add() string {\n\treturn `a\nb`\n}\n"], ["package a\n\nfunc add() string { return `a b` }\n"]),
    ("a.rb", "def add\n  say(<<~TEXT, 1)\n    a\n    b\n  TEXT\nend\n", ["def add\n  say( <<~TEXT, 1 )\n    a\n    b\n  TEXT\n\nend\n"], ["def add\n  say(<<~TEXT, 1)\n    a b\n  TEXT\nend\n", "def add\n  say(<<~TEXT, 1)\n    a\n\n    b\n  TEXT\nend\n"]),
])
def test_only_a_change_to_what_runs_counts(tmp_path, file, text, same, other):
    first = sha(tmp_path, file, text)
    assert [sha(tmp_path, file, one) for one in same] == [first] * len(same)
    assert first not in [sha(tmp_path, file, one) for one in other]


@pytest.mark.parametrize("file, text, noted, other", [
    ("order.blade.php", "<p>Order #{{ $order->number }}: {{ $order->total - $order->discount }}</p>\n", "{{-- What is left --}}\n<p>Order #{{ $order->number }}: {{ $order->total - $order->discount }}</p>\n", "<p>Order #{{ $order->number }}: {{ $order->total }}</p>\n"),
    ("page.php", "<p>#1 <?= $total // in cents\n?></p>\n", "<!-- Sum --><p>#1 <?= $total # cents\n?></p>\n", "<p>#1 <?= $sum // in cents\n?></p>\n"),
    ("a.erb", "<b><%= total %></b>\n", "<b><%# sum %><%= total %></b>\n", "<b><%= sum %></b>\n"), ("a.html", "<b>{{ total // 2 }}</b>\n", "{# half #}<b>{{ total // 2 }}</b>\n", "<b>{{ total // 3 }}</b>\n"),
    ("a.graphql", "type Query {\n  cart: Cart\n}\n", '"""What there is."""\ntype Query {\n  cart: Cart # one\n}\n', "type Query {\n  cart: [Cart]\n}\n"),
    ("a.lua", "return a - b\n", "--[[ Less.\n]]\nreturn a - b -- less\n", "return a - c\n"), ("a.hs", "add a b = a + b\n", "{- Sum. -}\nadd a b = a + b -- sum\n", "add a b = a - b\n"), ("a.R", "a <- 1\n", "# One\na <- 1\n", "a <- 2\n")])
def test_every_language_has_its_own_comments(tmp_path, file, text, noted, other):
    hashes = []
    for one in (text, noted, other):
        write(tmp_path, {file: one})
        hashes.append(places.find(places.Files(tmp_path), file).sha)
    assert hashes[0] == hashes[1] != hashes[2]


@pytest.mark.parametrize("suffix, text", [
    (".ts", 'a(`${b(`//`)}/${c ? "//" : `d`}`); «// why»'), (".ts", 'a(`${b.map((c) => { return { d: "}" }; })}//`); «// why»'), (".js", 'a("b \\\n//c"); «// why»'),
    (".go", "a(`\\`) «// why»"), (".go", "//go:embed b/* c/*\nvar a embed.FS «// why»"), (".go", "«//go:generate b»\n«// go:embed b»"), (".cpp", 'a(R"b(" //)b"); «// why»'), (".c", "a('\\'', '\"'); «// why»"),
    (".rs", 'a(r#"//"b"#); «// why»'), (".rs", "«/* a /* b */ c */» d();"), (".rs", 'a("b\n//c"); «// why»'), (".rs", "a::<'b>('\"'); «// '»"),
    (".cs", 'a($"{b["//"]}"); «// why»'), (".cs", 'a(@"b:\\"); «// why»'), (".cs", 'a($@"{b["//"]}\\"); «// why»'), (".cs", 'a("""{ "b": "//" }"""); «// why»'),
    (".kt", 'a("${b["//"]}") «// why»'), (".swift", 'a("\\(b["//"] ?? "")") «// why»'), (".swift", 'a(#"\\"//"#) «// why»'), (".dart", "a('${b['//']}'); «// why»"), (".java", 'a("""\n  "//"\n  """); «// why»'),
    (".php", "<?php a('<?xml version=\"1.0\"?>'); «# why»"), (".php", "<?php @a(); «/* ?> */» b('it'); «# why» ?><p># it's</p>"), (".php", '<?php a("{$b["#"]}"); «# why»'), (".php", "<?php a('b\n# c'); «# why»"), (".php", '<?php a(<<<"X"\n# b\nX); «# why»'),
    (".rb", "a.split /#/ «# why»"), (".rb", 'a "#{b["c#d"]}" «# why»'), (".rb", 'a = %(<b href="#">) «# why»'), (".rb", "a = %r{\n  [#] \\}\n}x «# why»"), (".rb", "a = /\n  [#/]\n/x «# why»"), (".rb", "a = $' «# '»"), (".rb", "a == ?# «# why»"),
    (".rb", "a <<-'end;', \"#\" «# why»\n  # b\n  end\nend;\n«# why»"), (".rb", "a %w[# b] «# why»"), (".ex", 'a("#{b("#")}") «# why»'), (".ex", 'a("b\n # c") «# why»'), (".ex", 'a = ?"\n«# why "b"»\nc'), (".ex", 'a =~ ~r/"/\n«# why»\nb "c"'), (".ex", 'a ~s(b "c)\n«# why»\nd "e"'),
    (".rb", "a \"#{b.gsub(/\"/, '')}\"\n«# why»\nc \"d\""), (".rb", "a = %|(#b| «# why»"), (".rb", 'a = %![(]#! «# why»'), (".js", 'a(`${b.replace(/`/g, "")}`);\n«// why»\nc(`d`)'),
    (".py", 'a(f"{b["#"]}") «# why»'), (".py", 'a("b \\\n#c") «# why»'), (".py", 'a = 1\n«"why"»\nb = (\n"c"\n)'), (".py", 'a = \\\n"b"'),
    (".sh", "a '\n# b\n' «# why»"), (".sh", "a;«# don't»\nb '# c'"), (".sh", 'a "$(b "# c")" «# why»'), (".sh", "a <<'X' «# why»\n# b\nX\n«# why»"), (".sh", 'a \\" «# why"»'), (".sh", "a $'\\' # b' «# why»"), (".sql", "select '--' «-- why»")])
def test_a_comment_is_told_from_what_looks_like_one(suffix, text):
    left = re.sub("«([^»]*)»", lambda comment: re.sub(r"[^\n]", " ", comment[1]), text)
    assert forge.line_mutants.code(re.sub("[«»]", "", text), suffix, strings=True) == left


@pytest.mark.parametrize("suffix, text, bare", [
    (".rb", "a %w[b (], ?), %|(c|, %![{]!, %q{d}", "a %w[___], ?_, %|__|, %!___!, %q{_}"), (".ex", 'a ~w[b (], ?), ~r/"/i, ~s({)', "a ~w[___], ?_, ~r/_/i, ~s(_)")])
def test_a_text_keeps_its_brackets_and_covers_those_in_it(suffix, text, bare):
    assert forge.line_mutants.code(text, suffix) == bare


def test_a_comment_that_nothing_closes_is_read_at_once():
    """Where comments stand within each other, each one below it doubled the time."""
    read = "import sys; sys.path.insert(0, sys.argv[1]); from forge.testing import line_mutants as read; [read.code('/* ' + '/* a */ ' * 60, one) for one in ('.rs', '.swift', '.kt', '.scala', '.dart')]"
    subprocess.run([sys.executable, "-c", read, str(SCRIPT.parent)], check=True, timeout=60)


def test_a_hash_stays_the_same_from_one_release_to_the_next(tmp_path):
    """Every record in every project goes stale when one of these changes: raise the record's version then."""
    assert [sha(tmp_path, "a.ts", TS, "addItem"), sha(tmp_path, "a.py", PY), sha(tmp_path, "a.rb", RB)] == ["94b3b88b4fd7d0ba", "ababd34f448837d9", "6d12450d090bc784"]


def test_what_became_of_saved_code_is_said(tmp_path):
    write(tmp_path, {"src/a.ts": TS})
    files = places.Files(tmp_path)
    saved = {cited: places.saved(files, cited) for cited in ("src/a.ts#addItem", "src/a.ts#L23-L30", "src/a.ts#total")}

    def seen(cited):
        return places.compare(places.Files(tmp_path), cited, saved[cited])

    assert {seen(cited).state for cited in saved} == {"same"}
    write(tmp_path, {"src/a.ts": "// more\nconst one = 1;\n" + TS.replace("a + b", "a - b")})
    assert [seen(cited)[:2] for cited in saved] == [("same", ""), ("moved", "now src/a.ts#L25-L32"), ("changed", "")]
    write(tmp_path, {"src/a.ts": TS.replace("addItem", "addOne").replace("db.all()", "db.none()")})
    assert [seen(cited)[:2] for cited in saved] == [("gone", "src/a.ts defines no addItem."), ("changed", ""), ("same", "")]
    (tmp_path / "src/a.ts").unlink()
    assert [seen(cited)[:2] for cited in saved] == [("gone", "src/a.ts is not there.")] * 3


TWINS = "def add(a, b):\n    if a:\n        return None\n    return a + b\n\n\ndef take(a, b):\n    if b:\n        return None\n    return a - b\n"


@pytest.mark.parametrize("cited, now, seen", [
    ("sums.py#L9", f"import math\n\n{TWINS}", ("moved", "now sums.py#L11")),
    ("sums.py#L9", TWINS.replace("    if a:", "\n" * 6 + "    if a:"), ("moved", "now sums.py#L15")),  # Its twin stands on its old line now.
    ("sums.py#L3", TWINS.replace("        return None", "        return 0", 1), ("changed", "")),  # Its twin says still what it said.
    ("sums.py#L3", f"\n{TWINS.replace('        return None', '        return 0', 1)}", ("changed", "")),
    ("sums.py#L3", TWINS.replace("        return None\n    return a - b", "        return 0"), ("same", "")),
    ("sums.py#L4", f"\n{TWINS}\n\ndef more(a, b):\n    return a + b\n", ("changed", "")),  # Which of the two it was, nobody can say.
    ("sums.py#L10", f"{TWINS}\n\ndef less(a, b):\n    return a - b\n", ("same", ""))])
def test_a_line_is_told_from_another_that_says_the_same(tmp_path, cited, now, seen):
    write(tmp_path, {"sums.py": TWINS})
    saved = places.saved(places.Files(tmp_path), cited)
    write(tmp_path, {"sums.py": now})
    assert places.compare(places.Files(tmp_path), cited, saved)[:2] == seen


@pytest.mark.parametrize("file, text, now, moved", [
    ("a.ts", "f();\nconst total = add(one, two);\nsave(total);\ng();\n", "f();\nconst total = add(\n  one,\n  two, // both\n);\n\nsave(total);\ng();\n", "a.ts#L2-L7"),
    ("a.py", "f()\nif total(one, two):\n    save(total)\ng()\n", "f()\nif total(\n    one,\n    two,\n):\n    save(total)\ng()\n", "a.py#L2-L6"),
    ("a.rs", "f();\nlet total = one\n    .add(two)\n    .save();\ng();\n", "f();\n\nlet total = one.add(two).save();\ng();\n", "a.rs#L3")])
def test_lines_that_are_laid_out_in_another_way_have_only_moved(tmp_path, file, text, now, moved):
    write(tmp_path, {file: text})
    cited = f"{file}#L2-L{text.count(chr(10)) - 1}"
    saved = places.saved(places.Files(tmp_path), cited)
    write(tmp_path, {file: now})
    assert places.compare(places.Files(tmp_path), cited, saved)[:2] == ("moved", f"now {moved}")


def test_a_name_that_finds_other_code_now_is_told(tmp_path):
    held = "class Cart:\n    def add(self, count):\n        return count < 11\n"
    write(tmp_path, {"cart.py": held})
    kept = places.saved(places.Files(tmp_path), "cart.py#add")
    write(tmp_path, {"cart.py": f"def add(item):\n    return Cart().add(1)\n\n\n{held}"})
    seen = places.compare(places.Files(tmp_path), "cart.py#add", kept)
    assert (seen.state, seen.why) == ("taken", "cart.py#add finds other code now, on line 1: what was recorded is cart.py#Cart.add")
    assert places.compare(places.Files(tmp_path), "cart.py#Cart.add", kept).state == "same"


def test_code_that_moved_to_another_file_is_found_again(tmp_path):
    write(tmp_path, {"src/a.ts": TS})
    saved = {cited: places.saved(places.Files(tmp_path), cited) for cited in ("src/a.ts#addItem", "src/a.ts#L23-L30")}
    (tmp_path / "src/a.ts").unlink()
    write(tmp_path, {"lib/a.ts": "const first = 1;\n" + TS, "lib/b.ts": "export const addItem = 1;\n"})
    names = ["lib/a.ts", "lib/b.ts"]
    assert [places.elsewhere(places.Files(tmp_path), names, cited, saved[cited]) for cited in saved] == ["lib/a.ts#addItem", "lib/a.ts#L24-L31"]
    assert places.elsewhere(places.Files(tmp_path), names[1:], "src/a.ts#addItem", saved["src/a.ts#addItem"]) is None
