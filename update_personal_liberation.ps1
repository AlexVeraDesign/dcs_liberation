param([switch]$DeployOnly)
$ErrorActionPreference = 'Stop'
$dev = $PSScriptRoot
$root = Split-Path -Parent $dev
$personal = Join-Path $root 'DCS-Liberation-Personal'
$staging = "$personal.new"
$backup = "$personal.backup-$(Get-Date -Format yyyyMMdd-HHmmss)"
$python = Join-Path $dev '.venv312\Scripts\python.exe'
$uv = Join-Path $dev '.toolchain\uv\bin\uv.exe'

function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Executable failed (exit $LASTEXITCODE)" }
}

Push-Location $dev
try {
    if (Get-Process liberation_main -ErrorAction SilentlyContinue) {
        throw 'Close DCS Liberation before updating.'
    }
    if (-not $DeployOnly) {
        if (git status --porcelain --untracked-files=no) { throw 'Commit or stash tracked changes first.' }
        Invoke-Checked git @('switch', 'alex-liberation')
        Invoke-Checked git @('fetch', 'upstream', 'develop')
        Invoke-Checked git @('merge', '--no-edit', 'upstream/develop')
        if (-not (Test-Path -LiteralPath $python)) { throw 'Create the Python 3.12 environment .venv312 first.' }
        $nodeDir = Get-ChildItem (Join-Path $dev '.toolchain') -Directory -Filter 'node-v26*-win-x64' -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
        if ($nodeDir) { $env:PATH = "$($nodeDir.FullName);$env:PATH" }
        if (Test-Path -LiteralPath $uv) {
            $env:UV_CACHE_DIR = Join-Path $dev '.toolchain\uv-cache'
            Invoke-Checked $uv @('pip', 'install', '--python', $python, '-r', 'requirements.txt')
        } else {
            Invoke-Checked $python @('-m', 'pip', 'install', '-r', 'requirements.txt')
        }
        Push-Location client
        try {
            $env:ELECTRON_SKIP_BINARY_DOWNLOAD = '1'
            Invoke-Checked npm.cmd @('ci', '--no-audit', '--no-fund')
            Invoke-Checked npm.cmd @('run', 'build')
        } finally { Pop-Location }
        Invoke-Checked $python @('-m', 'pytest', '-q')
        Invoke-Checked $python @('-m', 'PyInstaller', '--clean', '--noconfirm', 'pyinstaller.spec')
    }
    $source = Join-Path $dev 'dist\dcs_liberation'
    foreach ($required in @('liberation_main.exe', 'client\build\index.html', 'resources')) {
        if (-not (Test-Path -LiteralPath (Join-Path $source $required))) { throw "Build missing $required" }
    }
    # Never remove an existing staging folder automatically; it may contain a failed deployment to inspect.
    if (Test-Path -LiteralPath $staging) { throw "Remove or inspect existing staging directory: $staging" }
    foreach ($path in @($personal, $staging, $backup)) {
        if ([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($path)) -ne $root) { throw "Unexpected deployment path: $path" }
        if ((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing to deploy through a reparse point: $path"
        }
    }
    if (Test-Path -LiteralPath $backup) { throw "Backup already exists: $backup" }
    Copy-Item -LiteralPath $source -Destination $staging -Recurse
    if (Test-Path -LiteralPath $personal) {
        foreach ($name in @('state.json', 'liberation_preferences.json', 'serverconfig.env', 'logs', 'kneeboards')) {
            $old = Join-Path $personal $name
            if (Test-Path -LiteralPath $old) { Copy-Item -LiteralPath $old -Destination $staging -Recurse -Force }
        }
        Move-Item -LiteralPath $personal -Destination $backup
    }
    try { Move-Item -LiteralPath $staging -Destination $personal } catch {
        if ((-not (Test-Path -LiteralPath $personal)) -and (Test-Path -LiteralPath $backup)) {
            Move-Item -LiteralPath $backup -Destination $personal
        }
        throw
    }
    Write-Host "Updated playable build: $personal"
    if (Test-Path -LiteralPath $backup) { Write-Host "Previous version preserved: $backup" }
} catch {
    Write-Error -ErrorAction Continue $_
    exit 1
} finally { Pop-Location }
