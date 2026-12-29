// Cuts people or objects out of a clip with the Mac's own Vision framework. Nothing is uploaded or installed.
// cutout <person|object> <in.mp4> <out dir>   -> one grey mask per frame. "object" also keeps what a person holds.
import AVFoundation
import CoreImage
import Vision
let a = CommandLine.arguments, asset = AVURLAsset(url: URL(fileURLWithPath: a[2])), track = asset.tracks(withMediaType: .video)[0]
let reader = try! AVAssetReader(asset: asset), out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(out); reader.startReading()
let ctx = CIContext(), seq = VNSequenceRequestHandler(), person = VNGeneratePersonSegmentationRequest(), object = VNGenerateForegroundInstanceMaskRequest()
person.qualityLevel = .accurate; person.outputPixelFormat = kCVPixelFormatType_OneComponent8
var n = 0
while let s = out.copyNextSampleBuffer(), let p = CMSampleBufferGetImageBuffer(s) {
  autoreleasepool {
    let W = CGFloat(CVPixelBufferGetWidth(p)), H = CGFloat(CVPixelBufferGetHeight(p)), full = CGRect(x: 0, y: 0, width: W, height: H)
    var i = CIImage(color: .black).cropped(to: full)
    if a[1] == "person" { if (try? seq.perform([person], on: p)) != nil, let m = person.results?.first?.pixelBuffer { i = CIImage(cvPixelBuffer: m) } }
    else { let h = VNImageRequestHandler(cvPixelBuffer: p); if (try? h.perform([object])) != nil, let r = object.results?.first, let m = try? r.generateScaledMaskForImage(forInstances: r.allInstances, from: h) { i = CIImage(cvPixelBuffer: m) } }
    i = i.transformed(by: CGAffineTransform(scaleX: W / i.extent.width, y: H / i.extent.height))
    try! ctx.writePNGRepresentation(of: i, to: URL(fileURLWithPath: a[3] + String(format: "/%04d.png", n)), format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
    n += 1
  }
}
print(n)
