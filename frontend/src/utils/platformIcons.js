/**
 * Line icons for the consoles on the platforms page, drawn in the style of the app's Lucide icons: one stroke weight,
 * round caps and joins, no fill. Each is the markup inside a 48x48 viewBox (components/PlatformCard.vue sets the
 * stroke). Static strings, so they are safe to put in with v-html.
 *
 * They are front-on silhouettes, not logos: enough of each console's shape (the PS5's wings, the Xbox 360's curved
 * sides, the GameCube's handle) to tell them apart at a glance.
 */

const r = (x, y, w, h, rx = 0) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}"/>`
const c = (cx, cy, rad) => `<circle cx="${cx}" cy="${cy}" r="${rad}"/>`
const p = (d) => `<path d="${d}"/>`

/** A d-pad as a plus, centred on (x, y). */
const dpad = (x, y, s = 2.5) => p(`M${x - s} ${y}h${s * 2}M${x} ${y - s}v${s * 2}`)

const switchIcon = (w) => {
  const x = 24 - w / 2
  return [
    r(x, 13, w, 22, 1.5),
    r(x + 3, 16, w - 6, 16, 1),
    p(`M${x} 13h-3.5a5 5 0 0 0-5 5v12a5 5 0 0 0 5 5H${x}`),
    p(`M${x + w} 13h3.5a5 5 0 0 1 5 5v12a5 5 0 0 1-5 5H${x + w}`),
    c(x - 4, 19, 1.5),
    c(x + w + 4, 29, 1.5),
  ].join('')
}

const gameBoy = [
  p('M14 4h20a2 2 0 0 1 2 2v29a9 9 0 0 1-9 9H14a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z'),
  r(16, 8, 16, 13, 1),
  dpad(18.5, 30),
  c(28, 31.5, 1.5),
  c(31.5, 28, 1.5),
  p('M26 40l3-3M29.5 41l3-3'),
].join('')

const clamshell = (pad) => [
  r(10, 4, 28, 18, 2),
  r(14, 7, 20, 12, 1),
  r(10, 25, 28, 19, 2),
  r(17, 28, 14, 11, 1),
  pad ? c(13.5, 30, 1.3) + dpad(13.5, 37, 1.8) : dpad(13.5, 33, 1.8),
  c(34.5, 33, 1.3),
].join('')

