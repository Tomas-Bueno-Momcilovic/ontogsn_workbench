function Get-BranchLevelPolicyConfigs {
    param(
        [Parameter(Mandatory)] $BaseUrl,
        [Parameter(Mandatory)] $ApiVersion,
        [Parameter(Mandatory)] $Headers
    )
    $all = List-ProjectPolicyConfigurations -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers
    # Keep only those with scope entries containing refName (i.e., branch-level)
    $branchLevel = $all | Where-Object {
        $_.settings -and
        ($_.settings.PSObject.Properties.Name -contains 'scope') -and
        ($_.settings.scope | Where-Object { $_.refName })
    }

    # Return full configs (not just stubs) so we have complete settings
    foreach ($p in $branchLevel) {
        Get-PolicyConfiguration -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers -ConfigurationId $p.id
    }
}

function Get-RepoLookup {
    param(
        [Parameter(Mandatory)] $BaseUrl,
        [Parameter(Mandatory)] $ApiVersion,
        [Parameter(Mandatory)] $Headers
    )
    $repos = List-Repositories -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers
    $repoById = @{}
    foreach ($r in $repos) { $repoById[$r.id] = $r.name }
    return $repoById
}

function Expand-PolicyScopesToRows {
    <#
      Expands a full policy config into one row per (repo x branch) scope,
      returning the standard/common columns used as join keys.
    #>
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById
    )
    $cfg = $PolicyConfig
    $scopes = $cfg.settings.scope | Where-Object { $_.repositoryId -and $_.refName }
    foreach ($s in $scopes) {
        $branchShort = ($s.refName -replace '^refs/heads/','')
        [pscustomobject]@{
            PolicyId     = $cfg.id
            PolicyTypeId = $cfg.type.id
            PolicyName   = $cfg.type.displayName
            IsEnabled    = [bool]$cfg.isEnabled
            IsBlocking   = [bool]$cfg.isBlocking
            Revision     = $cfg.revision
            RepoId       = $s.repositoryId
            RepoName     = $RepoById[$s.repositoryId]
            BranchRef    = $s.refName
            MatchKind    = $s.matchKind
            Branch       = $branchShort
        }
    }
}

# Optional: resolve Graph descriptor -> display name for users/groups
function Resolve-GraphDescriptor {
    param(
        [Parameter(Mandatory)] [string]$Organization,
        [Parameter(Mandatory)] [string]$ApiVersion,
        [Parameter(Mandatory)] $Headers,
        [Parameter(Mandatory)] [string]$Descriptor
    )
    # Try user, then group
    try {
        $u = Invoke-DevOpsGet -Url "https://vssps.dev.azure.com/$Organization/_apis/graph/users/$Descriptor" + "?api-version=$ApiVersion" -Headers $Headers
        if ($u) { return $u.displayName }
    } catch {}
    try {
        $g = Invoke-DevOpsGet -Url "https://vssps.dev.azure.com/$Organization/_apis/graph/groups/$Descriptor" + "?api-version=$ApiVersion" -Headers $Headers
        if ($g) { return $g.displayName }
    } catch {}
    return $Descriptor
}

# Build definition name resolver (for Build Validation policies)
function Get-BuildDefinitionName {
    param(
        [Parameter(Mandatory)] $BaseUrl,
        [Parameter(Mandatory)] $ApiVersion,
        [Parameter(Mandatory)] $Headers,
        [Parameter(Mandatory)] [int]$DefinitionId
    )
    # Build Definitions live under _apis/build/definitions/{id}
    $buildBase = $BaseUrl -replace '/_apis$','/_apis/build'
    $url = "$buildBase/definitions/$DefinitionId" + "?api-version=$ApiVersion"
    $r = Invoke-DevOpsGet -Url $url -Headers $Headers
    return $r.name
}

#endregion Common helpers ------------------------------------------------------

#region Type detection ---------------------------------------------------------

