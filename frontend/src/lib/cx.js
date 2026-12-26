/** Joins class names, leaving out the empty ones. */
export const cx = (...names) => names.filter(Boolean).join(' ')
