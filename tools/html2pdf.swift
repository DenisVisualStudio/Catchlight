// 把一页本地 HTML 用系统 WebKit 排版后存成 PDF（灯位图导出用）。
// 编译：swiftc -O 工具/html2pdf.swift -o photo_studio/bin/html2pdf
// 用法：html2pdf <输入.html> <输出.pdf>
import AppKit
import WebKit

final class Job: NSObject, WKNavigationDelegate {
    let web = WKWebView(frame: NSRect(x: 0, y: 0, width: 1120, height: 1500))
    let out: URL
    init(out: URL) { self.out = out; super.init(); web.navigationDelegate = self }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {
            webView.evaluateJavaScript("document.documentElement.scrollHeight") { h, _ in
                let height = (h as? CGFloat) ?? 1500
                let cfg = WKPDFConfiguration()
                cfg.rect = CGRect(x: 0, y: 0, width: 1120, height: max(600, height))
                webView.createPDF(configuration: cfg) { result in
                    if case .success(let data) = result { try? data.write(to: self.out); exit(0) }
                    exit(2)
                }
            }
        }
    }
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) { exit(3) }
}

let args = CommandLine.arguments
guard args.count >= 3 else { exit(64) }
let src = URL(fileURLWithPath: args[1]), dst = URL(fileURLWithPath: args[2])
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let job = Job(out: dst)
job.web.loadFileURL(src, allowingReadAccessTo: src.deletingLastPathComponent())
DispatchQueue.main.asyncAfter(deadline: .now() + 20) { exit(4) }
app.run()
