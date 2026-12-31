"""What test runners print when tests fail, and which cited tests are told from it: never one that passed."""

from __future__ import annotations

import pytest

from adopt_support import forge
from test_undo import write

CART_JS = """describe("cart", () => {
  it("adds a product", () => {
    assert.equal(add(1), 2);
  });
  it("adds a product twice", () => {});
  describe("coupons", () => {
    it("takes one", () => {
      assert.ok(take());
    });
  });
});
it("alone", () => {});
"""
ORDER_JS = """describe("order", () => {
  it("adds a product", () => {});
  it("pays", () => {});
});
"""
JS = {"tests/cart.test.js": CART_JS, "tests/order.test.js": ORDER_JS}
JS_FAILED = ["tests/cart.test.js#adds a product", "tests/cart.test.js#takes one", "tests/cart.test.js#coupons", "tests/cart.test.js#cart", "tests/cart.test.js", "tests/cart.test.js#L2-L4"]
JS_PASSED = ["tests/cart.test.js#adds a product twice", "tests/cart.test.js#alone", "tests/cart.test.js#L5", "tests/order.test.js#adds a product", "tests/order.test.js#pays", "tests/order.test.js"]

PY = {"tests/test_cart.py": """import unittest


def test_add():
    assert add(1) == 2


def test_add_twice():
    pass


class CartTest(unittest.TestCase):
    def test_add(self):
        pass

    def test_total(self):
        self.assertEqual(total(), 1)
""", "tests/test_order.py": "import unittest\n\n\nclass CartTest(unittest.TestCase):\n    def test_total(self):\n        pass\n"}
RUST = {"src/db/mod.rs": "pub fn add() {}\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn add() {}\n\n    #[test]\n    fn add_twice() {\n        assert_eq!(1, 2);\n    }\n}\n",
        "src/db/stream.rs": "#[cfg(test)]\nmod tests {\n    #[test]\n    fn add() {\n        assert_eq!(1, 2);\n    }\n}\n", "tests/cli.rs": "#[test]\nfn add() {}\n\n#[test]\nfn completions() {\n    assert!(false);\n}\n"}
RUST_FAILED = ["src/db/stream.rs#tests.add", "src/db/mod.rs#tests.add_twice", "tests/cli.rs#completions", "src/db/stream.rs", "tests/cli.rs"]
RUST_PASSED = ["src/db/mod.rs#tests.add", "tests/cli.rs#add"]
GO = {"api/cart_test.go": "package api\n\nfunc TestAdd(t *testing.T) {\n\tt.Run(\"adds a product\", func(t *testing.T) { check(t) })\n\tt.Run(\"adds a product twice\", func(t *testing.T) {})\n}\n\nfunc TestAddTwice(t *testing.T) { t.Log(\"fine\") }\n",
      "auth/cart_test.go": "package auth\n\nfunc TestAdd(t *testing.T) {\n\tt.Run(\"adds a product\", func(t *testing.T) {})\n}\n"}
GO_FAILED, GO_PASSED = ["api/cart_test.go#TestAdd", "api/cart_test.go#adds a product", "api/cart_test.go"], ["api/cart_test.go#adds a product twice", "api/cart_test.go#TestAddTwice", "auth/cart_test.go#TestAdd", "auth/cart_test.go#adds a product", "auth/cart_test.go"]
RSPEC = {"spec/cart_spec.rb": "RSpec.describe Cart do\n  it \"adds a product\" do\n    expect(add).to eq 2\n  end\n  it \"adds a product twice\" do\n  end\n  context \"with a coupon\" do\n    it(\"takes one\") { expect(take).to eq 1 }\n  end\nend\n",
         "spec/order_spec.rb": "RSpec.describe Order do\n  it \"adds a product\" do\n  end\nend\n"}
RSPEC_FAILED = ["spec/cart_spec.rb#adds a product", "spec/cart_spec.rb#takes one", "spec/cart_spec.rb#with a coupon", "spec/cart_spec.rb"]
RSPEC_PASSED = ["spec/cart_spec.rb#adds a product twice", "spec/order_spec.rb#adds a product", "spec/order_spec.rb"]
RAILS = {"test/cart_test.rb": "class CartTest < ActiveSupport::TestCase\n  test \"adds a product\" do\n    assert_equal 1, 2\n  end\n\n  test \"adds a product twice\" do\n  end\n\n  def test_total\n    raise \"boom\"\n  end\nend\n",
         "test/order_test.rb": "class OrderTest < ActiveSupport::TestCase\n  test \"adds a product\" do\n  end\nend\n"}
RAILS_FAILED, RAILS_PASSED = ["test/cart_test.rb#adds a product", "test/cart_test.rb#test_total", "test/cart_test.rb"], ["test/cart_test.rb#adds a product twice", "test/order_test.rb#adds a product", "test/order_test.rb"]
JAVA = {"src/test/java/shop/CartTest.java": "package shop;\n\nclass CartTest {\n    @Test\n    void adds() {\n        assertEquals(1, 2);\n    }\n\n    @Test\n    void addsTwice() {\n    }\n}\n",
        "src/test/java/shop/OrderTest.java": "package shop;\n\nclass OrderTest {\n    @Test\n    void adds() {\n    }\n}\n"}
