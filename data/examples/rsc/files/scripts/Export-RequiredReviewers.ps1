. "$PSScriptRoot\Config.ps1"
. "$PSScriptRoot\Rest.ps1"
. "$PSScriptRoot\Policies.ps1"
. "$PSScriptRoot\PolicyExtractors.ps1"

$OutputCsv = Join-Path $PSScriptRoot "Exports\pol_required_reviewers.csv"

$repoById = Get-RepoLookup -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers
$configs  = Get-BranchLevelPolicyConfigs -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers

$rows = foreach ($cfg in $configs) {
    Extract-RequiredReviewersRows -PolicyConfig $cfg -RepoById $repoById #`
        #-Organization $Organization -ApiVersion $ApiVersion -Headers $Headers -ResolveNames
}

$rows | Sort-Object RepoName, Branch, PolicyName | Export-Csv -Path $OutputCsv -NoTypeInformation -Encoding UTF8
Write-Host "CSV written to $OutputCsv (rows: $($rows.Count))"
