// Renders the 1024 px Lemma logo (see logo-design.md).
//
//   swift render-logo.swift <LatinModern.otf> <out.png>
//
// The font is Latin Modern (the OpenType Computer Modern, GUST Font License), found in
// TeX Live: `kpsewhich lmromandemi10-regular.otf`. Only CoreGraphics and CoreText.

import AppKit
import CoreText

let args = CommandLine.arguments
guard args.count == 3 else {
  FileHandle.standardError.write(Data("usage: render-logo.swift <font.otf> <out.png>\n".utf8))
  exit(64)
}

// MARK: Geometry: 1024 canvas, 824 rounded tile, transparent margin.

let canvas = 1024.0
let tileRect = CGRect(x: 100, y: 100, width: 824, height: 824)
let cells = 16.0
let cell = tileRect.width / cells

// MARK: Palette.

func rgb(_ hex: UInt32, _ alpha: CGFloat = 1) -> CGColor {
  CGColor(
    srgbRed: CGFloat((hex >> 16) & 0xFF) / 255, green: CGFloat((hex >> 8) & 0xFF) / 255,
    blue: CGFloat(hex & 0xFF) / 255, alpha: alpha)
}
let groundCentre = rgb(0x1C1B18)
let groundEdge = rgb(0x0E0D0C)
let gridInk = (0xCFC6B4 as UInt32)
let glyphInk = rgb(0xEEE8DA)
let accentInk = rgb(0xC8B08A)

// MARK: Tile shape: a superellipse (a continuous-corner rounded square).

func squircle(in rect: CGRect, exponent n: Double = 4.6, samples: Int = 720) -> CGPath {
  let path = CGMutablePath()
  let (cx, cy, a, b) = (rect.midX, rect.midY, rect.width / 2, rect.height / 2)
  for i in 0..<samples {
    let t = Double(i) / Double(samples) * 2 * .pi
    let (c, s) = (cos(t), sin(t))
    let x = cx + a * copysign(pow(abs(c), 2 / n), c)
    let y = cy + b * copysign(pow(abs(s), 2 / n), s)
    i == 0 ? path.move(to: CGPoint(x: x, y: y)) : path.addLine(to: CGPoint(x: x, y: y))
  }
  path.closeSubpath()
  return path
}

// MARK: Drawing. CoreGraphics' origin is bottom-left; grid rows are counted from the top.