JAVA_FAILED, JAVA_PASSED = ["src/test/java/shop/CartTest.java#CartTest.adds", "src/test/java/shop/CartTest.java#adds", "src/test/java/shop/CartTest.java"], ["src/test/java/shop/CartTest.java#CartTest.addsTwice", "src/test/java/shop/OrderTest.java#adds", "src/test/java/shop/OrderTest.java"]
PHP = {"tests/Unit/CartTest.php": "<?php\n\nfinal class CartTest extends TestCase\n{\n    public function testAdds(): void\n    {\n        $this->assertSame(1, 2);\n    }\n\n    public function testAddsTwice(): void\n    {\n    }\n}\n",
       "tests/Feature/CartTest.php": "<?php\n\nfinal class CartTest extends TestCase\n{\n    public function testAdds(): void\n    {\n    }\n}\n"}
PHP_FAILED, PHP_PASSED = ["tests/Unit/CartTest.php#CartTest.testAdds", "tests/Unit/CartTest.php"], ["tests/Unit/CartTest.php#testAddsTwice", "tests/Feature/CartTest.php#testAdds", "tests/Feature/CartTest.php"]
PEST = {"tests/Unit/CartTest.php": "<?php\n\nit('adds a product', function () {\n    expect(1)->toBe(2);\n});\n\nit('adds a product twice', function () {\n});\n", "tests/Feature/CartTest.php": "<?php\n\nit('adds a product', function () {\n});\n"}
PEST_FAILED, PEST_PASSED = ["tests/Unit/CartTest.php#adds a product", "tests/Unit/CartTest.php"], ["tests/Unit/CartTest.php#adds a product twice", "tests/Feature/CartTest.php#adds a product", "tests/Feature/CartTest.php"]
NET = {"UnitTest1.cs": "namespace Shop.Tests;\n\npublic class CartTests\n{\n    [Fact]\n    public void Adds()\n    {\n        Assert.Equal(1, 2);\n    }\n\n    [Theory]\n    [InlineData(1)]\n    public void Takes(int n) => Assert.Equal(1, n);\n\n    [Fact]\n    public void AddsTwice()\n    {\n    }\n}\n"}
SWIFT = {"Tests/ShopTests/CartTests.swift": "final class CartTests: XCTestCase {\n    func testAdds() {\n        XCTAssertEqual(1, 2)\n    }\n\n    func testAddsTwice() {\n    }\n}\n"}
SWIFT_TESTING = {"Tests/ShopTests/CartTests.swift": "@Suite struct CartTests {\n    @Test(\"adds a product\") func adds() {\n        #expect(1 == 2)\n    }\n\n    @Test func addsTwice() {\n    }\n}\n"}
ELIXIR = {"test/shop_test.exs": "defmodule ShopTest do\n  use ExUnit.Case\n\n  describe \"cart\" do\n    test \"adds a product\" do\n      assert 1 == 2\n    end\n\n    test \"adds a product twice\" do\n    end\n  end\nend\n"}
DART = {"test/cart_test.dart": "void main() {\n  group('cart', () {\n    test('adds a product', () {\n      expect(1, 2);\n    });\n    test('adds a product twice', () {});\n  });\n}\n"}
ONE = "adds a product", "adds a product twice"

