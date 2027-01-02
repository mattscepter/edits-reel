// track <full dir> <ref> <first> <last> <8 corner numbers>: follows a flat surface from picture to picture with Apple Vision.
// Prints one line per picture: its number, then the four corners. Used by track.py.
import Foundation; import Vision; import CoreImage; import simd
let a = CommandLine.arguments, dir = a[1], ref = Int(a[2])!, lo = Int(a[3])!, hi = Int(a[4])!, start = (0..<4).map { SIMD3<Double>(Double(a[5 + 2 * $0])!, Double(a[6 + 2 * $0])!, 1) }, W = 1080.0, H = 1920.0, ctx = CIContext(), limit = 3.0
func load(_ n: Int) -> CIImage { CIImage(contentsOf: URL(fileURLWithPath: dir + String(format: "/%04d.jpg", n)))! }
func move(_ q: [SIMD3<Double>], _ m: simd_double3x3) -> [SIMD3<Double>] { q.map { let p = m * $0; return p / p.z } }
func put(_ n: Int, _ q: [SIMD3<Double>]) { print(n, q.map { String(format: "%.1f %.1f", $0.x, $0.y) }.joined(separator: " ")) }
// the change between two neighbouring pictures, measured only around where the surface is now
func step(_ from: CIImage, _ to: CIImage, _ q: [SIMD3<Double>]) -> simd_double3x3? {
  let xs = q.map { $0.x }, ys = q.map { $0.y }, px = (xs.max()! - xs.min()!) * 0.06 + 8, py = (ys.max()! - ys.min()!) * 0.06 + 8
  let x = max(0, xs.min()! - px).rounded(), y = max(0, ys.min()! - py).rounded(), w = (min(W, xs.max()! + px) - x).rounded(), h = (min(H, ys.max()! + py) - y).rounded(); if w < 60 || h < 60 { return nil }
  let r = CGRect(x: x, y: H - y - h, width: w, height: h); guard let f = ctx.createCGImage(from, from: r), let t = ctx.createCGImage(to, from: r) else { return nil }
  let req = VNHomographicImageRegistrationRequest(targetedCGImage: f, options: [:]); try? VNImageRequestHandler(cgImage: t, options: [:]).perform([req]); guard let m = (req.results?.first as? VNImageHomographicAlignmentObservation)?.warpTransform else { return nil }
  let shift = VNTranslationalImageRegistrationRequest(targetedCGImage: f, options: [:]); try? VNImageRequestHandler(cgImage: t, options: [:]).perform([shift]); let s = (shift.results?.first as? VNImageTranslationAlignmentObservation)?.alignmentTransform
  let T = simd_double3x3(rows: [SIMD3(1, 0, -x), SIMD3(0, -1, y + h), SIMD3(0, 0, 1)]), M = simd_double3x3(SIMD3<Double>(m.columns.0), SIMD3<Double>(m.columns.1), SIMD3<Double>(m.columns.2)); let full = T.inverse * M * T
  // something crossing the surface bends the answer. Then its corners no longer move together, and plain movement is the better guess
  if let s = s { let now = move(q, full), dx = Double(s.tx), dy = -Double(s.ty); if zip(q, now).contains(where: { hypot($1.x - $0.x - dx, $1.y - $0.y - dy) > limit }) { return simd_double3x3(rows: [SIMD3(1, 0, abs(dx) < 40 ? dx : 0), SIMD3(0, 1, abs(dy) < 40 ? dy : 0), SIMD3(0, 0, 1)]) } }
  return full
}
put(ref, start)
for d in [1, -1] { var q = start, prev = load(ref), n = ref + d; while n >= lo && n <= hi { let cur = load(n); guard let m = step(prev, cur, q) else { break }; q = move(q, m); put(n, q); prev = cur; n += d } }
