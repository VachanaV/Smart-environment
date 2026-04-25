$root = 'http://127.0.0.1:5000'
$phone = '9123456789'
$password = 'worker123'

$sendStatus = $null
$verifyStatus = $null
$dashStatus = $null
$token = $null
$assignedCount = $null
$historyCount = $null
$notifCount = $null

try {
  $send = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$root/api/send-otp" -ContentType 'application/json' -Body (@{ phone = $phone } | ConvertTo-Json -Compress)
  $sendStatus = [int]$send.StatusCode
} catch {
  $sendStatus = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { -1 }
}

try {
  $verify = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$root/api/verify-otp" -ContentType 'application/json' -Body (@{ phone = $phone; otp = 'otp_dev'; password = $password; role = 'worker' } | ConvertTo-Json -Compress)
  $verifyStatus = [int]$verify.StatusCode
  $verifyJson = $verify.Content | ConvertFrom-Json
  $token = $verifyJson.token
  if (-not $token) { $token = $verifyJson.access_token }
} catch {
  $verifyStatus = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { -1 }
}

try {
  $headers = @{ Authorization = "Bearer $token" }
  $dash = Invoke-WebRequest -UseBasicParsing -Method Get -Uri "$root/api/worker/dashboard" -Headers $headers
  $dashStatus = [int]$dash.StatusCode
  $dashJson = $dash.Content | ConvertFrom-Json
  $assignedCount = @($dashJson.assignedTasks).Count
  $historyCount = @($dashJson.history).Count
  $notifCount = @($dashJson.notifications).Count
} catch {
  $dashStatus = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { -1 }
}

Write-Output "SEND_STATUS=$sendStatus"
Write-Output "VERIFY_STATUS=$verifyStatus"
Write-Output "DASH_STATUS=$dashStatus"
Write-Output "ASSIGNED_TASKS_COUNT=$assignedCount"
Write-Output "HISTORY_COUNT=$historyCount"
Write-Output "NOTIFICATIONS_COUNT=$notifCount"
