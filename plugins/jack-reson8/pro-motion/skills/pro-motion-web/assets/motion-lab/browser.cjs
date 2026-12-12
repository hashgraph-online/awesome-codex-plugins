// Optional dev check. Install playwright-core and its Chromium headless shell.
// node browser.cjs [path to offline HTML] [screenshot directory]
const { chromium } = require("playwright-core"),
  path = require("node:path"),
  fs = require("fs"),
  assert = require("assert/strict");
(async () => {
  const browser = await chromium.launch(
      process.env.CHROME ? { executablePath: process.env.CHROME } : {},
    ),
    errors = [];
  const dir = process.argv[3];
  if (dir) fs.mkdirSync(dir, { recursive: true });
  try {
    for (const [width, height, reduce] of [
      [1440, 900, false],
      [390, 844, false],
      [844, 390, false],
      [320, 568, false],
      [390, 844, true],
    ]) {
      const page = await browser.newPage({
        viewport: { width, height },
        reducedMotion: reduce ? "reduce" : "no-preference",
      });
      page.on("pageerror", (e) => errors.push(e.message));
      page.on("console", (m) => {
        if (m.type() === "error") errors.push(m.text());
      });
      await page.goto(
        require("url").pathToFileURL(
          path.resolve(process.argv[2] || path.join(__dirname, "index.html")),
        ).href,
      );
      const buttons = page.locator("nav button");
      const wait = () =>
        page.evaluate(
          () =>
            new Promise((r) =>
              requestAnimationFrame(() => requestAnimationFrame(() => r())),
            ),
        );
      assert.equal(await buttons.count(), 5);
      for (let i = 0; i < (await buttons.count()); i++) {
        await buttons.nth(i).click();
        await wait();
        const sample = async (n) => {
          await page.locator("[type=range]").evaluate((e, n) => {
            e.value = n;
            e.dispatchEvent(new Event("input"));
          }, n);
          await wait();
          return page.locator("#stage").screenshot();
        };
        const a = await sample(450);
        if (dir)
          fs.writeFileSync(
            dir + "/" + width + "-" + i + (reduce ? "-r" : "") + ".png",
            await page.screenshot(),
          );
        const b = await sample(880),
          c = await sample(450);
        if (!a.equals(c) || a.equals(b)) errors.push([width, i, "reverse"]);
        let bounds = await page.evaluate(() => [
          document.documentElement.scrollWidth,
          document.querySelector("footer").getBoundingClientRect().bottom,
          document.querySelector("output").innerText,
        ]);
        if (bounds[0] > width || bounds[1] > height + 1)
          errors.push([width, i, bounds]);
        await page.locator("#finish").click();
        await wait();
        assert.equal(await page.locator("output").innerText(), "100.0%");
        await page.locator("#reset").click();
        await wait();
        assert.equal(await page.locator("output").innerText(), "0.0%");
      }

      await page.locator("#listen").click();
      await page.waitForFunction(
        () => document.querySelector("#listen").innerText.includes("停止"),
        null,
        { timeout: 2500 },
      );
      await page.waitForFunction(
        () =>
          playing &&
          playing.buffer.duration > 2.79 &&
          playing.buffer.getChannelData(0).some((x) => x > 0.09),
      );
      if (reduce) await page.waitForFunction(() => playing === null);
      else {
        await buttons.first().click();
        assert(await page.evaluate(() => playing === null));
      }
      await buttons.first().click();
      await page.locator("[type=range]").focus();
      await page.keyboard.press("End");
      await wait();
      assert.equal(await page.locator("output").innerText(), "100.0%");
      if (!reduce) {
        await page.mouse.move(width / 2, height / 2);
        await page.mouse.wheel(0, -height);
        await page.waitForFunction(
          () => Number(document.querySelector("[type=range]").value) < 900,
        );
        await page.setViewportSize({ width: height, height: width });
        await wait();
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        );
      }
      console.log(width, height, reduce, errors);
      await page.close();
    }
    assert.equal(errors.length, 0);
  } finally {
    await browser.close();
  }
})();
