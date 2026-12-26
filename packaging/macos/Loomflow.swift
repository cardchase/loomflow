// The Mac app: starts the engine, opens the browser, and stays in the menu bar.
// Built by packaging/build.sh. Set PORT or LOOMFLOW_DATA_DIR to change where it runs and keeps its files.
import AppKit

final class LoomflowApp: NSObject, NSApplicationDelegate {
    private let engine = Process()
    private let input = Pipe()
    private let resources = Bundle.main.resourceURL!
    private var status: NSStatusItem!
    private var openItem: NSMenuItem!
    private var splash: NSWindow?
    private var quitSignal: DispatchSourceSignal?
    private var port = 8000
    private var ready = false
    private var stopping = false

    private let dataFolder: URL = {
        if let chosen = ProcessInfo.processInfo.environment["LOOMFLOW_DATA_DIR"], !chosen.isEmpty { return URL(fileURLWithPath: chosen) }
        return FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("Loomflow")
    }()
    private var log: URL { dataFolder.appendingPathComponent("loomflow.log") }
    private var address: URL { URL(string: "http://localhost:\(port)")! }

    func applicationDidFinishLaunching(_ notification: Notification) {
        signal(SIGPIPE, SIG_IGN)
        signal(SIGTERM, SIG_IGN)
        quitSignal = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
        quitSignal?.setEventHandler { NSApp.terminate(nil) }
        quitSignal?.resume()

        makeMenu()
        showSplash()
        port = freePort()
        do {
            try FileManager.default.createDirectory(at: dataFolder, withIntermediateDirectories: true)
            try startEngine()
        } catch {
            fail(error.localizedDescription)
            return
        }
        waitUntilReady()
    }

