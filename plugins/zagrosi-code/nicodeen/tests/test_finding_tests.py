"""Which tests are about a source file: by its name and by what they bring in."""

from pathlib import PurePosixPath
import time

import pytest

from search_support import A_TEST, forge, project
from test_undo import git, write


def brings(line, use=""):
    return f"{line}\n\n\ndef test_it(): {use or '...'}\n"


PAGE = "import importlib\n\n\n@pytest.fixture(params=['page1', 'page2'])\ndef page(request): return importlib.import_module(f\"docs.FOLDER.{request.param}\")\n\n\ndef test_it(page): page.price()\n"
RESPONSES = {
    "lib/shop/http/response.rb": "module Shop\n  class Response\n    def send_file(path); end\n  end\nend\n",
    "lib/shop/testing/assertions/response.rb": "module Shop\n  module Assertions\n    module ResponseAssertions\n      def assert_sent_to(url); end\n      def assert_answer(kind); end\n    end\n  end\nend\n",
    "lib/shop/testing/test_response.rb": "module Shop\n  class TestResponse < Response\n    def parsed_body; end\n  end\nend\n",
    "test/dispatch/response_test.rb": "class ResponseTest < Minitest::Test\n  test 'it' do\n    Shop::Response.new.send_file('a')\n    assert_answer :ok\n  end\nend\n",
    "test/dispatch/test_response_test.rb": "class TestResponseTest < Minitest::Test\n  test 'it' do\n    Shop::TestResponse.new.parsed_body\n  end\nend\n",
    "test/controller/page_assertions_test.rb": "class PageAssertionsTest < Minitest::Test\n  test 'it' do\n    assert_sent_to '/'\n    assert_answer :ok\n  end\nend\n"}
