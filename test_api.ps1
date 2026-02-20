# Test API with authentication
$body = @{
    username = "admin"
    password = "admin123"
} | ConvertTo-Json

# Login and get token
$loginResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/auth/login" -Method POST -ContentType "application/json" -Body $body

if ($loginResponse.StatusCode -eq 200) {
    $data = $loginResponse.Content | ConvertFrom-Json
    $token = $data.access_token
    Write-Host "Login successful! Token: $($token.Substring(0, 20))..."
    
    # Test protected endpoint with token
    $headers = @{
        "Authorization" = "Bearer $token"
        "Content-Type" = "application/json"
    }
    
    $statusResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/network/status" -Headers $headers -Method GET
    
    if ($statusResponse.StatusCode -eq 200) {
        $statusData = $statusResponse.Content | ConvertFrom-Json
        Write-Host "✅ Network Status API working!"
        Write-Host "CPU: $($statusData.data.cpu.percent)%"
        Write-Host "Memory: $($statusData.data.memory.percent)%"
    } else {
        Write-Host "❌ Network Status failed: $($statusResponse.StatusCode)"
    }
    
    # Test blocked IPs endpoint
    $blockedIPsResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/network/blocked-ips" -Headers $headers -Method GET
    
    if ($blockedIPsResponse.StatusCode -eq 200) {
        $blockedData = $blockedIPsResponse.Content | ConvertFrom-Json
        Write-Host "✅ Blocked IPs API working!"
        Write-Host "Count: $($blockedData.data.count)"
    } else {
        Write-Host "❌ Blocked IPs failed: $($blockedIPsResponse.StatusCode)"
    }
    
    # Test system status endpoint (using network/status)
    $systemStatusResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/network/status" -Headers $headers -Method GET
    
    if ($systemStatusResponse.StatusCode -eq 200) {
        $systemData = $systemStatusResponse.Content | ConvertFrom-Json
        Write-Host "✅ System Status API working!"
        Write-Host "Status: $($systemData.data.status)"
    } else {
        Write-Host "❌ System Status failed: $($systemStatusResponse.StatusCode)"
    }
    
} else {
    Write-Host "❌ Login failed: $($loginResponse.StatusCode)"
}
