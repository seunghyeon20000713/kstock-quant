import { expect, test } from "@playwright/test";
import { E2E_BACKEND_URL } from "./constants";

const TEST_PASSWORD = "e2e-test-password";

async function readOutboxToken(page: import("@playwright/test").Page, email: string, expectedSubject: string) {
  const response = await page.request.get(`${E2E_BACKEND_URL}/api/v1/test/outbox/latest?email=${encodeURIComponent(email)}`);
  if (!response.ok()) {
    let detail = "응답 본문을 읽을 수 없습니다.";
    try {
      const payload = await response.json();
      detail = typeof payload.detail === "string" ? payload.detail.slice(0, 200) : "안전한 오류 detail이 없습니다.";
    } catch {
      // Never print an arbitrary response body: it could contain a token.
    }
    throw new Error(`E2E outbox helper failed: HTTP ${response.status()} (${detail})`);
  }
  const payload = await response.json();
  if (payload.subject !== expectedSubject) throw new Error("E2E outbox helper returned an unexpected message type.");
  const parsed = new URL(`http://localhost${payload.body}`);
  const tokens = parsed.searchParams.getAll("token");
  if (tokens.length !== 1 || !tokens[0] || tokens[0].length < 32) throw new Error("E2E outbox token format is invalid.");
  return tokens[0];
}

async function expectSafeApiSuccess(response: import("@playwright/test").Response) {
  if (response.ok()) return;
  let detail = "안전한 오류 detail이 없습니다.";
  try { const payload = await response.json(); if (typeof payload.detail === "string") detail = payload.detail.slice(0, 200); } catch {}
  throw new Error(`Password reset API failed: HTTP ${response.status()} (${detail})`);
}

