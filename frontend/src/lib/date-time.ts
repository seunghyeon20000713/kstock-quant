const KOREA_TIME_ZONE = "Asia/Seoul";

function parseApiDateTime(value: string): Date | null {
  // Python's UTC datetimes currently serialize without an offset. Treat those
  // values as UTC explicitly instead of letting each browser's local timezone
  // change their meaning.
  const normalizedValue = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value)
    ? value
    : `${value}Z`;
  const date = new Date(normalizedValue);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatKstDateTime(value: string | null | undefined): string {
  if (!value) {
    return "기록 없음";
  }

  const date = parseApiDateTime(value);
  if (!date) {
    return "시간 정보 없음";
  }

  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: KOREA_TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(date);
  const valueByType = Object.fromEntries(
    parts.map((part) => [part.type, part.value]),
  );

  return `${valueByType.year}-${valueByType.month}-${valueByType.day} ${valueByType.hour}:${valueByType.minute} KST`;
}

export function formatCalendarDate(value: string | null | undefined): string {
  if (!value) {
    return "기록 없음";
  }

  const matched = value.match(/^(\d{4})-?(\d{2})-?(\d{2})$/);
  if (!matched) {
    return value;
  }
  return `${matched[1]}-${matched[2]}-${matched[3]}`;
}
