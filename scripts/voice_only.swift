// Keeps the voice and drops the rest, with the Mac's own sound isolation. Nothing is uploaded or installed.
// swiftc -O scripts/voice_only.swift -o <work>/voice_only && <work>/voice_only in.wav out.wav      (48 kHz float wav: ffmpeg -i x.mp4 -vn -ac 2 -ar 48000 -c:a pcm_f32le in.wav)
// The result is about 0.076 s late: cut that much off the front (ffmpeg -ss 0.0764).
import AVFoundation
import AudioToolbox
let a = CommandLine.arguments, f = try! AVAudioFile(forReading: URL(fileURLWithPath: a[1])), fmt = f.processingFormat
let d = AudioComponentDescription(componentType: kAudioUnitType_Effect, componentSubType: kAudioUnitSubType_AUSoundIsolation, componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0)
let e = AVAudioEngine(), p = AVAudioPlayerNode(), u = AVAudioUnitEffect(audioComponentDescription: d); e.attach(p); e.attach(u)
e.connect(p, to: u, format: fmt); e.connect(u, to: e.mainMixerNode, format: fmt)
if let t = u.auAudioUnit.parameterTree { for q in t.allParameters { FileHandle.standardError.write("param \(q.address) \(q.displayName) \(q.minValue)-\(q.maxValue) = \(q.value)\n".data(using: .utf8)!) } }
AudioUnitSetParameter(u.audioUnit, AudioUnitParameterID(0), kAudioUnitScope_Global, 0, 100, 0)
if a.count > 3 { AudioUnitSetParameter(u.audioUnit, AudioUnitParameterID(1), kAudioUnitScope_Global, 0, Float(a[3])!, 0) }
try! e.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096); try! e.start(); p.scheduleFile(f, at: nil); p.play()
let o = try! AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: fmt.settings), b = AVAudioPCMBuffer(pcmFormat: e.manualRenderingFormat, frameCapacity: 4096)!
FileHandle.standardError.write("latency \(u.auAudioUnit.latency)\n".data(using: .utf8)!)
while e.manualRenderingSampleTime < f.length { let n = min(4096, AVAudioFrameCount(f.length - e.manualRenderingSampleTime)); if try! e.renderOffline(n, to: b) == .success { try! o.write(from: b) } else { break } }
