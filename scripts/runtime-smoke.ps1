Param(
  [string]$ApiBase = "http://localhost:8000",
  [string]$Email = "owner@seed.salon",
  [string]$Password = "Passw0rd!"
)

$ErrorActionPreference = "Stop"
$failures = @()

function Invoke-JsonRequest {
  Param(
    [string]$Method,
    [string]$Url,
    [hashtable]$Headers,
    $BodyObj
  )

  $params = @{
    Method      = $Method
    Uri         = $Url
    Headers     = $Headers
    UseBasicParsing = $true
  }

  if ($null -ne $BodyObj) {
    $params["ContentType"] = "application/json; charset=utf-8"
    $jsonBody = ($BodyObj | ConvertTo-Json -Depth 10 -Compress)
    $params["Body"] = [System.Text.Encoding]::UTF8.GetBytes($jsonBody)
  }

  try {
    $resp = Invoke-WebRequest @params
    return [PSCustomObject]@{
      StatusCode = [int]$resp.StatusCode
      Body       = $resp.Content
    }
  } catch {
    $res = $_.Exception.Response
    if ($null -eq $res) {
      throw
    }
    $reader = New-Object System.IO.StreamReader($res.GetResponseStream())
    $body = $reader.ReadToEnd()
    return [PSCustomObject]@{
      StatusCode = [int]$res.StatusCode
      Body       = $body
    }
  }
}

function Parse-JsonOrNull {
  Param([string]$Raw)
  try {
    return ($Raw | ConvertFrom-Json)
  } catch {
    return $null
  }
}

function Assert-Condition {
  Param(
    [bool]$Condition,
    [string]$SuccessMessage,
    [string]$FailureMessage
  )

  if ($Condition) {
    Write-Host "[PASS] $SuccessMessage"
  } else {
    Write-Host "[FAIL] $FailureMessage"
    $script:failures += $FailureMessage
  }
}

Write-Host "==> Login"
$login = Invoke-JsonRequest -Method "POST" -Url "$ApiBase/api/auth/login" -Headers @{} -BodyObj @{
  email = $Email
  password = $Password
}
$loginJson = Parse-JsonOrNull -Raw $login.Body
if ($login.StatusCode -eq 200 -and $null -ne $loginJson.jwt) {
  Write-Host "[PASS] Login success"
}

if ($null -eq $loginJson -or [string]::IsNullOrWhiteSpace($loginJson.jwt)) {
  Write-Host "==> Login fallback: signup tenant"
  $signup = Invoke-JsonRequest -Method "POST" -Url "$ApiBase/api/auth/signup-tenant" -Headers @{} -BodyObj @{
    tenant_name = "Smoke Tenant $(Get-Date -Format 'yyyyMMddHHmmss')"
    owner_email = $Email
    password = $Password
  }
  $signupJson = Parse-JsonOrNull -Raw $signup.Body
  if ($signup.StatusCode -eq 200 -and $null -ne $signupJson.jwt) {
    Write-Host "[PASS] Signup fallback success"
    $loginJson = [PSCustomObject]@{ jwt = $signupJson.jwt }
  }
}

if ($null -eq $loginJson -or [string]::IsNullOrWhiteSpace($loginJson.jwt)) {
  Write-Host "Login status: $($login.StatusCode)"
  Write-Host "Login body: $($login.Body)"
  Write-Host "Cannot continue smoke checks without JWT."
  exit 1
}

$authHeaders = @{
  Authorization = "Bearer $($loginJson.jwt)"
}

Write-Host "==> Auth me"
$me = Invoke-JsonRequest -Method "GET" -Url "$ApiBase/api/auth/me" -Headers $authHeaders -BodyObj $null
$meJson = Parse-JsonOrNull -Raw $me.Body
Assert-Condition -Condition ($me.StatusCode -eq 200 -and $null -ne $meJson.tenant) `
  -SuccessMessage "Auth me success" `
  -FailureMessage "Auth me failed"

