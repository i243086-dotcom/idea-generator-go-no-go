# Read-only, sanitized Phase 0 audit; run from repository root.
$ErrorActionPreference = 'Continue'
function Invoke-AuditCommand([string] $Label, [scriptblock] $Action) {
    Write-Output "> $Label"
    try {
        $global:LASTEXITCODE = 0
        $result = (& $Action 2>&1 | Out-String).Replace([string][char]0, '')
        # Drop token lines completely, including masked credential displays.
        $result = ($result -split "`n" | Where-Object { $_ -notmatch '^\s*-?\s*Token:' }) -join "`n"
        Write-Output $result.TrimEnd()
        Write-Output "Native exit code (where applicable): $LASTEXITCODE"
    } catch { Write-Output $_.Exception.Message }
}
Write-Output 'P0-M1 sanitized audit, 2026-12-04 Asia/Karachi; no full environment dump or kubeconfig.'
Invoke-AuditCommand 'Get-Location' { (Get-Location).Path }
Invoke-AuditCommand 'git status --short --branch' { git status --short --branch }
Invoke-AuditCommand 'git remote -v' { git remote -v }
Invoke-AuditCommand 'git log -5 --oneline' { git log -5 --oneline }
Invoke-AuditCommand 'git ls-tree -r --name-only origin/main' { git ls-tree -r --name-only origin/main }
Invoke-AuditCommand 'git identity configured (values withheld)' { foreach ($key in @('user.name','user.email')) { $value = git config $key; Write-Output "$key configured: $([bool]$value)" } }
Invoke-AuditCommand 'git --version' { git --version }
Invoke-AuditCommand 'gh --version' { gh --version }
Invoke-AuditCommand 'gh auth status (token line removed)' { gh auth status }
Invoke-AuditCommand 'gh repo view --json nameWithOwner,visibility,viewerPermission,defaultBranchRef' { gh repo view i243086-dotcom/idea-generator-go-no-go --json nameWithOwner,visibility,viewerPermission,defaultBranchRef }
Invoke-AuditCommand 'gh api collaborators (login and permissions only)' { gh api repos/i243086-dotcom/idea-generator-go-no-go/collaborators --jq '.[] | {login,permissions}' }
Invoke-AuditCommand 'gh api main protection (policy only)' { gh api repos/i243086-dotcom/idea-generator-go-no-go/branches/main/protection --jq '{required_status_checks,required_pull_request_reviews,enforce_admins}' }
Invoke-AuditCommand 'python --version' { python --version }
Invoke-AuditCommand 'py -0p (paths redacted if installed)' { (py -0p 2>&1 | Out-String) -replace '[A-Z]:\\[^\r\n]+','<local interpreter path>' }
Invoke-AuditCommand 'node --version' { node --version }
Invoke-AuditCommand 'npm --version' { npm --version }
Invoke-AuditCommand 'docker --version' { docker --version }
Invoke-AuditCommand 'docker compose version' { docker compose version }
Invoke-AuditCommand 'docker info --format server version' { docker info --format '{{.ServerVersion}}' }
Invoke-AuditCommand 'wsl --status' { wsl --status }
Invoke-AuditCommand 'wsl --list --verbose' { wsl --list --verbose }
Invoke-AuditCommand 'kubectl version --client' { kubectl version --client }
Invoke-AuditCommand 'kubectl config current-context' { kubectl config current-context }
Invoke-AuditCommand 'kind version' { kind version }
Invoke-AuditCommand 'RAM and OS (no hostname)' { Get-CimInstance Win32_OperatingSystem | Select-Object Caption,TotalVisibleMemorySize,FreePhysicalMemory | ConvertTo-Json -Compress }
Invoke-AuditCommand 'CPU only' { Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors | ConvertTo-Json -Compress }
Invoke-AuditCommand 'D drive capacity only' { Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'" | Select-Object DeviceID,Size,FreeSpace | ConvertTo-Json -Compress }
Invoke-AuditCommand 'GPU name and reported adapter RAM' { Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress }
Invoke-AuditCommand 'nvidia-smi GPU name and memory only' { nvidia-smi --query-gpu=name,memory.total --format=csv,noheader }
