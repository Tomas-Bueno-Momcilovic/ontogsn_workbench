Write-Host "=== Running all policy export scripts ==="

$exportScripts = @(
    "Export-BranchPolicies.ps1",
    "Export-MinimumReviewers.ps1",
    "Export-RequiredReviewers.ps1",
    "Export-BuildValidation.ps1",
    "Export-StatusChecks.ps1",
    "Export-CommentResolution.ps1",
    "Export-WorkItemLinking.ps1",
    "Export-RequireMergeStrategy.ps1"
)

foreach ($script in $exportScripts) {
    $path = Join-Path $PSScriptRoot $script
    if (Test-Path $path) {
        Write-Host "`n--- Running $script ---"
        try {
            & $path
        } catch {
            Write-Warning "Error running $script´: $($_.Exception.Message)"
        }
    } else {
        Write-Warning "Script not found: $path"
    }
}

Write-Host "`n=== All exporters finished ==="