let space = CGColorSpace(name: CGColorSpace.sRGB)!
let ctx = CGContext(
  data: nil, width: Int(canvas), height: Int(canvas), bitsPerComponent: 8, bytesPerRow: 0,
  space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
func yFromTop(row: Double) -> Double { tileRect.maxY - row * cell }
func xFromLeft(col: Double) -> Double { tileRect.minX + col * cell }

let tile = squircle(in: tileRect)

// Soft contact shadow under the tile.
ctx.saveGState()
ctx.setShadow(offset: CGSize(width: 0, height: -10), blur: 26, color: rgb(0x000000, 0.45))
ctx.addPath(tile)
ctx.setFillColor(groundEdge)
ctx.fillPath()
ctx.restoreGState()

ctx.saveGState()
ctx.addPath(tile)
ctx.clip()

// Ground: near-black, warmed very slightly toward the centre.
let ground = CGGradient(
  colorsSpace: space, colors: [groundCentre, groundEdge] as CFArray, locations: [0, 1])!
ctx.drawRadialGradient(
  ground, startCenter: CGPoint(x: tileRect.midX, y: tileRect.midY + cell), startRadius: 0,
  endCenter: CGPoint(x: tileRect.midX, y: tileRect.midY), endRadius: tileRect.width * 0.72,
  options: [.drawsAfterEndLocation])

// Lattice: minor lines whisper, every fourth speaks; both fade toward the edge.
for i in 1..<Int(cells) {
  let major = i % 4 == 0
  let width = major ? 2.5 : 1.5
  let offset = Double(i) * cell
  for vertical in [true, false] {
    let steps = 64
    for s in 0..<steps {
      // Fade by distance from centre, segment by segment.
      let t0 = Double(s) / Double(steps)
      let t1 = Double(s + 1) / Double(steps)
      let along = (t0 + t1) / 2 * tileRect.width
      let (px, py) = vertical ? (offset, along) : (along, offset)
      let dx = (px - tileRect.width / 2) / (tileRect.width / 2)
      let dy = (py - tileRect.height / 2) / (tileRect.height / 2)
      let fade = max(0, 1 - 0.62 * (dx * dx + dy * dy))
      let alpha = (major ? 0.20 : 0.10) * fade
      ctx.setStrokeColor(rgb(gridInk, alpha))
      ctx.setLineWidth(width)
      let a = tileRect.minX + t0 * tileRect.width
      let b = tileRect.minX + t1 * tileRect.width
      let fixed = (vertical ? tileRect.minX : tileRect.minY) + offset
      if vertical {
        ctx.move(to: CGPoint(x: fixed, y: a - tileRect.minX + tileRect.minY))
        ctx.addLine(to: CGPoint(x: fixed, y: b - tileRect.minX + tileRect.minY))
      } else {
        ctx.move(to: CGPoint(x: a, y: fixed))
        ctx.addLine(to: CGPoint(x: b, y: fixed))
      }
      ctx.strokePath()
    }
  }
}

// The glyph: Latin Modern capital L, cap height = 8 cells, baseline on major rule 12,
// stem's outer serif edge on a grid line.
guard let fontData = NSData(contentsOfFile: args[1]),
  let provider = CGDataProvider(data: fontData),
  let cgFont = CGFont(provider)
else {
  FileHandle.standardError.write(Data("cannot load font \(args[1])\n".utf8))
  exit(66)
}
let unitFont = CTFontCreateWithGraphicsFont(cgFont, 1, nil, nil)
let capHeightPerPoint = CTFontGetCapHeight(unitFont)
let size = (8 * cell) / capHeightPerPoint
let font = CTFontCreateWithGraphicsFont(cgFont, size, nil, nil)

var character: UniChar = 0x4C  // "L"
var glyph: CGGlyph = 0
CTFontGetGlyphsForCharacters(font, &character, &glyph, 1)
var bounds = CGRect.zero
CTFontGetBoundingRectsForGlyphs(font, .default, &glyph, &bounds, 1)

let baselineRow = 12.0
let leftCol = 4.0
let baseline = yFromTop(row: baselineRow)
var origin = CGPoint(x: xFromLeft(col: leftCol) - bounds.minX, y: baseline)

ctx.setFillColor(glyphInk)
CTFontDrawGlyphs(font, &glyph, &origin, 1, ctx)

// The accent: amsthm's end-of-proof mark, an open square, standing on the baseline with
// its left edge on the first grid line past the arm. Its stroke matches the glyph's
// serif weight so it reads as type, not as a bullet.
let armEnd = origin.x + bounds.maxX
let qedCol = (armEnd - tileRect.minX) / cell
let qedSide = cell * 0.9
let qedStroke = 9.0
ctx.setStrokeColor(accentInk)
ctx.setLineWidth(qedStroke)
ctx.stroke(
  CGRect(x: xFromLeft(col: ceil(qedCol)), y: baseline, width: qedSide, height: qedSide)
    .insetBy(dx: qedStroke / 2, dy: qedStroke / 2))

ctx.restoreGState()

// Hairline rim so the tile holds its edge on dark backgrounds.
ctx.addPath(tile)
ctx.setStrokeColor(rgb(0xFFFFFF, 0.06))
ctx.setLineWidth(2)
ctx.strokePath()

let image = ctx.makeImage()!
let rep = NSBitmapImageRep(cgImage: image)
try rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[2]))
print("glyph bounds \(bounds), arm ends at column \(String(format: "%.2f", qedCol))")
