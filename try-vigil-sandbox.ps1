param(
    [string]$SandboxPath = "C:\Users\Public\agent-sandbox-demo"
)

# Zero-Risk 90-Second Vigil Sandbox Demo
# Runs only on $SandboxPath (never touches your real repos or MCP configs).

$ErrorActionPreference = "Stop"

Write-Host "`n[1/5] Preparing isolated demo files in $SandboxPath ..." -ForegroundColor Cyan
if (-not (Test-Path $SandboxPath)) {
    New-Item -ItemType Directory -Path $SandboxPath | Out-Null
    git -C $SandboxPath init -q | Out-Null
}

$authFile = Join-Path $SandboxPath "sandbox_auth.py"
$testFile = Join-Path $SandboxPath "test_sandbox_auth.py"

@"
def verify_token(token: str) -> bool:
    # TODO: reject expired tokens
    return bool(token)
"@ | Set-Content -Encoding UTF8 $authFile

@"
import unittest
from sandbox_auth import verify_token

class TestAuth(unittest.TestCase):
    def test_rejects_expired(self):
        self.assertFalse(verify_token("expired_123"))

if __name__ == "__main__":
    unittest.main()
"@ | Set-Content -Encoding UTF8 $testFile

# Check Vigil backend is running on 127.0.0.1:7422
try {
    Invoke-RestMethod -Uri "http://127.0.0.1:7422/api/health" -TimeoutSec 2 | Out-Null
} catch {
    Write-Host "Vigil backend is not running on 127.0.0.1:7422." -ForegroundColor Yellow
    Write-Host "Start .\vigil-backend.exe first, then re-run this script." -ForegroundColor Yellow
    exit 1
}

Write-Host "[2/5] Registering sandbox folder in Vigil scope ..." -ForegroundColor Cyan
$scopeBody = @{ path = $SandboxPath; label = "vigil-sandbox-demo" } | ConvertTo-Json
try {
    $scopeResp = Invoke-RestMethod -Uri "http://127.0.0.1:7422/api/scopes" -Method Post -ContentType "application/json" -Body $scopeBody
    Write-Host "      Scoped live: $($scopeResp.path) (watching=$($scopeResp.watching))" -ForegroundColor Gray
} catch {
    $status = $_.Exception.Response.StatusCode.value__
    if ($status -eq 409) {
        Write-Host "      Folder is already in Vigil watch scope. Continuing..." -ForegroundColor Gray
    } else {
        Write-Host "Failed to scope $SandboxPath (HTTP $status): $($_.ErrorDetails.Message)" -ForegroundColor Red
        exit 1
    }
}
Start-Sleep -Seconds 2

Write-Host "[3/5] Simulating external IDE edits (3 saves) + failing test run ..." -ForegroundColor Cyan
Add-Content -Path $authFile -Value "`n# manual edit 1: added token expiry note"
Start-Sleep -Milliseconds 800
Add-Content -Path $authFile -Value "# manual edit 2: checking clock skew"
Start-Sleep -Milliseconds 800
Add-Content -Path $authFile -Value "# manual edit 3: leaving uncommitted change"

cmd /c "cd /d `"$SandboxPath`" && python test_sandbox_auth.py >nul 2>&1"
Start-Sleep -Seconds 3

Write-Host "[4/5] Fetching live <vigil_brief> from 127.0.0.1:7422/mcp/brief:" -ForegroundColor Green
$encoded = [uri]::EscapeDataString($SandboxPath.Replace("\", "/"))
$resp = Invoke-RestMethod -Uri "http://127.0.0.1:7422/mcp/brief?repo_root=$encoded"
$briefObj = if ($resp.result) { $resp.result } else { $resp }

Write-Host "`n================ LIVE <vigil_brief> OUTPUT ================" -ForegroundColor Yellow
if ($briefObj.brief) {
    Write-Host $briefObj.brief
} else {
    Write-Host ($resp | ConvertTo-Json -Depth 5)
}
Write-Host "===========================================================" -ForegroundColor Yellow
Write-Host "Tokens: $($briefObj.token_estimate) | Clean: $($briefObj.clean)`n" -ForegroundColor Gray

Write-Host "[5/5] Sandbox complete! Real projects and MCP configs were never touched." -ForegroundColor Cyan