export const PLATFORM_ICONS = {
  'switch-2': switchIcon(26),
  switch: switchIcon(22),

  // The black core between two white wings that flare out at the top and pinch in at the waist.
  ps5: [
    p('M21.5 6h5v34h-5z'),
    p('M21.5 5H15a2 2 0 0 0-2 2.3l2 15.7c.4 3.5-.6 8.5-1.8 14.6A2 2 0 0 0 15.2 40h6.3'),
    p('M26.5 5H33a2 2 0 0 1 2 2.3l-2 15.7c-.4 3.5.6 8.5 1.8 14.6a2 2 0 0 1-2 2.4h-6.3'),
    p('M18 44h12'),
  ].join(''),
  ps4: [p('M10 15h32l-4 18H6z'), p('M8 24h32')].join(''),
  ps3: [p('M6 33V23c0-5 7-9 18-9s18 4 18 9v10z'), p('M14 26h20')].join(''),
  ps2: [r(6, 15, 36, 18, 1.5), p('M12 15v18'), p('M16 21h22M16 27h22')].join(''),
  ps1: [r(6, 13, 36, 22, 3), c(24, 23, 6.5), c(11.5, 19, 1.3), c(11.5, 27, 1.3), c(36.5, 19, 1.3), p('M6 31h36')].join(''),
  psp: [r(3, 15, 42, 18, 9), r(14, 17, 20, 14, 1), dpad(8.5, 24, 2), c(39.5, 24, 1.5)].join(''),
  'ps-vita': [r(3, 14, 42, 20, 10), r(14, 16, 20, 16, 1), dpad(8.5, 21, 1.8), c(9, 28.5, 1.5), c(39.5, 21, 1.3), c(39, 28.5, 1.5)].join(''),

  'xbox-series': [r(14, 6, 20, 36, 2.5), c(24, 14, 4.5), c(24, 14, 1.5), c(18.5, 38, 0.6)].join(''),
  'xbox-one': [r(3, 17, 42, 14, 1.5), p('M30 17v14'), c(37.5, 24, 2.5)].join(''),
  'xbox-360': [p('M6 16c2.5 5 2.5 11 0 16h36c-2.5-5-2.5-11 0-16z'), c(33, 24, 3.5), p('M12 24h13')].join(''),
  xbox: [r(6, 13, 36, 22, 4), c(24, 24, 6), p('M21 21l6 6M27 21l-6 6')].join(''),

  wii: [r(19, 5, 10, 33, 2), p('M24 9v14'), p('M17 43h14l-2-5H19z')].join(''),
  'wii-u': [r(3, 11, 42, 26, 7), r(14, 14, 20, 20, 1), c(8.5, 18, 2), c(39.5, 18, 2), dpad(8.5, 28, 1.8), c(39.5, 28, 1.5)].join(''),
  '3ds': clamshell(true),
  ds: clamshell(false),
  'game-boy': gameBoy,
  gbc: gameBoy,
  gba: [
    p('M4 19a6 6 0 0 1 6-6h28a6 6 0 0 1 6 6v9a8 8 0 0 1-8 8H12a8 8 0 0 1-8-8z'),
    r(15, 16, 18, 14, 1),
    dpad(9.5, 23, 2.2),
    c(37, 25, 1.5),
    c(40.5, 21.5, 1.5),
  ].join(''),
  gamecube: [r(10, 13, 28, 28, 4), p('M16 13V9a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4'), c(24, 27, 7)].join(''),
  n64: [p('M5 35h38l-3-14H8z'), p('M15 21l2-6h14l2 6'), p('M20 18h8'), p('M11 30h4M33 30h4')].join(''),
  snes: [r(5, 19, 38, 14, 3), p('M13 19v-4h22v4'), p('M18 17h12'), p('M10 26h4M34 26h4')].join(''),
  nes: [r(5, 13, 38, 23, 1.5), p('M5 26h38'), r(13, 16, 22, 6, 1), p('M9 31h4M17 31h4')].join(''),
  'virtual-boy': [p('M5 15h38v10a5 5 0 0 1-5 5h-8l-3-4h-6l-3 4h-8a5 5 0 0 1-5-5z'), p('M24 30v10M18 42h12')].join(''),

  dreamcast: [r(8, 13, 32, 23, 3), c(24, 23, 6), p('M21 21c2-2 5-1 5 1.5S23 26 22 24')].join(''),
  saturn: [p('M5 34V20l5-5h28l5 5v14z'), c(17, 25, 6.5), c(17, 25, 2), p('M30 22h8M30 28h8')].join(''),
  genesis: [r(5, 22, 38, 12, 3), p('M13 22a11 7 0 0 1 22 0'), p('M20 18h8')].join(''),
  'master-system': [r(5, 16, 38, 18, 2), p('M5 22h38'), r(16, 12, 16, 4, 1)].join(''),
  'game-gear': [r(3, 14, 42, 20, 6), r(15, 17, 18, 14, 1), dpad(9, 24, 2), c(37.5, 26, 1.5), c(41, 22.5, 1.5)].join(''),

  pc: [r(5, 7, 38, 25, 2.5), p('M24 32v7M16 41h16')].join(''),

  /** A platform the catalog doesn't know: a gamepad (Lucide gamepad-2, scaled up). */
  generic: [
    p('M12 22h8M16 18v8'),
    c(30, 24, 0.8),
    c(34, 20, 0.8),
    p('M33.4 10H14.6a8 8 0 0 0-7.9 7.1c-.1.4-.1.6-.1 1-.2 1.4-1.2 8.8-1.2 11.4a6 6 0 0 0 6 6c2 0 3-1 4-2l2.8-2.8a4 4 0 0 1 2.8-1.2h6a4 4 0 0 1 2.8 1.2L32 33.6c1 1 2 2 4 2a6 6 0 0 0 6-6c0-2.6-1-10-1.2-11.4l-.1-1A8 8 0 0 0 33.4 10z'),
  ].join(''),

  /** Items without a platform: a box (Lucide package). */
  none: [
    p('M22 43.5a4 4 0 0 0 4 0l14-8a4 4 0 0 0 2-3.5V16a4 4 0 0 0-2-3.5l-14-8a4 4 0 0 0-4 0l-14 8A4 4 0 0 0 6 16v16a4 4 0 0 0 2 3.5z'),
    p('M24 44V24M6.6 14 24 24l17.4-10M15 8.5l18 10.3'),
  ].join(''),
}