CASES = {
    "jest": (JS, JS_FAILED, JS_PASSED, """
FAIL tests/cart.test.js (5.2 s)
  ● cart › adds a product

    Expected: 2
    > 3 |     assert.equal(add(1), 2);

      at Object.equal (tests/cart.test.js:3:12)

  ● cart › coupons › takes one

    cannot takes one

      at Object.<anonymous> (tests/cart.test.js:8:14)

PASS tests/order.test.js
Tests:       2 failed, 4 passed, 6 total"""),
    "jest --verbose": (JS, JS_FAILED, JS_PASSED, """
FAIL tests/cart.test.js
  ✓ alone
  cart
    ✕ adds a product (3 ms)
    ✓ adds a product twice (1 ms)
    coupons
      ✕ takes one

  ● cart › adds a product

    thrown: "Exceeded timeout of 5 ms for a test."

  ● cart › coupons › takes one

    cannot takes one

PASS tests/order.test.js
  order
    ✓ adds a product
    ✓ pays"""),
    "vitest": (JS, JS_FAILED, JS_PASSED, """
 ❯ tests/cart.test.js (4 tests | 2 failed) 37ms
   ❯ cart (3)
     × adds a product 11ms
     ❯ coupons (1)
       × takes one 4ms
 ✓ tests/order.test.js (2 tests) 10ms

⎯⎯⎯⎯⎯⎯⎯ Failed Tests 2 ⎯⎯⎯⎯⎯⎯⎯

 FAIL  tests/cart.test.js > cart > adds a product
AssertionError: 1 == 2
 ❯ tests/cart.test.js:3:12
      5|   it("adds a product twice", () => {});
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[1/2]⎯

 FAIL  tests/cart.test.js > cart > coupons > takes one
Error: cannot takes one
 ❯ tests/cart.test.js:8:14"""),
    "mocha": (JS, JS_FAILED, JS_PASSED, """
  ✔ alone
  cart
    1) adds a product
    ✔ adds a product twice
    coupons
      2) takes one

  order
    ✔ adds a product
    ✔ pays

  4 passing (158ms)
  2 failing

  1) cart
       adds a product:

      AssertionError [ERR_ASSERTION]: 1 == 2
      at Context.<anonymous> (tests/cart.test.js:3:12)
      at process.processImmediate (node:internal/timers:504:21)

  2) cart
       coupons
         takes one:
     Error: cannot takes one
      at Context.<anonymous> (tests/cart.test.js:8:14)"""),
    "jasmine": (JS, JS_FAILED, JS_PASSED, """
Failures:
1) cart coupons takes one
  Message:
    Error: cannot takes one
  Stack:
        at UserContext.<anonymous> (/work/shop/tests/cart.test.js:8:14)
        at <Jasmine>

2) cart adds a product
  Message:
    AssertionError: 1 == 2
  Stack:
        at UserContext.<anonymous> (/work/shop/tests/cart.test.js:3:12)

6 specs, 2 failures"""),
    "karma": (JS, JS_FAILED, JS_PASSED, """
Chrome Headless 120.0.0.0 (Mac OS 10.15.7) cart adds a product FAILED
\tError: Expected 1 to equal 2.
\t    at UserContext.<anonymous> (tests/cart.test.js:3:12)
Chrome Headless 120.0.0.0 (Mac OS 10.15.7) cart coupons takes one FAILED
\tError: cannot takes one
\t    at UserContext.<anonymous> (tests/cart.test.js:8:14)
Chrome Headless 120.0.0.0 (Mac OS 10.15.7): Executed 6 of 6 (2 FAILED) (0.01 secs / 0.002 secs)"""),
    "node --test": (JS, JS_FAILED, JS_PASSED, """
▶ cart
  ✖ adds a product (9.515041ms)
  ✔ adds a product twice (0.119584ms)
  ▶ coupons
    ✖ takes one (0.2ms)
  ✖ coupons (0.3ms)
✖ cart (10.408125ms)
✔ alone (0.1ms)
ℹ fail 2

✖ failing tests:

test at tests/cart.test.js:2:3
✖ adds a product (9.515041ms)
  AssertionError [ERR_ASSERTION]: 1 == 2
      at TestContext.<anonymous> (file:///work/shop/tests/cart.test.js:3:12)

test at tests/cart.test.js:7:5
✖ takes one (0.2ms)
  Error: cannot takes one"""),
    "bun": (JS, JS_FAILED, JS_PASSED, """
bun test v1.3.0

tests/cart.test.js:
(pass) alone [0.10ms]
error: expect(received).toBe(expected)
      at <anonymous> (/work/shop/tests/cart.test.js:3:12)
(fail) cart > adds a product [0.50ms]
(pass) cart > adds a product twice [0.02ms]
      at <anonymous> (/work/shop/tests/cart.test.js:8:14)
(fail) cart > coupons > takes one [0.10ms]

tests/order.test.js:
(pass) order > adds a product [0.10ms]"""),
    "playwright": (JS, JS_FAILED, JS_PASSED, """
Running 6 tests using 1 worker
  ✘  1 [chromium] › tests/cart.test.js:2:3 › cart › adds a product (105ms)
  ✓  2 [chromium] › tests/order.test.js:2:3 › order › adds a product (5ms)
  ✘  3 [chromium] › tests/cart.test.js:7:5 › cart › coupons › takes one (15ms)

  1) [chromium] › tests/cart.test.js:2:3 › cart › adds a product ───────────────────────────
    Error: expect(received).toBe(expected)
        at /work/shop/tests/cart.test.js:3:12

  2 failed"""),
    "tape": ({"test/cart.js": 'test("adds a product", (t) => {\n  t.equal(add(1), 2, "sum is right");\n});\ntest("adds a product twice", (t) => t.end());\n'}, [f"test/cart.js#{ONE[0]}"], [f"test/cart.js#{ONE[1]}"], """
TAP version 13
# adds a product
not ok 1 sum is right
  ---
    operator: equal
    at: Test.<anonymous> (/work/shop/test/cart.js:2:5)
  ...
# adds a product twice
ok 2 same

# tests 2
# pass  1
# fail  1"""),
    "bats": ({"test/cart.bats": '@test "adds a product" {\n  false\n}\n\n@test "adds a product twice" {\n  true\n}\n'}, ["test/cart.bats#L1-L3", "test/cart.bats"], ["test/cart.bats#L5-L7"], """
1..2
not ok 1 adds a product
# (in test file test/cart.bats, line 2)
#   `false' failed
ok 2 adds a product twice"""),
    "deno": ({"cart_test.ts": 'Deno.test("adds a product", () => {\n  assertEquals(1, 2);\n});\nDeno.test("adds a product twice", () => {});\n'}, [f"cart_test.ts#{ONE[0]}", "cart_test.ts"], [f"cart_test.ts#{ONE[1]}"], """
running 2 tests from ./cart_test.ts
adds a product ... FAILED (75ms)
adds a product twice ... ok (134µs)

 ERRORS

adds a product => ./cart_test.ts:1:6
error: Error: not equal
    at file:///work/shop/cart_test.ts:2:3

 FAILURES

adds a product => ./cart_test.ts:1:6

FAILED | 1 passed | 1 failed (196ms)"""),
    "pytest": (PY, ["tests/test_cart.py#test_add", "tests/test_cart.py#CartTest.test_total", "tests/test_cart.py", "tests/test_cart.py#CartTest"], ["tests/test_cart.py#test_add_twice", "tests/test_cart.py#CartTest.test_add", "tests/test_order.py#CartTest.test_total", "tests/test_order.py"], """
tests/test_cart.py F..F                                                  [ 80%]
tests/test_order.py .                                                    [100%]
=================================== FAILURES ===================================
___________________________________ test_add ___________________________________
E       AssertionError: test_add_twice says no
tests/test_cart.py:5: AssertionError
=========================== short test summary info ============================
FAILED tests/test_cart.py::test_add - AssertionError: test_add_twice says no
FAILED tests/test_cart.py::CartTest::test_total - AssertionError: 2 != 1
========================= 2 failed, 3 passed in 0.10s ========================="""),
    "pytest -v": (PY, ["tests/test_cart.py#test_add"], ["tests/test_cart.py#test_add_twice", "tests/test_cart.py#CartTest.test_add"], """
tests/test_cart.py::test_add FAILED                                      [ 20%]
tests/test_cart.py::test_add_twice PASSED                                [ 40%]
tests/test_cart.py::CartTest::test_add PASSED                            [ 60%]"""),
    "unittest -v": (PY, ["tests/test_cart.py#CartTest.test_total", "tests/test_cart.py#test_total", "tests/test_cart.py"], ["tests/test_cart.py#CartTest.test_add", "tests/test_order.py#CartTest.test_total", "tests/test_order.py"], """
test_add (tests.test_cart.CartTest.test_add) ... ok
test_total (tests.test_cart.CartTest.test_total) ... FAIL
test_total (tests.test_order.CartTest.test_total) ... ok

======================================================================
FAIL: test_total (tests.test_cart.CartTest.test_total)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/work/shop/tests/test_cart.py", line 17, in test_total
AssertionError: 2 != 1

Ran 3 tests in 0.025s

FAILED (failures=1)"""),
    "unittest before Python 3.11": (PY, ["tests/test_cart.py#CartTest.test_total"], ["tests/test_order.py#CartTest.test_total"], "FAIL: test_total (tests.test_cart.CartTest)\n"),
    "cargo": (RUST, RUST_FAILED, RUST_PASSED, """
     Running unittests src/main.rs (target/debug/deps/nav-98dc1b4873c994f1)

running 3 tests
test db::tests::add ... ok
test db::stream::tests::add ... FAILED
test db::tests::add_twice ... FAILED

failures:

---- db::stream::tests::add stdout ----

thread 'db::stream::tests::add' (293482379) panicked at src/db/stream.rs:5:9:
assertion `left == right` failed

---- db::tests::add_twice stdout ----
Error: "no place is named here"

failures:
    db::stream::tests::add
    db::tests::add_twice

test result: FAILED. 1 passed; 2 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.07s

     Running tests/cli.rs (target/debug/deps/cli-158f76c06682359d)

running 2 tests
test add ... ok
test completions ... FAILED"""),
    "cargo -q": (RUST, RUST_FAILED, RUST_PASSED, """
running 3 tests
db::stream::tests::add --- FAILED
db::tests::add_twice --- FAILED
.
failures:

failures:
    db::stream::tests::add
    db::tests::add_twice

running 2 tests
completions --- FAILED
."""),
    "cargo nextest": (RUST, RUST_FAILED, RUST_PASSED, """
        PASS [   0.004s] (1/5) nav db::tests::add
        FAIL [   0.005s] (2/5) nav db::stream::tests::add
        FAIL [   0.005s] (3/5) nav db::tests::add_twice
        PASS [   0.004s] (4/5) nav::cli add
        FAIL [   0.005s] (5/5) nav::cli completions
     Summary [   0.006s] 5 tests run: 2 passed, 3 failed, 0 skipped"""),
    "go test": (GO, GO_FAILED, GO_PASSED, """
--- FAIL: TestAdd (0.00s)
    --- FAIL: TestAdd/adds_a_product (0.00s)
        helpers_test.go:9: not equal
FAIL
FAIL\texample.com/shop/api\t0.592s
ok  \texample.com/shop/auth\t0.579s
FAIL"""),
    "go test -v": (GO, GO_FAILED, GO_PASSED, """
=== RUN   TestAdd
=== RUN   TestAdd/adds_a_product
    cart_test.go:4: not equal
=== RUN   TestAdd/adds_a_product_twice
--- FAIL: TestAdd (0.00s)
    --- FAIL: TestAdd/adds_a_product (0.00s)
    --- PASS: TestAdd/adds_a_product_twice (0.00s)
=== RUN   TestAddTwice
    cart_test.go:8: fine
--- PASS: TestAddTwice (0.00s)
FAIL
FAIL\texample.com/shop/api\t1.260s
=== RUN   TestAdd
--- PASS: TestAdd (0.00s)
ok  \texample.com/shop/auth\t1.479s"""),
    "go test -json": (GO, GO_FAILED, GO_PASSED, """
{"Action":"output","Package":"example.com/shop/api","Test":"TestAdd","Output":"--- FAIL: TestAdd (0.00s)\\n"}
{"Time":"2026-12-24T00:26:41Z","Action":"fail","Package":"example.com/shop/api","Test":"TestAdd/adds_a_product","Elapsed":0}
{"Time":"2026-12-24T00:26:41Z","Action":"fail","Package":"example.com/shop/api","Test":"TestAdd","Elapsed":0}
{"Action":"output","Package":"example.com/shop/api","Test":"TestAddTwice","Output":"    cart_test.go:8: fine\\n"}
{"Time":"2026-12-24T00:26:41Z","Action":"pass","Package":"example.com/shop/auth","Test":"TestAdd","Elapsed":0}"""),
    "rspec": (RSPEC, RSPEC_FAILED, RSPEC_PASSED, """
F.F.

Failures:

  1) Cart adds a product
     Failure/Error: expect(add).to eq 2
     # ./spec/cart_spec.rb:3:in `block (2 levels) in <top (required)>'

  2) Cart with a coupon takes one
     Failure/Error: expect(take).to eq 1
     # ./spec/cart_spec.rb:8:in `block (3 levels) in <top (required)>'

4 examples, 2 failures

Failed examples:

rspec ./spec/cart_spec.rb:2 # Cart adds a product
rspec ./spec/cart_spec.rb:8 # Cart with a coupon takes one"""),
    "minitest": (RAILS, RAILS_FAILED, RAILS_PASSED, """
  1) Failure:
CartTest#test_adds_a_product [test/cart_test.rb:3]:
Expected: 1
  Actual: 2

  2) Error:
CartTest#test_total:
RuntimeError: boom
    test/cart_test.rb:10:in `test_total'

4 runs, 3 assertions, 1 failures, 1 errors, 0 skips"""),
    "rails test": (RAILS, RAILS_FAILED, RAILS_PASSED, """
Failure:
CartTest#test_adds_a_product [test/cart_test.rb:3]:
Expected: 1
  Actual: 2

bin/rails test test/cart_test.rb:2

Error:
CartTest#test_total:
RuntimeError: boom
    test/cart_test.rb:10:in `test_total'"""),
    "maven": (JAVA, JAVA_FAILED, JAVA_PASSED, """
[ERROR] Tests run: 2, Failures: 1, Errors: 0, Skipped: 0, Time elapsed: 0.05 s <<< FAILURE! -- in shop.CartTest
[ERROR] shop.CartTest.adds -- Time elapsed: 0.01 s <<< FAILURE!
org.opentest4j.AssertionFailedError: expected: <1> but was: <2>
\tat shop.CartTest.adds(CartTest.java:6)
[INFO] Results:
[ERROR] Failures:
[ERROR]   CartTest.adds:6 expected: <1> but was: <2>
[ERROR] Tests run: 3, Failures: 1, Errors: 0, Skipped: 0"""),
    "gradle": (JAVA, JAVA_FAILED, JAVA_PASSED, """
> Task :test FAILED

CartTest > adds() FAILED
    org.opentest4j.AssertionFailedError at CartTest.java:6

3 tests completed, 1 failed"""),
    "phpunit": (PHP, PHP_FAILED, PHP_PASSED, """
There was 1 failure:

1) Tests\\Unit\\CartTest::testAdds with data set "two" (2)
Failed asserting that 2 is identical to 1.

/work/shop/tests/Unit/CartTest.php:7

FAILURES!
Tests: 3, Assertions: 1, Failures: 1."""),
    "pest": (PEST, PEST_FAILED, PEST_PASSED, """
   FAIL  Tests\\Unit\\CartTest
  ⨯ it adds a product                                                    0.01s
  ✓ it adds a product twice

   PASS  Tests\\Feature\\CartTest
  ✓ it adds a product

   FAILED  Tests\\Unit\\CartTest > it adds a product
  Failed asserting that 1 is identical to 2.

  at tests/Unit/CartTest.php:4

  Tests:    1 failed, 2 passed (3 assertions)"""),
    "dotnet test": (NET, ["UnitTest1.cs#CartTests.Adds", "UnitTest1.cs#Takes", "UnitTest1.cs"], ["UnitTest1.cs#CartTests.AddsTwice"], """
[xUnit.net 00:00:04.11]     Shop.Tests.CartTests.Takes(n: 2) [FAIL]
  Failed Shop.Tests.CartTests.Takes(n: 2) [37 ms]
  Error Message:
   Assert.Equal() Failure: Values differ
  Stack Trace:
     at Shop.Tests.CartTests.Takes(Int32 n) in /work/shop/UnitTest1.cs:line 13
  Failed Shop.Tests.CartTests.Adds [< 1 ms]
  Error Message:
   Assert.Equal() Failure: Values differ
Failed!  - Failed:     2, Passed:     2, Skipped:     0, Total:     4, Duration: 345 ms - shop.dll (net11.0)"""),
    "xctest": (SWIFT, ["Tests/ShopTests/CartTests.swift#CartTests.testAdds", "Tests/ShopTests/CartTests.swift"], ["Tests/ShopTests/CartTests.swift#testAddsTwice"], """
Test Case '-[ShopTests.CartTests testAdds]' started.
/work/shop/Tests/ShopTests/CartTests.swift:3: error: -[ShopTests.CartTests testAdds] : XCTAssertEqual failed: ("1") is not equal to ("2")
Test Case '-[ShopTests.CartTests testAdds]' failed (0.002 seconds).
Test Case '-[ShopTests.CartTests testAddsTwice]' passed (0.000 seconds)."""),
    "swift testing": (SWIFT_TESTING, ["Tests/ShopTests/CartTests.swift#adds"], ["Tests/ShopTests/CartTests.swift#addsTwice"], """
✘ Test "adds a product" recorded an issue at CartTests.swift:3:9: Expectation failed: (1 → 1) == 2
✘ Test "adds a product" failed after 0.001 seconds with 1 issue.
✔ Test addsTwice() passed after 0.001 seconds.
✘ Suite CartTests failed after 0.001 seconds with 1 issue.
✘ Test run with 2 tests in 1 suite failed after 0.002 seconds with 1 issue."""),
    "mix test": (ELIXIR, [f"test/shop_test.exs#{ONE[0]}", "test/shop_test.exs"], [f"test/shop_test.exs#{ONE[1]}"], """
  1) test cart adds a product (ShopTest)
     test/shop_test.exs:5
     Assertion with == failed
     code:  assert 1 == 2

2 tests, 1 failure"""),
    "dart test": (DART, [f"test/cart_test.dart#{ONE[0]}", "test/cart_test.dart"], [f"test/cart_test.dart#{ONE[1]}"], """
00:00 +0: test/cart_test.dart: cart adds a product
00:01 +0 -1: test/cart_test.dart: cart adds a product [E]
  Expected: <2>
    Actual: <1>
  test/cart_test.dart 4:7  main.<fn>.<fn>

00:01 +1 -1: Some tests failed."""),
}


