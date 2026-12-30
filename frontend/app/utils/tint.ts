// Style for a surface in the board's colour, with text that stays readable on it.
export function tint(hex: string | null, alpha: number) {
  if (!hex) return undefined
  // As seen on the white page behind it.
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map(i => 255 - alpha * (255 - Number.parseInt(hex.slice(i, i + 2), 16)))
  const isDark = 0.299 * r + 0.587 * g + 0.114 * b < 128
  return { backgroundColor: `rgb(${r} ${g} ${b})`, color: isDark ? 'white' : 'black' }
}
