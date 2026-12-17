/* Does an animation player start on its own, and only when it should?
 *
 * assets/anim.js starts a video muted and looping once half of it is on screen,
 * pauses it when it leaves, keeps it paused once the participant paused it, and
 * never starts it on its own under prefers-reduced-motion. This drives a real
 * page through those cases.
 *
 *     node scripts/anim_autoplay_check.js <base-url> <user> <password> <page> [path-to-playwright]
 *
 * e.g. node scripts/anim_autoplay_check.js http://127.0.0.1:8080 eleve s3cret /workshop/canard
 *
 * <page> must show at least one animation (`<!-- ws:anim … -->`) in an open
 * step for <user>, below the fold of an 800 px high window.
 *
 * Needs Playwright, so it is not part of scripts/phase2_validate.py.
 */
const [BASE, USER, PASS, PAGE] = process.argv.slice(2, 6);
const PLAYWRIGHT = process.argv[6] || "playwright";
if (!PAGE) {
  console.error("usage: node scripts/anim_autoplay_check.js <base-url> <user> <password> <page> [path-to-playwright]");
  process.exit(2);
}
const { chromium } = require(PLAYWRIGHT);

const failures = [];
function check(cond, label) {
  console.log((cond ? "ok   " : "FAIL ") + label);
  if (!cond) failures.push(label);
}

async function open(browser, reduced) {
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 800 },
                                         reducedMotion: reduced ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  await page.goto(BASE + "/login");
  const nonce = await page.evaluate(() => window.init && window.init.csrfNonce);
  await page.request.post(BASE + "/login", { form: { name: USER, password: PASS, nonce, _submit: "Submit" },
                                             maxRedirects: 0 });
  await page.goto(BASE + PAGE);
  await page.waitForSelector("video.ws-anim-video", { state: "attached", timeout: 15000 });
  await page.waitForTimeout(1000);
  return page;
}

const paused = (video) => video.evaluate((v) => v.paused);
const away = (page) => page.evaluate(() => window.scrollTo(0, 0)).then(() => page.waitForTimeout(700));
const back = (video, page) => video.scrollIntoViewIfNeeded().then(() => page.waitForTimeout(1200));

(async () => {
  const browser = await chromium.launch();
  try {
    let page = await open(browser, false);
    let video = page.locator("video.ws-anim-video:visible").first();
    await away(page);
    check(await paused(video), "off screen, the video waits");
    await back(video, page);
    check(!(await paused(video)), "on screen, it plays on its own");
    check(await video.evaluate((v) => v.muted && v.loop), "muted and looping");
    await away(page);
    check(await paused(video), "it pauses when it leaves the screen");
    await back(video, page);
    check(!(await paused(video)), "and plays again when it comes back");
    await video.click();
    await page.waitForTimeout(300);
    check(await paused(video), "a click pauses it");
    await away(page);
    await back(video, page);
    check(await paused(video), "paused by the participant, it stays paused across a scroll");
    await video.click();
    await page.waitForTimeout(500);
    check(!(await paused(video)), "a second click plays it");
    await page.context().close();

    page = await open(browser, true);
    video = page.locator("video.ws-anim-video:visible").first();
    await back(video, page);
    check(await paused(video), "with prefers-reduced-motion, it waits for a click");
  } finally {
    await browser.close();
  }
  console.log(failures.length ? `FAILURES: ${JSON.stringify(failures)}` : "ALL GREEN");
  process.exit(failures.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
