// The only E2E backend origin. It is intentionally separate from the browser
// baseURL because test-only outbox inspection must never hit the Next server.
export const E2E_BACKEND_URL = "http://127.0.0.1:18001";