def finder(root, files, *argv):
    write(root, files)
    return forge.failed_tests.Finder(forge.code_places.Files(root), lambda: list(files), list(argv))


@pytest.mark.parametrize("runner", CASES)
def test_cited_tests_that_failed_are_told_from_those_that_passed(tmp_path, runner):
    files, failed, passed, printed = CASES[runner]
    found, read = finder(tmp_path, files), forge.failed_tests.read(printed)
    assert {cited: found.among(read, cited) for cited in [*failed, *passed]} == {**dict.fromkeys(failed, True), **dict.fromkeys(passed, False)}, read


@pytest.mark.parametrize("printed", ["", "ok\n", "5 passing (3ms)\n", "test result: ok. 3 passed; 0 failed\n", "Tests: 3 failed\n", "=== FAILURES ===\n", "FAILED (failures=2)\n", "error: test failed, to rerun pass `--bin nav`\n"])
def test_counts_and_headings_are_no_tests(printed):
    assert forge.failed_tests.read(printed) == []


def test_a_place_that_node_names_first_is_of_the_test_below_it():
    printed = "✖ adds (1ms)\n✖ clears (1ms)\nℹ fail 2\n\n✖ failing tests:\n\ntest at a.test.js:2:1\n✖ adds (1ms)\n  Error: no\n\ntest at a.test.js:6:1\n✖ clears (1ms)\n  Error: no\n"
    assert [(one.id, one.places) for one in forge.failed_tests.read(printed)] == [("adds", (("a.test.js", 2),)), ("clears", (("a.test.js", 6),))]