test("회원가입부터 설정 저장, 관심 종목, 로그아웃까지 핵심 흐름", async ({ page, context }, testInfo) => {
  const testEmail = `e2e-${testInfo.workerIndex}-${Date.now()}@example.com`;
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "K-Stock Quant" })).toBeVisible();
  await page.getByRole("button", { name: "랭킹" }).click();
  await expect(page.locator("#ranking-results")).toBeInViewport();
  await expect(page.getByRole("link", { name: "테스트전자" })).toBeVisible();
  await expect(page.getByText("재무지표 기준일: 2026-01-05")).toBeVisible();
  await expect(page.getByText("완료 시각: 2026-01-06 03:01 KST")).toBeVisible();
  await expect(page.getByText("직전 거래일 랭킹이 쌓이면 변동이 표시됩니다.")).toBeVisible();
  const changeFilter = page.getByLabel("랭킹 변동");
  await changeFilter.selectOption("up");
  await expect(page).toHaveURL(/change=up/);
  await changeFilter.selectOption("all");
  await expect(page).not.toHaveURL(/change=up/);

  await page.getByRole("button", { name: "회원가입" }).click();
  const registerDialog = page.getByRole("dialog", { name: "회원가입" });
  await registerDialog.getByPlaceholder("이메일").fill(testEmail);
  await registerDialog.getByPlaceholder("비밀번호 (8자 이상)").fill("short");
  await registerDialog.getByPlaceholder("비밀번호 확인").fill("different");
  await registerDialog.getByRole("button", { name: "가입하기" }).click();
  await expect(registerDialog.getByText("비밀번호는 8자 이상이어야 합니다.")).toBeVisible();

  await registerDialog.getByPlaceholder("비밀번호 (8자 이상)").fill(TEST_PASSWORD);
  await registerDialog.getByPlaceholder("비밀번호 확인").fill(TEST_PASSWORD);
  const registerRequest = page.waitForResponse((response) => response.url().endsWith("/api/v1/auth/register") && response.request().method() === "POST");
  await registerDialog.getByRole("button", { name: "가입하기" }).click();
  await expectSafeApiSuccess(await registerRequest);
  await expect(page.getByText(testEmail)).toBeVisible();
  const authCookie = (await context.cookies()).find((cookie) => cookie.name === "kstock_access_token");
  expect(authCookie?.httpOnly).toBe(true);

  const verificationToken = await readOutboxToken(page, testEmail, "K-Stock Quant 이메일 인증");
  const [verifyRequest] = await Promise.all([
    page.waitForResponse((response) => new URL(response.url()).pathname === "/api/v1/auth/verify-email" && response.request().method() === "POST"),
    page.goto(`/verify-email?token=${verificationToken}`),
  ]);
  await expectSafeApiSuccess(verifyRequest);
  await expect(page.getByRole("status")).toHaveText("이메일 인증이 완료되었습니다.");

  await page.goto("/forgot-password");
  await page.getByPlaceholder("이메일").fill(testEmail);
  const resetRequest = page.waitForResponse((response) => new URL(response.url()).pathname === "/api/v1/auth/password-reset/request" && response.request().method() === "POST");
  await page.getByRole("button", { name: "재설정 이메일 요청" }).click();
  await expectSafeApiSuccess(await resetRequest);
  await expect(page.getByText("입력한 이메일로 재설정 안내를 보냈습니다. 개발 환경에서는 outbox를 확인하세요.", { exact: true })).toBeVisible();
  const resetToken = await readOutboxToken(page, testEmail, "K-Stock Quant 비밀번호 재설정");
  await page.goto(`/reset-password?token=${resetToken}`);
  await page.getByPlaceholder("새 비밀번호 (8자 이상)").fill("new-e2e-test-password");
  await page.getByPlaceholder("새 비밀번호 확인").fill("new-e2e-test-password");
  const [resetConfirm] = await Promise.all([
    page.waitForResponse((response) => new URL(response.url()).pathname === "/api/v1/auth/password-reset/confirm" && response.request().method() === "POST"),
    page.getByRole("button", { name: "비밀번호 재설정" }).click(),
  ]);
  await expectSafeApiSuccess(resetConfirm);
  await expect(page.getByRole("status")).toHaveText("비밀번호가 재설정되었습니다. 새 비밀번호로 로그인하세요.");
  await page.getByRole("link", { name: "로그인하러 가기" }).click();
  await page.getByRole("button", { name: "로그인", exact: true }).first().click();
  const loginDialog = page.getByRole("dialog", { name: "로그인" });
  await loginDialog.getByPlaceholder("이메일").fill(testEmail);
  await loginDialog.getByPlaceholder("비밀번호").fill("new-e2e-test-password");
  await loginDialog.getByRole("button", { name: "로그인", exact: true }).click();
  await expect(page.getByText(testEmail)).toBeVisible();

  await page.getByLabel("테스트전자 비교 선택").check();
  await page.getByLabel("테스트메모리 비교 선택").check();
  const compareButton = page.getByRole("button", { name: "비교하기 (2/2)" });
  await expect(compareButton).toBeEnabled();
  await compareButton.click();
  await expect(page).toHaveURL(/\/compare\?codes=/);
  await expect(page.getByRole("heading", { name: "2종목 비교" })).toBeVisible();
  await expect(page.getByText("테스트전자").first()).toBeVisible();
  await expect(page.getByText("테스트메모리").first()).toBeVisible();
  await expect(page.getByText("품질 점수").first()).toBeVisible();
  await expect(page.getByRole("link", { name: "랭킹에서 다시 선택" })).toBeVisible();
  await page.getByRole("link", { name: "테스트전자" }).first().click();
  await expect(page).toHaveURL(/\/stocks\/005930$/);
  await page.goto("/");

  await page.getByRole("link", { name: "테스트전자" }).click();
  await expect(page.getByRole("heading", { name: "테스트전자" })).toBeVisible();
  await page.getByRole("button", { name: "☆ 관심 종목 추가" }).click();
  await expect(page.getByText("관심 종목에 추가했습니다.")).toBeVisible();

  await page.getByRole("link", { name: "대시보드로 돌아가기" }).click();
  await page.getByRole("link", { name: /내 관심 종목/ }).click();
  await expect(page.getByRole("heading", { name: "내 관심 종목" })).toBeVisible();
  await expect(page.getByText("테스트전자").first()).toBeVisible();

  await page.goto("/");
  await page.getByLabel("회사명·종목코드 검색").fill("테스트전자");
  await page.getByLabel("등급").selectOption("우수");
  await page.getByLabel("랭킹 변동").selectOption("all");
  await page.getByRole("button", { name: "조건 저장" }).click();
  const savedScreenDialog = page.getByRole("dialog", { name: "현재 조건 저장" });
  await savedScreenDialog.getByLabel("조건 이름").fill("E2E 상승 우수");
  const saveScreenRequest = page.waitForResponse((response) =>
    new URL(response.url()).pathname === "/api/v1/users/me/saved-screens/"
    && response.request().method() === "POST",
  );
  await savedScreenDialog.getByRole("button", { name: "저장", exact: true }).click();
  await expectSafeApiSuccess(await saveScreenRequest);
  await expect(page.getByText("조건을 저장했습니다.")).toBeVisible();
  await page.getByLabel("회사명·종목코드 검색").fill("테스트메모리");
  await page.getByLabel("등급").selectOption("all");
  await page.getByRole("button", { name: "E2E 상승 우수", exact: true }).click();
  await expect(page.getByLabel("회사명·종목코드 검색")).toHaveValue("테스트전자");
  await expect(page.getByLabel("등급")).toHaveValue("우수");
  await expect(page).toHaveURL(/q=%ED%85%8C%EC%8A%A4%ED%8A%B8%EC%A0%84%EC%9E%90/);
  const deleteScreenRequest = page.waitForResponse((response) =>
    new URL(response.url()).pathname.includes("/api/v1/users/me/saved-screens/")
    && response.request().method() === "DELETE",
  );
  await page.getByRole("button", { name: "E2E 상승 우수 저장 조건 삭제" }).click();
  await expectSafeApiSuccess(await deleteScreenRequest);
  await expect(page.getByText("저장한 조건을 삭제했습니다.")).toBeVisible();

  await page.getByRole("button", { name: "전략 설정" }).click();
  const strategyDialog = page.getByRole("dialog", { name: "랭킹 전략 설정" });
  await strategyDialog.getByLabel("품질 비중").fill("50");
  await strategyDialog.getByLabel("가치 비중").fill("25");
  await strategyDialog.getByLabel("모멘텀 비중").fill("25");
  const strategySave = page.waitForResponse((response) => new URL(response.url()).pathname === "/api/v1/users/me/strategy/" && response.request().method() === "PUT");
  await strategyDialog.getByRole("button", { name: "저장" }).click();
  await expectSafeApiSuccess(await strategySave);
  const strategyLoad = page.waitForResponse((response) => new URL(response.url()).pathname === "/api/v1/users/me/strategy/" && response.request().method() === "GET");
  await page.reload();
  await page.getByRole("button", { name: "전략 설정" }).click();
  await expectSafeApiSuccess(await strategyLoad);
  await expect(page.getByRole("dialog", { name: "랭킹 전략 설정" }).getByLabel("품질 비중")).toHaveValue("50");
  await page.getByRole("button", { name: "전략 설정 모달 닫기" }).click();

  await page.getByRole("button", { name: "알림 설정" }).click();
  const notificationDialog = page.getByRole("dialog", { name: "관심 종목 알림 설정" });
  await notificationDialog.getByRole("spinbutton", { name: "순위 변화 기준" }).fill("8");
  await notificationDialog.getByRole("spinbutton", { name: "총점 변화 기준" }).fill("15");
  await notificationDialog.getByRole("button", { name: "저장" }).click();
  await expect(notificationDialog.getByText("알림 설정을 저장했습니다.")).toBeVisible();
  await notificationDialog.getByRole("button", { name: "알림 설정 모달 닫기" }).click();
  await page.reload();
  await page.getByRole("button", { name: "알림 설정" }).click();
  await expect(page.getByRole("dialog", { name: "관심 종목 알림 설정" }).getByRole("spinbutton", { name: "순위 변화 기준" })).toHaveValue("8");
  await page.getByRole("button", { name: "알림 설정 모달 닫기" }).click();

  await page.getByRole("button", { name: "로그아웃" }).click();
  await page.goto("/favorites");
  await expect(page.getByText("관심 종목은 로그인한 사용자에게만 제공됩니다.")).toBeVisible();
});
