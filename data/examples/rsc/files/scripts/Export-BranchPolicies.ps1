. "$PSScriptRoot\Config.ps1"
. "$PSScriptRoot\Rest.ps1"
. "$PSScriptRoot\Policies.ps1"

$OutputCsv = Join-Path $PSScriptRoot "Exports\branch_policy_report.csv"

# repoId -> repoName lookup
$repos = List-Repositories -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers
$repoById = @{}; foreach ($r in $repos) { $repoById[$r.id] = $r.name }

# branch-level only
$all = List-ProjectPolicyConfigurations -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers
$branchLevel = $all | Where-Object { (Get-PolicyScopeKind $_) -eq 'Branch' }

$rows = New-Object System.Collections.Generic.List[object]

foreach ($p in $branchLevel) {
    $cfg    = Get-PolicyConfiguration -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers -ConfigurationId $p.id
    $scopes = $cfg.settings.scope | Where-Object { $_.repositoryId -and $_.refName }
    foreach ($s in $scopes) {
        $branchShort = ($s.refName -replace '^refs/heads/','')
        $rows.Add([pscustomobject]@{
            PolicyId     = $cfg.id
            PolicyTypeId = $cfg.type.id
            PolicyName   = $cfg.type.displayName
            IsEnabled    = [bool]$cfg.isEnabled
            IsBlocking   = [bool]$cfg.isBlocking
            Revision     = $cfg.revision
            RepoId       = $s.repositoryId
            RepoName     = $repoById[$s.repositoryId]
            BranchRef    = $s.refName
            MatchKind    = $s.matchKind
            Branch       = $branchShort
        })
    }
}

$rows | Sort-Object RepoName, Branch, PolicyName | Export-Csv -Path $OutputCsv -NoTypeInformation -Encoding UTF8
Write-Host "CSV written to $OutputCsv (rows: $($rows.Count))"