def test_a_name_that_two_files_share_is_not_guessed(tmp_path):
    """Mocha doesn't say which file a test stands in; the place that failed does."""
    same = 'describe("cart", () => {\n  it("adds a product", () => {\n    check();\n  });\n});\n'
    files = {"a.test.js": same, "b.test.js": f"\n\n\n\n\n\n{same}"}
    read = forge.failed_tests.read
    found = finder(tmp_path, files)
    told = "  1) cart\n       adds a product:\n     Error: no\n      at Context.<anonymous> (b.test.js:9:5)\n"
    untold = "  1) cart\n       adds a product:\n     Error: Timeout of 2000ms exceeded.\n"
    assert [found.among(read(told), f"{file}#adds a product") for file in files] == [False, True]
    assert [found.among(read(untold), f"{file}#adds a product") for file in files] == [False, False]
    alone = finder(tmp_path, files, "mocha", "a.test.js")  # The command runs only one of them.
    assert [alone.among(read(untold), f"{file}#adds a product") for file in files] == [True, False]


def test_titles_that_run_together_are_split_where_the_file_does(tmp_path):
    files = {"a.test.js": 'describe("a product", () => {\n  it("adds a product", () => {});\n});\n', "b.test.js": 'describe("a product adds", () => {\n  it("a product", () => {\n    check();\n  });\n});\n'}
    read = forge.failed_tests.read("1) a product adds a product\n  Message:\n    Error: no\n  Stack:\n        at UserContext.<anonymous> (/work/b.test.js:3:5)\n")
    assert [finder(tmp_path, files).among(read, cited) for cited in ("a.test.js#adds a product", "b.test.js#L2-L4")] == [False, True]


