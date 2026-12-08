# Run this, then trigger a Jenkins build. Press Ctrl+C after the deploy finishes.
# It sends one request every 200 ms and counts failures: your "0 failed requests during deploy" number.
param([Parameter(Mandatory = $true)] [string] $Url)
$ok = 0; $fail = 0
try {
  while ($true) {
    try {
      $r = Invoke-WebRequest -Uri "$Url/_stcore/health" -Headers @{ "X-Loadtest" = "campus-k6" } -TimeoutSec 3 -UseBasicParsing
      if ($r.StatusCode -eq 200) { $ok++ } else { $fail++; Write-Host "$(Get-Date -Format T) HTTP $($r.StatusCode)" }
    } catch { $fail++; Write-Host "$(Get-Date -Format T) FAILED: $($_.Exception.Message)" }
    Write-Progress -Activity "Zero-downtime check" -Status "ok=$ok failed=$fail"
    Start-Sleep -Milliseconds 200
  }
} finally {
  Write-Host "`nRequests OK: $ok   Failed: $fail"
}