$PolicyTypeMap = @{
  'fa4e907d-c16b-4a4c-9dfa-4906e5d171dd' = 'MinimumReviewers'
  'fd2167ab-b0be-447a-8ec8-39368250530e' = 'RequiredReviewers'
  '0609b952-1397-4640-95ec-e00a01b2c241' = 'BuildValidation'
  'c6a1889d-b943-4856-b76f-9e46bb6b0df2' = 'CommentResolution'
  'cbdc66da-9728-4af8-aada-9a5a32e4a226' = 'StatusCheck'
  '40e92b44-2fe1-4dd6-b3d8-74a9c21d0c6e' = 'WorkItemLinking'
  'fa4e907d-c16b-4a4c-9dfa-4916e5d171ab' = 'RequireMergeStrategy'
}


function Get-PolicyTypeKind {
    <#
      Heuristic classifier based on settings keys.
      Returns one of:
        MinimumReviewers | RequiredReviewers | BuildValidation | StatusCheck | CommentResolution | WorkItemLinking | Other
    #>
    param([Parameter(Mandatory)] $PolicyConfig)

    $s = $PolicyConfig.settings
    $name = [string]$PolicyConfig.type.displayName
    $tid  = [string]$PolicyConfig.type.id

    if ($PolicyTypeMap.ContainsKey($tid)) { return $PolicyTypeMap[$tid] }

    if ($null -ne $s.minimumApproverCount   -or $name -match '(?i)minimum.*reviewer') { return 'MinimumReviewers' }
    if ($null -ne $s.requiredReviewerIds -or $name -match '(?i)required.*reviewer') { return 'RequiredReviewers' }
    if ($null -ne $s.buildDefinitionId)         { return 'BuildValidation' }
    if ($null -ne $s.requireDiscussionResolution -or $null -ne $s.requireCommentsToBeResolved -or $name -match '(?i)comment.*(requirement|resolution|resolve)'){ return 'CommentResolution' }

    # Status checks often expose one of these:
    if ($null -ne $s.statusName -or $null -ne $s.contextName -or $null -ne $s.contextType) {
        return 'StatusCheck'
    }

    # Linked work items detection (name varies; fall back to displayName substring)
    if ($PolicyConfig.type.displayName -match 'work item') { return 'WorkItemLinking' }

    if ($tid -eq 'fa4e907d-c16b-4a4c-9dfa-4916e5d171ab' -or $PolicyConfig.type.displayName -match '(?i)require.*merge.*strategy') {
    return 'RequireMergeStrategy'
    }

    return 'Other'
}



#endregion Type detection ------------------------------------------------------

#region Extractors per policy type --------------------------------------------

function Extract-MinimumReviewersRows {
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById
    )
    $kind = Get-PolicyTypeKind -PolicyConfig $PolicyConfig
    if ($kind -ne 'MinimumReviewers') { return @() }

    $baseRows = Expand-PolicyScopesToRows -PolicyConfig $PolicyConfig -RepoById $RepoById
    foreach ($row in $baseRows) {
        $s = $PolicyConfig.settings
        # Add type-specific fields
        $row | Add-Member -NotePropertyName MinimumApproverCount        -NotePropertyValue $s.minimumApproverCount
        $row | Add-Member -NotePropertyName CreatorVoteCounts           -NotePropertyValue $s.creatorVoteCounts
        $row | Add-Member -NotePropertyName AllowDownvotes              -NotePropertyValue $s.allowDownvotes
        $row | Add-Member -NotePropertyName RequireVoteOnLastIteration  -NotePropertyValue $s.requireVoteOnLastIteration
        $row | Add-Member -NotePropertyName ResetOnSourcePush           -NotePropertyValue $s.resetOnSourcePush
        $row | Add-Member -NotePropertyName ResetRejectionsOnSourcePush -NotePropertyValue $s.resetRejectionsOnSourcePush
        $row | Add-Member -NotePropertyName BlockLastPusherVote         -NotePropertyValue $s.blockLastPusherVote
        $row
    }
}