# Files, one of them that several tests could be about, and those that are, the likeliest first.
ABOUT = {
    "one that only has the same name": ({"tests/letters/test_filters.py": A_TEST[".py"], "tests/test_back_office.py": brings("from shop.admin.filters import PriceFilter", "PriceFilter()")},
                                        "shop/admin/filters.py", ["tests/test_back_office.py"]),
    "one in no folder but its own": ({"tests/Testing/AssertTest.php": A_TEST[".php"], "tests/Testing/Fluent/AssertTest.php": A_TEST[".php"]}, "src/Testing/Assert.php", ["tests/Testing/AssertTest.php"]),
    "one in folders called alike": ({"tests/admin_docs/test_filters.py": A_TEST[".py"], "tests/old/test_filters_mixin.py": brings("from shop.admindocs.filters import PriceFilter", "PriceFilter()")},
                                    "shop/admindocs/filters.py", ["tests/admin_docs/test_filters.py"]),
    "one in a folder whose name only begins alike": ({"tests/db_functions/test_filters.py": A_TEST[".py"], "tests/tests.py": brings("from shop.db.till.filters import PriceFilter", "PriceFilter()")},
                                                     "shop/db/till/filters.py", ["tests/tests.py"]),
    "the nearest of those that bring it in": ({f"tests/{folder}/test_filters.py": brings("from shop.utils.filters import PriceFilter", "PriceFilter()") for folder in ("letters", "utils_tests")},
                                              "shop/utils/filters.py", ["tests/utils_tests/test_filters.py"]),
    "the nearest of those that do not": ({f"tests/till/{folder}/test_filters.py": A_TEST[".py"] for folder in ("euro", "pound")}, "shop/till/pound/filters.py", ["tests/till/pound/test_filters.py"]),
    "one that brings it in and one that lies nearer": ({"tests/till/test_filters.py": A_TEST[".py"], "tests/letters/test_filters.py": brings("import importlib\n\npage = importlib.import_module('shop.till.filters')")},
                                                       "shop/till/filters.py", ["tests/letters/test_filters.py", "tests/till/test_filters.py"]),
    "one in a folder that it is not in": ({"tests/old/till/pound/test_filters.py": A_TEST[".py"], "tests/tests.py": brings("from shop.till.pound.filters import PriceFilter", "PriceFilter()")},
                                          "shop/till/pound/filters.py", ["tests/tests.py"]),
    "one in no folder of its": ({"tests/test_filters.py": A_TEST[".py"], "tests/tests.py": brings("from shop.till.filters import PriceFilter", "PriceFilter()")}, "shop/till/filters.py", ["tests/tests.py"]),
    "one in a folder with a number": ({"tests/v1/test_filters.py": A_TEST[".py"], "tests/tests.py": brings("from shop.till.v1.filters import PriceFilter", "PriceFilter()")},
                                      "shop/till/v1/filters.py", ["tests/v1/test_filters.py"]),
    "one among the unit tests": ({"tests/unit/till/test_filters.py": A_TEST[".py"], "tests/tests.py": brings("from shop.desk.till.filters import PriceFilter", "PriceFilter()")},
                                 "shop/desk/till/filters.py", ["tests/unit/till/test_filters.py"]),
    "one that brings it in and one called nearly like it": ({"tests/till/test_price_filter.py": A_TEST[".py"], "tests/tests.py": brings("from shop.till.price_filters import PriceFilter", "PriceFilter()")},
                                                             "shop/till/price_filters.py", ["tests/tests.py"]),
    "that of a file further up": ({"shop/forms/filters.py": "", "tests/forms/test_filters.py": A_TEST[".py"], "tests/mail/tests.py": brings("from shop.mail.forms.filters import PriceFilter", "PriceFilter()")},
                                  "shop/mail/forms/filters.py", ["tests/mail/tests.py"]),
    "a folder of tests with its name": ({"shop/till/filters.py": "", "tests/filters_tests/tests.py": brings("from shop.middleware.filters import PriceFilter", "PriceFilter()"),
                                         "tests/till/test_filters.py": brings("import shop.till.filters")}, "shop/middleware/filters.py", ["tests/filters_tests/tests.py"]),
    "a name by way of the package": ({"shop/models/__init__.py": "from .filters import PriceFilter\n", "tests/filters/tests.py": brings("from shop.models import (\n    PriceFilter,\n)", "PriceFilter()"), "tests/money/tests.py": brings("from shop.models import PriceFilter", "PriceFilter()"),
                                      "tests/letters/test_filters.py": brings("from shop.letters import PriceFilter", "PriceFilter()")}, "shop/models/filters.py", ["tests/filters/tests.py"]),
    "one that brings in its name by way of the package, and a namesake": (
        {"shop/till/__init__.py": "from .filters import PriceFilter\n", "shop/mail/filters.py": "", "tests/till/test_filters.py": brings("from shop.mail.filters import letter\nfrom shop.till import PriceFilter", "PriceFilter(letter())")},
        "shop/till/filters.py", ["tests/till/test_filters.py"]),
    "one that brings it in, and one in a folder with its name that is about what lies there": (
        {"tests/admin_filters/models.py": "class Desk: ...\n", "tests/admin_filters/tests.py": brings("from .models import Desk", "Desk()"), "tests/admin_views/test_tags.py": brings("from shop.admin.tags.admin_filters import PriceFilter", "PriceFilter()")},
        "shop/admin/tags/admin_filters.py", ["tests/admin_views/test_tags.py"]),
    "a name that something else has": ({"tests/letters_tests/test_filters.py": brings("import logging\n\nlog = logging.getLogger('shop.till.filters')"), "tests/tests.py": brings("from shop.checks.till.filters import PriceFilter", "PriceFilter()")},
                                       "shop/checks/till/filters.py", ["tests/tests.py"]),
    "a module that a fixture brings in": ({"tests/test_cookies/test_page1.py": PAGE.replace("FOLDER", "cookies"), "tests/test_body/test_page1.py": PAGE.replace("FOLDER", "body")}, "docs/cookies/page1.py", ["tests/test_cookies/test_page1.py"]),
    "a file of a package by its name": ({"packages/api/flows.test.ts": "import { PriceFilter } from '@shop/lib/filters';\nit('works', () => PriceFilter());\n", "packages/lib/package.json": '{"name": "@shop/lib"}'},
                               "packages/lib/filters.ts", ["packages/api/flows.test.ts"]),
    "a name brought in from the root": ({"src/index.ts": "export * from './ui';\n", "src/ui/index.ts": "export {\n  PriceFilter,\n} from './filters';\n", "test/till/filters.test.ts": "import {\n  PriceFilter,\n} from '../../src';\nit('works', () => PriceFilter());\n",
                                         "test/money.test.ts": "import { PriceFilter } from '../src/ui/filters';\nit('works', () => PriceFilter());\n"}, "src/ui/filters.ts", ["test/till/filters.test.ts"]),
    "the one for the whole after that for the part": ({"tests/Integration/Mail/PriceFilterTest.php": A_TEST[".php"], "tests/Mail/PriceFilterTest.php": "public function testIt() { new PriceFilter(); }\n"},
                                                      "src/Mail/PriceFilter.php", ["tests/Mail/PriceFilterTest.php", "tests/Integration/Mail/PriceFilterTest.php"]),
    "a namesake of another package": ({"src/Letters/Mail/PriceFilter.php": "", "tests/MoneyTest.php": "use Shop\\Letters\\Mail\\PriceFilter;\npublic function testIt() {}\n"}, "src/Till/Mail/PriceFilter.php", []),
    "a file whose name has a sign in it": ({"test/checkout.test.ts": "import * as till from '@/ui/price-filter';\nit('works', () => till.start());\n", "test/mail.test.ts": A_TEST[".ts"],
                                            "test/receipt.test.ts": "import * as till from '../src/ui/price-filter.js';\nit('works', () => till.start());\n"},
                                           "src/ui/price-filter.ts", ["test/checkout.test.ts", "test/receipt.test.ts"]),
    "that of the folder which a path from the root names": ({"src/index.ts": "", "docs/till/index.ts": "", "test/desk.test.ts": "import page from '@/ui/till';\nit('works', page);\n"}, "src/ui/till/index.ts", ["test/desk.test.ts"]),
    "a package that the line begins with": ({"docs/till/__init__.py": "", "web/tests/test_desk.py": brings("from till import PriceFilter", "PriceFilter()")}, "web/till/__init__.py", ["web/tests/test_desk.py"]),
    "that of the nearest folder of its name": ({"docs/till/index.ts": "", "src/desk/desk.test.ts": "import page from '@/till';\nit('works', page);\n"}, "src/till/index.ts", ["src/desk/desk.test.ts"]),
    "a package by the name that it gives itself": ({"lib/till/index.ts": "", "packages/till/package.json": '{\n  "name": "@shop/till"\n}\n', "test/desk.test.ts": "import page from '@shop/till';\nit('works', page);\n"},
                                                   "packages/till/index.ts", ["test/desk.test.ts"]),
    "one beside an index that says nothing of its folder": ({"src/till/price.test.ts": "import { PriceFilter } from './index';\nit('works', () => PriceFilter());\n", "src/till/mail.test.ts": A_TEST[".ts"]},
                                                            "src/till/index.ts", ["src/till/price.test.ts"]),
    "that of a folder in src": ({"docs/till/index.ts": "", "test/desk.test.ts": "import page from '@/till';\nit('works', page);\n"}, "src/till/index.ts", ["test/desk.test.ts"]),
    "a package that a fixture holds another of": ({"packages/shop/package.json": '{"name": "shop"}', "test/app/node_modules/shop/package.json": '{"name": "shop"}', "test/app/node_modules/shop/ui/filters.js": "",
                                                   "test/till.test.ts": "import { PriceFilter } from 'shop/dist/ui/filters';\nit('works', () => PriceFilter());\n"}, "packages/shop/src/ui/filters.ts", ["test/till.test.ts"]),
    "one that brings in an index, not one beside it that is about its neighbour": (
        {"src/ui/till/desk.ts": "export function PriceFilter() {}\n", "src/ui/till/index.ts": "import { money } from '../money';\nexport { PriceFilter } from './desk';\n", "src/ui/money.ts": "",
         "src/ui/till/desk.test.ts": "import { PriceFilter } from './desk';\nimport { money } from '../money';\nit('works', PriceFilter);\n", "src/lib/mount.test.ts": "import { PriceFilter } from '../ui/till';\nit('works', PriceFilter);\n"},
        "src/ui/till/index.ts", ["src/lib/mount.test.ts"]),
    "one of another package that has its name and brings it in": (
        {"mail/lib/rails/generators/filters/filters_generator.rb": "", "rails/test/generators/filters_generator_test.rb": f'require "rails/generators/filters/filters_generator"\n{A_TEST[".rb"]}',
         "rails/test/generators/names_test.rb": f'require "rails/generators/filters/filters_generator"\n{A_TEST[".rb"]}'},
        "mail/lib/rails/generators/filters/filters_generator.rb", ["rails/test/generators/filters_generator_test.rb"]),
    "one of its own package, not of another that uses more of it": (
        {"packages/api/package.json": "{}", "packages/ui/package.json": '{"name": "@shop/ui"}', "packages/ui/src/filters.ts": "export function PriceFilter() {}\nexport function priceRange() {}\n",
         "packages/api/test/money.test.ts": "import { PriceFilter, priceRange } from '@shop/ui/filters';\nit('works', () => PriceFilter(priceRange()));\n",
         "packages/ui/test/desk.test.ts": "import { PriceFilter } from '../src/filters';\nit('works', () => PriceFilter());\n"},
        "packages/ui/src/filters.ts", ["packages/ui/test/desk.test.ts"]),
    "one that is called like another of its kind after its own": (
        {"tills/euro/filters.py": "", "tests/tills/euro/test_filters.py": brings("from tills.euro.filters import till"), "tests/tills/pound/tests.py": brings("from tills.pound.filters import PriceFilter", "PriceFilter()"),
         "tests/tills/euro/test_pound.py": brings("from tills.pound.filters import PriceFilter, price", "PriceFilter(price())")},
        "tills/pound/filters.py", ["tests/tills/pound/tests.py", "tests/tills/euro/test_pound.py"]),
    "the one called after a file that many use": (
        {f"tests/till/test_flow_{number}.py": brings("from shop.mail.price_filter import PriceFilter", "PriceFilter()") for number in range(13)} | {"tests/test_mail_price_filter.py": brings("from shop.mail.price_filter import price", "price()")},
        "shop/mail/price_filter.py", ["tests/test_mail_price_filter.py"]),
    **{f"the one called {name} of many that bring it in": (
        {f"{path}/test_flow{number}{ending}": text for number in range(13)} | {f"{path}/{name}{ending}": text}, source, [f"{path}/{name}{ending}"])
       for name, ending, path, source, text in (("test_main", ".py", "tests", "shop/main.py", brings("from shop.main import PriceFilter", "PriceFilter()")),
                                                ("test_mail", ".py", "tests", "shop/mail/__init__.py", brings("from shop.mail import PriceFilter", "PriceFilter()")),
                                                ("index", ".test.ts", "test/unit/till", "packages/till/src/index.ts", "import { PriceFilter } from '../../../packages/till/src';\nit('works', PriceFilter);\n"))},
    "one called after it and its folder, wherever that lies": (
        {"src/lib/till/filters.ts": "export function PriceFilter() {}\nexport function priceRange() {}\n", "test/unit/till-filters.test.ts": "import { PriceFilter } from '../../src/lib/till/filters';\nit('works', PriceFilter);\n",
         "test/till/money.test.ts": "import { PriceFilter, priceRange } from '../../src/lib/till/filters';\nit('works', () => PriceFilter(priceRange()));\n"},
        "src/lib/till/filters.ts", ["test/unit/till-filters.test.ts", "test/till/money.test.ts"]),
    "one called after a part of its name": (
        {"src/till/filter.test.ts": "import { PriceFilter } from './price-filter';\nit('works', () => PriceFilter());\n", "src/till/desk.test.ts": "import { PriceFilter } from './price-filter';\nit('works', () => PriceFilter(PriceFilter()));\n"},
        "src/till/price-filter.ts", ["src/till/filter.test.ts", "src/till/desk.test.ts"]),
    "one called after a namesake of it last": (
        {"tills/euro/filters.py": "", "tests/tills/pound/tests.py": brings("from tills.pound.filters import PriceFilter", "PriceFilter()"),
         "tests/tills/euro/test_filters.py": brings("from tills.euro.filters import till\nfrom tills.pound.filters import PriceFilter, price", "PriceFilter(price(till))")},
        "tills/pound/filters.py", ["tests/tills/pound/tests.py", "tests/tills/euro/test_filters.py"]),
    # In Ruby, a file of a library may well be called like a test, and only one that is named after it is told to be about it.
    "that of code called like a test": (RESPONSES, "lib/shop/testing/test_response.rb", ["test/dispatch/test_response_test.rb"]),
    "that of its namesake": (RESPONSES, "lib/shop/http/response.rb", ["test/dispatch/response_test.rb"]),
    "none, though one shares its name and one its words": (RESPONSES, "lib/shop/testing/assertions/response.rb", []),
    # Each way to bring something in.
    "one that brings it in late": ({"src/flows.test.ts": "it('works', async () => {\n  const { PriceFilter } = await import(\n    './till/filters'\n  );\n});\n"}, "src/till/filters.ts", ["src/flows.test.ts"]),
    "one that requires it": ({"test/flows.test.js": "const { PriceFilter } = require('../lib/filters');\ntest('works', PriceFilter);\n", "lib/filters.js": "module.exports = { PriceFilter };\n"}, "lib/filters.js", ["test/flows.test.js"]),
    "one that requires the folder it lies in": ({"packages/till/index.js": "", "packages/till/test/prices.test.js": "const till = require('..');\ntest('works', () => till.start());\n"}, "packages/till/index.js", ["packages/till/test/prices.test.js"]),
    "one of Cypress": ({"src/flows.cy.tsx": "import { PriceFilter } from './filters';\nit('works', () => cy.mount(<PriceFilter />));\n"}, "src/filters.ts", ["src/flows.cy.tsx"]),
    "one that begins with a byte order mark": ({"tests/test_flows.py": "\ufefffrom shop import filters\n\n\ndef test_it(): filters.price()\n"}, "shop/filters.py", ["tests/test_flows.py"]),
    "one whose settings begin with a byte order mark": (
        {"tsconfig.json": '\ufeff{"compilerOptions": {"paths": {"@lib/*": ["./src/shared/code/*"]}}}', "src/flows.test.ts": "import { PriceFilter } from '@lib/filters';\nit('works', () => PriceFilter());\n"}, "src/shared/code/filters.ts", ["src/flows.test.ts"]),
    **{f"one of {name}": ({"test/flows.test.ts": f"import page from '../src/{name}';\nit('works', page);\n"}, f"src/{name}.ts", ["test/flows.test.ts"])  # Pages are called by what they answer to.
       for name in ("[id]", "[...slug]", "+page.server", "$userId", "404", "price list", "_desk")},
    "one that uses a component": ({"src/PriceFilter.vue": "<script setup>\n</script>\n", "test/flows.test.ts": "import Filter from '../src/PriceFilter.vue';\nit('works', () => mount(Filter));\n"}, "src/PriceFilter.vue", ["test/flows.test.ts"]),
    "the file itself": ({"src/till/filters.rs": "pub struct PriceFilter;\n\n#[cfg(test)]\nmod tests {\n    #[tokio::test]\n    async fn works() {}\n}\n", "tests/filters.rs": A_TEST[".rs"]}, "src/till/filters.rs", ["src/till/filters.rs"]),
    "a file that it holds its tests in": ({"src/till/mod.rs": "pub mod filters;\n\n#[cfg(test)]\nmod tests;\n", "src/till/tests.rs": A_TEST[".rs"]}, "src/till/mod.rs", ["src/till/tests.rs"]),
    "one beside it at the root": ({"index.js": "module.exports = { start() {} };\n", "desk.test.js": "const till = require('./index.js');\ntest('works', () => till.start());\n"}, "index.js", ["desk.test.js"]),
    # What a test may look like.
    "one in C++": ({"till/filters.h": "class PriceFilter {};\n", "test/filters_test.cc": "TEST(Filters, Adds) {\n}\n"}, "till/filters.h", ["test/filters_test.cc"]),
    "one that another file holds": ({"src/filters.test.ts": "import { runMoneyTestSuite } from './money';\n\nrunMoneyTestSuite('filters');\n"}, "src/filters.ts", ["src/filters.test.ts"]),
    "one that asks over the network": ({"tests/Integration/PriceFilterTests.cs": "namespace Shop.Integration;\n\npublic class PriceFilterTests\n{\n    [Fact] public void Works() { client.Get(\"/till\"); }\n}\n",
                                        "src/Till/PriceFilter.cs": "namespace Shop.Till;\n\npublic class PriceFilter { }\n"}, "src/Till/PriceFilter.cs", ["tests/Integration/PriceFilterTests.cs"]),
    "one of its own package": ({f"packages/{name}/{file}": text for name in ("till", "mail") for file, text in (("src/filters.js", ""), ("test/filters.spec.js", A_TEST[".js"]))},
                               "packages/till/src/filters.js", ["packages/till/test/filters.spec.js"]),
    "one with a class for them": ({"tests/test_filters.py": "import unittest\n\n\nclass FilterTest(unittest.TestCase): ...\n"}, "shop/filters.py", ["tests/test_filters.py"]),
    "one for a browser": ({"web/e2e/filters.spec.ts": "import { test } from '@playwright/test';\ntest('works', () => {});\n"}, "web/src/filters.ts", ["web/e2e/filters.spec.ts"]),
    "one of QUnit": ({"src/filters.js": "", "test/filters_test.js": "const {module} = QUnit;\nmodule('filters', run);\n"}, "src/filters.js", ["test/filters_test.js"]),
    "one of Deno": ({"src/filters.test.ts": "Deno.test('works', () => {});\n"}, "src/filters.ts", ["src/filters.test.ts"]),
    "one of Playwright": ({"web/playwright/tests/filters.e2e.ts": "test('works', async ({ page }) => page.goto('/'));\n", "web/src/mail/filters.py": ""}, "web/src/filters.ts", ["web/playwright/tests/filters.e2e.ts"]),
    "one of a rule for ESLint": ({"lint/no-pound.js": "export default { create: () => ({}) };\n", "lint/tests/no-pound.test.js": "import rule from '../no-pound';\nnew RuleTester().run('no-pound', rule, { valid: [], invalid: [] });\n"}, "lint/no-pound.js", ["lint/tests/no-pound.test.js"]),
    "that of the plainest of several": ({"shop/extra/pg/till/schema.py": "", "tests/till/pg/test_schema.py": A_TEST[".py"]}, "shop/pg/till/schema.py", ["tests/till/pg/test_schema.py"]),
    "one with a list of rows": ({"src/filters.test.ts": "import run from './filters';\n\ndescribe.each`\n  a | b\n  ${1} | ${2}\n`('$a', () => run());\n"}, "src/filters.ts", ["src/filters.test.ts"]),
    # What has to say where a name comes from.
    "one that brings in all of its package": (
        {"src/main/java/shop/till/PriceFilter.java": "package shop.till;\n\nclass PriceFilter { void openDesk() {} }\n", "src/main/java/shop/desk/PriceFilter.java": "package shop.desk;\n\nclass PriceFilter {}\n",
         "src/test/java/shop/mail/PriceFilterTest.java": "package shop.mail;\n\nimport shop.till.*;\n\nclass PriceFilterTest {\n    @Test void works() { new PriceFilter().openDesk(); }\n}\n",
         "src/test/java/shop/bell/PriceFilterTest.java": "package shop.bell;\n\nimport shop.desk.*;\n\nclass PriceFilterTest {\n    @Test void works() { new PriceFilter().openDesk(); }\n}\n"},
        "src/main/java/shop/till/PriceFilter.java", ["src/test/java/shop/mail/PriceFilterTest.java"]),
    "one in a namespace inside its own": (
        {"src/Till/PriceFilter.cs": "namespace Shop.Till;\n\npublic class PriceFilter { public void OpenDesk() {} }\n", "src/Bell/PriceFilter.cs": "namespace Shop.Bell;\n\npublic class PriceFilter { public void OpenDesk() {} }\n"}
        | {f"tests/{folder}/PriceFilterTests.cs": f"{using}namespace Shop.{space}.Tests;\n\npublic class PriceFilterTests\n{{\n    [Fact] public void Works() {{ new PriceFilter().OpenDesk(); }}\n}}\n"
           for folder, using, space in (("Money", "", "Till"), ("Mail", "using Shop.Till;\n\n", "Mail"), ("Letters", "using Shop.Bell;\n\n", "Mail"))},
        "src/Till/PriceFilter.cs", ["tests/Mail/PriceFilterTests.cs", "tests/Money/PriceFilterTests.cs"]),
    "one that brings in this one of two": (
        {"src/Mail/PriceFilter.php": "namespace Shop\\Mail;\n\nclass PriceFilter {\n    public function openDesk() {}\n}\n", "src/Till/PriceFilter.php": "namespace Shop\\Till;\n\nclass PriceFilter {}\n",
         "tests/Money/PriceFilterTest.php": "use Shop\\Mail\\{Letter, PriceFilter};\n\npublic function testIt() { (new PriceFilter())->openDesk(); }\n",
         "tests/Bell/PriceFilterTest.php": "use Shop\\Till\\PriceFilter;\n\npublic function testIt() { (new PriceFilter())->openDesk(); }\n"}, "src/Mail/PriceFilter.php", ["tests/Money/PriceFilterTest.php"]),
    "those in Ruby that require it": (
        {"till/lib/shop/filters.rb": "module Shop\nend\n", "till/test/flows_test.rb": f'require "shop/filters"\n{A_TEST[".rb"]}', "till/test/desk/bell_test.rb": f"require_relative('../../lib/shop/filters')\n{A_TEST['.rb']}",
         "till/test/mail_test.rb": f'require "shop/filters/price"\n{A_TEST[".rb"]}', "till/test/desk/mail_test.rb": f'require_relative "../lib/shop/filters"\n{A_TEST[".rb"]}'},
        "till/lib/shop/filters.rb", ["till/test/flows_test.rb", "till/test/desk/bell_test.rb"]),
}
# Where a language or a runner puts the test of a file.
LAYOUTS = [("shop/billing.py", "tests/test_billing.py"), ("web/shop/billing.py", "web/shop/tests/test_billing.py"), ("src/billing.ts", "src/billing.test.ts"), ("src/billing.ts", "src/billing.cy.ts"),
           ("lib/billing.mjs", "test/billing.test.mjs"), ("app/(shop)/[id]/billing.ts", "app/(shop)/[id]/__tests__/billing.ts"), ("packages/billing/src/invoice.ts", "test/unit/billing/invoice/test.ts"),
           ("src/billing/index.js", "test/billing.test.js"), ("till/billing.go", "till/billing_test.go"), ("src/main/java/shop/Billing.java", "src/test/java/shop/BillingTest.java"),
           ("till/src/main/java/Billing.java", "till/src/test/java/BillingTest.java"), ("core/src/main/kotlin/Billing.kt", "core/src/test/kotlin/BillingTests.kt"),
           ("core/src/main/java/Billing.java", "core/src/integrationTest/java/BillingTests.java"), ("lib/billing.rb", "spec/billing_spec.rb"), ("app/models/billing.rb", "test/models/billing_test.rb"),
           ("till/lib/till/billing.rb", "till/test/cases/billing_test.rb"), ("src/Billing.php", "tests/BillingTest.php"), ("Shop.Api/Till/Billing.cs", "tests/Shop.Desk.Integration.Tests/Till/BillingTests.cs"),
           ("src/Shop/Billing.Totals.cs", "tests/Shop.Tests/BillingTests.cs"), ("crates/till/src/billing.rs", "crates/till/tests/billing.rs"), ("src/billing.rs", "tests/it/billing.rs"),
           ("Sources/Shop/Billing.swift", "Tests/ShopTests/BillingTests.swift"), ("lib/shop/billing.ex", "test/shop/billing_test.exs"), ("till/src/Billing.cpp", "till/testsuite/src/BillingTest.cpp"),
           ("till/billing.cc", "till/testing/billing_test.cc"), ("src/till/billing.cpp", "unittests/billing_test.cc"), ("src/billing.rs", "tests/suite/billing.rs")]
