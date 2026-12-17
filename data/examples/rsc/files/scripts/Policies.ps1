function List-Repositories {
    param($BaseUrl, $ApiVersion, $Headers)
    $url = "$BaseUrl/git/repositories" + "?api-version=$ApiVersion"
    (Invoke-DevOpsGet -Url $url -Headers $Headers).value
}

function List-ProjectPolicyConfigurations {
    param($BaseUrl, $ApiVersion, $Headers)
    $url = "$BaseUrl/policy/configurations" + "?api-version=$ApiVersion"
    (Invoke-DevOpsGet -Url $url -Headers $Headers).value
}

function Get-PolicyConfiguration {
    param($BaseUrl, $ApiVersion, $Headers, [string]$ConfigurationId)
    if ([string]::IsNullOrWhiteSpace($ConfigurationId)) { return $null }
    $url = "$BaseUrl/policy/configurations/$ConfigurationId" + "?api-version=$ApiVersion"
    Invoke-DevOpsGet -Url $url -Headers $Headers
}

function Get-PolicyScopeKind {
    param([object]$Policy)
    if (-not $Policy.settings) { return 'Project' }
    if (-not ($Policy.settings.PSObject.Properties.Name -contains 'scope')) { return 'Project' }
    $sc = $Policy.settings.scope
    if (-not $sc -or ($sc -is [Array] -and $sc.Count -eq 0)) { return 'Project' }
    $hasRepo = ($sc | Where-Object { $_.repositoryId }) -ne $null
    $hasRef  = ($sc | Where-Object { $_.refName })      -ne $null
    if ($hasRef)  { return 'Branch' }
    if ($hasRepo) { return 'Repo' }
    'Project'
}
