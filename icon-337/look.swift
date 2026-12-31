// What a person (or a menu bar manager) sees of an app: its windows, its icon, and what pressing it does.
import AppKit
import ApplicationServices

func pid(_ id: String) -> pid_t? { NSRunningApplication.runningApplications(withBundleIdentifier: id).first?.processIdentifier }
let args = CommandLine.arguments
let what = args.count > 1 ? args[1] : "trust"
let id = "dev.superci.mac"

func screens() -> String { NSScreen.screens.map { "\($0.frame) visible \($0.visibleFrame)" }.joined(separator: "; ") }
/// Its windows, in the window server's coordinates (from the top left).
func windows(_ p: pid_t, all: Bool = false) -> [(Int, Int, CGRect, Double, Bool)] {
    let l = CGWindowListCopyWindowInfo(all ? [.optionAll] : [.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
    return l.compactMap { w in
        guard (w[kCGWindowOwnerPID as String] as? Int).map({ pid_t($0) }) == p, let b = w[kCGWindowBounds as String] as? NSDictionary, let r = CGRect(dictionaryRepresentation: b) else { return nil }
        return (w[kCGWindowNumber as String] as? Int ?? 0, w[kCGWindowLayer as String] as? Int ?? 0, r, w[kCGWindowAlpha as String] as? Double ?? 1, w[kCGWindowIsOnscreen as String] as? Bool ?? false)
    }
}
func attribute(_ e: AXUIElement, _ name: String) -> AnyObject? { var v: AnyObject?; let r = AXUIElementCopyAttributeValue(e, name as CFString, &v); if r != .success { FileHandle.standardError.write(Data("  \(name): \(r.rawValue)\n".utf8)) }; return v }

switch what {
case "trust":
    print("AX trusted:", AXIsProcessTrusted(), "screens:", screens())
case "windows":
    guard let p = pid(id) else { print("not running"); exit(1) }
    print("pid", p, "screens:", screens())
    for w in windows(p, all: args.contains("--all")) { print("  window \(w.0) layer \(w.1) \(w.2) alpha \(w.3) onscreen \(w.4)") }
case "press":
    guard let p = pid(id) else { print("not running"); exit(1) }
    let app = AXUIElementCreateApplication(p)
    guard let bar = attribute(app, "AXExtrasMenuBar") else { print("no extras menu bar"); exit(1) }
    let kids = attribute(bar as! AXUIElement, kAXChildrenAttribute) as? [AXUIElement] ?? []
    print("items:", kids.count)
    guard let k = kids.first else { exit(1) }
    if let v = attribute(k, kAXPositionAttribute) { var pt = CGPoint.zero; AXValueGetValue(v as! AXValue, .cgPoint, &pt); print("its icon at", pt) }
    let t = Date(), r = AXUIElementPerformAction(k, kAXPressAction as CFString)
    print("press:", r.rawValue, "in", Date().timeIntervalSince(t))
case "click":
    let at = CGPoint(x: Double(args[2])!, y: Double(args[3])!)
    for t in [CGEventType.mouseMoved, .leftMouseDown, .leftMouseUp] { CGEvent(mouseEventSource: nil, mouseType: t, mouseCursorPosition: at, mouseButton: .left)?.post(tap: .cghidEventTap); usleep(60_000) }
case "switch":
    // (macOS 27's own switch, System Settings › Menu Bar › Allow in the Menu Bar: as CapyBar turns it.)
    let on = args[2] == "on"
    let path = NSHomeDirectory() + "/Library/Group Containers/group.com.apple.controlcenter/Library/Preferences/group.com.apple.controlcenter"
    let f = open(path + ".plist", O_RDONLY)
    print("the list file:", f >= 0 ? "readable" : String(cString: strerror(errno)))
    CFPreferencesSynchronize(path as CFString, kCFPreferencesCurrentUser, kCFPreferencesAnyHost)
    guard let d = CFPreferencesCopyValue("trackedApplications" as CFString, path as CFString, kCFPreferencesCurrentUser, kCFPreferencesAnyHost) as? Data else { print("no list"); exit(1) }
    var format = PropertyListSerialization.PropertyListFormat.binary
    guard var list = try? PropertyListSerialization.propertyList(from: d, options: [.mutableContainersAndLeaves], format: &format) as? [Any] else { print("not a list"); exit(1) }
    var did = 0
    for i in stride(from: 0, to: list.count - 1, by: 2) {
        let key = "\(list[i])"
        print("  ", key.replacingOccurrences(of: "\n", with: " "), (list[i + 1] as? NSDictionary)?["isAllowed"] ?? "?")
        if key.contains(id), let e = list[i + 1] as? NSMutableDictionary { e["isAllowed"] = on; list[i + 1] = e; did += 1 }
    }
    guard did > 0, let out = try? PropertyListSerialization.data(fromPropertyList: list, format: format, options: 0) else { print("SuperCI is not in it"); exit(1) }
    CFPreferencesSetValue("trackedApplications" as CFString, out as CFData, path as CFString, kCFPreferencesCurrentUser, kCFPreferencesAnyHost)
    print("switched", on ? "on" : "off", CFPreferencesSynchronize(path as CFString, kCFPreferencesCurrentUser, kCFPreferencesAnyHost))
case "wide":
    // (As Hidden Bar, Dozer and Ice hide icons: an item so wide that the ones left of it are off the screen.)
    let app = NSApplication.shared; app.setActivationPolicy(.accessory)
    let item = NSStatusBar.system.statusItem(withLength: 10_000); item.button?.title = "|"
    DispatchQueue.main.asyncAfter(deadline: .now() + Double(args[2])!) { exit(0) }
    app.run()
default: print("?")
}
