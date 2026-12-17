# Export-PullRequests.ps1
# Exports pull requests (active/completed/abandoned) with reviewers, votes, branches, etc.

. "$PSScriptRoot\Config.ps1"
. "$PSScriptRoot\Rest.ps1"
. "$PSScriptRoot\Policies.ps1"   # for List-Repositories reuse

$OutputCsv = Join-Path $PSScriptRoot "Exports\$Project\ado_pull_requests.csv"
$IncludePolicyEvaluations = $true   # set $false to skip policy calls (faster)

# ---------------- Helpers ----------------

function Get-ProjectIdByName {
    param([string]$ServerUrl,[string]$Organization,[string]$ProjectName,[string]$ApiVersion,$Headers)
    $url = "$ServerUrl/$Organization/_apis/projects" + "?api-version=$ApiVersion&`$top=200"
    # page through projects (use Invoke-WebRequest to read continuation header)
    $cont = $null; $found = $null
    do {
        $u = $url
        if ($cont) { $u = "$url&continuationToken=$cont" }
        $resp = Invoke-WebRequest -Uri $u -Headers $Headers -Method Get -ContentType 'application/json'
        $obj  = $resp.Content | ConvertFrom-Json
        $match = $obj.value | Where-Object { $_.name -eq $ProjectName } | Select-Object -First 1
        if ($match) { $found = $match.id; break }
        $cont = $null
        foreach ($h in @('x-ms-continuationtoken','x-ms-continuationToken')) {
            if ($resp.Headers[$h]) { $cont = $resp.Headers[$h][0]; break }
        }
    } while ($cont)
    return $found
}

function Get-PullRequestsPaged {
    <#
      Lists PRs for a repo and a given status, handling continuation tokens.
      status ∈ Active | Completed | Abandoned
    #>
    param([string]$BaseUrl,[string]$RepoId,[string]$Status,[string]$ApiVersion,$Headers)
    $all = @()
    $cont = $null
    do {
        $url = "$BaseUrl/git/repositories/$RepoId/pullrequests" + "?api-version=$ApiVersion&searchCriteria.status=$Status&`$top=100"
        if ($cont) { $url = "$url&continuationToken=$cont" }
        $resp = Invoke-WebRequest -Uri $url -Headers $Headers -Method Get -ContentType 'application/json'
        $obj  = $resp.Content | ConvertFrom-Json
        if ($obj -and $obj.value) { $all += $obj.value }
        $cont = $null
        foreach ($h in @('x-ms-continuationtoken','x-ms-continuationToken')) {
            if ($resp.Headers[$h]) { $cont = $resp.Headers[$h][0]; break }
        }
    } while ($cont)
    return $all
}

function Get-PRThreadsCount {
    param([string]$BaseUrl,[string]$RepoId,[int]$PullRequestId,[string]$ApiVersion,$Headers)
    $url = "$BaseUrl/git/repositories/$RepoId/pullRequests/$PullRequestId/threads" + "?api-version=$ApiVersion"
    $r = Invoke-DevOpsGet -Url $url -Headers $Headers
    if ($r -and $r.value) { return $r.value.Count }
    return 0
}

function Map-ReviewerVotes {
    param($Reviewers)
    # ADO vote values: -10 Rejected, -5 Waiting, 0 No vote, 5 Approved with suggestions, 10 Approved
    $map = @{
        (-10)='Rejected'; (-5)='Waiting'; 0='NoVote'; 5='ApprovedWithSuggestions'; 10='Approved'
    }
    $names   = @()
    $votes   = @()
    $summary = @{Approved=0; ApprovedWithSuggestions=0; Waiting=0; Rejected=0; NoVote=0}

    foreach ($rv in @($Reviewers)) {
        $n = if ($rv.displayName) { $rv.displayName } else { $rv.uniqueName }
        $v = if ($null -ne $rv.vote) { [int]$rv.vote } else { 0 }
        $label = if ($map.ContainsKey($v)) { $map[$v] } else { "Vote_$v" }
        if ($n) { $names += $n }
        $votes += ("{0}={1}" -f $n, $label)
        if ($summary.ContainsKey($label)) { $summary[$label]++ } else { $summary['NoVote']++ }
    }
    return [pscustomobject]@{
        Names       = ($names -join ';')
        NameVotes   = ($votes -join ';')
        Approved    = $summary['Approved']
        ApprovedWS  = $summary['ApprovedWithSuggestions']
        Waiting     = $summary['Waiting']
        Rejected    = $summary['Rejected']
        NoVote      = $summary['NoVote']
        Count       = @($Reviewers).Count
    }
}

function Get-PolicyEvaluationsForPR {
    <#
      Returns an array of policy evaluations for a PR (status/name).
      Requires projectId to build the artifactId: vstfs:///CodeReview/CodeReviewId/{projectId}/{prId}
    #>
    param([string]$BaseUrl,[string]$ProjectId,[int]$PullRequestId,[string]$ApiVersion,$Headers)
    $artifact = "vstfs:///CodeReview/CodeReviewId/$ProjectId/$PullRequestId"
    $url = "$BaseUrl/policy/evaluations" + "?artifactId=$([uri]::EscapeDataString($artifact))&api-version=$ApiVersion"
    $r = Invoke-DevOpsGet -Url $url -Headers $Headers
    if ($r -and $r.value) { return $r.value }
    return @()
}

