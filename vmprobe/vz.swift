import Foundation
import Virtualization
print("VZVirtualMachine.isSupported:", VZVirtualMachine.isSupported)
if #available(macOS 15.0, *) { print("nested supported:", VZGenericPlatformConfiguration.isNestedVirtualizationSupported) }
let args = CommandLine.arguments
guard args.count > 1 else { exit(0) }
let boot = VZLinuxBootLoader(kernelURL: URL(fileURLWithPath: args[1]))
boot.commandLine = "console=hvc0 panic=-1"
let c = VZVirtualMachineConfiguration()
c.bootLoader = boot; c.cpuCount = 2; c.memorySize = 512 << 20
let out = FileHandle(forWritingAtPath: args[2])!
let serial = VZVirtioConsoleDeviceSerialPortConfiguration()
serial.attachment = VZFileHandleSerialPortAttachment(fileHandleForReading: nil, fileHandleForWriting: out)
c.serialPorts = [serial]
var fds: [Int32] = [0, 0]; socketpair(AF_UNIX, SOCK_DGRAM, 0, &fds)
let net = VZVirtioNetworkDeviceConfiguration()
net.attachment = VZFileHandleNetworkDeviceAttachment(fileHandle: FileHandle(fileDescriptor: fds[0]))
c.networkDevices = [net]
do { try c.validate(); print("config valid") } catch { print("validate failed:", error); exit(1) }
let vm = VZVirtualMachine(configuration: c)
let t0 = Date()
vm.start { r in
  switch r { case .success: print("VM started in", Date().timeIntervalSince(t0), "s")
  case .failure(let e): print("VM start failed:", e); exit(2) }
}
DispatchQueue.main.asyncAfter(deadline: .now() + 15) { print("state after 15 s:", vm.state.rawValue); exit(0) }
RunLoop.main.run()
