# files.txt: the version and the sums of everything the program keeps up to date. Run after every change, before the push.
param([string]$Root = "$(Split-Path $PSScriptRoot)\app", [string]$Version = (Get-Date -Format 'yyyy.MM.dd'))
$skip = 'files.txt', 'README.md', '.gitattributes', '.gitignore', 'make-list.ps1'
$r = (Resolve-Path $Root).Path.TrimEnd('\'); $out = "version $Version`n"
Get-ChildItem $r -Recurse -File | Where-Object {
    $p = $_.FullName.Substring($r.Length + 1).Replace('\', '/'); $p -notin $skip -and $p -notmatch '^(\.git|source)/'
} | Sort-Object FullName | ForEach-Object {
    $out += (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower() + " $($_.Length) " + $_.FullName.Substring($r.Length + 1).Replace('\', '/') + "`n"
}
[IO.File]::WriteAllText("$r\files.txt", $out, (New-Object Text.UTF8Encoding($false)))
"$(($out -split "`n").Count - 2) files, version $Version"