Write-Host "==> Create ADULT hair job"
$adultJobRes = Invoke-JsonRequest -Method "POST" -Url "$ApiBase/api/jobs/hair-grid" -Headers $authHeaders -BodyObj @{
  input_image_url = "http://storage.local/mock-adult.png"
  gender = "male"
  customer_type = "ADULT"
  guardian_consent = $false
}
$adultJobJson = Parse-JsonOrNull -Raw $adultJobRes.Body
Assert-Condition -Condition ($adultJobRes.StatusCode -eq 200 -and $null -ne $adultJobJson.job_id) `
  -SuccessMessage "ADULT job creation success" `
  -FailureMessage "ADULT job creation failed"

Write-Host "==> Create KIDS hair job without consent (must fail)"
$kidsNoConsentRes = Invoke-JsonRequest -Method "POST" -Url "$ApiBase/api/jobs/hair-grid" -Headers $authHeaders -BodyObj @{
  input_image_url = "http://storage.local/mock-kids-no-consent.png"
  gender = "female"
  customer_type = "KIDS"
  guardian_consent = $false
}
Assert-Condition -Condition ($kidsNoConsentRes.StatusCode -eq 400) `
  -SuccessMessage "KIDS no-consent blocked (400)" `
  -FailureMessage "KIDS no-consent was not blocked"

Write-Host "==> Create KIDS hair job with consent"
$kidsJobRes = Invoke-JsonRequest -Method "POST" -Url "$ApiBase/api/jobs/hair-grid" -Headers $authHeaders -BodyObj @{
  input_image_url = "http://storage.local/mock-kids.png"
  gender = "female"
  customer_type = "KIDS"
  guardian_consent = $true
}
$kidsJobJson = Parse-JsonOrNull -Raw $kidsJobRes.Body
Assert-Condition -Condition ($kidsJobRes.StatusCode -eq 200 -and $null -ne $kidsJobJson.job_id) `
  -SuccessMessage "KIDS job creation success" `
  -FailureMessage "KIDS consented job creation failed"

if ($null -ne $adultJobJson -and $null -ne $kidsJobJson) {
  Write-Host "==> Input URL TTL policy"
  $adultInputRes = Invoke-JsonRequest -Method "GET" -Url "$ApiBase/api/jobs/$($adultJobJson.job_id)/input-url" -Headers $authHeaders -BodyObj $null
  $kidsInputRes = Invoke-JsonRequest -Method "GET" -Url "$ApiBase/api/jobs/$($kidsJobJson.job_id)/input-url" -Headers $authHeaders -BodyObj $null
  $adultInputJson = Parse-JsonOrNull -Raw $adultInputRes.Body
  $kidsInputJson = Parse-JsonOrNull -Raw $kidsInputRes.Body

  $ttlPolicyOk = ($adultInputRes.StatusCode -eq 200 -and $kidsInputRes.StatusCode -eq 200 -and $adultInputJson.ttl_seconds -ge $kidsInputJson.ttl_seconds)
  Assert-Condition -Condition $ttlPolicyOk `
    -SuccessMessage "Input URL TTL policy ok (adult >= kids)" `
    -FailureMessage "Input URL TTL policy mismatch"

  Write-Host "==> KIDS share must be blocked"
  $kidsShareRes = Invoke-JsonRequest -Method "POST" -Url "$ApiBase/api/jobs/$($kidsJobJson.job_id)/share-link" -Headers $authHeaders -BodyObj @{}
  Assert-Condition -Condition ($kidsShareRes.StatusCode -eq 403) `
    -SuccessMessage "KIDS share blocked (403)" `
    -FailureMessage "KIDS share not blocked"
}

if ($failures.Count -gt 0) {
  Write-Host ""
  Write-Host "Smoke test failed:"
  $failures | ForEach-Object { Write-Host " - $_" }
  exit 1
}

Write-Host ""
Write-Host "Runtime smoke checks passed."