    // Opening the app again while it runs.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        if ready { openPage() }
        return false
    }

    func applicationWillTerminate(_ notification: Notification) {
        stopping = true
        guard engine.isRunning else { return }
        // Closing its input asks the engine to stop. It is ended if it does not.
        try? input.fileHandleForWriting.close()
        let limit = Date().addingTimeInterval(8)
        while engine.isRunning && Date() < limit { usleep(50_000) }
        if engine.isRunning { killpg(engine.processIdentifier, SIGKILL) }
    }

    private func startEngine() throws {
        var environment = ProcessInfo.processInfo.environment
        environment["PYTHONHOME"] = nil
        environment["PYTHONPATH"] = nil
        environment["PORT"] = String(port)
        environment["LOOMFLOW_DATA_DIR"] = dataFolder.path
        // Another Python on this Mac must not mix its packages into this one, and nothing may change inside a signed app.
        environment["PYTHONNOUSERSITE"] = "1"
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        engine.executableURL = resources.appendingPathComponent("python/bin/python3")
        engine.arguments = ["-s", "desktop.py"]
        engine.currentDirectoryURL = resources.appendingPathComponent("app/backend")
        engine.environment = environment
        engine.standardInput = input
        engine.terminationHandler = { [weak self] _ in DispatchQueue.main.async { self?.engineEnded() } }
        try engine.run()
    }

    private func freePort() -> Int {
        let wanted = Int(ProcessInfo.processInfo.environment["PORT"] ?? "").flatMap { (1...65535).contains($0) ? $0 : nil } ?? 8000
        for number in wanted..<min(wanted + 200, 65536) {
            let probe = Darwin.socket(AF_INET, SOCK_STREAM, 0)
            defer { Darwin.close(probe) }
            var yes: Int32 = 1
            setsockopt(probe, SOL_SOCKET, SO_REUSEADDR, &yes, socklen_t(MemoryLayout<Int32>.size))
            var place = sockaddr_in()
            place.sin_family = sa_family_t(AF_INET)
            place.sin_port = in_port_t(number).bigEndian
            place.sin_addr.s_addr = inet_addr("127.0.0.1")
            let bound = withUnsafePointer(to: &place) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { Darwin.bind(probe, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) }
            }
            if bound == 0 { return number }
        }
        return wanted
    }

    private func waitUntilReady() {
        var request = URLRequest(url: URL(string: "http://127.0.0.1:\(port)/api/health")!)
        request.timeoutInterval = 2
        URLSession.shared.dataTask(with: request) { [weak self] _, response, _ in
            DispatchQueue.main.async {
                guard let self = self, !self.stopping else { return }
                if (response as? HTTPURLResponse)?.statusCode == 200 {
                    self.ready = true
                    self.openItem.isEnabled = true
                    self.closeSplash()
                    self.openPage()
                } else {
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { self.waitUntilReady() }
                }
            }
        }.resume()
    }

    private func engineEnded() {
        guard !stopping else { return }
        let lines = (try? String(contentsOf: log, encoding: .utf8))?.split(separator: "\n") ?? []
        fail(lines.suffix(6).joined(separator: "\n"))
    }

    private func fail(_ reason: String) {
        stopping = true
        closeSplash()
        let alert = NSAlert()
        alert.alertStyle = .critical
        alert.messageText = ready ? "Loomflow stopped unexpectedly." : "Loomflow could not start."
        alert.informativeText = "\(reason)\n\nThe full log is in \(log.path)"
        NSApp.activate(ignoringOtherApps: true)
        alert.runModal()
        exit(1)
    }

    private func makeMenu() {
        status = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        let logo = NSImage(contentsOf: resources.appendingPathComponent("logo.png"))
        logo?.size = NSSize(width: 18, height: 18)
        status.button?.image = logo
        status.button?.toolTip = "Loomflow"
        let menu = NSMenu()
        menu.autoenablesItems = false
        openItem = menu.addItem(withTitle: "Open Loomflow", action: #selector(openPage), keyEquivalent: "")
        openItem.isEnabled = false
        menu.addItem(withTitle: "Open My Files", action: #selector(openFiles), keyEquivalent: "")
        menu.addItem(withTitle: "Show the Log", action: #selector(openLog), keyEquivalent: "")
        menu.addItem(.separator())
        let quit = menu.addItem(withTitle: "Quit Loomflow", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        for item in menu.items where item !== quit { item.target = self }
        status.menu = menu
    }

    @objc private func openPage() { NSWorkspace.shared.open(address) }
    @objc private func openFiles() { NSWorkspace.shared.open(dataFolder) }
    @objc private func openLog() { NSWorkspace.shared.open(log) }

    private func showSplash() {
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 340, height: 200), styleMask: [.titled, .fullSizeContentView], backing: .buffered, defer: false)
        window.titlebarAppearsTransparent = true
        window.isReleasedWhenClosed = false
        let icon = NSImageView(image: NSApp.applicationIconImage)
        let title = NSTextField(labelWithString: "Starting Loomflow")
        title.font = .systemFont(ofSize: 15, weight: .semibold)
        let note = NSTextField(labelWithString: "It opens in your browser and stays in the menu bar.\nThe first start takes a little longer.")
        note.font = .systemFont(ofSize: 11)
        note.textColor = .secondaryLabelColor
        note.alignment = .center
        let stack = NSStackView(views: [icon, title, note])
        stack.orientation = .vertical
        stack.spacing = 8
        stack.translatesAutoresizingMaskIntoConstraints = false
        window.contentView?.addSubview(stack)
        NSLayoutConstraint.activate([
            icon.widthAnchor.constraint(equalToConstant: 72), icon.heightAnchor.constraint(equalToConstant: 72),
            stack.centerXAnchor.constraint(equalTo: window.contentView!.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: window.contentView!.centerYAnchor),
        ])
        window.center()
        NSApp.activate(ignoringOtherApps: true)
        window.makeKeyAndOrderFront(nil)
        splash = window
    }

    private func closeSplash() {
        splash?.close()
        splash = nil
    }
}

let app = NSApplication.shared
let delegate = LoomflowApp()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()
