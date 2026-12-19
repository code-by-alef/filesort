param([string]$Python = ".\.venv\Scripts\python.exe")

$ErrorActionPreference = 'Stop'
if ($PWD.Path -ne (Split-Path -Parent $PSScriptRoot)) {
    throw 'Run the build from the repository root.'
}
& $Python -B -c 'import struct; assert struct.calcsize("P") == 8, "Use 64-bit Python"'
if ($LASTEXITCODE -ne 0) { throw 'Python architecture check failed.' }
$icon = (Resolve-Path -LiteralPath 'assets/FolderFlow.ico').Path
$versionResource = (Resolve-Path -LiteralPath 'scripts/windows-version.txt').Path
$notices = New-Item -ItemType Directory -Force -Path 'build/notices'
$pythonHome = & $Python -B -c 'import sys; print(sys.base_prefix)'
if ($LASTEXITCODE -ne 0) { throw 'Could not locate the Python installation.' }
$pyInstallerNotice = & $Python -B -c 'from importlib.metadata import distribution; d = distribution("pyinstaller"); print(d.locate_file(next(p for p in d.files if p.name == "COPYING.txt")))'
if ($LASTEXITCODE -ne 0) { throw 'Could not locate the PyInstaller notice.' }
$tkNotice = Get-ChildItem -Directory -Path (Join-Path $pythonHome 'tcl/tk*') |
    Select-Object -First 1
Copy-Item -LiteralPath 'LICENSE' -Destination (Join-Path $notices.FullName 'FolderFlow.txt')
Copy-Item -LiteralPath (Join-Path $pythonHome 'LICENSE.txt') -Destination (Join-Path $notices.FullName 'Python.txt')
Copy-Item -LiteralPath (Join-Path $tkNotice.FullName 'license.terms') -Destination (Join-Path $notices.FullName 'Tcl-Tk.txt')
Copy-Item -LiteralPath $pyInstallerNotice -Destination (Join-Path $notices.FullName 'PyInstaller.txt')
& $Python -B -m PyInstaller --noconfirm --onefile --name FolderFlow --hide-console hide-early `
    --python-option 'X utf8' `
    --icon $icon --version-file $versionResource `
    --add-data "$icon;assets" --add-data "$($notices.FullName);licenses" `
    --specpath build folderflow.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

$artifact = 'dist/FolderFlow.exe'
$hash = (Get-FileHash -LiteralPath $artifact -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -Encoding ascii -LiteralPath "$artifact.sha256" -Value "$hash  FolderFlow.exe"
Compress-Archive -Path (Join-Path $notices.FullName '*.txt') -DestinationPath 'dist/FolderFlow-notices.zip' -Force
