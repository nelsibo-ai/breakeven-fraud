# Trains the models and saves the predictions that the notebooks read.
# Run it in the main folder, with the two Kaggle files in data/raw.
$ErrorActionPreference = "Stop"
$python = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
Set-Location $PSScriptRoot

function Invoke-Step {
    Write-Host "python $args"
    & $python @args
    if ($LASTEXITCODE -ne 0) { throw "This step failed: $args" }
}

Invoke-Step -m src.validate prepare
foreach ($model in "reference", "logistic", "cart", "random_forest", "boosting") {
    Invoke-Step -m src.validate model $model
}

# The configuration that notebook 3 keeps for each model
$configs = [ordered]@{ logistic = 1; cart = 1; random_forest = 3; boosting = 2 }
foreach ($model in $configs.Keys) {
    Invoke-Step -m src.validate imbalance $model --config $configs[$model]
}
foreach ($check in "no_month_0", "no_C", "no_M", "with_V", "gap_7", "gap_30") {
    Invoke-Step -m src.validate check $check --config 2
}

# The final test runs only once. If its predictions exist, they are kept.
if (-not (Test-Path "data\processed\final_test.parquet")) {
    Invoke-Step -m src.final_test open
}
Invoke-Step -m src.explain

# The results that the web interface shows
Invoke-Step -m src.export_results
