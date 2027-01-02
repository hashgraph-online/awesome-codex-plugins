[CmdletBinding(PositionalBinding = $false)]
param(
    [Parameter()]
    [string]$JenkinsUrl,

    [Parameter()]
    [string]$CredentialPath,

    [Parameter()]
    [string]$TokenCredentialPath,

    [Parameter()]
    [string]$ConnectionFile,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$JopsArguments
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2.0

$repositoryRoot = Split-Path $PSScriptRoot -Parent
$sourceCheckout = Test-Path -LiteralPath (Join-Path $repositoryRoot 'go.mod') -PathType Leaf
if ([string]::IsNullOrWhiteSpace($ConnectionFile)) {
    if ($env:JOPS_CONFIG_DIR -and $env:JOPS_CONFIG_DIR -notmatch '^(?:[a-zA-Z]:[\\/]|\\\\)') {
        throw 'JOPS_CONFIG_DIR must be absolute.'
    }
    $configDir = if ($env:JOPS_CONFIG_DIR) { $env:JOPS_CONFIG_DIR } else { Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'JOps' }
    $ConnectionFile = Join-Path $configDir 'jenkins-connection.psd1'
    if ($sourceCheckout -and !$env:JOPS_CONFIG_DIR -and !(Test-Path -LiteralPath $ConnectionFile)) {
        $ConnectionFile = Join-Path $repositoryRoot ".local/jenkins-connection.psd1"
    }
} elseif (!(Test-Path -LiteralPath $ConnectionFile -PathType Leaf)) {
    throw 'Explicit connection file not found.'
}

$connection = @{}
if (Test-Path -LiteralPath $ConnectionFile) {
    $connection = Import-PowerShellDataFile -LiteralPath $ConnectionFile
}

if ([string]::IsNullOrWhiteSpace($JenkinsUrl)) {
    $JenkinsUrl = if (-not [string]::IsNullOrWhiteSpace($env:JENKINS_URL)) {
        $env:JENKINS_URL
    }
    elseif ($connection.ContainsKey("JenkinsUrl")) {
        [string]$connection.JenkinsUrl
    }
    else {
        ""
    }
}

# Explicit selections override defaults. Never retry rejected tokens with passwords.
$boundUrl = $null
if ($TokenCredentialPath -and $CredentialPath) { throw 'Select one credential source.' }
if (!$TokenCredentialPath -and !$CredentialPath) {
    if ($env:JENKINS_TOKEN_CREDENTIAL_PATH -or $env:JENKINS_CREDENTIAL_PATH) {
        $boundUrl = $env:JENKINS_URL
    } elseif ($connection.ContainsKey("JenkinsUrl")) {
        $boundUrl = [string]$connection.JenkinsUrl
    }
    if ($env:JENKINS_TOKEN_CREDENTIAL_PATH) { $TokenCredentialPath = $env:JENKINS_TOKEN_CREDENTIAL_PATH }
    elseif ($env:JENKINS_CREDENTIAL_PATH) { $CredentialPath = $env:JENKINS_CREDENTIAL_PATH }
    elseif ($connection.ContainsKey("TokenCredentialPath")) {
        $TokenCredentialPath = [string]$connection.TokenCredentialPath
        if ([string]::IsNullOrWhiteSpace($TokenCredentialPath)) { throw 'Empty TokenCredentialPath.' }
    }
    elseif ($connection.ContainsKey("CredentialPath")) { $CredentialPath = [string]$connection.CredentialPath }
    elseif ($sourceCheckout -and !$env:JOPS_CONFIG_DIR) { $CredentialPath = Join-Path $repositoryRoot ".local/jenkins-admin.credential.xml" }
}
if ($TokenCredentialPath) { $CredentialPath = $TokenCredentialPath }

if ($null -eq $JopsArguments -or $JopsArguments.Count -eq 0) {
    throw "A jops command is required after --, for example: -- node list --no-proxy"
}
if ($JopsArguments[0] -eq "--") {
    $JopsArguments = @($JopsArguments | Select-Object -Skip 1)
}
if ($JopsArguments.Count -eq 0) {
    throw "A jops command is required after --."
}

if ($env:JOPS_PROFILE -or ($JopsArguments -match '^--?profile(=|$)')) { throw 'Use the CLI directly for named profiles. Do not mix DPAPI and profile credentials.' }
$inspectRoute = $JopsArguments.Count -ge 2 -and $JopsArguments[0] -eq 'connection' -and $JopsArguments[1] -eq 'inspect'
$topicHelp = $JopsArguments.Count -in @(2,3) -and $JopsArguments[-1] -cin @('-h','--help')
$nodeCommand = if ($JopsArguments.Count -ge 2 -and $JopsArguments[0] -ceq 'node') { $JopsArguments[1] } else { '' }
$preview = $nodeCommand -ceq 'create' -and !($JopsArguments -match '^--?apply(=|$)')
$offline = $topicHelp -or $preview -or $nodeCommand -ceq 'tools' -or ($JopsArguments[0] -eq 'doctor' -and $JopsArguments -contains '--offline') -or $inspectRoute -or ($JopsArguments[0] -in @("help","-h","--help","version","--version") -or
    ($JopsArguments.Count -ge 2 -and $JopsArguments[0] -eq 'job' -and $JopsArguments[1] -in @('diff','review','render','render-scm')) -or
    ($JopsArguments.Count -ge 2 -and $JopsArguments[0] -eq 'node' -and $JopsArguments[1] -eq 'render'))
if (!$offline -and (($boundUrl -and $boundUrl -cne $JenkinsUrl) -or
    ($JopsArguments -match '^--?(url|user|token-file|auth-secret-file|ca-file)(=|$)'))) {
    throw 'Cannot override the DPAPI connection. Select a separate connection file.'
}
if (!$offline -and [string]::IsNullOrWhiteSpace($JenkinsUrl)) {
    throw "Jenkins URL is required. Set -JenkinsUrl, JENKINS_URL, or JenkinsUrl in $ConnectionFile."
}
if (!$offline -and (!$CredentialPath -or !(Test-Path -LiteralPath $CredentialPath -PathType Leaf))) {
    throw "Protected Jenkins PSCredential file does not exist: $CredentialPath"
}
$previousEnvironment = @{
    JOPS_DPAPI_NODE_TOOLS = $env:JOPS_DPAPI_NODE_TOOLS
    JENKINS_URL = $env:JENKINS_URL
    JENKINS_USER = $env:JENKINS_USER
    JENKINS_AUTH_SECRET = $env:JENKINS_AUTH_SECRET
    JENKINS_TOKEN = $env:JENKINS_TOKEN
}
$networkCredential = $null
$plainCredential = $null
$exitCode = 1
# Private, content-addressed cache. No Jenkins credentials are passed to Go.
function Get-JopsExecutable {
    if (!$sourceCheckout) {
        $binary = Join-Path $repositoryRoot 'bin/jops.exe'
        if (Test-Path -LiteralPath (Join-Path $repositoryRoot 'bin/windows-amd64') -PathType Container) {
            $arch = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString().ToLowerInvariant()
            if ($arch -eq 'x64') { $arch = 'amd64' }
            if ($arch -notin 'amd64','arm64') { throw 'Unsupported Windows architecture.' }
            $binary = Join-Path $repositoryRoot "bin/windows-$arch/jops.exe"
        }
        if (!(Test-Path -LiteralPath $binary -PathType Leaf)) { throw 'Reinstall the Windows bundle. Missing jops.exe.' }
        return $binary
    }
    $buildDir = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'JOps/cache/build'
    New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
    $identity = & go env -C $repositoryRoot -json GOVERSION GOROOT GOOS GOARCH GOAMD64 GOARM64 GOFLAGS CGO_ENABLED GOEXPERIMENT GOTOOLCHAIN GOWORK
    if ($LASTEXITCODE -ne 0) { throw 'Cannot identify the Go toolchain.' }
    $sources = @(Get-ChildItem -LiteralPath (Join-Path $repositoryRoot 'tools/jops') -Recurse -File |
        Where-Object { $_.Name -notlike '*_test.go' } | Sort-Object FullName)
    foreach ($item in @('go.mod','go.sum','go.work','go.work.sum')) {
        $file = Join-Path $repositoryRoot $item
        if (Test-Path -LiteralPath $file) { $sources += Get-Item -LiteralPath $file }
    }
    $fingerprints = foreach ($file in $sources) {
        $file.FullName + '=' + (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    }
    $hasher = [Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [Text.Encoding]::UTF8.GetBytes((@($identity) + $fingerprints) -join "`n")
        $key = [BitConverter]::ToString($hasher.ComputeHash($bytes)).Replace('-','')
    } finally { $hasher.Dispose() }
    $exe = Join-Path $buildDir "jops-$key.exe"
    $lock = [Threading.Mutex]::new($false, "Local\jops-for-jenkins-$key")
    $held = $false
    try {
        try { $held = $lock.WaitOne(120000) } catch [Threading.AbandonedMutexException] { $held = $true }
        if (!$held) { throw 'Timed out waiting for local jops cache.' }
        if ((Test-Path -LiteralPath $exe) -and (Test-Path -LiteralPath "$exe.sha256") -and
            (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -eq (Get-Content -LiteralPath "$exe.sha256" -Raw).Trim()) {
            Write-Verbose 'jops cache hit'
            return $exe
        }
        Write-Verbose 'jops cache miss'
        & go build -C $repositoryRoot -buildvcs=false -o $exe ./tools/jops
        if ($LASTEXITCODE -ne 0) { throw 'Cannot build jops. No Jenkins request sent.' }
        (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash | Set-Content -LiteralPath "$exe.sha256" -Encoding ASCII
        return $exe
    } finally {
        if ($held) { $lock.ReleaseMutex() }
        $lock.Dispose()
    }
}

# Only the administrator-approved CLI from this connection's tool manifest can run.
# This is deliberately not an arbitrary Java/CLI argument passthrough.
try {
    foreach ($name in $previousEnvironment.Keys) { [Environment]::SetEnvironmentVariable($name, $null, 'Process') }
    $executable = Get-JopsExecutable
    if ($inspectRoute -or $nodeCommand -ceq 'tools') { $env:JENKINS_URL = $JenkinsUrl }
    # Adapt only the selected connection's adjacent trust file. No credentials in this manifest.
    $pluginApply = $JopsArguments.Count -ge 2 -and $JopsArguments[0] -ceq 'plugin' -and $JopsArguments[1] -ceq 'install' -and ($JopsArguments -match '^--?apply(=|$)')
    $nodeOnline = !$offline -and ($pluginApply -or $JopsArguments[0] -ceq 'official' -or $nodeCommand -cin @('create','verify','export'))
    if ($nodeOnline -or ($nodeCommand -ceq 'tools' -and !$topicHelp -and !($JopsArguments -match '^--?out(=|$)'))) {
        if ($nodeOnline) {
            $source = if ($connection.ContainsKey('TokenCredentialPath')) { 'TokenCredentialPath' } else { 'CredentialPath' }
            if (!$connection.ContainsKey($source) -or $CredentialPath -cne $connection[$source] -or $connection.JenkinsUrl -cne $JenkinsUrl) {
                throw 'Official CLI requires the identity bound to this connection.'
            }
        }
        # PowerShell's current location can differ from the process working directory.
        $dir = Split-Path -Parent ($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ConnectionFile))
        $trust = Join-Path $dir 'jenkins-cli-tools.psd1'
        $json = Join-Path $dir 'jenkins-cli-tools.json'
        if (Test-Path -LiteralPath $trust -PathType Leaf) {
            $env:JOPS_DPAPI_NODE_TOOLS = Import-PowerShellDataFile -LiteralPath $trust | ConvertTo-Json -Compress
        } elseif (Test-Path -LiteralPath $json -PathType Leaf) {
            $env:JOPS_DPAPI_NODE_TOOLS = [IO.File]::ReadAllText($json)
        } else { throw 'Missing trusted tool manifest beside the connection file. See jops help node tools.' }
    }
    if (!$offline) {
        $credential = Import-Clixml -LiteralPath $CredentialPath
        if ($credential -isnot [System.Management.Automation.PSCredential]) {
            throw "Credential file must contain a PowerShell PSCredential exported with Export-Clixml."
        }

        $networkCredential = $credential.GetNetworkCredential()
        $plainCredential = $networkCredential.Password
        $env:JENKINS_URL = $JenkinsUrl
        $env:JENKINS_USER = $credential.UserName
        if ($TokenCredentialPath) { $env:JENKINS_TOKEN = $plainCredential }
        else { $env:JENKINS_AUTH_SECRET = $plainCredential }
    }
    # Windows PowerShell 5.1 treats redirected native stderr as an ErrorRecord.
    # Keep the CLI's diagnostic and exit code even when the caller uses 2>&1.
    if ($PSVersionTable.PSVersion.Major -eq 5) { $ErrorActionPreference = 'Continue' }
    & $executable @JopsArguments
    $exitCode = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = 'Stop'
    foreach ($name in $previousEnvironment.Keys) {
        $previousValue = $previousEnvironment[$name]
        if ($null -eq $previousValue) {
            Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
        }
        else {
            Set-Item -LiteralPath "Env:$name" -Value $previousValue
        }
    }
    $plainCredential = $null
    $networkCredential = $null
    $credential = $null
}

exit $exitCode
