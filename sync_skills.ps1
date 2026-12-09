<#
.SYNOPSIS
Sincroniza skills criando Directory Junctions individuais nas pastas globais dos agentes (sem necessidade de privilégios de Administrador).

.DESCRIPTION
Cria links (Directory Junctions) de cada subpasta em CAMINHO_DAS_SKILLS (padrão: .\skills)
para os diretórios globais de Antigravity/Gemini, Codex e Claude Code.

.PARAMETER SourceDir
Caminho para a pasta que contém as skills (padrão: .\skills).

.PARAMETER Pull
Executa 'git pull' no repositório antes de criar os links (-p / --pull).

.PARAMETER Force
Remove pastas antigas no destino sem criar backup .bak (-f / --force).

.PARAMETER Help
Mostra esta mensagem de ajuda (-h / --help).
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [string]$SourceDir = (Join-Path (Get-Location) "skills"),

    [Alias("p")]
    [switch]$Pull,

    [Alias("f")]
    [switch]$Force,

    [Alias("h")]
    [switch]$Help
)

$ErrorActionPreference = "Stop"

function Show-Usage {
    $scriptName = Split-Path -Leaf $PSCommandPath
    @"
Uso: .\$scriptName [OPÇÕES] [CAMINHO_DAS_SKILLS]

Sincroniza skills criando Directory Junctions individuais nas pastas globais dos agentes.

Argumentos:
  CAMINHO_DAS_SKILLS    Caminho para a pasta que contém as skills (padrão: .\skills)

Opções:
  -Pull, -p             Executa 'git pull' no repositório antes de criar os links
  -Force, -f            Remove pastas antigas no destino sem criar backup (.bak)
  -Help, -h             Mostra esta mensagem de ajuda

Exemplos:
  .\$scriptName                          # Usa .\skills do diretório atual
  .\$scriptName -Pull                    # Faz git pull e linka .\skills
  .\$scriptName C:\dev\agentic-forge\skills
"@
}

if ($Help) {
    Show-Usage
    exit 0
}

# Diretórios globais dos seus agentes
$Targets = @(
    (Join-Path $HOME ".gemini\config\skills"),
    (Join-Path $HOME ".codex\skills"),
    (Join-Path $HOME ".claude\skills")
)

if (-not (Test-Path -LiteralPath $SourceDir -PathType Container)) {
    Write-Error "Erro: O diretório '$SourceDir' não existe."
    exit 1
}

$SourceDir = (Resolve-Path -LiteralPath $SourceDir).Path

# Executa git pull se solicitado
if ($Pull) {
    $repoRoot = $null
    try {
        $repoRoot = (git -C $SourceDir rev-parse --show-toplevel 2>$null)
    } catch {
        $repoRoot = $null
    }

    if ($repoRoot) {
        Write-Host "Atualizando repositório em $repoRoot..."
        git -C $repoRoot pull
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }
    } else {
        Write-Warning "Aviso: '$SourceDir' não está dentro de um repositório Git. Pulando git pull."
    }
}

# Garante que as pastas de destino existem
foreach ($target in $Targets) {
    if (-not (Test-Path -LiteralPath $target -PathType Container)) {
        New-Item -ItemType Directory -Path $target -Force | Out-Null
    }
}

$skills = Get-ChildItem -LiteralPath $SourceDir -Directory
if (-not $skills -or $skills.Count -eq 0) {
    Write-Warning "Nenhuma skill encontrada em $SourceDir."
    exit 0
}

$timestamp = Get-Date -Format "yyyyMMddHHmmss"

foreach ($skill in $skills) {
    foreach ($target in $Targets) {
        $destino = Join-Path $target $skill.Name

        if (Test-Path -LiteralPath $destino) {
            $item = Get-Item -LiteralPath $destino -Force
            $isReparsePoint = [bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)

            if ($isReparsePoint) {
                # Remove apenas a junction/symlink sem apagar o conteúdo do destino original
                [System.IO.Directory]::Delete($destino)
            } elseif (-not $Force) {
                $backupPath = "$destino.bak.$timestamp"
                Move-Item -LiteralPath $destino -Destination $backupPath
                Write-Host "Backup criado para pasta existente: $destino"
            } else {
                Remove-Item -LiteralPath $destino -Recurse -Force
            }
        }

        New-Item -ItemType Junction -Path $destino -Target $skill.FullName | Out-Null
    }

    Write-Host "Skill linkada: $($skill.Name)"
}

Write-Host "Sincronização concluída!"
