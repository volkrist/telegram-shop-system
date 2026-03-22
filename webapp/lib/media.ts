/**
 * Django often returns relative media URLs (/media/...). The browser loads them from Django origin, not Next.
 */
export function resolveMediaUrl(path: string | null | undefined): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  const origin = (
    process.env.NEXT_PUBLIC_DJANGO_ORIGIN || "http://localhost:8000"
  ).replace(/\/$/, "");
  return `${origin}${path.startsWith("/") ? path : `/${path}`}`;
}
