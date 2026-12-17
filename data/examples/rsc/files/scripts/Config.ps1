$Organization = "N_Financials"
#$Project      = "Other"
$Project      = "Main"
$ApiVersion   = "6.0"
$ServerUrl    = "https://nf.azure.internal"
$BaseUrl      = "$ServerUrl/$Organization/$Project/_apis"
$ReposUrl     = "$BaseUrl/git/repositories?api-version=6.0"

$Pat = Get-Content "$PSScriptRoot\pat.txt"

# Basic Auth header
$BasicAuth = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$Pat"))
$Headers   = @{ Authorization = "Basic $BasicAuth"; Accept = 'application/json' }
