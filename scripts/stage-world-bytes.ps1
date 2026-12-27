param(
    [string]$Adb = 'D:\softwares\MuMuPlayer\nx_main\adb.exe',
    [string]$Serial = 'emulator-5554',
    [string]$PcClient = 'D:\AOECloud\hybrid\2\4649\win64\AoE_Data\StreamingAssets\res\main',
    [string]$Story = 'story_1004'
)
# Stage the optional story map bytes (ManorLineEdgeInfo.bin / MapGridInformation.bin /
# ResLandConfDataBytes.bin / ViewTreeInfoBytes.bin / ...) from the local PC reference
# client into the Android emulator's IFS.  These bytes are plain data files and load
# on Android; the story world *bundles* (bundle/environment/world/s1004/*) in the PC
# client are Windows-target AssetBundles and CANNOT be used on Android (Unity rejects
# them: "not built with the right version or build target").
#
# Without the bytes the stock client logs "资源文件不存在 ... bytes/ManorLineEdgeInfo.bin"
# and crashes when clicking the world-map button.  After staging them the byte errors
# disappear and the only remaining blocker is the Android-target world bundle set.
$ErrorActionPreference = 'Stop'
$srcDir = Join-Path $PcClient "bytes_story\$Story"
$dstDir = "/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/bytes_story/$Story/"
if (-not (Test-Path $srcDir)) { throw "PC map bytes directory not found: $srcDir" }
if (-not (Test-Path $Adb)) { throw "adb not found: $Adb" }
$files = Get-ChildItem $srcDir -File
Write-Host "Pushing $($files.Count) map data files from $srcDir to $dstDir ..."
foreach ($f in $files) {
    & $Adb -s $Serial push $f.FullName $dstDir 2>&1 | Select-Object -Last 1 | Out-Null
}
& $Adb -s $Serial shell "chown -R u0_a51:u0_a51 /data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/bytes_story/$Story; chmod 600 /data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/bytes_story/$Story/*" 2>&1 | Out-Null
Write-Host "Done. Restart the client so the resource index picks up the new files."
Write-Host "Remaining world-map blocker: Android bundle/environment/world/s1004 (PC bundles are Windows-only)."