def test_a_longer_name_where_the_report_stands_is_the_one_that_failed(tmp_path):
    files = {"a.test.js": 'it("adds a product", () => {\n  check();\n});\ndescribe("adds", () => {\n  it("a product", () => {\n    check();\n  });\n});\n'}
    read = forge.failed_tests.read("✖ failing tests:\n\ntest at a.test.js:1:1\n✖ adds a product (1ms)\n  Error: no\n      at check (a.test.js:2:3)\n")
    assert [finder(tmp_path, files).among(read, cited) for cited in ("a.test.js#adds a product", "a.test.js#L1-L3", "a.test.js#L5-L7")] == [True, True, False]


def test_titles_with_values_in_them_are_found(tmp_path):
    files = {"a.test.js": 'describe.each(roles)("as %s", () => {\n  it.each([1, 2])("takes %d of $name", () => {\n    check();\n  });\n  it(`pays ${sum} at once`, () => {});\n});\n'}
    found, cited = finder(tmp_path, files), ("a.test.js#takes %d of $name", "a.test.js#pays ${sum} at once")
    milk, sums = forge.failed_tests.read("FAIL a.test.js\n  ● as admin › takes 2 of milk\n  ● as guest › pays 12 at once\n")
    assert [[found.among([one], name) for name in cited] for one in (milk, sums)] == [[True, False], [False, True]]


def told(root, files, streams, cited, *argv):
    """Which of these tests the output of a run says have failed."""
    found, read = finder(root, files, *argv), forge.failed_tests.read(*([streams] if isinstance(streams, str) else streams))
    return [found.among(read, one) for one in cited]


