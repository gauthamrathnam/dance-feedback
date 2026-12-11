# The IEEE template is saved in "Strict Open XML", which python-docx cannot read. Word re-saves it as an ordinary .docx.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $doc = $word.Documents.Open((Join-Path $here "ieee_template\conference-template-letter.docx"), $false, $true)
    $doc.SaveAs([ref](Join-Path $here "ieee_template\template.docx"), [ref]12)
    $doc.Close($false)
} finally { $word.Quit() }
