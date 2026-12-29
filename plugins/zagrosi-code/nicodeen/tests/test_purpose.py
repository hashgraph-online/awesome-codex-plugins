"""What a file says about itself in its first words, and the first words that say nothing about it."""

import time

import pytest

from search_support import forge

MIT = """/*
 * Copyright (c) 2026 Shop
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED.
 */
"""
APACHE = """// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS.
// See the License for the specific language governing permissions and
// limitations under the License.
"""
BSD = """# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice,
#    this list of conditions and the following disclaimer.
"""
GPL = """# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
"""
FOUNDATION = "// Licensed to the .NET Foundation under one or more agreements.\n// The .NET Foundation licenses this file to you under the MIT license.\n\n"
SYMFONY = """<?php

/*
 * This file is part of the Shop package.
 *
 * (c) Ada <ada@example.com>
 *
 * For the full copyright and license information, please view the LICENSE
 * file that was distributed with this source code.
 */

namespace Shop;

"""
XCODE = "//\n//  Billing.swift\n//  Shop\n//\n//  Created by Ada on 1/2/26.\n//\n\nimport Foundation\n\n"
FIRST_WORDS = {
    "a.py": ['"""Bills the customers. Nothing else."""\nimport os\n', "# Copyright 2026 Shop\n\n'''Bills the customers.\n\nMore.'''\n", "#!/usr/bin/env python3\n# Bills the customers.\nimport os\n",
             BSD + "\n# Bills the customers.\nimport os\n", GPL + '"""Bills the customers."""\n'],
    "a.ts": ["/**\n * Bills the customers.\n * @module billing\n */\nimport a from 'a';\n", "/* eslint-disable no-console */\nimport a from 'a';\n\n// Bills the customers.\nexport class Billing {}\n",
             MIT + "\n/** Bills the customers. */\nexport class Billing {}\n", "/**\n * Author: Ada\n * Date: 2026-01-02\n *\n * Bills the customers.\n */\nimport a from 'a';\n"],
    "billing.tsx": ["'use client';\n\nimport { a } from 'a';\n\n// Bills the customers.\nexport default function Billing() {}\n",
                    "import {\n  a,\n  b,\n} from 'a';\n\n/** Bills the customers. */\nexport class Billing {}\n\nexport class Line {}\n"],
    "billing.js": ["const a = require('a');\nconst { b } = require('b');\n\n// Bills the customers.\nclass Billing {}\n\nclass Line {}\n",
                   "// Bills the customers.\nstart(80);\n\nfunction one() {}\n\nfunction other() {}\n"],
    "a.go": ["//go:build linux\n\n// Bills the customers.\npackage billing\n", "package billing\n\nimport \"os\"\n\n// Bills the customers.\ntype Bill struct{}\n",
             "// Bills the customers.\n\n// Keeps one bill.\ntype Bill struct{}\n\ntype Line struct{}\n", APACHE + "\n// Bills the customers.\npackage billing\n",
             "package billing\n\nimport (\n\t\"fmt\"\n\t\"os\"\n)\n\n// Bills the customers.\ntype Bill struct{}\n"],
    "A.java": ["/*\n * Licensed under the Apache License, Version 2.0.\n */\npackage shop;\n\nimport java.util.List;\n\n/**\n * <p>Bills the customers.\n */\npublic class A {}\n"],
    "a.rb": ["# frozen_string_literal: true\n\nrequire \"json\"\n\n# Bills the customers.\nclass A\nend\n"],
    "bill.rb": ["# = Bills the customers.\nclass Bill\nend\n"],
    "invoice_job.rb": ["module Shop\n  # = Shop Invoice \\Job\n  #\n  # Bills the customers.\n  class Billing::InvoiceJob\n  end\n\n  class Other\n  end\nend\n",
                       "# Shop Invoice Job\n# ================\n#\n# Bills the customers.\nclass InvoiceJob\nend\n\nclass Other\nend\n"],
    "A.php": ["<?php\n\nnamespace Shop;\n\nuse Shop\\B;\n\n/**\n * Bills the customers.\n */\nclass A {}\n", SYMFONY + "/**\n * Bills the customers.\n */\nclass A {}\n"],
    "Billing.cs": ["using System;\n\nnamespace Shop;\n\n/// <summary>\n/// Bills the customers.\n/// </summary>\npublic class Billing {}\n",
                   FOUNDATION + "namespace Shop\n{\n    /// <summary>\n    /// Bills the customers.\n    /// </summary>\n    public class Billing {}\n\n    public class Line {}\n}\n"],
    "Billing.kt": ["@file:JvmName(\"Bills\")\n\npackage shop\n\nimport java.util.UUID\n\n/** Bills the customers. */\nclass Billing\n\nclass Line\n"],
    "a.rs": ["//! Bills the customers.\nuse std::io;\n", "#![allow(dead_code)]\n/*! Bills the customers. */\n"],
    "Billing.swift": [XCODE + "/// Bills the customers.\nfinal class Billing {}\n"],
    "a.css": ["/* Bills the customers. */\n\n.bill {\n  color: red;\n}\n"],
    "a.js": ["// ###\n// ### Bills the customers. ###\n// ###\n\nstart(80);\n"],
}


