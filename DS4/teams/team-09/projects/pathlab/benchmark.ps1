$ErrorActionPreference = "Stop"
./compilar.ps1
& java -Xms256m -Xmx512m -cp out pathlab.Experiment resultados
if ($LASTEXITCODE -ne 0) { throw "Experimento fallido" }
