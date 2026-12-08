import { expect, test, type Page } from "@playwright/test";

const EMAIL = process.env.E2E_EMAIL ?? "e2e@grammaros.test";
const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-pass-123";

// Logs in with a dedicated test account, registering it on first run.
async function login(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(EMAIL);
  await page.getByLabel("Mật khẩu").fill(PASSWORD);
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  const failed = page.getByText("Email hoặc mật khẩu không đúng");
  await Promise.race([page.waitForURL("/"), failed.waitFor()]);
  if (await failed.isVisible()) {
    await page.goto("/register");
    await page.getByLabel("Email").fill(EMAIL);
    await page.getByLabel("Mật khẩu, ít nhất 8 ký tự").fill(PASSWORD);
    await page.getByLabel("Nhập lại mật khẩu").fill(PASSWORD);
    await page.getByRole("button", { name: "Tạo tài khoản" }).click();
    await page.waitForURL("/onboarding");
    await page.goto("/");
  }
}

test("core loop: diagnostic, lesson, try before answer, review rating", async ({ page }) => {
  test.setTimeout(120_000); // the review may serve a sentence that waits for AI grading
  await login(page);
  await page.request.delete("/api/v1/data"); // lessons resume saved answers; every run starts fresh
  await page.goto("/grammar/grammar_sva_001");
  await page.getByRole("button", { name: "1. Kiểm tra nhanh" }).click();
  // diagnostic hides the grammar title
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Kiểm tra nhanh");
  await page.getByLabel("allows").check();
  await page.getByRole("button", { name: "Kiểm tra câu" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Đúng" })).toBeVisible();

  await page.getByRole("button", { name: "2. Bài học" }).click();
  await expect(page.getByRole("heading", { name: "Subject–verb agreement" })).toBeVisible();
  await expect(page.getByText("Nguồn tham khảo")).toBeVisible();
  const done = page.getByRole("button", { name: "Đánh dấu đã học xong phần cốt lõi" });
  if (await done.isVisible()) await done.click();
  await page.getByRole("button", { name: "Tiếp tục" }).click();

  // practice: wrong first, then try again, then reveal
  await page.getByLabel("are").check();
  await page.getByRole("button", { name: "Kiểm tra câu" }).click();
  await expect(page.getByText("Chưa đúng")).toBeVisible();
  await page.getByRole("button", { name: "Thử lại" }).click();
  await page.getByLabel("is").check();
  await page.getByRole("button", { name: "Kiểm tra câu" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Đúng" })).toBeVisible();

  // review: answer something, rating buttons say when the next review is
  await page.goto("/review");
  await expect(page.getByText(/Mục 1 trên/)).toBeVisible();
  const radio = page.getByRole("radio").first();
  if (await radio.isVisible()) await radio.check();
  else await page.getByRole("textbox").first().fill("Every student has a laptop.");
  await page.getByRole("button", { name: "Kiểm tra câu" }).click();
  await expect(page.getByText(/lần sau:/).first()).toBeVisible({ timeout: 45_000 }); // a production item waits for AI grading
  await page.keyboard.press("1");
  await expect(page.getByText(/Mục 2 trên|Đã ôn xong/)).toBeVisible();
});

test("knowledge base: search, save, quiz; writing studio: plan, write, autosave", async ({ page }) => {
  await login(page);
  await page.goto("/knowledge");
  await page.getByRole("searchbox").fill("routine tasks");
  await page.getByRole("button", { name: "Tìm", exact: true }).click();
  await expect(page.getByText("1 cụm ý khớp")).toBeVisible();
  const save = page.getByRole("button", { name: "Lưu: automate routine tasks" });
  if (await save.isVisible()) await save.click();
  await expect(page.getByRole("button", { name: "Bỏ lưu: automate routine tasks" })).toBeVisible();

  await page.goto("/knowledge/quiz");
  const card = page.getByText("tự động hóa công việc lặp lại");
  if (await card.isVisible()) {
    await page.getByRole("textbox").fill("automate routine tasks");
    await page.getByRole("button", { name: "Xem đáp án" }).click();
    await expect(page.getByText("Đúng cụm từ")).toBeVisible();
    await page.getByRole("button", { name: "Nhớ được" }).click();
  }

  await page.goto("/writing");
  await page.getByRole("button", { name: "Bắt đầu viết" }).first().click();
  await page.waitForURL(/\/writing\/[0-9a-f-]{36}$/);
  await page.getByRole("button", { name: "2. Ý tưởng" }).click();
  await page.getByPlaceholder("Ý của bạn, mỗi dòng một ý").fill("machines do boring work\ncompanies save money");
  await page.getByRole("button", { name: "Bí ý? Gợi mở bằng câu hỏi" }).click();
  await expect(page.getByText(/Câu hỏi gợi mở/)).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: "4. Viết" }).click();
  const text = "Automation brings more benefits than problems for most workers today.";
  await page.getByPlaceholder("Bài viết của bạn").fill(text);
  await expect(page.getByText("Đã tự lưu")).toBeVisible();
  await page.waitForTimeout(1200); // autosave debounce
  await page.reload();
  await expect(page.getByPlaceholder("Bài viết của bạn")).toHaveValue(text);
  await page.screenshot({ path: "e2e/.shots/studio-write.png", fullPage: true });
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Xóa bài này" }).click(); // keep the test account tidy
  await page.waitForURL("/writing");
});

test("task 1 prompts show their chart, table or process", async ({ page }) => {
  await login(page);
  for (const scheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
    for (const width of [390, 1280]) {
      await page.setViewportSize({ width, height: 900 });
      for (const id of ["w1_cinema_line", "w1_commute_bar", "w1_energy_pie", "w1_spending_table", "w1_recycling_process"]) {
        const d = await (await page.request.post("/api/v1/writing/drafts", { data: { prompt_id: id } })).json();
        await page.goto(`/writing/${d.id}`);
        await expect(page.locator("figure").first()).toBeVisible();
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
        expect(overflow, `horizontal scroll on ${id}`).toBe(false);
        await page.locator("figure").first().screenshot({ path: `e2e/.shots/task1-${scheme}-${width}-${id}.png` });
        await page.request.delete(`/api/v1/writing/drafts/${d.id}`);
      }
    }
  }
  // method tips per step; Task 1 plans by intro / overview / body
  const d = await (await page.request.post("/api/v1/writing/drafts", { data: { prompt_id: "w1_cinema_line" } })).json();
  await page.goto(`/writing/${d.id}`);
  await expect(page.getByText("Phương pháp cho dạng này: Biểu đồ đường (line graph)")).toBeVisible();
  await page.getByRole("button", { name: "3. Dàn ý" }).click();
  await page.getByLabel(/2\. Overview/).fill("All three countries fell by 2020.");
  await page.getByRole("button", { name: "4. Viết" }).click();
  await expect(page.getByText("All three countries fell by 2020.")).toBeVisible(); // plan beside the text box
  await page.getByRole("button", { name: "5. Phản hồi" }).click();
  await expect(page.getByText("Tự kiểm tra trước khi nhận phản hồi")).toBeVisible();
  await page.screenshot({ path: "e2e/.shots/task1-feedback-checklist.png", fullPage: true });
  await page.request.delete(`/api/v1/writing/drafts/${d.id}`);
});

test("free sentence gets naturalness coaching, not only right or wrong", async ({ page }) => {
  await login(page);
  await page.goto("/grammar/grammar_sva_001");
  await page.getByRole("button", { name: "4. Tự viết câu" }).click();
  await page.getByRole("button", { name: /^Câu 1: / }).click();
  const redo = page.getByRole("button", { name: /^(Làm lại câu này|Thử lại)$/ });
  if (await redo.isVisible()) await redo.click(); // a saved answer from an earlier run
  await page.getByRole("textbox").first().fill("My best friend go to the gym every morning which make him very healthy");
  await page.getByRole("button", { name: "Kiểm tra câu" }).click();
  await expect(page.getByText(/Độ tự nhiên:/)).toBeVisible({ timeout: 90_000 });
  // feedback sits under the sentence, above the model answer, not in the side margin
  await expect(page.locator("aside").getByText(/Độ tự nhiên:/)).toHaveCount(0);
  await expect(page.getByText("Hướng cải thiện, áp dụng được cho câu sau")).toBeVisible();
  await page.screenshot({ path: "e2e/.shots/production-naturalness.png", fullPage: true });

  // coming back reopens the saved answer and feedback instead of a blank exercise
  await page.reload();
  await page.getByRole("button", { name: "4. Tự viết câu" }).click();
  await expect(page.getByText(/Mục [2-4] trên/)).toBeVisible(); // resumes at the first unanswered item
  await page.getByRole("button", { name: /^Câu 1: / }).click();
  await expect(page.getByText(/Độ tự nhiên:/)).toBeVisible();
});

test("chat bubble answers about the current page", async ({ page }) => {
  await login(page);
  await page.goto("/grammar/grammar_sva_001");
  await page.getByRole("button", { name: "2. Bài học" }).click();
  await page.getByRole("button", { name: "Mở hỏi đáp với AI về trang đang xem" }).click();
  await page.getByLabel("Câu hỏi cho AI").fill("Vì sao 'The number of cars' đi với 'is'?");
  await page.getByRole("button", { name: "Gửi" }).click();
  await expect(page.getByText("AI trả lời:")).toBeAttached({ timeout: 90_000 });
  await page.screenshot({ path: "e2e/.shots/chat-bubble.png" });
  await page.getByRole("button", { name: "Đóng" }).click();
  await expect(page.getByRole("button", { name: "Mở hỏi đáp với AI về trang đang xem" })).toBeVisible();
});

test("vocab bank: words become chunks sorted by topic, then combined in practice", async ({ page }) => {
  test.setTimeout(150_000);
  await login(page);
  await page.goto("/vocab");
  await page.getByPlaceholder("Từ hoặc cụm từ, cách nhau bằng dấu phẩy").fill("commute, pack light");
  await page.getByRole("button", { name: "Thêm vào sổ" }).click();
  await expect(page.getByText(/Đã thêm \d+ cụm|Đã có trong sổ/)).toBeVisible({ timeout: 90_000 });
  await expect(page.getByText("pack light").first()).toBeVisible();
  await expect(page.getByText("từ “commute”")).toBeVisible(); // a single word was turned into a chunk
  // move a chunk to "other", then filter the list by that topic
  const row = page.getByRole("listitem").filter({ hasText: "pack light" });
  await row.getByLabel("Chuyển chủ đề").selectOption({ label: "Chủ đề khác" });
  await expect(page.getByRole("heading", { name: /Chủ đề khác/ })).toBeVisible();
  await page.getByRole("combobox", { name: "Chủ đề", exact: true }).selectOption("other");
  await expect(page.getByText("từ “commute”")).toHaveCount(0);
  await page.getByRole("combobox", { name: "Chủ đề", exact: true }).selectOption("");
  await expect(page.getByText("từ “commute”")).toBeVisible();
  await page.getByRole("button", { name: "Lấy cụm để luyện" }).click();
  await expect(page.getByPlaceholder("Câu trả lời của bạn, dùng cả các cụm trên")).toBeVisible();
  await page.screenshot({ path: "e2e/.shots/vocab.png", fullPage: true });
});

test("each grammar stage ends with a cumulative test that opens after its lessons", async ({ page }) => {
  await login(page);
  await page.goto("/grammar");
  await expect(page.getByText("Bài test cuối chặng")).toHaveCount(6);
  await expect(page.getByText("Mở khi mọi bài trong chặng đã xong 4/4 phần.").first()).toBeVisible();
});

test("light mode can be chosen even when the system is dark, and it sticks", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await login(page);
  const bg = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  await page.goto("/settings");
  expect(await bg()).toBe("rgb(27, 20, 16)"); // follows the system
  const pick = page.getByLabel("Chế độ màu (lưu trên thiết bị này)");
  await pick.selectOption({ label: "Sáng" });
  expect(await bg()).toBe("rgb(251, 245, 236)");
  await page.goto("/grammar");
  expect(await bg()).toBe("rgb(251, 245, 236)"); // saved across pages and reloads
  await page.goto("/settings");
  await page.getByLabel("Chế độ màu (lưu trên thiết bị này)").selectOption({ label: "Theo hệ thống" });
  expect(await bg()).toBe("rgb(27, 20, 16)");
});

test("phone bar holds the daily places, the rest sits behind Thêm", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await login(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Thêm" }).click();
  await page.getByRole("link", { name: "Sổ lỗi" }).click();
  await page.waitForURL("/errors");
  await expect(page.getByRole("button", { name: "Thêm" })).toHaveAttribute("aria-expanded", "false");
});

const PAGES = ["/register", "/", "/grammar", "/grammar/grammar_pp_ps_001", "/review", "/errors", "/progress", "/settings", "/knowledge", "/knowledge/topic_technology",
  "/knowledge/quiz", "/vocab", "/writing", "/writing/method", "/dev/annotated"];

for (const scheme of ["light", "dark"] as const) {
  for (const width of [390, 1280]) {
    test(`screenshots ${scheme} ${width}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
      await page.setViewportSize({ width, height: 900 });
      await login(page);
      for (const p of PAGES) {
        await page.goto(p);
        await page.waitForLoadState("networkidle");
        if (p.startsWith("/grammar/")) await page.getByRole("button", { name: "2. Bài học" }).click();
        // 28.7: no horizontal scroll
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
        expect(overflow, `horizontal scroll on ${p}`).toBe(false);
        await page.screenshot({ path: `e2e/.shots/${scheme}-${width}${p.replaceAll("/", "_") || "_home"}.png`, fullPage: true });
      }
    });
  }
}
