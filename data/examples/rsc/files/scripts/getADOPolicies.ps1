# === KONFIGURATION ===
$organization = "N Financials"
$project = "Main"
#$targetBranches = @("main", "master")
$pat = "xyz"
$projects = @("Main","Archive")
$apiVersion = "5.1"
$baseUrl = "https://nf.azure.internal/$organization/$project/_apis"
#$outputCsvFile = ".\branch_policy_report.csv"

 
# Prepare Basic Auth header
$basicAuth = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$pat"))
$headers   = @{ Authorization = "Basic $basicAuth"; Accept = 'application/json' }

function Invoke-DevOpsGet {
    param(
        [string]$Url,
        [hashtable]$Params = $null
    )
    try {
        if ($Params) {
            return Invoke-RestMethod -Uri $Url -Headers $headers -Method Get -ContentType 'application/json' -Query $Params
        } else {
            return Invoke-RestMethod -Uri $Url -Headers $headers -Method Get -ContentType 'application/json'
        }
    } catch {
        Write-Warning "Error calling $Url`: $($_.Exception.Response.Content)"
        return $null
    }
}

function List-PolicyTypes {
    $url = "$baseUrl/policy/types" + "?api-version=$apiVersion"
    $resp = Invoke-DevOpsGet -Url $url
    return $resp.value
}

function Get-PolicyConfiguration {
    param(
        [string]$ConfigurationId
    )
    if ([string]::IsNullOrWhiteSpace($ConfigurationId)) { return $null }
    $url = "$baseUrl/policy/configurations/$ConfigurationId" + "?api-version=$apiVersion"
    return Invoke-DevOpsGet -Url $url
}

function Parse-Settings {
    param([object]$Settings)
    if (-not $Settings) { return " • <no settings>" }
    $properties = $Settings.PSObject.Properties.Name
    $out = foreach ($key in $properties) {
        " • $key`: $(ConvertTo-Json $Settings.$key -Depth 5)"
    }
    return $out -join "`n"
}

function Show-PolicyDetails {
    param(
        [object]$Policy
    )
    $id   = $Policy.id
    $full = Get-PolicyConfiguration -ConfigurationId $id
    if (-not $full) {
        Write-Host "Skipping policy $id — unable to fetch configuration."
        return
    }
    $settings = $full.settings

    Write-Host "`nPolicy $id — $($Policy.type.displayName)"
    Write-Host "Scope:`n$(ConvertTo-Json $Policy.scope -Depth 3)"
    Write-Host "All settings:`n$(Parse-Settings -Settings $settings)"

    if ($Policy.type.id -eq 'fa4e907d-c16b-4a4c-9dfa-4906e5d171dd') {
        Write-Host "`n→ Interpreted:"
        Write-Host "   – Minimum reviewers required: $($settings.minimumApproverCount)"
        Write-Host "   – Creator vote counts?     : $($settings.creatorVoteCounts)"
        Write-Host "   – Reset votes on push?    : $($settings.resetOnSourcePush)"
    }
}

function List-Repositories {
    $url = "$baseUrl/git/repositories" + "?api-version=$apiVersion"
    $resp = Invoke-DevOpsGet -Url $url
    return $resp.value
}

function List-Branches {
    param([string]$RepoId)
    if ([string]::IsNullOrWhiteSpace($RepoId)) { return @() }
    $url    = "$baseUrl/git/repositories/$RepoId/refs?filter=heads/&api-version=$apiVersion"
    $resp   = Invoke-DevOpsGet -Url $url
    return $resp.value | ForEach-Object { $_.name }
}

function Get-RepositoryDetails {
    param([string]$RepoId)
    if ([string]::IsNullOrWhiteSpace($RepoId)) { return $null }
    $url = "$baseUrl/git/repositories/$RepoId" + "?api-version=$apiVersion"
    return Invoke-DevOpsGet -Url $url
}

function List-ProjectPolicyConfigurations {
    $url = "$baseUrl/policy/configurations" + "?api-version=$apiVersion"
    $resp = Invoke-DevOpsGet -Url $url
    return $resp.value
}

# Updated: Use the policy endpoint, not git/policy, for repo/branch scoped policies
function Get-RepoBranchPolicies {
    param(
        [string]$RepoId,
        [string]$Branch = $null
    )
    $url    = "$baseUrl/policy/configurations" + "?api-version=$apiVersion"
    $params = @{ repositoryId = $RepoId }
    if ([string]::IsNullOrWhiteSpace($RepoId)) { return @() }
    if (-not [string]::IsNullOrWhiteSpace($Branch)) { $params.refName = $Branch }
    $resp = Invoke-DevOpsGet -Url $url -Params $params
    return $resp.value
}

function List-GraphGroups {
    $url = "https://nf.azure.internal/$organization/_apis/graph/groups" + "?api-version=$apiVersion"
    $resp = Invoke-DevOpsGet -Url $url
    return $resp.value
}

function List-GraphUsers {
    $url = "https://nf.azure.internal/$organization/_apis/graph/users" + "?api-version=$apiVersion"
    $resp = Invoke-DevOpsGet -Url $url
    return $resp.value
}

# === MAIN SCRIPT ===
Write-Host "Listing repositories..."
$repos = List-Repositories
foreach ($r in $repos) {
    Write-Host " • $($r.name) (ID=$($r.id))"
}

Write-Host "`nListing policy types..."
$types = List-PolicyTypes
foreach ($t in $types) {
    Write-Host " • $($t.displayName) (ID=$($t.id))"
}

Write-Host "`nListing project-wide policies..."
$policies = List-ProjectPolicyConfigurations
Write-Host "Found $($policies.Count) policies."
foreach ($p in $policies) { Show-PolicyDetails -Policy $p }

if ($repos.Count -gt 0) {
    $repo = $repos[0]
    # Fallback to main if defaultBranch is null or empty
    $branch = $repo.defaultBranch
    if ([string]::IsNullOrWhiteSpace($branch)) { $branch = 'refs/heads/master' }
    Write-Host "`nListing policies for repo '$($repo.name)' on branch '$branch'..."    
    $scoped = Get-RepoBranchPolicies -RepoId $repo.id -Branch $branch
    foreach ($pol in $scoped) { Show-PolicyDetails -Policy $pol }
}

Write-Host "`nListing branches..."
foreach ($repo in $repos) {
    Write-Host "`nRepository: $($repo.name) (ID: $($repo.id))"
    $branches = List-Branches -RepoId $repo.id
    foreach ($branch in $branches) {
        Write-Host "  Branch: $branch"
        $policies = Get-RepoBranchPolicies -RepoId $repo.id -Branch $branch
        if ($policies) { $policies | ForEach-Object { Show-PolicyDetails -Policy $_ } }
        else { Write-Host "    No policies found." }
        }
    }

Write-Host "`nListing graph groups..."
$groups = List-GraphGroups
foreach ($g in $groups) { Write-Host " • $($g.displayName) (descriptor=$($g.descriptor))" }

Write-Host "`nListing graph users..."
$users = List-GraphUsers
foreach ($u in $users) { Write-Host " • $($u.principalName) (descriptor=$($u.descriptor))" }
