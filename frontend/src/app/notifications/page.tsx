"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { type AuthUser } from "@/components/auth-panel";
import { apiFetch, getApiError } from "@/lib/api";
import { formatCalendarDate, formatKstDateTime } from "@/lib/date-time";

type Notification = {
  id: number;
  company: string;
  stock_code: string;
  snapshot_date: string;
  message: string;
  is_read: boolean;
  created_at: string;
};

export default function NotificationsPage() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [readingId, setReadingId] = useState<number | null>(null);

  const loadNotifications = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const userResponse = await apiFetch("/api/v1/auth/me");
      if (userResponse.status === 401) {
        setUser(null);
        setNotifications([]);
        return;
      }
      if (!userResponse.ok) {
        throw new Error(await getApiError(userResponse));
      }
      setUser(await userResponse.json());

      const notificationResponse = await apiFetch("/api/v1/users/me/notifications/");
      if (!notificationResponse.ok) {
        throw new Error(await getApiError(notificationResponse));
      }
      const data = await notificationResponse.json();
      setNotifications(data.notifications ?? []);
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : "알림을 불러오지 못했습니다.",
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadNotifications();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadNotifications]);

  async function markAsRead(notificationId: number) {
    setReadingId(notificationId);
    try {
      const response = await apiFetch(
        `/api/v1/users/me/notifications/${notificationId}/read`,
        { method: "POST" },
      );
      if (response.status === 401) {
        setUser(null);
        setNotifications([]);
        return;
      }
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }
      setNotifications((current) =>
        current.map((notification) =>
          notification.id === notificationId
            ? { ...notification, is_read: true }
            : notification,
        ),
      );
      window.dispatchEvent(new Event("notifications-updated"));
    } catch (readError) {
      setError(
        readError instanceof Error ? readError.message : "읽음 처리에 실패했습니다.",
      );
    } finally {
      setReadingId(null);
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-12 text-slate-100">
      <div className="mx-auto max-w-3xl">
        <Link href="/" className="text-sm font-bold text-cyan-400">
          ← 대시보드로 돌아가기
        </Link>
        <header className="mt-8">
          <p className="text-sm font-bold tracking-[0.2em] text-violet-300">
            K-STOCK QUANT · NOTIFICATIONS
          </p>
          <h1 className="mt-3 text-4xl font-bold">관심 종목 변화 알림</h1>
          <p className="mt-3 text-slate-400">
            관심 종목의 순위 5계단 또는 총점 10점 이상 변화를 알려드립니다.
          </p>
        </header>

        {error && (
          <div className="mt-6 rounded-lg border border-rose-400/30 bg-rose-400/10 p-4 text-sm text-rose-100">
            <p>알림을 불러오지 못했습니다. {error}</p>
            <button
              type="button"
              onClick={() => void loadNotifications()}
              disabled={isLoading}
              className="mt-3 rounded-lg border border-rose-300/60 px-3 py-2 font-bold disabled:opacity-50"
            >
              {isLoading ? "다시 연결 중..." : "다시 시도"}
            </button>
          </div>
        )}

        {isLoading ? (
          <p className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6 text-slate-400">
            알림을 불러오는 중...
          </p>
        ) : !user ? (
          <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <h2 className="text-xl font-bold">로그인이 필요합니다</h2>
            <p className="mt-2 text-slate-400">
              관심 종목 변화 알림은 로그인한 사용자에게만 표시됩니다.
            </p>
            <Link
              href="/"
              className="mt-4 inline-block rounded-lg border border-cyan-400/40 px-4 py-2 font-bold text-cyan-300"
            >
              대시보드에서 로그인하기
            </Link>
          </section>
        ) : notifications.length === 0 ? (
          <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <h2 className="text-xl font-bold">새 알림이 없습니다</h2>
            <p className="mt-2 text-slate-400">
              관심 종목의 순위 또는 총점 변화가 기준에 도달하면 이곳에 표시됩니다.
            </p>
          </section>
        ) : (
          <section className="mt-8 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
            <div className="border-b border-slate-800 p-6">
              <p className="text-sm text-slate-400">최근 알림 {notifications.length}개</p>
            </div>
            <div className="divide-y divide-slate-800">
              {notifications.map((notification) => (
                <article
                  key={notification.id}
                  className={`p-5 ${notification.is_read ? "bg-slate-900" : "bg-violet-400/5"}`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <Link
                        href={`/stocks/${notification.stock_code}`}
                        className="text-lg font-bold transition hover:text-cyan-300"
                      >
                        {notification.company} ({notification.stock_code})
                      </Link>
                      <p className="mt-2 text-slate-200">{notification.message}</p>
                      <p className="mt-2 text-sm text-slate-400">
                        기준일 {formatCalendarDate(notification.snapshot_date)} · 알림 시각 {formatKstDateTime(notification.created_at)}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`rounded-full px-2 py-1 text-xs font-bold ${notification.is_read ? "bg-slate-800 text-slate-400" : "bg-violet-300 text-slate-950"}`}>
                        {notification.is_read ? "읽음" : "읽지 않음"}
                      </span>
                      {!notification.is_read && (
                        <button
                          type="button"
                          onClick={() => void markAsRead(notification.id)}
                          disabled={readingId === notification.id}
                          className="rounded-lg border border-slate-600 px-3 py-2 text-sm font-bold text-slate-200 disabled:opacity-50"
                        >
                          {readingId === notification.id ? "처리 중..." : "읽음 처리"}
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}
