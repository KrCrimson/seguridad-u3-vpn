# 1) Actualiza el índice de los Word de documentos\u3.  2) Convierte la presentación a PDF.
# Los PDF de los informes no usan Word: los genera generar_documentos.py con Microsoft Edge.
$dir = (Resolve-Path "$PSScriptRoot\..\documentos\u3").Path
$word = New-Object -ComObject Word.Application
foreach ($f in Get-ChildItem "$dir\*.docx") {
    $d = $word.Documents.Open($f.FullName)
    if ($d.TablesOfContents.Count) { $d.TablesOfContents.Item(1).Update() }
    "{0}.docx: indice actualizado, {1} paginas" -f $f.BaseName, $d.ComputeStatistics(2)
    $d.Save(); $d.Close()
}
$word.Quit()
$ppt = New-Object -ComObject PowerPoint.Application
$p = $ppt.Presentations.Open("$dir\Presentacion_U3.pptx", $true, $false, $false)
$p.SaveAs("$dir\Presentacion_U3.pdf", 32)
"Presentacion_U3.pdf: {0} diapositivas" -f $p.Slides.Count
$p.Close()
if ($ppt.Presentations.Count -eq 0) { $ppt.Quit() }   # no cerrar presentaciones que tengas abiertas
python -B "$PSScriptRoot\autoria.py"
