/**
 * ResearchIQ Utility Functions
 */

/**
 * Combines conditional class names into a single string.
 */
export function cn(...classes: unknown[]): string {
  return classes.filter(Boolean).join(' ');
}

/**
 * Formats byte counts into human-readable strings.
 */
export function formatBytes(bytes: number, decimals = 1): string {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
}

/**
 * Truncates text with an ellipsis if it exceeds the specified maximum length.
 */
export function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return `${text.slice(0, maxLength)}...`;
}
