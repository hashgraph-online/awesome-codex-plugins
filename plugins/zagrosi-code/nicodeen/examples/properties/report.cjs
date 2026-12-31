// Exercise an existing Playwright HTML report from the two tests in fixture.spec.cjs.
const { readFileSync } = require("node:fs");
const { pathToFileURL } = require("node:url");
const { chromium } = require(process.argv[2] || "playwright");

const query = { filter: "orders", miss: "missing", clear: "" };

async function observe(browser, history, width) {
  const context = await browser.newContext({ viewport: { width, height: 850 } });
  try {
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    await page.goto(pathToFileURL("playwright-report/index.html").href);
    const search = page.getByRole("textbox", { name: "Search tests" });
    const orders = page.getByRole("link", { name: "list open orders" });
    const schedule = page.getByRole("link", { name: "schedule retries an incomplete check" });
    await Promise.all([orders.waitFor(), schedule.waitFor()]);
    const results = [];
    for (const action of history) {
      await search.fill(query[action]);
      const filtered = page.getByText(/^Filtered:/);
      await filtered.waitFor({ state: query[action] ? "visible" : "hidden" });
      // The report updates results and search text in the same render.
      const count = await page.getByRole("listitem").count();
      const hasOrders = await orders.isVisible();
      const hasSchedule = await schedule.isVisible();
      if (count === 2 && hasOrders && hasSchedule) results.push("all");
      else if (count === 1 && hasOrders && !hasSchedule) results.push("orders");
      else if (count === 0 && await page.getByText("No tests found").isVisible()) results.push("none");
      else results.push("unexpected");
    }
    return results;
  } finally {
    await context.close();
  }
}

async function main() {
  const { histories } = JSON.parse(readFileSync(0, "utf8"));
  const browser = await chromium.launch();
  try {
    const rows = [];
    for (const history of histories) {
      const mobile = await observe(browser, history, 390);
      const desktop = await observe(browser, history, 1280);
      rows.push(mobile.map((label, i) => label === desktop[i] ? label : "viewport_mismatch"));
    }
    console.log(JSON.stringify(rows));
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
