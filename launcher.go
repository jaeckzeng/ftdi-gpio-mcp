package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"unsafe"
)

func main() {
	exe, err := os.Executable()
	if err != nil {
		panic(err)
	}
	dir := filepath.Join(filepath.Dir(exe), "runtime")
	cmd := exec.Command(filepath.Join(dir, "python.exe"), "-B", "-X", "utf8", filepath.Join(dir, "desktop.py"))
	cmd.Dir = dir
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000}
	if err := cmd.Run(); err != nil {
		msg, _ := syscall.UTF16PtrFromString("启动失败。请完整解压并保留 runtime 目录，检查 Visual C++ x64 运行库和 %LOCALAPPDATA%\\FTDI-GPIO-MCP\\desktop.log。\n" + err.Error())
		title, _ := syscall.UTF16PtrFromString("FTDI GPIO MCP")
		syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(msg)), uintptr(unsafe.Pointer(title)), 16)
	}
}