DEFINES = {".py": "class PriceFilter: ...\n\n\ndef price(): ...\n", ".ts": "export function PriceFilter() {}\n", ".php": "class PriceFilter {}\n", ".java": "public class PriceFilter {}\n"}


@pytest.mark.parametrize("name", ABOUT)
def test_of_several_tests_the_one_that_is_about_a_file(forge, tmp_path, name):
    files, source, tests = ABOUT[name]
    files = project(tmp_path, {source: DEFINES.get(PurePosixPath(source).suffix)} | files)
    assert forge.test_finder.Tests(tmp_path, files).of({source: files[source]})[source] == tests


def a_test(path):
    return A_TEST[PurePosixPath(path).suffix].replace("NAME", PurePosixPath(path).stem)


@pytest.mark.parametrize(("source", "test"), LAYOUTS)
def test_a_test_called_after_a_file_where_its_language_puts_it(forge, tmp_path, source, test):
    files = project(tmp_path, {source: "", test: a_test(test), "tests/it/main.rs": "mod billing;\n", "tests/suite/main.rs": "mod billing;\n", "runtime-tests/deno/billing.test.ts": A_TEST[".ts"]})
    assert forge.test_finder.Tests(tmp_path, files).of({source: ""}) == {source: [test]}


@pytest.mark.parametrize(("source", "test", "says"), [
    ("lib/price_card.dart", "test/price_card_test.dart", "testWidgets('shows a price', (tester) async {\n  await tester.pumpWidget(PriceCard());\n});\n"),
    ("lib/price_cubit.dart", "test/price_cubit_test.dart", "blocTest<PriceCubit, int>(\n  'adds',\n  build: PriceCubit.new,\n);\n"),
    ("app/models/invoice.rb", "spec/models/invoice_spec.rb", "RSpec.describe Invoice, type: :model do\n  include_examples :priced\nend\n"),
    ("app/models/invoice.rb", "spec/models/invoice_spec.rb", "describe Invoice do\n  it { should belong_to(:account) }\nend\n"),
    ("src/Invoice.java", "test/InvoiceTest.java", "public class InvoiceTest extends TestCase {\n    public void testTotal() {}\n}\n"),
    ("src/Invoice.java", "test/InvoiceTest.java", "class InvoiceTest {\n    @TestFactory Stream<DynamicTest> totals() { return all(); }\n}\n"),
    ("src/Invoice.php", "tests/InvoiceTest.php", "final class InvoiceTest extends AbstractLetterTestCase\n{\n    protected function make(): Invoice { return new Invoice(); }\n}\n"),
    ("Shop/Invoice.m", "Tests/InvoiceTests.m", "@implementation InvoiceTests\n\n- (void)testTotal {\n}\n\n@end\n"), ("src/invoice.c", "tests/test_invoice.c", "static void test_total(void **state) {\n}\n"),
    ("till/invoice.go", "till/invoice_test.go", 'var _ = Describe("Invoice", func() {})\n'), ("till/invoice.go", "till/invoice_test.go", "func (s *InvoiceSuite) TestTotal() {}\n"),
    ("lib/invoice.js", "test/invoice.js", "const t = require('tap');\n\nt.test('adds', async t => {});\n"), ("lib/invoice.js", "test/invoice.js", "const tape = require('tape');\n\ntape('adds', t => t.end());\n"),
    ("lib/invoice.ts", "lib/invoice.test.ts", "import { ruleTester } from './shared';\n\nruleTester.run('invoice', rule, { valid: [], invalid: [] });\n")])
