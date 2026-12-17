function Invoke-DevOpsGet {
    param(
        [string]$Url,
        [hashtable]$Params,
        [hashtable]$Headers
    )
    try {
        if ($Params) {
            $ub  = [System.UriBuilder]$Url
            $nvc = [System.Web.HttpUtility]::ParseQueryString($ub.Query)
            foreach ($k in $Params.Keys) { $nvc[$k] = [string]$Params[$k] }
            $ub.Query = $nvc.ToString()
            $Url = $ub.Uri.AbsoluteUri
        }
        return Invoke-RestMethod -Uri $Url -Headers $Headers -Method Get -ContentType 'application/json'
    } catch {
        $resp = $_.Exception.Response
        if ($resp -and $resp.GetResponseStream) {
            $sr = New-Object IO.StreamReader($resp.GetResponseStream())
            $body = $sr.ReadToEnd(); $sr.Close()
            $code = [int]$resp.StatusCode
            $desc = $resp.StatusDescription
            Write-Warning "HTTP $code $desc calling $Url`n$body"
        } else {
            Write-Warning "Error calling $Url´: $($_.Exception.Message)"
        }
        return $null
    }
}
