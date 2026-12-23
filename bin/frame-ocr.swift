import Vision
import Foundation
import ImageIO
for path in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: path)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil), let cg = CGImageSourceCreateImageAtIndex(src, 0, nil) else { print("\(path)\tLOADFAIL"); continue }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .fast  // .accurate fails in the sandbox (e5rt 13)
    req.usesLanguageCorrection = false
    do { try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req]) } catch { print("\(path)\tERR \(error)"); continue }
    let words = (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }
    print("\((path as NSString).lastPathComponent)\t\(words.joined(separator: " | "))")
}