def test_ways_to_write_a_test(forge, tmp_path, source, test, says):
    files = project(tmp_path, {source: "", test: says})
    assert forge.test_finder.Tests(tmp_path, files).of({source: ""}) == {source: [test]}


@pytest.mark.parametrize(("header", "code", "test", "says"), [
    ("src/PriceQuote.h", "src/PriceQuote.cpp", "tests/desk/PriceQuoteTest.cpp", "TEST(Desk, Works) {\n    PriceQuote quote;\n}\n"), ("include/shop/price_quote.hpp", "src/price_quote.cc", "test/price_quote_test.cc", A_TEST[".cc"]),
    ("till/include/price_quote.h", "till/src/price_quote.cc", "till/src/price_quote_test.cc", "TEST(Desk, Works) {\n    PriceQuote quote;\n}\n"),
    ("Shop/PriceQuote.h", "Shop/PriceQuote.m", "Tests/Tests/PriceQuoteTests.m", "- (void)testIt {\n    [PriceQuote new];\n}\n")])
def test_a_header_of_c_and_the_code_to_it_share_their_test(forge, tmp_path, header, code, test, says):
    files = project(tmp_path, {header: "class PriceQuote {\n};\n", code: "class PriceQuote {\n};\n", test: says})
    assert forge.test_finder.Tests(tmp_path, files).of({path: files[path] for path in (header, code)}) == {header: [test], code: [test]}


