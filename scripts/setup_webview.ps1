param([Parameter(Mandatory)][string]$TemporaryRoot)
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '../plugins/reset-reminder/skills/reset-reminder/scripts/webview'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
$assembly = Join-Path $source 'Microsoft.Web.WebView2.Core.dll'
$output = Join-Path $TemporaryRoot 'TiboReader.exe'
& $compiler /nologo /target:exe /platform:anycpu /optimize+ "/reference:$assembly" "/out:$output" (Join-Path $source 'TiboReader.cs')
if ($LASTEXITCODE -ne 0) { throw 'Could not build the embedded Tibo reader.' }
Copy-Item -LiteralPath $output -Destination $source -Force

# Microsoft's Evergreen runtime is already present on most Windows installations.
$client = 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
foreach ($base in @('HKCU:\Software', 'HKLM:\Software\WOW6432Node', 'HKLM:\Software')) {
    $pv = Get-ItemPropertyValue -LiteralPath (Join-Path $base $client) -Name pv -ErrorAction SilentlyContinue
    if ($pv -and [version]$pv -gt [version]'0.0.0.0') { return }
}
try {
    $setup = Join-Path $TemporaryRoot 'MicrosoftEdgeWebview2Setup.exe'
    Invoke-WebRequest -UseBasicParsing -Uri 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile $setup -TimeoutSec 60
    $signature = Get-AuthenticodeSignature -FilePath $setup
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Microsoft Corporation') {
        throw 'Invalid Microsoft signature.'
    }
    $process = Start-Process -FilePath $setup -ArgumentList '/silent','/install' -WindowStyle Hidden -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw 'WebView2 Runtime setup failed.' }
} catch {
    Write-Warning "Dynamic Tibo posts require WebView2 Runtime. Rerun setup to retry. $_"
}
