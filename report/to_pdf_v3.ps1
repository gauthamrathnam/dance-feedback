# Turns report_v3.docx into report_v3.pdf using Word. Run from the project folder:  powershell -File report\to_pdf_v3.ps1
# Word is only closed if this script's document was the only one open in that Word, so a copy you are editing is left alone.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$word = New-Object -ComObject Word.Application
try {
    $doc = $word.Documents.Open((Join-Path $here "report_v3.docx"), $false, $true)
    $doc.SaveAs([ref](Join-Path $here "report_v3.pdf"), [ref]17)
    Write-Output ("pages: " + $doc.ComputeStatistics(2))
    $doc.Close($false)
} finally { if ($word.Documents.Count -eq 0) { $word.Quit() } }