BOTH_JS = 'test("adds a product", () => {\n  check();\n});\n\ntest("answers", () => {\n  console.error(new Error("put"));\n});\n'
BOTH_RS = "#[test]\nfn adds() {\n    assert!(add(11));\n}\n\n#[test]\nfn answers() {\n    let added = add(1);\n}\n"
BOTH_PY = "def test_put():\n    put([], 1)\n\n\ndef test_add():\n    assert add(1) == 2\n"


@pytest.mark.parametrize("file,text,streams,cited", [
    ("a.test.js", BOTH_JS, "✖ adds a product (1ms)\nError: put\n    at answers (/work/a.test.js:6:17)\n✔ answers (1ms)\n", ["adds a product", "answers", "L5-L7"]),
    ("tests/cart.rs", BOTH_RS, ("running 2 tests\ntest answers ... ok\ntest adds ... FAILED\n\n---- adds stdout ----\n\nthread 'adds' (7) panicked at tests/cart.rs:3:5:\nno\n",
                                "warning: unused variable: `added`\n --> tests/cart.rs:8:9\n"), ["adds", "answers", "L6-L9"]),
    ("tests/test_cart.py", BOTH_PY, "tests/test_cart.py::test_put PASSED\ntests/test_cart.py::test_add FAILED\n\n=== FAILURES ===\n=== warnings summary ===\n"
     "tests/test_cart.py:2\n  /work/tests/test_cart.py:2: DeprecationWarning: use add\n=== short test summary info ===\nFAILED tests/test_cart.py::test_add - assert 1 == 2\n", ["test_add", "test_put", "L1-L2"])])
def test_a_place_that_another_test_or_a_warning_prints_proves_nothing(tmp_path, file, text, streams, cited):
    assert told(tmp_path, {file: text}, streams, [f"{file}#{one}" for one in cited]) == [True, False, False]


def test_a_place_tells_a_test_whose_name_is_worked_out(tmp_path):
    """No name in the file is the one that the runner prints, so the place that failed has to say which it is."""
    files = {"a.test.js": "for (const [name, count] of cases) {\n  test(name, () => {\n    check(count);\n  });\n}\ntest(last, () => {\n  check(9);\n});\n", "b.test.js": 'test("adds", () => {});\n'}
    printed = "✖ takes three (1ms)\n  Error: no\n      at check (/work/a.test.js:3:5)\n"
    assert told(tmp_path, files, printed, ["a.test.js#L2-L4", "a.test.js#L6-L8", "b.test.js#adds"]) == [True, False, False]


def test_a_path_that_fits_two_files_says_neither(tmp_path):
    go = {"store/cart_test.go": "package store\n\nfunc TestAdd(t *testing.T) {\n\tt.Fatal(1)\n}\n", "api/cart_test.go": "package api\n\nfunc TestAnswers(t *testing.T) {\n\tt.Fatal(1)\n}\n"}
    printed = "--- FAIL: TestAdd (0.00s)\n    cart_test.go:4: 1\nFAIL\nFAIL\tshop/store\t0.2s\nok  \tshop/api\t0.3s\n"
    cited = ["store/cart_test.go#TestAdd", "store/cart_test.go#L3-L5", "api/cart_test.go#TestAnswers", "api/cart_test.go#L3-L5", "api/cart_test.go"]
    assert told(tmp_path / "go", go, printed, cited) == [True, True, False, False, False]
    same = 'test("refuses too many", () => {\n  check();\n});\n'
    packages = {f"packages/{name}/tests/cart.test.js": same for name in ("api", "store")}
    printed = "✖ failing tests:\n\ntest at tests/cart.test.js:1:1\n✖ refuses too many (1ms)\n  Error: no\n{}"
    cited = [f"{file}{name}" for file in packages for name in ("#refuses too many", "")]
    assert told(tmp_path / "js", packages, printed.format(""), cited) == [False] * 4
    assert told(tmp_path / "js", packages, printed.format("      at check (/work/packages/store/tests/cart.test.js:2:3)\n"), cited) == [False, False, True, True]


CASED = {
    "test_cart.py": ("class CartTest(TestCase):\n    def test_refuses(self):\n        for role in (\"guest\", \"admin\"):\n            with self.subTest(role):\n                check(role)\n\n    def test_names(self):\n        login(\"admin\", \"ann\")\n",
                     "FAIL: test_refuses (test_cart.CartTest.test_refuses) [admin]\nTraceback (most recent call last):\n", ["test_refuses", "test_names"]),
    "tests/test_cart.py": ("def test_refuses(role):\n    check(role)\n\n\ndef test_names():\n    login(\"admin\", \"ann\")\n", "FAILED tests/test_cart.py::test_refuses[admin] - AssertionError\n", ["test_refuses", "test_names"]),
    "cart_test.go": ("package shop\n\nfunc TestAdd(t *testing.T) {\n\tfor _, one := range cases {\n\t\tt.Run(one.name, func(t *testing.T) { check(t) })\n\t}\n}\n\nfunc TestClear(t *testing.T) {\n\tt.Run(\"empty\", func(t *testing.T) {})\n}\n",
                     "--- FAIL: TestAdd (0.00s)\n    --- FAIL: TestAdd/empty (0.00s)\n", ["TestAdd", "TestClear"]),
    "CartTests.cs": ("public class CartTests\n{\n    public void Refuses(string role)\n    {\n        Check(role);\n    }\n\n    public void Names()\n    {\n        Login(\"admin\", \"ann\");\n    }\n}\n",
                     "  Failed Shop.CartTests.Refuses(role: \"admin\") [3 ms]\n", ["Refuses", "Names"]),
}


