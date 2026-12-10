# Convierte a PDF los documentos de documentos\u3 con Word y PowerPoint instalados.
$dir = (Resolve-Path "$PSScriptRoot\..\documentos\u3").Path
$word = New-Object -ComObject Word.Application
foreach ($f in Get-ChildItem "$dir\*.docx") {
    $d = $word.Documents.Open($f.FullName, $false, $true)
    $d.SaveAs([ref]($f.FullName -replace '\.docx$', '.pdf'), [ref]17)
    "{0}: {1} paginas" -f $f.BaseName, $d.ComputeStatistics(2)
    $d.Close($false)
}
$word.Quit()
$ppt = New-Object -ComObject PowerPoint.Application
foreach ($f in Get-ChildItem "$dir\*.pptx") {
    $p = $ppt.Presentations.Open($f.FullName, $true, $false, $false)
    $p.SaveAs(($f.FullName -replace '\.pptx$', '.pdf'), 32)
    "{0}: {1} diapositivas" -f $f.BaseName, $p.Slides.Count
    $p.Close()
}
$ppt.Quit()
