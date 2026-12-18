$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (Test-Path 'gradlew.bat') { Write-Host 'Gradle wrapper đã tồn tại'; exit 0 }
$version='8.9'
$dir=Join-Path $env:LOCALAPPDATA 'AnimeVote\gradle-bootstrap'
New-Item -ItemType Directory -Force $dir | Out-Null
$zip=Join-Path $dir "gradle-$version-bin.zip"
$base="https://services.gradle.org/distributions/gradle-$version-bin.zip"
if (!(Test-Path $zip)) { Invoke-WebRequest -UseBasicParsing $base -OutFile $zip }
$expected=((Invoke-WebRequest -UseBasicParsing "$base.sha256").Content).Trim()
if ((Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower() -ne $expected.ToLower()) { Remove-Item $zip; throw 'Gradle checksum mismatch; run again' }
$bin=Join-Path $dir "gradle-$version\bin\gradle.bat"
if (!(Test-Path $bin)) { Expand-Archive $zip $dir -Force }
# Generate wrapper in a neutral project to avoid configuring Android before SDK is ready.
$work=Join-Path $dir 'wrapper-project'; New-Item -ItemType Directory -Force $work | Out-Null
Set-Content (Join-Path $work 'settings.gradle') "rootProject.name = 'wrapper-bootstrap'"
& $bin -p $work wrapper --gradle-version $version --distribution-type bin
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Copy-Item (Join-Path $work 'gradlew') .; Copy-Item (Join-Path $work 'gradlew.bat') .; Copy-Item (Join-Path $work 'gradle') . -Recurse -Force
Write-Host 'Gradle wrapper ready. Open Android folder in Android Studio.'
