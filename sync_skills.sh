#!/usr/bin/env bash
set -euo pipefail

# Diretórios globais dos seus agentes
TARGETS=(
  "$HOME/.gemini/config/skills"
  "$HOME/.codex/skills"
  "$HOME/.claude/skills"
)

# Valores padrão
SOURCE_DIR="$(pwd)/skills"
DO_PULL=false
BACKUP=true

usage() {
  cat <<EOF
Uso: $(basename "$0") [OPÇÕES] [CAMINHO_DAS_SKILLS]

Sincroniza skills criando links simbólicos individuais nas pastas globais dos agentes.

Argumentos:
  CAMINHO_DAS_SKILLS    Caminho para a pasta que contém as skills (padrão: ./skills)

Opções:
  -p, --pull            Executa 'git pull' no repositório antes de criar os links
  -f, --force           Remove pastas antigas no destino sem criar backup (.bak)
  -h, --help            Mostra esta mensagem de ajuda

Exemplos:
  $(basename "$0")                          # Usa ./skills do diretório atual
  $(basename "$0") -p                       # Faz git pull e linka ./skills
  $(basename "$0") ~/dev/agentic-forge/skills
EOF
}

# Processa os parâmetros
while [[ $# -gt 0 ]]; do
  case "$1" in
    -p|--pull)
      DO_PULL=true
      shift
      ;;
    -f|--force)
      BACKUP=false
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    -*)
      echo "❌ Opção desconhecida: $1" >&2
      usage
      exit 1
      ;;
    *)
      SOURCE_DIR="$1"
      shift
      ;;
  esac
done

# Converte para caminho absoluto
if [[ ! -d "$SOURCE_DIR" ]]; then
  echo "❌ Erro: O diretório '$SOURCE_DIR' não existe." >&2
  exit 1
fi
SOURCE_DIR="$(cd "$SOURCE_DIR" && pwd)"

# Executa git pull se solicitado
if [[ "$DO_PULL" == true ]]; then
  REPO_ROOT="$(git -C "$SOURCE_DIR" rev-parse --show-toplevel 2>/dev/null || true)"
  if [[ -n "$REPO_ROOT" ]]; then
    echo "🔄 Atualizando repositório em $REPO_ROOT..."
    git -C "$REPO_ROOT" pull
  else
    echo "⚠️  Aviso: '$SOURCE_DIR' não está dentro de um repositório Git. Pulando git pull."
  fi
fi

# Garante que as pastas de destino existem
for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
done

# Evita erro caso a pasta skills esteja vazia
shopt -s nullglob
SKILLS=("$SOURCE_DIR"/*)
shopt -u nullglob

if [[ ${#SKILLS[@]} -eq 0 ]]; then
  echo "⚠️  Nenhuma skill encontrada em $SOURCE_DIR."
  exit 0
fi

# Detecta se está rodando em ambiente Windows (Git Bash / MSYS2 / Cygwin)
IS_WINDOWS=false
case "$(uname -s 2>/dev/null || echo "")" in
  MINGW*|MSYS*|CYGWIN*)
    IS_WINDOWS=true
    ;;
esac

# Cria os links simbólicos (ou Directory Junctions no Windows)
for skill in "${SKILLS[@]}"; do
  # Ignora arquivos soltos se você quiser linkar apenas diretórios
  [[ ! -d "$skill" ]] && continue

  nome="$(basename "$skill")"

  for target in "${TARGETS[@]}"; do
    destino="$target/$nome"

    # Se existir e NÃO for um link simbólico/junction (ou seja, é uma pasta/arquivo real)
    if [[ -e "$destino" && ! -L "$destino" ]]; then
      if [[ "$BACKUP" == true ]]; then
        mv "$destino" "${destino}.bak.$(date +%Y%m%d%H%M%S)"
        echo "📦 Backup criado para pasta existente: $destino"
      else
        rm -rf "$destino"
      fi
    fi

    if [[ "$IS_WINDOWS" == true ]]; then
      if [[ -L "$destino" ]]; then
        cmd.exe //c rmdir "$(cygpath -w "$destino")" >/dev/null 2>&1 || rm -f "$destino"
      fi
      cmd.exe //c mklink //J "$(cygpath -w "$destino")" "$(cygpath -w "$skill")" >/dev/null
    else
      ln -sfn "$skill" "$destino"
    fi
  done

  echo "✅ Skill linkada: $nome"
done

echo "🎉 Sincronização concluída!"

