. "$PSScriptRoot\Config.ps1"
. "$PSScriptRoot\Rest.ps1"
. "$PSScriptRoot\Policies.ps1"
. "$PSScriptRoot\PolicyExtractors.ps1"

$OutputCsv = Join-Path $PSScriptRoot "Exports\pol_build_validation.csv"

$repoById = Get-RepoLookup -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers
$configs  = Get-BranchLevelPolicyConfigs -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers

$rows = foreach ($cfg in $configs) {
    Extract-BuildValidationRows -PolicyConfig $cfg -RepoById $repoById `
        -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers -ResolveDefinitionName
}

$rows | Sort-Object RepoName, Branch, PolicyName | Export-Csv -Path $OutputCsv -NoTypeInformation -Encoding UTF8
Write-Host "CSV written to $OutputCsv (rows: $($rows.Count))"
