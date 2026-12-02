# เปิดระบบให้ผู้ทดสอบเข้าใช้ผ่านอินเทอร์เน็ต (HTTPS) ด้วย Cloudflare Quick Tunnel
#   backend (FastAPI :8000, เฉพาะเครื่องนี้)  <-  web (Next.js :3000 ส่งต่อ /api, /files)  <-  https://xxxx.trycloudflare.com
# ใช้งาน: ดับเบิลคลิก start_test.bat   ·   ปิดระบบ: กด Enter ในหน้าต่างนี้
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$procs = @()

function Say($msg, $color = "Gray") { Write-Host $msg -ForegroundColor $color }
function Test-Url($url) {
    try { return (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200 } catch { return $false }
}
function Test-Port($port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

try {
    # ---------- ตรวจความพร้อม ----------
    $py = Join-Path $root "backend\.venv\Scripts\python.exe"
    if (-not (Test-Path $py)) { throw "ยังไม่ได้ติดตั้ง backend — ดับเบิลคลิก start_backend.bat ให้เสร็จหนึ่งครั้งก่อน" }
    if (-not (Test-Path (Join-Path $root "backend\vris.db"))) { throw "ยังไม่มีฐานข้อมูล — ดับเบิลคลิก start_backend.bat ให้เสร็จหนึ่งครั้งก่อน" }
    if (-not (Test-Path (Join-Path $root "web\node_modules"))) {
        Say "[1/5] ติดตั้งแพ็กเกจเว็บ (ครั้งแรก)..."
        Push-Location (Join-Path $root "web"); npm install; Pop-Location
    }
    foreach ($p in 8000, 3000) {
        if (Test-Port $p) { throw "พอร์ต $p ถูกใช้งานอยู่ — ปิดหน้าต่าง start_backend.bat / start_web.bat หรือโปรแกรมที่ใช้พอร์ตนี้ก่อน" }
    }

    # ---------- cloudflared ----------
    $cf = Join-Path $root "tools\cloudflared.exe"
    if (-not (Test-Path $cf)) {
        Say "[2/5] ดาวน์โหลด cloudflared (ครั้งแรก ~60MB)..."
        New-Item -ItemType Directory -Force (Split-Path $cf) | Out-Null
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -UseBasicParsing -OutFile $cf `
            -Uri "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
    }

    # ---------- backend ----------
    Say "[3/5] เปิด backend (AI) ..."
    $procs += Start-Process -FilePath $py -ArgumentList "-m uvicorn app.main:app --host 127.0.0.1 --port 8000" `
        -WorkingDirectory (Join-Path $root "backend") -WindowStyle Minimized -PassThru
    for ($i = 0; $i -lt 60 -and -not (Test-Url "http://127.0.0.1:8000/api/health"); $i++) {
        if ($procs[0].HasExited) { throw "backend ปิดตัวเอง — รัน start_backend.bat เพื่อดู error" }
        Start-Sleep -Seconds 2
    }

    # ---------- web (production build) ----------
    $web = Join-Path $root "web"
    $buildId = Join-Path $web ".next\BUILD_ID"
    $srcNewest = Get-ChildItem -Path (Join-Path $web "app"), (Join-Path $web "components"), (Join-Path $web "lib") -Recurse -File |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $cfg = Get-Item (Join-Path $web "next.config.mjs")
    if (-not (Test-Path $buildId) -or $srcNewest.LastWriteTime -gt (Get-Item $buildId).LastWriteTime -or $cfg.LastWriteTime -gt (Get-Item $buildId).LastWriteTime) {
        Say "[4/5] build หน้าเว็บ (ใช้เวลา 1-2 นาที เฉพาะเมื่อมีการแก้โค้ด)..."
        Push-Location $web
        npm run build
        if ($LASTEXITCODE -ne 0) { Pop-Location; throw "build หน้าเว็บไม่สำเร็จ" }
        Pop-Location
    } else { Say "[4/5] ใช้หน้าเว็บที่ build ไว้แล้ว" }
    $procs += Start-Process -FilePath "node" -ArgumentList "node_modules\next\dist\bin\next start -p 3000" `
        -WorkingDirectory $web -WindowStyle Minimized -PassThru

    Say "      รอระบบพร้อม..."
    $ok = $false
    for ($i = 0; $i -lt 90; $i++) {
        if (Test-Url "http://127.0.0.1:3000/api/health") { $ok = $true; break }
        if ($procs | Where-Object { $_.HasExited }) { throw "backend หรือเว็บปิดตัวเอง — ดูข้อความในหน้าต่างที่ย่อไว้ หรือรัน start_backend.bat เพื่อดู error" }
        Start-Sleep -Seconds 2
    }
    if (-not $ok) { throw "ระบบไม่ตอบสนองภายใน 3 นาที" }

    # กันลืม: ถ้ารหัสผ่านเริ่มต้นยังใช้ได้ ห้ามเปิดลิงก์สาธารณะ
    $weak = @()
    foreach ($acc in @(@("admin@vris.local", "admin1234"), @("staff@vris.local", "staff1234"))) {
        try {
            $null = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/auth/login" -Method Post -UseBasicParsing -TimeoutSec 10 `
                -ContentType "application/json" -Body (@{ email = $acc[0]; password = $acc[1] } | ConvertTo-Json)
            $weak += $acc[0]
        } catch {}
    }
    if ($weak.Count) {
        throw "บัญชี $($weak -join ', ') ยังใช้รหัสผ่านเริ่มต้นอยู่ — รัน: cd backend; .venv\Scripts\python scripts\setup_accounts.py แล้วเปิดสคริปต์นี้ใหม่"
    }

    # ---------- Cloudflare Tunnel ----------
    Say "[5/5] เปิดลิงก์ HTTPS ..."
    $log = Join-Path $env:TEMP "vris-cloudflared.log"
    Remove-Item $log -ErrorAction SilentlyContinue
    $procs += Start-Process -FilePath $cf -ArgumentList "tunnel --no-autoupdate --url http://127.0.0.1:3000" `
        -RedirectStandardError $log -WindowStyle Hidden -PassThru
    $url = $null
    for ($i = 0; $i -lt 60 -and -not $url; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Path $log) {
            $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
            if ($m) { $url = $m.Matches[0].Value }
        }
    }
    if (-not $url) { throw "เปิดลิงก์ไม่สำเร็จ — ตรวจอินเทอร์เน็ต แล้วลองใหม่ (log: $log)" }
    Say "      รอให้ลิงก์ใช้งานได้..."
    for ($i = 0; $i -lt 30; $i++) { if (Test-Url "$url/api/health") { break }; Start-Sleep -Seconds 2 }

    Set-Content -Path (Join-Path $root "tunnel_url.txt") -Value $url -Encoding ascii
    try { Set-Clipboard -Value $url } catch {}

    Write-Host ""
    Say "==============================================================" Green
    Say "  ระบบพร้อมให้ทดสอบแล้ว (คัดลอกลิงก์ไว้ในคลิปบอร์ดแล้ว)" Green
    Write-Host ""
    Say "  ลิงก์เว็บ:   $url" Yellow
    Say "  แอป Android: เปิดแอป > 'เซิร์ฟเวอร์' > ใส่ลิงก์เดียวกันนี้" Yellow
    Write-Host ""
    Say "  ลิงก์จะเปลี่ยนทุกครั้งที่รันสคริปต์นี้ใหม่ — ส่งลิงก์ใหม่ให้ผู้ทดสอบทุกครั้ง"
    Say "  คอมเครื่องนี้ต้องเปิดไว้และต่ออินเทอร์เน็ตตลอดช่วงทดสอบ (ห้ามพักเครื่อง)"
    Say "  บัญชี/รหัสผ่านสำหรับแจกผู้ทดสอบ: ไฟล์ ACCOUNTS.private.md (ส่งให้แต่ละคนเฉพาะบัญชีของคนนั้น)" Cyan
    Say "==============================================================" Green
    Write-Host ""
    Read-Host "กด Enter เพื่อปิดระบบ"
}
catch {
    Write-Host ""
    Say "*** $($_.Exception.Message)" Red
    Read-Host "กด Enter เพื่อปิด"
}
finally {
    foreach ($p in $procs) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } }
    Remove-Item (Join-Path $root "tunnel_url.txt") -ErrorAction SilentlyContinue
}
