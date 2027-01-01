# The app says, from the moment its menu is shown, where it believes it to be: once every 50 ms for three seconds.
p = "superci/apps/mac/Sources/SuperCI/App.swift"
s = open(p).read()
old = "        popover.contentViewController?.view.window?.makeKey()\n        let folder = hostFolder"
assert s.count(old) == 1
s = s.replace(old, "        told(\"shown\"); var n = 0; Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { [weak self] t in MainActor.assumeIsolated { n += 1; self?.told(\"+\\(n * 50)\"); if n >= 60 { t.invalidate() } } }\n" + old)
fn = '''    func told(_ when: String) {
        guard let f = ProcessInfo.processInfo.environment["SUPERCI_HOME"] else { return }
        let w = popover.contentViewController?.view.window, b = item.button
        let line = "\\(Date().timeIntervalSince1970) \\(when) shown=\\(popover.isShown) window=\\(w.map { "\\($0.frame) vis=\\($0.isVisible) occ=\\($0.occlusionState.contains(.visible)) n=\\($0.windowNumber) scr=\\($0.screen != nil)" } ?? "none") icon=\\(b?.window.map { "\\($0.frame)" } ?? "none") onscreen=\\(b.flatMap { b in b.window.map { "\\($0.convertToScreen(b.convert(b.bounds, to: nil)))" } } ?? "none")\\n"
        let u = URL(fileURLWithPath: f).appendingPathComponent("told.log")
        if let h = try? FileHandle(forWritingTo: u) { h.seekToEndOfFile(); h.write(line.data(using: .utf8)!); try? h.close() } else { try? line.write(to: u, atomically: false, encoding: .utf8) }
    }
'''
at = "    func popoverDidClose(_ note: Notification)"
assert s.count(at) == 1
s = s.replace(at, fn + at)
open(p, "w").write(s)

# The fix tried beside it (FIX=1): the menu's window stands still while macOS moves the others aside.
import os
if os.environ.get("FIX") == "1":
    s = open(p).read()
    old = "        popover.contentViewController?.view.window?.makeKey()\n"
    assert s.count(old) == 1
    s = s.replace(old, old + "        popover.contentViewController?.view.window?.collectionBehavior.insert(.stationary)\n")
    open(p, "w").write(s)

# The test's own helpers (all before its steps), then this loop.
t = open("superci/apps/mac/smoke.swift").read()
head = t.split("// MARK: Used")[0]
open("probe.swift", "w").write(head + open("loop.swift").read())
