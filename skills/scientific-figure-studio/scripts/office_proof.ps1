<#
.SYNOPSIS
Render a trusted local schematic through Windows PowerPoint. Read-only input.
.EXAMPLE
.\office_proof.ps1 -InputFile .\figures\collection.pptx -OutputFolder .\proof
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$InputFile,
    [Parameter(Mandatory)][string]$OutputFolder,
    [ValidateRange(300, 6000)][int]$Width = 1800,
    [switch]$SkipPdf
)
$ErrorActionPreference = 'Stop'
$source = Get-Item -LiteralPath $InputFile
if ($source.PSProvider.Name -ne 'FileSystem' -or $source.Extension -ine '.pptx' -or
    $source.FullName.StartsWith('\\') -or $source.PSIsContainer) {
    throw 'Use a locally saved, trusted .pptx file.'
}
$target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputFolder)
if ((Test-Path -LiteralPath $target) -or $target.StartsWith('\\')) {
    throw 'Choose a new local output directory.'
}
$before = (Get-FileHash -LiteralPath $source.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
# Screen out linked media and embedded objects before starting Office.
# This is a format guard. Only use this exporter on trusted presentations.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($source.FullName)
try {
    $total = 0L
    foreach ($entry in $zip.Entries) {
        $total += $entry.Length
        if ($entry.FullName -match '(?i)(\.bin$|(^|/)(activeX|embeddings|customUI|vbaProject)(/|\.))' -or
            $total -gt 384MB -or $zip.Entries.Count -gt 15000) {
            throw 'Use a simple schematic presentation without embedded objects.'
        }
        if (!$entry.FullName.EndsWith('.rels', [StringComparison]::OrdinalIgnoreCase)) { continue }
        if ($entry.Length -gt 2MB) { throw 'Oversized relationship file.' }
        $settings = [Xml.XmlReaderSettings]::new()
        $settings.DtdProcessing = [Xml.DtdProcessing]::Prohibit
        $settings.XmlResolver = $null
        $settings.CloseInput = $true
        $reader = [Xml.XmlReader]::Create($entry.Open(), $settings)
        try {
            while ($reader.Read()) {
                if ($reader.NodeType -ne [Xml.XmlNodeType]::Element -or
                    $reader.LocalName -ne 'Relationship') { continue }
                $uri = $reader.GetAttribute('Target')
                if ($reader.GetAttribute('TargetMode') -eq 'External') {
                    if ($reader.GetAttribute('Type') -notmatch '/hyperlink$' -or
                        $uri -notmatch '^https://[^/\\@\s]+(/|$)') {
                        throw 'Remove external objects or non-HTTPS links before rendering.'
                    }
                } elseif ($uri -match '(^//|:|\\)') {
                    throw 'Unexpected internal path.'
                }
            }
        } finally { $reader.Dispose() }
    }
} finally { $zip.Dispose() }

$rows = [Collections.Generic.List[object]]::new()
$alreadyRunning = @(Get-Process -Name POWERPNT -ErrorAction SilentlyContinue).Count -gt 0
$office = New-Object -ComObject PowerPoint.Application
$startedEmpty = $false
$doc = $null
try {
    $startedEmpty = (-not $alreadyRunning -and $office.Presentations.Count -eq 0 -and $office.Windows.Count -eq 0 -and
                     $office.ProtectedViewWindows.Count -eq 0)
    foreach ($presentation in $office.Presentations) {
        if ($presentation.Name -ieq $source.Name) {
            throw 'A presentation with the same name is already open. Use a fresh copy.'
        }
    }
    [void][IO.Directory]::CreateDirectory($target)
    try {
        $doc = $office.Presentations.Open($source.FullName, -1, 0, 0)
    } catch {
        throw "PowerPoint could not open the trusted copy. Check for dialogs or an incomplete prior session. Save your work before restarting PowerPoint. $($_.Exception.Message)"
    }
    $n = [int]$doc.Slides.Count
    $height = [int][Math]::Round($Width * $doc.PageSetup.SlideHeight / $doc.PageSetup.SlideWidth)
    if ($height -lt 1 -or $height -gt 12000) { throw 'Check the aspect ratio and export width.' }
    for ($page = 1; $page -le $n; $page++) {
        $slide = $doc.Slides.Item($page)
        $image = Join-Path $target ('page-{0:D3}.png' -f $page)
        $slide.Export($image, 'PNG', $Width, $height)
        if (!(Test-Path -LiteralPath $image -PathType Leaf)) { throw "Missing export for page $page" }
        $pendingShapes = [Collections.Generic.Stack[object]]::new()
        foreach ($shape in $slide.Shapes) { $pendingShapes.Push($shape) }
        while ($pendingShapes.Count) {
            $s = $pendingShapes.Pop()
            if ($s.Visible -eq 0) { continue }
            if ($s.Type -eq 6) {
                foreach ($nested in $s.GroupItems) { $pendingShapes.Push($nested) }
            } elseif ($s.HasTextFrame -eq -1 -and $s.TextFrame.HasText -eq -1) {
                $t = $s.TextFrame.TextRange
                if ([String]::IsNullOrWhiteSpace($t.Text)) { continue }
                # PowerPoint reports points. Keep slide pixels independent of export DPI.
                $rows.Add([ordered]@{
                    page = $page
                    id = [int]$s.Id
                    left = [double]$t.BoundLeft * 4 / 3
                    top = [double]$t.BoundTop * 4 / 3
                    width = [double]$t.BoundWidth * 4 / 3
                    height = [double]$t.BoundHeight * 4 / 3
                    rotation = [double]$s.Rotation
                })
            }
        }
    }
    if (!$SkipPdf) {
        $pdf = Join-Path $target 'proof.pdf'
        $doc.SaveCopyAs($pdf, 32)
        if (!(Test-Path -LiteralPath $pdf -PathType Leaf)) { throw 'PDF export failed.' }
    }
    if ($before -ne (Get-FileHash -LiteralPath $source.FullName -Algorithm SHA256).Hash) {
        throw 'The input changed during export. Discard this proof.'
    }
    $metrics = [ordered]@{
        sha256 = $before
        unit = 'px96'
        pages = $n
        text = $rows.ToArray()
    } | ConvertTo-Json -Depth 5
    [IO.File]::WriteAllText((Join-Path $target 'metrics.json'), $metrics, [Text.UTF8Encoding]::new($false))
    Write-Output "Exported $n page(s) and measured $($rows.Count) label(s) to $target."
} finally {
    if ($null -ne $doc) { $doc.Close() }
    if ($startedEmpty -and $office.Presentations.Count -eq 0 -and $office.Windows.Count -eq 0 -and
        $office.ProtectedViewWindows.Count -eq 0) { $office.Quit() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($office)
}
