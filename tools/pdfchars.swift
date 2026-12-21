import PDFKit
// 1文字ずつ「ページ 文字 x y」を出す（選択範囲で位置を取る）
let d = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
for pi in 0..<d.pageCount {
  let p = d.page(at: pi)!; let s = (p.string ?? "") as NSString
  for i in 0..<s.length {
    let c = s.substring(with: NSRange(location: i, length: 1))
    if c.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty { continue }
    guard let sel = p.selection(for: NSRange(location: i, length: 1)) else { continue }
    let b = sel.bounds(for: p)
    if b.width <= 0 { continue }
    print("\(pi)\t\(c)\t\(String(format: "%.1f", b.midX))\t\(String(format: "%.1f", b.midY))\t\(String(format: "%.1f", b.height))")
  }
}