@pytest.mark.parametrize(("path", "text"), [(path, text) for path, texts in FIRST_WORDS.items() for text in texts])
def test_a_file_says_what_it_is_for(forge, path, text):
    assert forge.purpose.purpose(path, text) == "Bills the customers."


@pytest.mark.parametrize(("path", "text"), [
    ("a.py", '"""Billing."""\n'), ("a.py", "# Adds one to a number.\ndef add(n): ...\n\n\ndef take(n): ...\n"),  # One function of several.
    ("a.py", GPL), ("a.py", BSD), ("a.go", APACHE + "package billing\n"), ("a.ts", MIT + "export const a = 1;\n"), ("A.php", SYMFONY + "class A {}\n"), ("A.cs", FOUNDATION + "namespace Shop;\n"),
    ("a.go", "// Copyright 2026 The Shop Authors. All rights reserved.\npackage billing\n"),
    ("a.ts", "// https://example.com/a/long/address/of/a/page\nexport const a = 1;\n"), ("a.ts", "// TODO: bill the customers in their own currency.\nimport a from 'a';\n"),
    ("a.py", "# Standard library imports.\nimport os\n"), ("Billing.swift", XCODE + "final class Billing {}\n"),
    ("a.ts", "// const old = require('old');\nexport const a = 1;\n"), ("a.ts", "export const a = 1;\n\n// Bills the customers.\nexport const b = 1;\n"),
    ("A.cs", "#nullable disable\n// We need lower case for the printer\n#pragma warning disable CA1308\n\nusing System;\n\npublic class A {}\n"),
    ("Bill.swift", "import Foundation\n\n// MARK: Bills the customers\n\nclass Bill {}\n"),
    ("a.ts", "// #region Bills for the customers\nexport const a = 1;\n"), ("bill.rb", "# See Shop::Billing for documentation.\nmodule Bill\nend\n"),
    ("a.css", "/* Leaves the border out, since a bill draws its own. */\n.bill {\n  border: 0;\n}\n"), ("a.ts", "// < --- Bills (not for customers) --- >\n\nexport const a = 1;\n"),
    ("types.ts", "/** The name of one method. */\ntype Method = string;\n\n/** All names. */\nexport type Methods = Method[];\n"),
    ("billing.ts", "/** How long a bill may stay open. */\nconst BILLING_DURATION = 30;\n\nexport class Billing {}\n")])
def test_first_words_about_something_else_do_not_count(forge, path, text):
    assert forge.purpose.purpose(path, text) == ""


@pytest.mark.parametrize(("text", "said"), [
    ("// Bills the customers, e.g. those of a shop. More.\n", "Bills the customers, e.g. those of a shop."), ("// Bills J. Smith and all the others. More.\n", "Bills J. Smith and all the others."),
    ("// 给客户开账单并寄出提醒。还有更多。\n", "给客户开账单并寄出提醒。"), ("/** Bills with {@link Bill the bill} as `Desk` does. */\n", "Bills with the bill as `Desk` does.")])
def test_a_sentence_ends_where_a_reader_would_end_it(forge, text, said):
    assert forge.purpose.purpose("a.ts", text + "import a from 'a';\n") == said


def test_a_long_line_takes_no_time(forge):
    purpose, asked, begun = forge.purpose.purpose, forge.request_words.asked, time.process_time()
    assert purpose("shop/till.js", f"// Counts the coins.\n// {'[' * 100_000}\n") == "Counts the coins."
    assert asked(f"count coins {'a-' * 50_000}")[:2] == ("count", "coin")
    assert time.process_time() - begun < 5
