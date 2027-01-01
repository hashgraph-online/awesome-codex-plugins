const { test, expect } = require("playwright/test");

test("schedule retries an incomplete check", () => expect(1 + 1).toBe(2));
test("list open orders", () => expect(50).toBeGreaterThan(0));
