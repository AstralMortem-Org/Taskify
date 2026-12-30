// Offered as the background of a board.
export const boardColors = ['#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#f43f5e', '#8b5cf6', '#64748b']

// Attributes that paint an element with the background of a board. An image wins over a colour.
export function paint({ background, background_url }: { background: string | null, background_url: string | null }) {
  if (background_url) return { class: 'paint paint-image', style: { '--paint': `url("${apiSrc(background_url)}")` } }
  return background ? { class: 'paint', style: { '--paint': background } } : { class: 'bg-column' }
}

// A surface in this colour, with text that stays readable on it.
export function solid(hex: string) {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map(i => Number.parseInt(hex.slice(i, i + 2), 16))
  return { backgroundColor: hex, color: 0.299 * r + 0.587 * g + 0.114 * b < 128 ? 'white' : 'black' }
}
