# Build a fresh ISO using the locally installed megacd-build Docker image.
param(
    [ValidateSet('US', 'EU', 'JP')]
    [string]$Region = 'US',
    [ValidateSet('NTSC', 'PAL')]
    [string]$Video = 'NTSC',
    [string]$OutputName = 'valis3.iso'
)

$ErrorActionPreference = 'Stop'
if (($Region -eq 'EU') -ne ($Video -eq 'PAL')) {
    throw 'Use EU/PAL together for the PAL build, or US/NTSC or JP/NTSC.'
}
if ($OutputName -notmatch '^[A-Za-z0-9_-]+\.iso$') {
    throw 'OutputName must be a simple ISO filename, for example valis3-ntsc.iso.'
}
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Stage = Join-Path ([System.IO.Path]::GetTempPath()) ('valis3-build-' + [guid]::NewGuid().ToString('N'))
$Image = 'valis3-build-' + [guid]::NewGuid().ToString('N')
$Container = $null

try {
    # Fail before touching existing outputs if Docker is unavailable.
    $ServerVersion = & docker info --format '{{.ServerVersion}}'
    if ($LASTEXITCODE -ne 0 -or -not ($ServerVersion -match '^\d+\.\d+')) {
        throw 'Docker is unavailable; existing build artifacts were preserved.'
    }

    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Recurse (Join-Path $Repo 'game') (Join-Path $Stage 'game')
    $Dockerfile = @'
FROM megacd-build
COPY game /work/game
WORKDIR /work/game
RUN mkdir -p build disc && make clean && make all REGION=__REGION__ VIDEO=__VIDEO__
'@
    $Dockerfile = $Dockerfile.Replace('__REGION__', $Region).Replace('__VIDEO__', $Video)
    Set-Content -LiteralPath (Join-Path $Stage 'Dockerfile') -Value $Dockerfile -Encoding ascii

    & docker build --progress plain -t $Image $Stage
    if ($LASTEXITCODE -ne 0) { throw 'Mega CD build failed; existing build artifacts were preserved.' }

    # The build image has no default command; supply one so docker create can
    # make a stopped container from which the compiled ISO can be copied.
    $Container = & docker create --entrypoint /bin/true $Image
    if ($LASTEXITCODE -ne 0 -or -not $Container) { throw 'Could not create the build container.' }
    $Iso = Join-Path $Stage 'valis3.iso'
    & docker cp "${Container}:/work/game/valis3.iso" $Iso
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $Iso -PathType Leaf) -or (Get-Item -LiteralPath $Iso).Length -eq 0) {
        throw 'The build did not produce a valid ISO; existing build artifacts were preserved.'
    }

    $OutputDir = Join-Path $Repo 'build'
    New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
    $Destination = Join-Path $OutputDir $OutputName
    # Copy to the destination filesystem first, then replace only after success.
    $Pending = Join-Path $OutputDir ($OutputName + '.' + [guid]::NewGuid().ToString('N') + '.tmp')
    try {
        Copy-Item -LiteralPath $Iso -Destination $Pending
        Move-Item -LiteralPath $Pending -Destination $Destination -Force
    } finally {
        if (Test-Path -LiteralPath $Pending) { Remove-Item -LiteralPath $Pending -Force }
    }
    Write-Host "Built $Destination ($Region/$Video)"
} finally {
    if ($Container) { & docker rm $Container | Out-Null }
    # Only remove the uniquely named directory created by this invocation.
    if (Test-Path -LiteralPath $Stage) {
        $ResolvedStage = (Resolve-Path -LiteralPath $Stage).Path
        if ($ResolvedStage -eq $Stage) { Remove-Item -LiteralPath $ResolvedStage -Recurse -Force }
    }
}