function Extract-RequiredReviewersRows {
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById,
        [string]$Organization,
        [string]$ApiVersion,
        $Headers,
        [switch]$ResolveNames
    )
    $kind = Get-PolicyTypeKind -PolicyConfig $PolicyConfig
    if ($kind -ne 'RequiredReviewers') { return @() }

    $baseRows = Expand-PolicyScopesToRows -PolicyConfig $PolicyConfig -RepoById $RepoById
    $ids = @($PolicyConfig.settings.requiredReviewerIds)
    $idsJoined = ($ids -join ';')

    $namesJoined = $null
    if ($ResolveNames -and $ids -and $Organization -and $ApiVersion -and $Headers) {
        $names = foreach ($id in $ids) {
            Resolve-GraphDescriptor -Organization $Organization -ApiVersion $ApiVersion -Headers $Headers -Descriptor $id
        }
        $namesJoined = ($names -join ';')
    }

    foreach ($row in $baseRows) {
        $row | Add-Member -NotePropertyName RequiredReviewerIds   -NotePropertyValue $idsJoined
        if ($ResolveNames) {
            $row | Add-Member -NotePropertyName RequiredReviewerNames -NotePropertyValue $namesJoined
        }
        $row
    }
}

function Extract-BuildValidationRows {
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById,
        [Parameter(Mandatory)] $BaseUrl,
        [Parameter(Mandatory)] $ApiVersion,
        [Parameter(Mandatory)] $Headers,
        [switch]$ResolveDefinitionName
    )
    $kind = Get-PolicyTypeKind -PolicyConfig $PolicyConfig
    if ($kind -ne 'BuildValidation') { return @() }

    $baseRows = Expand-PolicyScopesToRows -PolicyConfig $PolicyConfig -RepoById $RepoById
    $s = $PolicyConfig.settings
    $defName = $null
    if ($ResolveDefinitionName -and $s.buildDefinitionId) {
        $defName = Get-BuildDefinitionName -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers -DefinitionId $s.buildDefinitionId
    }

    $filters = $null
    if ($s.pathFilters) {
        # Join path filters into a single string; keep +/- as-is
        $filters = ($s.pathFilters -join ';')
    }

    foreach ($row in $baseRows) {
        $row | Add-Member -NotePropertyName DisplayName              -NotePropertyValue $s.displayName
        $row | Add-Member -NotePropertyName BuildDefinitionId        -NotePropertyValue $s.buildDefinitionId
        if ($ResolveDefinitionName) {
            $row | Add-Member -NotePropertyName BuildDefinitionName  -NotePropertyValue $defName
        }
        $row | Add-Member -NotePropertyName QueueOnSourceUpdateOnly  -NotePropertyValue $s.queueOnSourceUpdateOnly
        $row | Add-Member -NotePropertyName ManualQueueOnly          -NotePropertyValue $s.manualQueueOnly
        $row | Add-Member -NotePropertyName ValidDuration            -NotePropertyValue $s.validDuration
        $row | Add-Member -NotePropertyName PathFilters              -NotePropertyValue $filters
        $row
    }
}

function Extract-StatusCheckRows {
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById
    )
    $kind = Get-PolicyTypeKind -PolicyConfig $PolicyConfig
    if ($kind -ne 'StatusCheck') { return @() }

    $baseRows = Expand-PolicyScopesToRows -PolicyConfig $PolicyConfig -RepoById $RepoById
    $s = $PolicyConfig.settings
    foreach ($row in $baseRows) {
        $row | Add-Member -NotePropertyName StatusName                -NotePropertyValue ($s.statusName -or $s.contextName)
        $row | Add-Member -NotePropertyName ContextType               -NotePropertyValue $s.contextType
        $row | Add-Member -NotePropertyName Timeout                   -NotePropertyValue $s.timeout
        $row | Add-Member -NotePropertyName InvalidateOnSourceUpdate  -NotePropertyValue $s.invalidateOnSourceUpdate
        $row
        }
}