@pytest.mark.parametrize(("source", "test", "says", "help"), [
    ("app/api/routes/users.py", "tests/api/routes/test_users.py", brings("from tests.utils.users import create_user", "client.get('/users')"), "tests/utils/users.py"),
    ("shop/views/orders.py", "tests/views/test_orders.py", brings("from tests.factories.orders import OrderFactory", "client.get('/orders')"), "tests/factories/orders.py"),
    ("src/routes/invoices.ts", "tests/routes/invoices.test.ts", "import { paid } from '../fixtures/invoices';\nit('works', () => request(app).get('/invoices').expect(paid));\n", "tests/fixtures/invoices.ts"),
    ("src/parse.ts", "test/parse.js", "import { parse } from '../lib/index.js';\nimport output from './fixtures/parse/output.json';\nit('works', () => expect(parse('1')).toEqual(output));\n", "test/fixtures/parse/output.json"),
    ("src/commands/build.ts", "test/commands/build.test.ts", "import config from '../fixtures/build/config';\nit('works', () => run('build', config));\n", "test/fixtures/build/config.ts"),
    # Help that lies beside the test.
    ("shop/orders/orders.py", "tests/orders/test_orders.py", brings("from tests.orders.test_commons import OrderCase", "client.get('/orders')"), "tests/orders/test_commons.py"),
    ("web/src/invoices.ts", "web/__tests__/e2e/invoices.spec.ts", "import { paid } from './invoices.mock';\nit('works', () => request(app).get('/invoices').expect(paid));\n", "web/__tests__/e2e/invoices.mock.ts"),
    ("src/billing.ts", "src/billing.test.ts", "import { paid } from './billing.mock';\nit('works', () => request(app).get('/billing').expect(paid));\n", "src/billing.mock.ts")])
def test_a_test_may_bring_in_help_that_is_called_like_its_file(forge, tmp_path, source, test, says, help):
    files = project(tmp_path, {source: "", test: says, help: ""})
    assert forge.test_finder.Tests(tmp_path, files).of({source: ""}) == {source: [test]}