@pytest.mark.parametrize("file", CASED)
def test_the_name_of_a_case_is_no_other_test_that_uses_the_word(tmp_path, file):
    text, printed, cited = CASED[file]
    assert told(tmp_path, {file: text}, printed, [f"{file}#{one}" for one in cited]) == [True, False]


@pytest.mark.parametrize("printed,named", [
    ("✖ locks for 30 s (1.2ms)", "locks for 30 s"), ("× locks for 30s 4ms", "locks for 30s"), ("FAILED test_cache.py::test_expires_after_30s - assert 1", "test_cache.py::test_expires_after_30s"), ("✕ adds [0.12ms]", "adds"),
    ("SUBFAILED[old] test_cache.py::CacheTest::test_fresh - assert 1", "test_cache.py::CacheTest::test_fresh"), ("SUBFAILED[old](i=1) test_cache.py::test_fresh - assert 1", "test_cache.py::test_fresh"),
    ("  1) Failure:\nCartTest#test_adds [/tmp/work/test/cart_test.rb:8]:\n", "CartTest#test_adds"), ("cart ... adds => ./tests/cart_test.ts:4:11", "cart ... adds")])
def test_a_name_is_told_without_its_time_and_place(printed, named):
    assert [one.id for one in forge.failed_tests.read(printed)] == [named]


def test_a_file_with_brackets_in_its_path_heads_its_own_tests(tmp_path):
    page = 'it("shows a price", () => {});\n'
    files = {"app/cart/page.test.js": page, "app/shop/[id]/page.test.js": page, "app/(shop)/page.test.js": page}
    for failing in files:
        printed = "".join(f"{'FAIL' if file == failing else 'PASS'} {file}\n  ● Console\n\n    console.log\n      put\n\n" + "  ● shows a price\n\n    no\n\n" * (file == failing) for file in files)
        assert [one.id for one in forge.failed_tests.read(printed)] == ["shows a price"]
        assert told(tmp_path, files, printed, [f"{file}{name}" for file in files for name in ("", "#shows a price")]) == [file == failing for file in files for _ in range(2)]


def test_cargo_names_the_file_of_a_test_on_its_other_stream(tmp_path):
    files = {f"tests/{name}.rs": "#[test]\nfn works() {\n    check();\n}\n" for name in ("cart", "orders")}
    streams = ("\nrunning 1 test\ntest works ... ok\n\n\nrunning 1 test\ntest works ... FAILED\n\n---- works stdout ----\n\nthread 'works' (9) panicked at src/lib.rs:6:50:\ntoo many\n",
               "    Finished `test` profile\n     Running tests/cart.rs (target/debug/deps/cart-66968bef91c8fdf4)\n     Running tests/orders.rs (target/debug/deps/orders-651c9eacb613cc7d)\nerror: test failed, to rerun pass `--test orders`\n")
    assert told(tmp_path, files, streams, [f"{file}#works" for file in files]) == [False, True]
    assert told(tmp_path, files, streams[:1], [f"{file}#works" for file in files]) == [False, False]


def test_what_a_class_sets_up_fails_every_test_in_it(tmp_path):
    printed = "ERROR: setUpClass (test_cart.CartTest)\nTraceback (most recent call last):\n"
    files = {"test_cart.py": "class CartTest(TestCase):\n    def test_add(self):\n        pass\n\n\nclass OrderTest(TestCase):\n    def test_pay(self):\n        pass\n"}
    assert told(tmp_path, files, printed, ["test_cart.py#CartTest.test_add", "test_cart.py#CartTest", "test_cart.py#OrderTest.test_pay"]) == [True, True, False]


@pytest.mark.parametrize("printed,unread", [
    ("✖ tests/a.test.js (41ms)\n", True), (" FAIL  tests/a.test.js [ tests/a.test.js ]\nTypeError: no\n", True), ("Uncaught error from ./tests/a.test.js FAILED\n", True),
    ("✖ tests/plain.js (41ms)\n", False), ("✖ tests/a.test.js (41ms)\n✖ adds (1ms)\n", False), ("", False)])
def test_a_file_that_fails_before_its_tests_run_shows_nothing(tmp_path, printed, unread):
    files = {"tests/a.test.js": 'const app = open();\ntest("adds", () => {});\n', "tests/plain.js": "assert.equal(add(1), 2);\n"}
    assert finder(tmp_path, files).unread(forge.failed_tests.read(printed)) is unread


def test_an_output_that_names_no_test_leaves_it_to_the_command(tmp_path):
    files = {"check.py": "def check_add():\n    pass\n\n\ndef check_add_many():\n    pass\n", "tests/a.sh": "", "tests/b.sh": ""}
    said = [finder(tmp_path, files, *argv).among([], cited) for argv, cited in [
        (["python", "check.py"], "check.py"), (["python", "check.py"], "check.py#check_add"), (["python", "check.py", "check_add"], "check.py#check_add"), (["python", "check.py", "check_add_many"], "check.py#check_add"),
        (["sh", "tests/a.sh"], "tests/a.sh"), (["sh", "tests/a.sh"], "tests/b.sh"), (["sh", "tests/a.sh", "tests/b.sh"], "tests/a.sh"), (["sh", "tests"], "tests/a.sh")]]
    assert said == [True, False, True, False, True, False, False, False]
    assert finder(tmp_path, files, "python", "check.py").among([forge.failed_tests.Failed("adds")], "check.py")
