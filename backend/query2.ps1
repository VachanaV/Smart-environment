$root = 'http://127.0.0.1:5000'
$phone = '9123456789'
$password = 'worker123'

$sendResp = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$root/api/send-otp" -ContentType 'application/json' -Body (@{ phone = $phone } | ConvertTo-Json -Compress)
$sendStatus = [int]$sendResp.StatusCode
$sendJson = $sendResp.Content | ConvertFrom-Json
$otp = $sendJson.otp_dev

$verifyResp = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$root/api/verify-otp" -ContentType 'application/json' -Body (@{ phone = $phone; otp = $otp; password = $password; role = 'worker' } | ConvertTo-Json -Compress)
$verifyStatus = [int]$verifyResp.StatusCode
$verifyJson = $verifyResp.Content | ConvertFrom-Json
$token = $verifyJson.token

$dashResp = Invoke-WebRequest -UseBasicParsing -Method Get -Uri "$root/api/worker/dashboard" -Headers @{ Authorization = "Bearer $token" }
$dashStatus = [int]$dashResp.StatusCode
$dashJson = $dashResp.Content | ConvertFrom-Json

Write-Output "SEND_STATUS=$sendStatus"
Write-Output "VERIFY_STATUS=$verifyStatus"
Write-Output "DASH_STATUS=$dashStatus"
Write-Output "ASSIGNED_TASKS_COUNT=$(@($dashJson.assignedTasks).Count)"
Write-Output "HISTORY_COUNT=$(@($dashJson.history).Count)"
Write-Output "NOTIFICATIONS_COUNT=$(@($dashJson.notifications).Count)"
