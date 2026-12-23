// face-boxes: print face rectangles (top-left origin, 0-1) for each image, via Apple Vision on device.
//   swiftc -O bin/face-boxes.swift -o .work/frame-ocr/faces && .work/frame-ocr/faces a.png b.png
import Vision
import Foundation
import ImageIO
for path in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: path)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil), let cg = CGImageSourceCreateImageAtIndex(src, 0, nil) else { print("\(path)\tLOADFAIL"); continue }
    let req = VNDetectFaceRectanglesRequest()
    do { try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req]) } catch { print("\(path)\tERR \(error)"); continue }
    let boxes = (req.results ?? []).map { f -> String in
        let b = f.boundingBox
        return String(format: "%.3f,%.3f,%.3f,%.3f", b.minX, 1 - b.maxY, b.width, b.height)
    }
    print("\((path as NSString).lastPathComponent)\t\(boxes.joined(separator: " "))")
}
