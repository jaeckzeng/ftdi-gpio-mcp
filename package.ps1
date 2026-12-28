$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location $PSScriptRoot
$app = 'dist/FTDI-GPIO-MCP'
$rt = "$app/runtime"
if (Test-Path $app) { throw 'Move the previous dist/FTDI-GPIO-MCP directory first.' }
New-Item -ItemType Directory -Path $rt -Force | Out-Null
Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile dist/python.zip
if ((Get-FileHash dist/python.zip).Hash -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') { throw 'Unexpected Python runtime checksum' }
Expand-Archive dist/python.zip -DestinationPath $rt -Force
Remove-Item dist/python.zip
@('python312.zip','.','win32','win32/lib') | Set-Content "$rt/python312._pth" -Encoding ascii
python -m pip install --only-binary=:all: --no-compile --target $rt -r requirements-desktop.txt
Copy-Item *.py -Destination $rt
Copy-Item config.example.json "$rt/config.json"
Copy-Item README.md,launcher.go -Destination $app
Copy-Item docs -Destination $app -Recurse
& "$rt/python.exe" -B -X utf8 "$app/docs/clients/test_templates.py"
Copy-Item "$(go env GOROOT)/LICENSE" "$app/GO-LICENSE.txt"
go build -trimpath -ldflags="-s -w -H=windowsgui" -o "$app/FTDI-GPIO-MCP.exe" launcher.go
& "$rt/python.exe" -B -X utf8 tools/embed_icon.py "$app/FTDI-GPIO-MCP.exe"
if ($LASTEXITCODE) { throw 'Could not embed taskbar icons.' }
Push-Location $rt
try {
    ./python.exe -B -X utf8 -c "import wx, wx.adv, serial, service, server"
    ./python.exe -B -X utf8 test_devices.py
    ./python.exe -B -X utf8 test_acl.py
    ./python.exe -B -X utf8 test_service.py
} finally { Pop-Location }
Compress-Archive -Path $app -DestinationPath dist/ftdi-gpio-mcp-win64.zip -Force