function Compact-Json {
    param($Object,[int]$Depth=10)
    if ($null -eq $Object) { return $null }
    $j = $Object | ConvertTo-Json -Depth $Depth
    if ($j) { return ($j -replace '\s+',' ') }
    return $null
}

# ---------------- Main ----------------

$repoList = List-Repositories -BaseUrl $BaseUrl -ApiVersion $ApiVersion -Headers $Headers
$repoById = @{}; foreach ($r in $repoList) { $repoById[$r.id] = $r.name }

$projectId = Get-ProjectIdByName -ServerUrl $ServerUrl -Organization $Organization -ProjectName $Project -ApiVersion $ApiVersion -Headers $Headers

$rows = New-Object System.Collections.Generic.List[object]

$statuses = @('active','completed','abandoned')  # API expects TitleCase in docs; server accepts lower too
foreach ($repo in $repoList) {
    foreach ($st in $statuses) {
        $prs = Get-PullRequestsPaged -BaseUrl $BaseUrl -RepoId $repo.id -Status $st -ApiVersion $ApiVersion -Headers $Headers
        foreach ($pr in $prs) {
            # Reviewers
            $rvInfo = Map-ReviewerVotes -Reviewers $pr.reviewers

            # Policy evaluations (optional)
            $polSum = $null; $polJson = $null
            if ($IncludePolicyEvaluations -and $projectId) {
                $evals = Get-PolicyEvaluationsForPR -BaseUrl $BaseUrl -ProjectId $projectId -PullRequestId $pr.pullRequestId -ApiVersion $ApiVersion -Headers $Headers
                if ($evals.Count -gt 0) {
                    $approved = ($evals | Where-Object { $_.status -eq 'approved' }).Count
                    $rejected = ($evals | Where-Object { $_.status -eq 'rejected' }).Count
                    $pending  = ($evals | Where-Object { $_.status -eq 'queued' -or $_.status -eq 'notApplicable' -or $_.status -eq 'notStarted' -or $_.status -eq 'running' -or $_.status -eq 'pending' }).Count
                    $polSum = "{0}A/{1}R/{2}P" -f $approved, $rejected, $pending
                    # keep compact detail with policy type display names + status
                    $polPairs = $evals | ForEach-Object { "{0}:{1}" -f $_.configuration.type.displayName, $_.status }
                    $polJson = ($polPairs -join ';')
                }
            }

            # Threads/comments count
            $threadCount = Get-PRThreadsCount -BaseUrl $BaseUrl -RepoId $repo.id -PullRequestId $pr.pullRequestId -ApiVersion $ApiVersion -Headers $Headers

            # Basic commit refs (if present)
            $srcCommit = if ($pr.lastMergeSourceCommit) { $pr.lastMergeSourceCommit.commitId } else { $null }
            $tgtCommit = if ($pr.lastMergeTargetCommit) { $pr.lastMergeTargetCommit.commitId } else { $null }
            $mergeCommit = if ($pr.lastMergeCommit) { $pr.lastMergeCommit.commitId } else { $null }

            # Compose row
            $rows.Add([pscustomobject]@{
                # Join keys
                RepoId              = $repo.id
                RepoName            = $repoById[$repo.id]
                PullRequestId       = $pr.pullRequestId

                # Identity / state
                Title               = $pr.title
                Status              = $pr.status                # active/completed/abandoned
                IsDraft             = [bool]$pr.isDraft
                CreationDate        = $pr.creationDate
                ClosedDate          = $pr.closedDate

                # Branches
                SourceRefName       = $pr.sourceRefName         # refs/heads/feature/x
                TargetRefName       = $pr.targetRefName         # refs/heads/main
                SourceBranch        = ($pr.sourceRefName -replace '^refs/heads/','')
                TargetBranch        = ($pr.targetRefName -replace '^refs/heads/','')

                # Merge info
                MergeStatus         = $pr.mergeStatus           # succeeded/conflicts/queued/notSet
                MergeId             = $pr.mergeId
                LastMergeSourceCommit = $srcCommit
                LastMergeTargetCommit = $tgtCommit
                LastMergeCommit       = $mergeCommit

                # People
                CreatedByName       = if ($pr.createdBy.displayName) { $pr.createdBy.displayName } else { $pr.createdBy.uniqueName }
                CreatedByUniqueName = $pr.createdBy.uniqueName

                # Reviewers (rollups)
                ReviewersCount      = $rvInfo.Count
                Approvals           = $rvInfo.Approved
                ApprovalsWithSuggestions = $rvInfo.ApprovedWS
                Waiting             = $rvInfo.Waiting
                Rejected            = $rvInfo.Rejected
                NoVote              = $rvInfo.NoVote
                ReviewerNames       = $rvInfo.Names
                ReviewerNameVotes   = $rvInfo.NameVotes

                # Policies (optional)
                PolicySummary       = $polSum         # e.g., "3A/0R/2P"
                PolicyEvaluations   = $polJson        # "Build validation:approved;Required reviewers:approved;..."

                # Threads/comments
                ThreadCount         = $threadCount

                # Handy URLs / JSON
                WebUrl              = $pr._links.web.href
                PRJson              = (Compact-Json -Object $pr)
            })
        }
    }
}

$rows |
  Sort-Object RepoName, PullRequestId |
  Export-Csv -Path $OutputCsv -NoTypeInformation -Encoding UTF8

Write-Host "CSV written to $OutputCsv (rows: $($rows.Count))"
