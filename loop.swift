// MARK: The menu opened again and again
setvbuf(stdout, nil, _IOLBF, 0)
guard AXIsProcessTrusted() else { print("No Accessibility permission."); exit(2) }
try? FileManager.default.createDirectory(at: snaps, withIntermediateDirectories: true)
try? FileManager.default.createDirectory(at: home.appendingPathComponent("host"), withIntermediateDirectories: true)
print("macOS \(ProcessInfo.processInfo.operatingSystemVersionString), screens \(screens())")
let minutes = Double(CommandLine.arguments.count > 3 ? CommandLine.arguments[3] : "8") ?? 8
let how = CommandLine.arguments.count > 4 ? CommandLine.arguments[4] : "test"
let stamp = DateFormatter(); stamp.dateFormat = "HH:mm:ss.SSS"
func log(_ s: String) { print(stamp.string(from: Date()), s) }
func box(_ r: CGRect?) -> String { r.map { "(\(Int($0.minX)),\(Int($0.minY)) \(Int($0.width))x\(Int($0.height)))" } ?? "none" }
func everyWindow() -> [String] {
    guard let all = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else { return [] }
    return all.compactMap { w in
        guard let b = w[kCGWindowBounds as String] as? NSDictionary, let r = CGRect(dictionaryRepresentation: b) else { return nil }
        return "\(w[kCGWindowOwnerName as String] ?? "?") layer \(w[kCGWindowLayer as String] ?? 0) \(box(r)) alpha \(w[kCGWindowAlpha as String] ?? 1)"
    }
}
/// Where the window server has the menu, each change of it, for `s` seconds.
func watch(_ s: Double) -> [(String, CGRect?)] {
    var seen: [(String, CGRect?)] = []
    let end = Date().addingTimeInterval(s)
    while Date() < end {
        let m = menu()?.frame
        if seen.last.map({ $0.1 != m }) ?? true { seen.append((stamp.string(from: Date()), m)) }
        RunLoop.current.run(until: Date().addingTimeInterval(0.02))
    }
    return seen
}
var presses = 0, off = 0, none = 0, starts = 0
func pressed(_ what: String, byHand: Bool = false) {
    presses += 1
    if how == "banner" { sh("osascript -e 'display notification \"A job ended\" with title \"SuperCI test\"'", wait: false); rest(Double.random(in: 0.05...1.6)) }
    let i = icon(), at = Date()
    if byHand { guard let i else { log("\(what): no icon to click"); return }; click(CGPoint(x: i.midX, y: i.midY)) } else { guard press() else { log("\(what): not pressed"); return } }
    let w = watch(1.2)
    let m = menu()
    let good = m.map(whole) ?? false
    if m == nil { none += 1 } else if !good { off += 1 }
    if !good || presses <= 6 {
        log("\(good ? "ok " : "BAD") press \(presses) (\(what), start \(starts)) at \(stamp.string(from: at)); icon \(box(i)) now \(box(icon())); menu: \(w.map { "\($0.0) \(box($0.1))" }.joined(separator: " > "))\(afterClick ? "; others: " + others().map { "\($0.0) \(box($0.1))" }.joined(separator: ", ") : "")")
    }
    if presses <= 6 { picture("press-\(presses)") }
    guard !good else { return }
    picture("bad-\(presses)")
    log("  its Settings (accessibility): \(box(find("Settings").flatMap(frame)))")
    for l in everyWindow().prefix(14) { print("    \(l)") }
    let told = (try? String(contentsOf: home.appendingPathComponent("told.log"), encoding: .utf8)) ?? ""
    let mine = told.split(separator: "\n").filter { Double($0.split(separator: " ").first ?? "") ?? 0 >= at.timeIntervalSince1970 - 0.05 }
    var last = ""
    for l in mine { let rest = l.split(separator: " ", maxSplits: 2).dropFirst(2).joined(separator: " "); if rest != last { print("    app: \(l)"); last = rest } }
    // Does it come back by itself?
    let more = watch(4)
    log("  four seconds more: \(more.map { "\($0.0) \(box($0.1))" }.joined(separator: " > "))")
}
/// Another program's ordinary windows on the screen.
func others() -> [(String, CGRect)] {
    guard let all = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else { return [] }
    return all.compactMap { w in
        guard w[kCGWindowLayer as String] as? Int == 0, let b = w[kCGWindowBounds as String] as? NSDictionary, let r = CGRect(dictionaryRepresentation: b), r.width > 40 else { return nil }
        return ("\(w[kCGWindowOwnerName as String] ?? "?")", r)
    }
}
func sh(_ line: String, wait: Bool = true) { let p = Process(); p.executableURL = URL(fileURLWithPath: "/bin/sh"); p.arguments = ["-c", line]; try? p.run(); if wait { p.waitUntilExit() } }
/// A point of the desktop itself: in no window, not under the menu, the Dock or the menu bar.
func desktop() -> CGPoint {
    let s = screens()[0], w = others().map(\.1) + (menu().map { [$0.frame] } ?? [])
    for y in stride(from: s.maxY - 120, to: 60, by: -40) { for x in stride(from: CGFloat(30), to: s.maxX - 30, by: 40) { let p = CGPoint(x: x, y: y); if !w.contains(where: { $0.insetBy(dx: -8, dy: -8).contains(p) }) { return p } } }
    return CGPoint(x: s.midX, y: s.midY)
}
let afterClick = ["window", "windows", "stopped", "stoppedwindow"].contains(how)
/// The desktop clicked while the menu is still there: the app is held for that moment, as a busy Mac holds it, so macOS
/// shows the desktop (every window moved past the edges) with the menu among its windows; then the app goes on, and closes it.
func shownWithTheMenu() {
    guard let p = running() else { return }
    let was = menu()?.frame
    kill(p, SIGSTOP)
    click(desktop())
    var seen: [String] = [], last: CGRect? = .null
    let end = Date().addingTimeInterval(1.2)
    while Date() < end { let m = menu()?.frame; if m != last { seen.append("\(stamp.string(from: Date())) \(box(m))"); last = m }; RunLoop.current.run(until: Date().addingTimeInterval(0.02)) }
    if presses <= 6 { picture("shown-\(presses)") }
    kill(p, SIGCONT)
    let closed = wait(4) { menu() == nil }
    log("    desktop clicked with the menu there, at \(box(was)): \(seen.joined(separator: " > ")); then \(closed ? "closed" : "NOT closed, at \(box(menu()?.frame))"); others: \(others().map { "\($0.0) \(box($0.1))" }.joined(separator: ", "))")
}
func elsewhere() { if let s = screens().first { click(afterClick ? desktop() : CGPoint(x: s.midX, y: s.midY)) }; if !wait(4, { menu() == nil }) { log("not closed by a click elsewhere: \(box(menu()?.frame))") } }
switch how {
case "window", "stoppedwindow": sh("open \(NSHomeDirectory())"); rest(3)
case "windows": sh("open \(NSHomeDirectory()); open -a TextEdit /etc/hosts; open -a Terminal"); rest(6)
case "load": for _ in 0..<(ProcessInfo.processInfo.activeProcessorCount * 3) { sh("while :; do :; done", wait: false) }
case "update": sh("softwareupdate -l 2>&1 | tail -12"); rest(5)
default: break
}
picture("before")
log("others: \(others().map { "\($0.0) \(box($0.1))" }.joined(separator: ", "))")
let end = Date().addingTimeInterval(minutes * 60)
while Date() < end {
    starts += 1
    try? FileManager.default.removeItem(at: home.appendingPathComponent("told.log"))
    open(signIn: true)
    _ = wait { icon() != nil }
    rest(how == "soon" ? 0.1 : 1)
    pressed("first")
    if how.hasPrefix("stopped") {
        shownWithTheMenu(); rest(2); pressed("after the desktop was shown with the menu there")
        elsewhere(); rest(2); pressed("after one more click elsewhere")
        shownWithTheMenu(); rest(2); pressed("clicked by hand after the desktop was shown with the menu there", byHand: true)
        quit()
        continue
    }
    elsewhere()
    rest(how == "soon" ? 0.3 : 2)
    pressed("after a click elsewhere")
    if afterClick { elsewhere(); rest(2); pressed("clicked by hand after a click elsewhere", byHand: true) }
    if how == "many" { for _ in 0..<8 { elsewhere(); rest(Double.random(in: 0.1...1.5)); pressed("again") } }
    quit()
}
if how == "load" { sh("pkill -f 'while :; do :; done'") }
print("\n\(how): \(starts) starts, \(presses) presses, \(off) menus off the screen, \(none) with none")