@pytest.mark.parametrize("files", [
    {"shop/billing.py": "def run_it(): ...\n", "tests/test_mail.py": "def test_it(): run_it()\n"},  # One name that any file might have.
    {"shop/billing.py": "def send_reminder(): ...\ndef overdue_total(): ...\n", "tests/helpers.py": "from shop.billing import *\nsend_reminder(overdue_total())\n"},  # Not a test.
    {"src/billing.ts": "export function hashApiKey() {}\nexport function sendReminder() {}\n",  # What another file defines as well.
     "src/keys.test.ts": "import { hashApiKey, sendReminder } from './keys';\nit('works', () => hashApiKey(sendReminder()));\n"},
    {"src/till/billing.ts": "export function hashApiKey() {}\nexport function sendReminder() {}\n",  # What a file next to it defines as well.
     "src/mail/flows.test.ts": "import { hashApiKey, sendReminder } from '../till/keys';\nit('works', () => hashApiKey(sendReminder()));\n"},
    {"src/index.ts": "export const start = 1;\n", "src/mail.test.ts": "import { send } from './mail';\nit('works', send);\n"},  # A test beside it that is about its neighbour.
    {"src/billing.ts": "export const sendReminder = () => 1;\nexport const overdueTotal = 2;\n", "tests/mail.test.ts": A_TEST[".ts"],  # Help for them, though it says "test(".
     "tests/helpers/api.ts": "import { overdueTotal, sendReminder } from '../../src/billing';\nexport const late = /days/.test(`${overdueTotal}`) && test(sendReminder());\n"},
    {"src/billing.ts": "export const sendReminder = () => 1;\nexport const overdueTotal = 2;\n", "test/mail.test.ts": A_TEST[".ts"],  # Though it holds what a test does.
     "test/lib/shop-test-utils.ts": "import { overdueTotal, sendReminder } from '../../src/billing';\nexport const each = (run) => describe(`${overdueTotal}`, () => run(sendReminder()));\n"},
    {"shop/billing.py": "", "shop/billing_test.py": '"""`shop billing-test`: whether the till answers."""\nassert True\n'},  # A command that tests something else.
    {"Sources/Queue.swift": "final class Queue {}\n", "Tests/QueueTests.swift": "/// Waits for `Queue` on the calling test's task.\nextension Queue {}\n"},  # Prose about tests.
    {"src/main/java/shop/Utils.java": "", "src/test/java/shop/TestUtils.java": "class TestUtils {}\n"}, {"src/Case.php": "", "tests/TestCase.php": "public function testCase() {}\n"},  # Help for tests.
    {"shop/core/checks.py": "class PriceChecks: ...\n", "shop/mail/checks.py": "class MailChecks: ...\n", "tests/mail_tests/test_checks.py": A_TEST[".py"]},  # The test of a namesake.
    {"shop/till/desks/base.py": "class TillDesk: ...\n", "shop/mail/desks/letters/base.py": "class LetterDesk: ...\n",  # And one that imports it from a folder called alike.
     "tests/mail/tests.py": "from shop.mail.desks.letters.base import LetterDesk\n\n\ndef test_it(): LetterDesk()\n"},
    {"shop/billing.py": "", "shop/test_mail.py": "from shop import mail\n\n\ndef test_it(): ...\n"},
    {"shop/till/mail/base.py": "", "shop/till/desk/base.py": "", "shop/till/pound/base.py": "", "tests/till/pound/test_base.py": A_TEST[".py"]},  # It belongs to the third.
    {"shop/till/desk/base.py": "", "shop/till/mail/base.py": "", "tests/till/mail/test_base.py": A_TEST[".py"], "tests/desk_money/test_base.py": A_TEST[".py"]},  # One less near than that.
    {"shop/admin/base.py": "class AdminBase: ...\n", "tests/files/test_base.py": A_TEST[".py"], "tests/fields/test_base.py": A_TEST[".py"]},  # Tests of who knows what.
    {"shop/billing.py": "", "tests/test_billing_printer.py": A_TEST[".py"]}, {"shop/till/desk/billing.py": "", "tests/test_billings.py": A_TEST[".py"]},  # Of something that is called alike.
    {"web/src/billing.ts": "", "tests/test_billing.py": "from shop.till import billing\n" + A_TEST[".py"]},  # Of something in another language.
    {"a/src/billing.ts": "", "b/src/billing.ts": "", "b/src/billing.test.ts": A_TEST[".ts"]},  # The test of another package.
    {"packages/ui/src/format.ts": "", "packages/api/test/format.test.ts": A_TEST[".ts"]},
    {"shop/billing.py": "def price(): ...\ndef tariff(): ...\n", "tests/test_desk.py": "from shop import desk\n\n\ndef test_it(): desk.price(desk.tariff())\n"},  # Two words that any file might define.
    {"shop/till/billing.py": "class TillDesk: ...\n", "tests/test_desk.py": "import billing\n\n\ndef test_it(): billing.TillDesk()\n"},  # A module at the root that is called like this one.
    {"src/till/index.ts": "", "till/index.ts": "", "test/desk.test.ts": "import page from '@/till';\nit('works', page);\n"},  # One of two folders that are as far away.
    {"src/till/index.ts": "", "test/desk.test.ts": "import page from '@shop/desk/till';\nit('works', page);\n"},  # A folder of its name in another one.
    {"web/till/__init__.py": "", "shop/till/__init__.py": "", "web/tests/test_desk.py": "from shop.till import price\n\n\ndef test_it(): price()\n"},
    {"lib/desk/desk.ts": "", "lib/desk/index.ts": "", "lib/desk/package.json": '{\n  "name": "@shop/desk"\n}\n', "lib/mail/mail.test.ts": "import page from '@shop/desk';\nit('works', page);\n"},  # Its neighbour stands for the package.
    {"src/react/index.ts": "", "src/desk/desk.test.ts": "import { render } from '@testing-library/react';\nit('works', render);\n"},  # A library.
    # A file at the root of the project, whose folder has no name.
    {"main.py": "def create_app(): ...\n", "shop/app.py": "def create_app(): ...\n", "tests/test_app.py": brings("from shop.app import create_app", "create_app()")},
    {"index.ts": "export const start = 1;\n", "tests/desk.test.ts": "import page from '../dist/index';\nit('works', page);\n"},
    # What only a library has, or a file that lies nearer.
    {"shop/logging.py": "def configure_logs(): ...\n", "shop/__init__.py": "", "shop/desk.py": "", "shop/tests/__init__.py": "", "shop/tests/test_desk.py": brings("import logging\nfrom shop.desk import open_desk")},
    {"shop/celery.py": "def shop_app(): ...\n", "shop/__init__.py": "", "tests/test_desk.py": brings("from celery import shared_task")},
    {"services/common.py": "def open_desk(): ...\n", "services/api/common.py": "", "services/api/tests/test_desk.py": brings("from common import open_till")},
    {"server/index.ts": "", "src/desk.test.ts": "import { render } from 'react-dom/server';\nit('works', render);\n"}, {"utils/index.ts": "", "src/desk.test.ts": "import page from '@acme/ui/utils';\nit('works', page);\n"},
    {"packages/button/index.ts": "", "packages/button/package.json": '{"name": "button"}', "src/page.test.ts": "it('works', () => screen.getByRole('button'));\n"},  # A word, not a package.
    {"packages/till/index.ts": "", "packages/till/package.json": '{"author": {"name": "desk"}, "name": "@shop/till"}', "src/mail.test.ts": "import page from 'desk';\nit('works', page);\n"},
    {"packages/lib/filters.ts": "", "packages/lib/package.json": '{"name": "@shop/money"}', "packages/api/flows.test.ts": "import page from '@shop/lib/filters';\nit('works', page);\n"},  # A folder called like a package.
    {"shop/management/commands/__init__.py": "", "tests/desk/management/commands/__init__.py": "", "tests/desk/management/commands/dance.py": "", "tests/desk/tests.py": brings("from .management.commands import dance")},
    {"src/billing.ts": "export function sendReminder() {}\n", "src/mail.test.ts": "import { sendLetter } from './mail';\nvi.mock('./billing', () => ({ sendReminder: vi.fn() }));\nit('works', sendLetter);\n"},  # What a test does without.
    *({"src/billing.ts": "export function sendReminder() {}\n", "src/mail.test.ts": f"import {{ sendReminder }} from './billing';\nimport {{ sendLetter }} from './mail';\n{fake}\nit('works', () => expect(sendReminder(sendLetter)).toBeCalled());\n"}
      for fake in ("vi.mock('./billing');", "vi.mock(import('./billing.js'), () => ({ sendReminder: vi.fn() }));", "jest.mock(\n  \"../src/billing\",\n  () => ({ sendReminder: jest.fn() }),\n);", "mock.module(`./billing`, () => ({}));")),
    {"src/billing/invoice.ts": "export function sendReminder() {}\n", "src/billing/index.ts": "export * from './invoice';\n", "src/mail.test.ts": "import { sendReminder } from './billing';\nvi.mock('./billing');\nit('works', () => sendReminder());\n"},
    # A test of another package, which only uses it.
    {"packages/till/src/billing.ts": "export function sendReminder() {}\n", "packages/till/package.json": '{"name": "@shop/till"}', "packages/mail/test/mail.test.ts": "import { sendReminder } from '@shop/till/src/billing';\nit('works', () => sendReminder());\n"},
    {"till/lib/shop/billing.rb": "class Billing\nend\n", "mail/test/mail_test.rb": f'require "shop/billing"\n{A_TEST[".rb"]}'},
    # What a line of Ruby brings in, or says of something else.
    *({"lib/shop/billing_desk.rb": "class BillingDesk\nend\n", "test/mail_test.rb": f"{line}\n{A_TEST['.rb']}"}
      for line in ('require "shop/billing_desk/letters"', 'require "billing_desk"', "require 'set' # billing_desk", "required: ['shop/billing_desk'],", 'require_relative "shop/billing_desk"')),
    {"shop/tills/euro/client.py": "class TillClient:\n    def settings_to_words(self): ...\n", "shop/tills/pound/client.py": "class TillClient:\n    def settings_to_words(self): ...\n",  # The same names from a namesake.
     "shop/tills/__init__.py": "", "tests/shell/test_pound.py": brings("from shop.tills import desk\nfrom shop.tills.pound.client import TillClient", "TillClient(desk).settings_to_words()")},
    # What no word of a test tells for sure: another form of the name, one that goes on, or what other files have as well.
    {"shop/filters.py": "", "tests/test_filter.py": A_TEST[".py"]}, {"lib/billing/invoice.rb": "", "spec/billing/invoices_spec.rb": A_TEST[".rb"]},
    {"src/main/java/BillingDesk.java": "class BillingDesk {}\n", "src/test/java/BillingDeskPrinterTests.java": "class BillingDeskPrinterTests {\n    @Test void works() {}\n}\n"},
    {"shop/mail/forms/filters.py": "", "shop/forms/filters.py": "", "tests/forms/test_filters.py": A_TEST[".py"]}, {"till/billing.go": "package till\n", "till/mail_test.go": A_TEST[".go"]},
    {"shop/billing.py": "", "tests/letters/test_billing.py": A_TEST[".py"]}, {"shop/billing.py": "", "shop/till/billing.py": "", "tests/test_billing.py": A_TEST[".py"]},
    {"shop/till/old/desk.py": "def open_desk(): ...\ndef close_desk(): ...\n", "shop/till/desk.py": "def open_desk(): ...\ndef close_desk(): ...\n", "shop/till/__init__.py": "from .desk import close_desk, open_desk\n",
     "tests/test_flows.py": brings("from shop.till import close_desk, open_desk", "open_desk(close_desk())")},
    # What a test cannot see, or what it brings in from elsewhere under the same name.
    {"docs/main/java/shop/weblogic/MyApplication.java": "package shop.weblogic;\n\nclass MyApplication {}\n", "docs/main/java/shop/builder/MyApplication.java": "package shop.builder;\n\nclass MyApplication {}\n",
     "docs/test/java/shop/fluent/MyApplicationTests.java": "package shop.fluent;\n\nclass MyApplicationTests {\n    @Test void works() { MyApplication.main(); }\n}\n"},
    # One that is called like it, and brings in another file or a folder of that name.
    {"src/ui/billing.ts": "", "src/billing/charge.ts": "", "test/billing.test.ts": "import { charge } from '../src/billing/charge';\nit('works', charge);\n"},
    {"src/till/index.ts": "", "src/till/till.ts": "", "src/till/till.test.ts": "import till from './till';\nit('works', till);\n"}, {"app.py": "", "shop/app.py": "", "tests/test_app.py": brings("from shop.app import create_app")},
    {"shop/forms/backends/utils.py": "", "shop/db/backends/utils.py": "", "tests/backends/test_utils.py": brings("from shop.db.backends import utils")},
    {"shop/letters/__init__.py": "", "shop/letters/test.py": "# For any unittest of letters.\nclass Letters: ...\n"},
    {"src/config/app.ts": "export default {};\n", "src/app.module.ts": "", "test/app.e2e-spec.ts": "import { AppModule } from '../src/app.module';\nit('works', () => new AppModule());\n"},
    {"api/src/config/app.ts": "export default {};\n", "api/src/app.controller.ts": "", "api/src/app.e2e-spec.ts": "import { AppController } from './app.controller';\nit('works', () => new AppController());\n"},
    {"src/web/request/headers.ts": "", "src/web/spec-extension/headers.ts": "", "src/web/spec-extension/headers.test.ts": "import { Headers } from './headers';\nit('works', () => new Headers());\n"},
    {"shop/db/sums.py": "class StringSum: ...\n", "shop/db/__init__.py": "from .sums import *\n", "shop/extra/pg/sums/__init__.py": "class StringSum: ...\n",
     "tests/pg_tests/test_sums.py": brings("from shop.db import Field\nfrom shop.extra.pg.sums import StringSum", "warns(StringSum, 'Use shop.db.sums.StringSum instead.')  # Or shop.db.sums")},
    {"packages/till/src/till.ts": "", "packages/till/src/cli/till-test.ts": "", "test/e2e/till-test/till-test.test.ts": A_TEST[".ts"]},  # That of `till-test`.
    # One in a folder that the file is not in, which says nothing of the file, even where it has a word of its name.
    {"docs/fields/tutorial1.py": "", "tests/test_tutorial/test_body/test_tutorial1.py": A_TEST[".py"]},
    {"till/lib/till/schema.rb": "class Schema\nend\n", "till/test/cases/adapters/postgresql/schema_test.rb": A_TEST[".rb"]},
    {"packages/billing/src/invoice.ts": "", "packages/desk/tests/billing/invoice.test.ts": A_TEST[".ts"]},
    # Two of a name lie as near to it, each in a folder of which it says nothing.
    {"shop/db/pound/schema.py": "", "shop/db/euro/lib/schema.py": "", "tests/db/test_schema.py": A_TEST[".py"]},
    # What it uses may be that of a namesake, which lies nearer to it or as near.
    {"lib/shop/testing/tagged_logging.rb": "module TaggedLogging\n  def tagged_logger; end\nend\n", "lib/shop/tagged_logging.rb": "module TaggedLogging\n  def tagged_logger; end\nend\n",
     "test/tagged_logging_test.rb": f"{A_TEST['.rb']}TaggedLogging.new(tagged_logger)\n"},
    {"lib/desks/euro/price_quote.rb": "class PriceQuote\nend\n", "lib/desks/pound/price_quote.rb": "class PriceQuote\nend\n", "test/cases/letters/price_quote_test.rb": f"{A_TEST['.rb']}PriceQuote.new\n"},
    {"lib/desks/euro/price_quote.rb": "class PriceQuote\nend\n", "lib/desks/pound/price_quote.rb": "class PriceQuote\nend\n", "test/cases/price_quote_test.rb": f"{A_TEST['.rb']}PriceQuote.new\n"},
    {"src/bench/pool.cpp": "", "src/pool.h": "", "src/test/pool_tests.cpp": A_TEST[".cpp"]}, {"src/lamp/pool.h": "", "src/desk/pool.h": "", "tests/pool_test.cc": A_TEST[".cc"]},
    {"include/shop/pool.h": "", "src/bench/pool.cc": "", "test/pool_test.cc": A_TEST[".cc"]},
    {"desk/pool.cpp": "class Pool {\n};\n", "desk/pool.h": "class Pool {\n};\n", "desk/till/pool.h": "class Pool {\n};\n", "desk/till/test/pool_test.cpp": "TEST(Till, Works) {\n    Pool pool;\n}\n"},
    # What lies beside a test that brings it in, or is only called like one.
    {"shop/models.py": "", "tests/models.py": "class Desk: ...\n", "tests/test_models.py": brings("from .models import Desk", "Desk()")},
    {"lib/install.js": "", "lib/install-test.js": "module.exports = () => 1;\n", "test/lib/install-test.js": "const run = require('../../lib/install-test.js');\ntest('works', run);\n"},
    # That of another package, by the language's own mark, or in a folder at the top that is not called for tests.
    {"packages/till_tools/bin/till.dart": "", "packages/till_tools/pubspec.yaml": "", "packages/till_test/pubspec.yaml": "", "packages/till_test/lib/till_test.dart": "test('works', () {});\n"}, {"src/billing.ts": "", "integration/billing.spec.ts": A_TEST[".ts"]},
    # What a runner never takes for a test, whatever it is called and says of tests.
    {"src/Invoice.php": "", "tests/InvoiceTest.php": "class InvoiceTest extends TestCase\n{\n}\n"},
    {"src/billing.ts": "", "test/billing.ts": "import '../src/billing';\n\nexport const late = (t: RegExp, day: string) => t.test(day);\n"},
    {"src/polyfill.ts": "", "src/setupTests.ts": "import './polyfill';\n// Run `CI=1 npm test` to see more.\n"},
    {"src/shop.ts": "", ".shop-test.js": "module.exports = defineConfig({ files: `out/${suite.name.toLowerCase()}/test/`, root: `out/test` });\n"},
    {"src/lib/folder.ts": "export function folderOf() {}\n", "src/cli/shop-test.ts": "import { folderOf } from '../lib/folder';\n/** What `shop test` (or test('all')) does. */\nexport const shopTest = () => folderOf();\n"},
    {"packages/lint/src/vitals.ts": "", "test/unit/lint/vitals/test.tsx": "export function Test() {\n  return <img />;\n}\n"},
    {"src/main/java/shop/Desk.java": "package shop;\n\npublic class Desk {}\n", "src/test/java/shop/DeskTest.java": "package shop;\n\n/** A {@link Test test} of a {@link Desk}. */\n@Test\npublic @interface DeskTest {\n}\n"},
    {"src/till/parse.rs": "pub fn parse() {}\n\n#[cfg(test)]\npub(crate) fn parse_low() {}\n"}, {"src/till/line.rs": "// `#[cfg(test)]` is nowhere here.\npub struct Line;\n"},
    # What no test calls, or none in that language.
    {"src/desk/PriceFilter.css": "", "src/desk/PriceFilter.test.tsx": A_TEST[".ts"]}, {"build/wsl.psm1": "function Install { }\n", "test/wsl.test.ts": f"{A_TEST['.ts']}// Install it first.\n"},
    {"src/types.py": "", "tests/test_desk.py": brings("import types", "types.SimpleNamespace()")}])  # A module that Python has.