function Extract-CommentResolutionRows {
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById
    )
    $kind = Get-PolicyTypeKind -PolicyConfig $PolicyConfig
    if ($kind -ne 'CommentResolution') { return @() }

    $baseRows = Expand-PolicyScopesToRows -PolicyConfig $PolicyConfig -RepoById $RepoById
    $s = $PolicyConfig.settings
    foreach ($row in $baseRows) {
        $row | Add-Member -NotePropertyName RequireDiscussionResolution -NotePropertyValue $s.requireDiscussionResolution
        $row
    }
}

function Extract-WorkItemLinkingRows {
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById
    )
    $kind = Get-PolicyTypeKind -PolicyConfig $PolicyConfig
    if ($kind -ne 'WorkItemLinking') { return @() }

    $baseRows = Expand-PolicyScopesToRows -PolicyConfig $PolicyConfig -RepoById $RepoById
    $s = $PolicyConfig.settings
    # The exact schema can vary; capture the most common flags if present.
    $val1 = $null; if ($null -ne $s.blocking)        { $val1 = $s.blocking }
    $val2 = $null; if ($null -ne $s.workItemLinking) { $val2 = $s.workItemLinking }

    foreach ($row in $baseRows) {
        if ($null -ne $val1) { $row | Add-Member -NotePropertyName Blocking           -NotePropertyValue $val1 }
        if ($null -ne $val2) { $row | Add-Member -NotePropertyName WorkItemLinking    -NotePropertyValue $val2 }
        $row
    }
}

function Infer-MergeStrategy {
    param([Parameter(Mandatory)] $Settings)

    if (-not $Settings) { return $null }

    # Common key patterns we’ve observed across tenants:
    $map = @(
        @{ Key='requireSquash';           Name='Squash' }
        @{ Key='useSquashMerge';          Name='Squash' }

        @{ Key='requireRebase';           Name='Rebase (FF)' }
        @{ Key='useRebase';               Name='Rebase (FF)' }

        @{ Key='requireRebaseMerge';      Name='Rebase and merge' }
        @{ Key='useRebaseMerge';          Name='Rebase and merge' }

        @{ Key='requireNoFastForward';    Name='No fast-forward' }
        @{ Key='useNoFastForward';        Name='No fast-forward' }
        @{ Key='useNoFF';                 Name='No fast-forward' }
    )

    foreach ($m in $map) {
        $k = $m.Key
        if ($Settings.PSObject.Properties.Name -contains $k) {
            $v = $Settings.$k
            if ($v -is [bool] -and $v) { return $m.Name }
            # Some tenants encode as strings "true"/"false"
            if ($v -is [string] -and $v.ToLower() -eq 'true') { return $m.Name }
        }
    }

    # Fallback: if exactly one boolean-like key is true, use that name
    $trueKeys = @()
    foreach ($p in $Settings.PSObject.Properties) {
        $val = $p.Value
        if ($val -is [bool] -and $val) { $trueKeys += $p.Name; continue }
        if ($val -is [string] -and $val.ToLower() -eq 'true') { $trueKeys += $p.Name; continue }
    }
    if ($trueKeys.Count -eq 1) { return $trueKeys[0] }

    return $null
}

function Extract-RequireMergeStrategyRows {
    param(
        [Parameter(Mandatory)] $PolicyConfig,
        [Parameter(Mandatory)] $RepoById
    )

    $kind = Get-PolicyTypeKind -PolicyConfig $PolicyConfig
    if ($kind -ne 'RequireMergeStrategy') { return @() }

    $baseRows = Expand-PolicyScopesToRows -PolicyConfig $PolicyConfig -RepoById $RepoById
    $s = $PolicyConfig.settings
    $strategy = Infer-MergeStrategy -Settings $s

    # Compact JSON for settings (one column; safe for CSV; helpful for audits)
    $settingsJson = ($s | ConvertTo-Json -Depth 10)
    if ($settingsJson) { $settingsJson = $settingsJson -replace '\s+', ' ' }

    foreach ($row in $baseRows) {
        $row | Add-Member -NotePropertyName EnforcedStrategy -NotePropertyValue $strategy
        $row | Add-Member -NotePropertyName SettingsJson     -NotePropertyValue $settingsJson
        $row
    }
}

#endregion Extractors per policy type -----------------------------------------

