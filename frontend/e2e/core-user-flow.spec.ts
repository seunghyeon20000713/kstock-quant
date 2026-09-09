import { expect, test } from "@playwright/test";
import { E2E_BACKEND_URL } from "./constants";

const TEST_EMAIL = "e2e-user@example.com";
const TEST_PASSWORD = "e2e-test-password";

async function readOutboxToken(page: import("@playwright/test").Page, email: string) {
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
  return new URL(`http://localhost${payload.body}`).searchParams.get("token");
}

test("회원가입부터 설정 저장, 관심 종목, 로그아웃까지 핵심 흐름", async ({ page, context }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "국내주식 퀀트 대시보드" })).toBeVisible();
  await expect(page.getByRole("link", { name: "테스트전자" })).toBeVisible();
  await expect(page.getByText("재무지표 기준일: 2026-01-05")).toBeVisible();
  await expect(page.getByText("완료 시각: 2026-01-06 03:01 KST")).toBeVisible();

  await page.getByRole("button", { name: "회원가입" }).click();
  const registerDialog = page.getByRole("dialog", { name: "회원가입" });
  await registerDialog.getByPlaceholder("이메일").fill(TEST_EMAIL);
  await registerDialog.getByPlaceholder("비밀번호 (8자 이상)").fill("short");
  await registerDialog.getByPlaceholder("비밀번호 확인").fill("different");
  await registerDialog.getByRole("button", { name: "가입하기" }).click();
  await expect(registerDialog.getByText("비밀번호는 8자 이상이어야 합니다.")).toBeVisible();

  await registerDialog.getByPlaceholder("비밀번호 (8자 이상)").fill(TEST_PASSWORD);
  await registerDialog.getByPlaceholder("비밀번호 확인").fill(TEST_PASSWORD);
  await registerDialog.getByRole("button", { name: "가입하기" }).click();
  await expect(page.getByText(TEST_EMAIL)).toBeVisible();
  const authCookie = (await context.cookies()).find((cookie) => cookie.name === "kstock_access_token");
  expect(authCookie?.httpOnly).toBe(true);

  const verificationToken = await readOutboxToken(page, TEST_EMAIL);
  await page.goto(`/verify-email?token=${verificationToken}`);
  await expect(page.getByText("이메일 인증이 완료되었습니다.")).toBeVisible();

  await page.goto("/forgot-password");
  await page.getByPlaceholder("이메일").fill(TEST_EMAIL);
  await page.getByRole("button", { name: "재설정 이메일 요청" }).click();
  const resetToken = await readOutboxToken(page, TEST_EMAIL);
  await page.goto(`/reset-password?token=${resetToken}`);
  await page.getByPlaceholder("새 비밀번호 (8자 이상)").fill("new-e2e-test-password");
  await page.getByPlaceholder("새 비밀번호 확인").fill("new-e2e-test-password");
  await page.getByRole("button", { name: "비밀번호 재설정" }).click();
  await expect(page.getByText("비밀번호가 재설정되었습니다. 새 비밀번호로 로그인하세요.")).toBeVisible();
  await page.goto("/");
  await page.getByPlaceholder("이메일").fill(TEST_EMAIL);
  await page.getByPlaceholder("비밀번호").fill("new-e2e-test-password");
  await page.getByRole("button", { name: "로그인" }).click();
  await expect(page.getByText(TEST_EMAIL)).toBeVisible();

  await page.getByRole("link", { name: "테스트전자" }).click();
  await expect(page.getByRole("heading", { name: "테스트전자" })).toBeVisible();
  await page.getByRole("button", { name: "☆ 관심 종목 추가" }).click();
  await expect(page.getByText("관심 종목에 추가했습니다.")).toBeVisible();

  await page.getByRole("link", { name: "대시보드로 돌아가기" }).click();
  await page.getByRole("link", { name: /내 관심 종목/ }).click();
  await expect(page.getByRole("heading", { name: "내 관심 종목" })).toBeVisible();
  await expect(page.getByText("테스트전자").first()).toBeVisible();

  await page.goto("/");
  await page.getByRole("button", { name: "전략 설정" }).click();
  const strategyDialog = page.getByRole("dialog", { name: "랭킹 전략 설정" });
  await strategyDialog.getByLabel("품질 비중").fill("50");
  await strategyDialog.getByLabel("가치 비중").fill("25");
  await strategyDialog.getByLabel("모멘텀 비중").fill("25");
  await strategyDialog.getByRole("button", { name: "저장" }).click();
  await page.reload();
  await page.getByRole("button", { name: "전략 설정" }).click();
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