def test_a_file_is_not_given_the_tests_of_another(forge, tmp_path, files):
    source = next(iter(project(tmp_path, files)))
    assert forge.test_finder.Tests(tmp_path, files).of({source: files[source]}) == {source: []}


@pytest.mark.parametrize(("source", "text", "test", "says"), [
    # What a test says of a file or uses of it, in a language where it need not bring that in, does not tell that it is about the file.
    ("lib/shop/desk.rb", "class PriceDesk\nend\n", "test/mail_test.rb", "PriceDesk.new"), ("src/PriceDesk.php", "<?php\n\nclass PriceDesk {}\n", "tests/MailTest.php", "new PriceDesk();"),
    ("src/desk.go", "package shop\n\nfunc OpenDesk() {}\n", "src/mail_test.go", "func opens() { OpenDesk() }"), ("src/PriceDesk.cs", "public class PriceDesk {}\n", "tests/MailTests.cs", "class Desks { PriceDesk one; }"),
    ("src/main/java/shop/PriceDesk.java", "class PriceDesk {}\n", "src/test/java/shop/MailTest.java", "class Desks { PriceDesk one; }"), ("shop/desk.py", "class PriceDesk: ...\n", "tests/test_mail.py", "# Unlike PriceDesk."),
    ("shop/desk.py", "class PriceDesk: ...\n", "tests/test_price_and_desk.py", ""),
    # Nor does an import of which nothing is there once the test runs, or in whose place it puts something else.
    ("src/desk.ts", "export class PriceDesk {}\n", "src/mail.test.ts", "import type { PriceDesk } from './desk';"), ("src/desk.ts", "export class PriceDesk {}\n", "src/mail.test.ts", "import { type PriceDesk, type Lamp as Light } from './desk';"),
    ("src/types.ts", "export type PriceDesk = { open: boolean };\n\nexport interface PriceTill {\n  close(): void;\n}\n", "src/mail.test.ts", "import { PriceDesk } from './types';"),
    ("src/desk.ts", "export class PriceDesk {}\n", "src/mail.test.ts", "// import { PriceDesk } from './desk';\n/* import { PriceDesk } from './desk'; */\n/*\nimport { PriceDesk } from './desk';\n*/"),
    ("src/desk.ts", "export class PriceDesk {}\n", "src/mail.test.ts", "import {\n  PriceDesk,\n} from './desk';\nTest.create({ providers: [Mail, { provide: PriceDesk, useValue: { open: () => 1 } }] });"),
    ("shop/desk.py", "class PriceDesk: ...\n", "tests/test_mail.py", "import typing\n\nif typing.TYPE_CHECKING:\n    import shop.mail\n\n    from shop.desk import PriceDesk"),
    ("src/desk.ts", "export class PriceDesk {}\n", "src/mail.test.ts", "start(); // import { PriceDesk } from './desk';\nstop(); /* import('./desk') */"),
    # Nor does a program that it writes.
    ("src/desk.ts", "export class PriceDesk {}\n", "src/mail.test.ts", "build(`\nimport { PriceDesk } from './desk';\nexport default ${name(`x`)};\n`);"),
    *(("shop/desk.py", "class PriceDesk: ...\n", "tests/test_mail.py", f"pytester.makepyfile({quotes}\nfrom shop.desk import PriceDesk\n{quotes})") for quotes in ('"' * 3, "'" * 3)),
    # Only a test of the same package tells, whether that has a `src` or not.
    *((f"packages/{one}desk.ts", "export class PriceDesk {}\n", f"packages/{other}mail.test.ts", f"import {{ PriceDesk }} from '{way}desk';\n") for one, other, way in (("core/", "mail/", "../core/"), ("lib/", "app/", "../lib/"), ("lib/src/", "mail/src/", "../../lib/src/"))),
    ("till/src/desk.ts", "export default 1;\n", "mail/test/mail.test.ts", "import page from '../../till/src/desk';"), ("src/desk.ts", "export default 1;\n", "attestation/mail.test.ts", "import page from '../src/desk';"), ("libs/till/till/desk.py", "class PriceDesk: ...\n", "libs/mail/tests/test_mail.py", "from till.desk import PriceDesk")])
