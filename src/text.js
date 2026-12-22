// Shared escaping for generated pages and interactive HTML. No DOM dependency.
export const esc = (value) =>
  String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('"', '&quot;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll("'", '&#39;')
export function safeHref(value) {
  try {
    const u = new URL(value)
    return u.protocol === 'https:' && !u.username && !u.password ? esc(u.href) : '#'
  } catch {
    return '#'
  }
}
