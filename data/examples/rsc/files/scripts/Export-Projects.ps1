
. "$PSScriptRoot\Config.ps1"
. "$PSScriptRoot\Rest.ps1"

# ---- Settings ---------------------------------------------------------------
$OutputCsv = Join-Path $PSScriptRoot "Exports\ado_projects.csv"
$ApiVer    = $ApiVersion  # alias for brevity

# ---- Helpers ----------------------------------------------------------------

function Get-AllProjects {
    <#
      Returns ALL projects (paged via continuationToken).
      Uses Invoke-WebRequest to access response headers.
    #>
    param(
        [Parameter(Mandatory)] [string]$ServerUrl,
        [Parameter(Mandatory)] [string]$Organization,
        [Parameter(Mandatory)] [string]$ApiVersion,
        [Parameter(Mandatory)] $Headers
    )
    $projects = @()
    $cont = $null
    do {
        $url = "$ServerUrl/$Organization/_apis/projects" + "?api-version=$ApiVersion&`$top=100"
        if ($cont) { $url = "$url&continuationToken=$cont" }

        $resp = Invoke-WebRequest -Uri $url -Headers $Headers -Method Get -ContentType 'application/json'
        $obj = $resp.Content | ConvertFrom-Json
        if ($obj -and $obj.value) { $projects += $obj.value }

        # continuationToken is in headers (can be multiple); take first if present
        $cont = $null
        foreach ($h in @('x-ms-continuationtoken','x-ms-continuationToken','ContinuationToken')) {
            if ($resp.Headers[$h]) { $cont = $resp.Headers[$h][0]; break }
        }
    } while ($cont)

    return $projects
}

function Get-ProjectDetail {
    <#
      Fetches project with capabilities and history.
      Returns fields including:
        - capabilities.versioncontrol.sourceControlType
        - capabilities.processTemplate.templateName / templateTypeId
        - defaultTeam (id, name)
        - lastUpdateTime (when includeHistory=true)
    #>
    param(
        [Parameter(Mandatory)] [string]$ServerUrl,
        [Parameter(Mandatory)] [string]$Organization,
        [Parameter(Mandatory)] [string]$ProjectId,
        [Parameter(Mandatory)] [string]$ApiVersion,
        [Parameter(Mandatory)] $Headers
    )
    $url = "$ServerUrl/$Organization/_apis/projects/$ProjectId" + "?includeCapabilities=true&includeHistory=true&api-version=$ApiVersion"
    return Invoke-DevOpsGet -Url $url -Headers $Headers
}

function Get-ProjectProperties {
    <#
      Returns custom project properties as an array of name/value pairs.
      Some orgs don’t use this -> return empty.
    #>
    param(
        [Parameter(Mandatory)] [string]$ServerUrl,
        [Parameter(Mandatory)] [string]$Organization,
        [Parameter(Mandatory)] [string]$ProjectId,
        [Parameter(Mandatory)] [string]$ApiVersion,
        [Parameter(Mandatory)] $Headers
    )
    $url = "$ServerUrl/$Organization/_apis/projects/$ProjectId/properties" + "?api-version=$ApiVersion"
    $r = Invoke-DevOpsGet -Url $url -Headers $Headers
    if ($r -and $r.value) { return $r.value }
    return @()
}

function Compact-Json {
    param([Parameter(Mandatory)] $Object, [int]$Depth = 12)
    if ($null -eq $Object) { return $null }
    $j = $Object | ConvertTo-Json -Depth $Depth
    if ($j) { return ($j -replace '\s+', ' ') }
    return $null
}

# ---- Main -------------------------------------------------------------------

Write-Host "Fetching projects..."
$projects = Get-AllProjects -ServerUrl $ServerUrl -Organization $Organization -ApiVersion $ApiVer -Headers $Headers
Write-Host ("Found {0} projects." -f $projects.Count)

$rows = New-Object System.Collections.Generic.List[object]

foreach ($p in $projects) {
    # $p has: id, name, url, state, revision, visibility (and sometimes lastUpdateTime)
    $detail = Get-ProjectDetail -ServerUrl $ServerUrl -Organization $Organization -ProjectId $p.id -ApiVersion $ApiVer -Headers $Headers

    # Pull safe fields (guard in case some are missing)
    $cap    = $detail.capabilities
    $vc     = $null; if ($cap -and $cap.versioncontrol) { $vc = $cap.versioncontrol }
    $proc   = $null; if ($cap -and $cap.processTemplate) { $proc = $cap.processTemplate }
    $defT   = $detail.defaultTeam

    $props  = Get-ProjectProperties -ServerUrl $ServerUrl -Organization $Organization -ProjectId $p.id -ApiVersion $ApiVer -Headers $Headers
    # Flatten properties into a name->value map for readability in JSON
    $propMap = @{}
    foreach ($pr in $props) {
        # each $pr typically has "name" and "value"
        $n = $pr.name
        $v = $pr.value
        if ($n) { $propMap[$n] = $v }
    }

    # Row assembly
    $rows.Add([pscustomobject]@{
        ProjectId           = $p.id
        ProjectName         = $p.name
        ProjectUrl          = $p.url
        State               = $p.state
        Visibility          = $p.visibility
        Revision            = $p.revision
        Description         = $detail.description
        LastUpdateTime      = $detail.lastUpdateTime

        # Default team (if present)
        DefaultTeamId       = if ($defT) { $defT.id } else { $null }
        DefaultTeamName     = if ($defT) { $defT.name } else { $null }
        DefaultTeamUrl      = if ($defT) { $defT.url } else { $null }

        # Capabilities
        SourceControlType   = if ($vc)   { $vc.sourceControlType } else { $null }
        ProcessTemplateId   = if ($proc) { $proc.templateTypeId } else { $null }
        ProcessTemplateName = if ($proc) { $proc.templateName } else { $null }

        # Keep full capabilities as compact JSON for completeness
        CapabilitiesJson    = (Compact-Json -Object $cap)

        # Custom properties bag as compact JSON
        PropertiesJson      = (Compact-Json -Object $propMap)
    })
}

# Export
$rows |
  Sort-Object ProjectName |
  Export-Csv -Path $OutputCsv -NoTypeInformation -Encoding UTF8

Write-Host "CSV written to $OutputCsv (rows: $($rows.Count))"

# Optional: quick preview to screen (comment out if not needed)
$rows | Select-Object ProjectName, State, Visibility, SourceControlType, ProcessTemplateName, DefaultTeamName | Format-Table -AutoSize