def test_what_does_not_tell_that_a_test_is_about_a_file(forge, tmp_path, source, text, test, says):
    packages = {f"{folder}/{name}": text for folder in ("packages/core", "packages/mail", "packages/lib", "packages/app", "libs/till", "libs/mail") for name, text in (("package.json", "{}"), ("pyproject.toml", ""))}
    files = project(tmp_path, packages | {source: text, test: f"{a_test(test)}{says}\n"})
    assert forge.test_finder.Tests(tmp_path, files).of({source: text}) == {source: []}


def test_a_user_may_have_set_git_to_print_otherwise(forge, tmp_path):
    files = project(tmp_path, {"shop/billing.py": "def send_reminder(): ...\n", "tests/test_flows.py": "from shop.billing import send_reminder\n\n\ndef test_it(): send_reminder()\n"})
    write(tmp_path, {"attributes": "*.py -diff\n"})
    for name, value in (("core.attributesFile", str(tmp_path / "attributes")), ("color.ui", "always"), ("color.grep", "always"), ("grep.lineNumber", "true"), ("grep.column", "true"), ("submodule.recurse", "true")):
        git(tmp_path, "config", name, value)
    assert forge.test_finder.Tests(tmp_path, files).of({"shop/billing.py": files["shop/billing.py"]}) == {"shop/billing.py": ["tests/test_flows.py"]}


def test_a_test_counts_before_git_knows_it(forge, tmp_path):
    files = project(tmp_path, {"shop/billing.py": "def send_reminder(): ...\n"}) | {"tests/test_flows.py": "from shop.billing import send_reminder\n\n\ndef test_it(): send_reminder()\n"}
    write(tmp_path, files)
    assert forge.test_finder.Tests(tmp_path, files).of({"shop/billing.py": files["shop/billing.py"]}) == {"shop/billing.py": ["tests/test_flows.py"]}


def test_more_names_than_one_command_takes_are_searched_in_turns(forge, tmp_path, monkeypatch):
    names = [f"send_reminder_{number}" for number in range(4)]
    files = project(tmp_path, {f"shop/{name}/desk.py": f"def {name}(): ...\ndef print_{name}(): ...\n" for name in names}
                    | {f"tests/test_flow_{at}.py": f"from shop.{name}.desk import {name}, print_{name}\n\n\ndef test_it(): {name}(print_{name}())\n" for at, name in enumerate(names)})
    monkeypatch.setattr(forge.test_finder, "AT_ONCE", 3)
    sources = {path: text for path, text in files.items() if path.startswith("shop/")}
    assert forge.test_finder.Tests(tmp_path, files).of(sources) == {f"shop/{name}/desk.py": [f"tests/test_flow_{at}.py"] for at, name in enumerate(names)}


def test_a_file_that_many_tests_bring_in_is_what_none_of_them_is_about(forge, tmp_path):
    files = project(tmp_path, {"shop/billing.py": "def print_invoice(): ...\n"} | {f"tests/test_flow_{number}.py": brings("from shop.billing import print_invoice", "print_invoice()") for number in range(13)})
    text = {"shop/billing.py": files["shop/billing.py"]}
    assert forge.test_finder.Tests(tmp_path, files).of(text) == {"shop/billing.py": []}
    del files["tests/test_flow_0.py"]
    assert forge.test_finder.Tests(tmp_path, files).of(text, 1) == {"shop/billing.py": ["tests/test_flow_1.py"]}


def test_only_tests_of_its_own_package_are_read_for_what_they_bring_in(forge, tmp_path):
    """Thousands in a big project may say `utils`."""
    files = project(tmp_path, {f"{package}/{name}": text for package in ("desk", "till") for name, text in (
        ("package.json", "{}"), ("src/utils.ts", "export function price() {}\n"), ("test/flow.test.ts", "import { price } from '../src/utils'\n" + A_TEST[".ts"]))})
    tests = forge.test_finder.Tests(tmp_path, files)
    assert tests.of({"desk/src/utils.ts": files["desk/src/utils.ts"]}) == {"desk/src/utils.ts": ["desk/test/flow.test.ts"]}
    assert [*tests.imports.found] == ["desk/test/flow.test.ts"]


def test_many_files_of_one_name_take_no_time(forge, tmp_path):
    files = {f"app/page{number}/{name}": text for number in range(1500) for name, text in (("page.tsx", ""), ("page.test.tsx", A_TEST[".ts"]), ("utils.py", ""), ("test_flow.py", "from utils import price\n" + A_TEST[".py"]))}
    files = project(tmp_path, {"app/last/page.tsx": "export function LonelyDesk() {}\n", "app/last/utils.py": ""} | files)
    tests, begun = forge.test_finder.Tests(tmp_path, files), time.process_time()
    assert tests.of({path: files[path] for path in ("app/last/page.tsx", "app/last/utils.py", "app/page7/utils.py")}) == {"app/last/page.tsx": [], "app/last/utils.py": [], "app/page7/utils.py": ["app/page7/test_flow.py"]}
    assert time.process_time() - begun < 5


@pytest.mark.parametrize(("source", "test", "text"), [
    *(("shop/billing.py", "tests/test_billing.py", text) for text in ("KEY = 0x" + "a1" * 50_000, "KEY = '" + "a-" * 50_000 + "'", "KEY = '" + "shop." * 20_000 + "'", "import " + "shop." * 20_000, "\n" * 100_000,
                                                                          "from" + " " * 100_000 + "x", "from shop import (" + "a," * 50_000, "\\'" * 50_000)),
    *(("src/main/java/shop/Billing.java", "src/test/java/shop/BillingTest.java", text) for text in ("import" + " " * 100_000 + "x", "abstract " * 11_000, "@Slow\n" * 16_000 + ";", "TEST_" * 20_000)),
    *(("src/billing.ts", "tests/flows.test.ts", text) for text in ("import" + " " * 100_000 + "x", "  import a\n" * 11_000, "export a\n" * 11_000, "/* " * 40_000 + "*/", "type " * 20_000, "import type A\n" * 8_000, "\\'" * 50_000, "\\`" * 50_000)), ("till/billing.go", "till/billing_test.go", "func" + " " * 100_000 + "x"),
    ("src/Billing.php", "tests/BillingTest.php", "use" + " " * 100_000 + "x")])
def test_a_long_line_takes_no_time(forge, tmp_path, source, test, text):
    files = project(tmp_path, {source: f"{text}\n{DEFINES.get(PurePosixPath(source).suffix, '')}", test: f"{text}\n{a_test(test)}import {{ PriceFilter }} from '../src/billing';\n"})
    tests, begun = forge.test_finder.Tests(tmp_path, files), time.process_time()
    assert tests.of({source: files[source]}) == {source: [test]}
    assert time.process_time() - begun < 5
