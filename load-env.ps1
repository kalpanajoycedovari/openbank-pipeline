Get-Content .env | ForEach-Object {
    if ($_ -match "^\s*([^#][^=]*?)\s*=\s*(.*)$") {
        $name = $matches[1].Trim()
        $value = $matches[2].Trim().Trim('"').Trim("'")
        [Environment]::SetEnvironmentVariable($name, $value, "Process")
    }
}
$env:DBT_PROFILES_DIR = "$PWD\dbt_project"
Write-Host "Env loaded. DBT_PROFILES_DIR = $env:DBT_PROFILES_DIR"
