// segpipe w h : raw BGRA frames on stdin -> 8-bit subject mask per frame on stdout (Apple Vision foreground instance mask, all instances)
import Foundation; import Vision; import CoreVideo
let w=Int(CommandLine.arguments[1])!, h=Int(CommandLine.arguments[2])!; let n=w*h*4; let si=FileHandle.standardInput, so=FileHandle.standardOutput
func readN(_ n:Int)->Data?{ var d=Data(); d.reserveCapacity(n); while d.count<n { guard let c=try? si.read(upToCount:n-d.count), c.count>0 else { return nil }; d.append(c) }; return d }
while let d=readN(n) { autoreleasepool {
  var pb:CVPixelBuffer?; CVPixelBufferCreate(nil,w,h,kCVPixelFormatType_32BGRA,[kCVPixelBufferIOSurfacePropertiesKey:[:]] as CFDictionary,&pb); let b=pb!; CVPixelBufferLockBaseAddress(b,[]); let p=CVPixelBufferGetBaseAddress(b)!, r=CVPixelBufferGetBytesPerRow(b)
  d.withUnsafeBytes{ s in for y in 0..<h { memcpy(p+y*r,s.baseAddress!+y*w*4,w*4) } }; CVPixelBufferUnlockBaseAddress(b,[])
  var out=[UInt8](repeating:0,count:w*h); let q=VNGenerateForegroundInstanceMaskRequest(); let hd=VNImageRequestHandler(cvPixelBuffer:b,options:[:])
  if (try? hd.perform([q])) != nil, let o=q.results?.first, let m=try? o.generateScaledMaskForImage(forInstances:o.allInstances,from:hd) {
    CVPixelBufferLockBaseAddress(m,.readOnly); let mp=CVPixelBufferGetBaseAddress(m)!, mr=CVPixelBufferGetBytesPerRow(m), mw=CVPixelBufferGetWidth(m), mh=CVPixelBufferGetHeight(m); let f32=CVPixelBufferGetPixelFormatType(m)==kCVPixelFormatType_OneComponent32Float
    for y in 0..<min(h,mh) { let row=mp+y*mr; if f32 { let v=row.assumingMemoryBound(to:Float.self); for x in 0..<min(w,mw) { out[y*w+x]=UInt8(max(0,min(255,v[x]*255+0.5))) } } else { let v=row.assumingMemoryBound(to:UInt8.self); for x in 0..<min(w,mw) { out[y*w+x]=v[x] } } }
    CVPixelBufferUnlockBaseAddress(m,.readOnly) }
  so.write(Data(out)) } }
