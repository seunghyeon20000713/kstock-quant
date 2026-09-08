export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8001";

const MAX_RETRIES = 2;
const RETRY_DELAY_MS = 300;

export class ApiConnectionError extends Error {
  constructor() {
    super("서버 연결이 일시적으로 불안정합니다. 잠시 후 다시 시도해 주세요.");
    this.name = "ApiConnectionError";
  }
}

function wait(milliseconds: number) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

export async function apiFetch(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  for (let attempt = 0; attempt <= MAX_RETRIES; attempt += 1) {
    try {
      const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        credentials: "include",
      });
      if (response.status < 500 || attempt === MAX_RETRIES) {
        return response;
      }
    } catch {
      if (attempt === MAX_RETRIES) {
        throw new ApiConnectionError();
      }
    }

    await wait(RETRY_DELAY_MS * (attempt + 1));
  }

  throw new ApiConnectionError();
}

export async function getApiError(response: Response): Promise<string> {
  try {
    const data = await response.json();
    return data.detail ?? "요청을 처리하지 못했습니다.";
  } catch {
    return "요청을 처리하지 못했습니다.";
  }
}
