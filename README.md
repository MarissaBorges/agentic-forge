<!-- BADGES -->

<p align="center">
  <img src="https://img.shields.io/badge/Status-Est%C3%A1vel-brightgreen?style=for-the-badge" alt="Status: Estável">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3670A0?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Antigravity-Compatible-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Antigravity Compatible">
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License: MIT">
  <img src="https://img.shields.io/badge/Showcase%20Score-65%2F100-brightgreen?style=for-the-badge" alt="Showcase Quality Score: 65/100">
</p>

<h1 align="center">Agentic Forge ⚒️</h1>

<p align="center">
  <strong>Repositório central de habilidades modulares, runbooks de engenharia e ferramentas de governança para agentes de inteligência artificial autônomos.</strong>
</p>

<p align="center">
  <a href="#-visão-geral">Visão Geral</a> •
  <a href="#️-catálogo-de-skills">Catálogo de Skills</a> •
  <a href="#-destaque-showcase-engineer">Showcase Engineer</a> •
  <a href="#-destaque-session-manager">Session Manager</a> •
  <a href="#-estrutura-do-repositório">Estrutura</a> •
  <a href="#-como-instalar-e-usar-no-antigravity">Como Usar</a> •
  <a href="#-testes-e-verificação">Testes</a> •
  <a href="#-licença">Licença</a> •
  <a href="#-colaboradores">Colaboradores</a>
</p>

---

## 🧭 Visão Geral

O **Agentic Forge** é o laboratório e repositório de habilidades (*skills*) desenvolvidas para expandir o raciocínio, a segurança e a capacidade operacional de agentes autônomos (como Google Antigravity e assistentes compatíveis com o ecossistema Gemini CLI).

Cada habilidade contida neste ecossistema é projetada com quatro pilares inegociáveis:
1. **Engenharia Defensiva:** Operação em modo estritamente *read-only* por padrão, sem efeitos colaterais silenciosos.
2. **Aprovação por Etapas (Human-in-the-loop):** Ações com impacto relevante exigem autorização explícita.
3. **Degradação Segura:** Ausência de ferramenta ou contexto incompleto resulta em `NOT RUN`, nunca em falso positivo de conformidade.
4. **Independência Operacional:** Scripts nativos construídos prioritariamente sobre a biblioteca padrão do Python, sem dependências externas obrigatórias.

---

## 🗂️ Catálogo de Skills

| Skill | Versão | Status | Descrição | Diretório |
|---|---|---|---|---|
| **[Showcase Engineer](#-destaque-showcase-engineer)** | `v1.0.0` | 🟢 Estável | Audita, prepara, sanitiza e gera showcases públicos de projetos no GitHub com controle rigoroso de propriedade intelectual e segredos. | [`skills/showcase-engineer`](./skills/showcase-engineer) |
| **[Session Manager](#-destaque-session-manager)** | `v1.2.0` | 🟢 Estável | Agente autônomo, adaptativo e multiplataforma para recuperação de contexto, rastreamento de tarefas com agrupamento por arquivo (`task batches`), handoffs, ADRs, compactação com orçamentos de tamanho, diagnóstico de performance e auditoria de integridade. | [`skills/session-manager`](./skills/session-manager) |

---

## 🌟 Destaque: Showcase Engineer

A primeira habilidade integrada à forja é a **Showcase Engineer** (`showcase-engineer`).

Projetada para desenvolvedores e pesquisadores que desejam demonstrar suas criações profissionalmente sem incorrer no erro de expor código de produção, credenciais, histórico sujo ou infraestrutura sensível de clientes/empresas.

### 🛡️ Matriz de Auditoria e Portais de Validação

```mermaid
flowchart LR
    A["Descoberta & Escopo (Read-Only)"] --> B["Gate de Titularidade (Lei 9.609 & Contratos)"]
    B --> C["Auditoria Técnica & Segredos (Regex + Heurística)"]
    C --> D["Classificação de Conteúdo (A/B/C/D)"]
    D --> E["Staging & Sanitização"]
    E --> F["Auditoria de Docs & Score"]
    F --> G["Publicação Aprovada"]
```

### 📋 Capacidades do CLI Integrado

A skill inclui utilitário nativo em Python (`showcase.py`) com zero dependências externas:

```bash
# 1. Inspecionar volume e tipos de arquivo de um projeto
python skills/showcase-engineer/scripts/showcase.py inspect /caminho/do/projeto

# 2. Executar auditoria completa com cálculo de Quality Score
python skills/showcase-engineer/scripts/showcase.py audit /caminho/do/projeto

# 3. Auditoria estrutural de documentação e links internos
python skills/showcase-engineer/scripts/showcase.py validate-docs /caminho/do/projeto

# 4. Inspecionar referências e caminhos históricos no Git
python skills/showcase-engineer/scripts/showcase.py audit-git /caminho/do/projeto
```

### 📊 Sistema de Pontuação (Quality Score)

A avaliação segue pesos bem calibrados, onde verificações não executadas permanecem sem pontuação:
- **Segurança e Privacidade:** 30 pontos (rastreamento de credenciais, chaves e dados pessoais/LGPD).
- **Documentação e Links:** 20 pontos (README informativo, ausência de placeholders e consistência).
- **Evidência Técnica & Testes:** 20 pontos.
- **Apresentação Visual:** 15 pontos.
- **Reprodutibilidade & Estrutura:** 15 pontos (arquivos essenciais, setup e acessibilidade).

---

## 🧠 Destaque: Session Manager

A segunda habilidade integrada à forja é a **Session Manager** (`session-manager`).

Projetada como uma skill multiplataforma (Antigravity, Claude Code, Codex e outros agentes de codificação) para manter a continuidade de contexto em sessões longas sem forçar o carregamento do repositório inteiro, utilizando Markdown como fonte de verdade, índice SQLite reconstruível e histórico Git.

### 🔄 Fluxo Operacional e Módulos

```mermaid
flowchart LR
    A["Context Recovery (recover)"] --> B["Task Tracking (task)"]
    B --> C["Decision Tracking (decision)"]
    C --> D["Context Optimization (optimize)"]
    D --> E["Context Integrity (audit)"]
    E --> F["Session Handoff (handoff)"]
```

### 📋 Capacidades do CLI Integrado

A skill funciona via comandos slash (`/session-manager ...`) ou linguagem natural (PT-BR/EN) e inclui utilitário nativo em Python 3.10+ (`session_manager.py`) com zero dependências externas:

```bash
# 1. Inicializar arquivos do Session Manager no workspace
python -B skills/session-manager/scripts/session_manager.py init

# 2. Recuperar contexto atual (fatos, inferências e pendências)
python -B skills/session-manager/scripts/session_manager.py recover

# 3. Iniciar tarefa com arquivos-alvo e agrupar lotes por afinidade de arquivo
python -B skills/session-manager/scripts/session_manager.py task start "Investigar correspondência de itens" --file "src/llm.py:120-165"
python -B skills/session-manager/scripts/session_manager.py task batches

# 4. Registrar uma decisão arquitetural (ADR)
python -B skills/session-manager/scripts/session_manager.py decision record "Usar índice SQLite reconstruível"

# 5. Compactar contexto excedente, diagnosticar lentidão e auditar integridade
python -B skills/session-manager/scripts/session_manager.py compact --dry-run
python -B skills/session-manager/scripts/session_manager.py optimize "Slow query" --save-baseline
python -B skills/session-manager/scripts/session_manager.py audit --fix

# 6. Gerar snapshot verificado de handoff (SESSION.md)
python -B skills/session-manager/scripts/session_manager.py handoff
```

### 🛡️ Garantias de Design

- **Markdown como fonte de verdade, orçamentos de contexto e leitura cirúrgica:** `index.sqlite` é apenas cache local reconstruível (`index rebuild`), enquanto limites configuráveis de linhas/bytes/tokens, `compact` e `task batches` evitam inflar arquivos de contexto ou abrir arquivos gigantes inteiros para edições pontuais.
- **Autonomia com limites de segurança:** operações locais reversíveis são autônomas; ações destrutivas ou externas exigem aprovação explícita.
- **Preservação do workspace:** respeita instruções existentes (`AGENTS.md`, `CLAUDE.md`, etc.) e alterações não commitadas do usuário.
- **Execução segura:** scripts não executam comandos arbitrários de shell nem editam código-fonte do projeto.
- **Evidência sobre suposição:** dados ausentes são reportados explicitamente, nunca fabricados.

---

## 📁 Estrutura do Repositório

```text
agentic-forge/
├── .gitignore
├── LICENSE
├── README.md
├── sync_skills.ps1              # Sincroniza skills no Windows via Directory Junction (PowerShell)
├── sync_skills.sh               # Sincroniza skills via symlink/junction (Linux/macOS/Git Bash)
└── skills/
    ├── session-manager/
    │   ├── SKILL.md             # Contrato de instruções, roteador e módulos
    │   ├── README.md            # Documentação técnica específica da skill
    │   ├── CHANGELOG.md         # Histórico de versões
    │   ├── LICENSE
    │   ├── pyproject.toml
    │   ├── adapters/            # Adaptadores finos por plataforma
    │   ├── docs/                # Arquitetura e limites de segurança
    │   ├── templates/           # Modelos de SESSION.md, TASKS.md e ADRs
    │   ├── scripts/             # CLI nativo (session_manager.py, sm_*.py, validate_skill.py)
    │   └── tests/               # Suíte de testes unitários e de integração
    └── showcase-engineer/
        ├── SKILL.md             # Contrato de instruções e workflow do agente
        ├── README.md            # Documentação técnica específica da skill
        ├── checklists/          # Checklists operacionais de segurança e publicação
        ├── scoring/             # Critérios de pontuação e bloqueios obrigatórios
        ├── templates/           # Modelos de Threat Model, SBOM e relatórios
        ├── workflows/           # Procedimentos passo a passo
        └── scripts/             # CLI e suíte de validação em Python nativo
            ├── showcase.py
            ├── analyzers/
            ├── validators/
            └── tests/
```

---

## 🚀 Como Instalar e Usar no Antigravity

### Opção 1: Por Projeto (Workspace Local)
Copie a skill desejada para a pasta `.agents/skills/` do seu projeto:

```bash
mkdir -p .agents/skills
cp -r skills/showcase-engineer .agents/skills/
cp -r skills/session-manager .agents/skills/
```

### Opção 2: Globalmente na Máquina
Para disponibilizar as skills para qualquer projeto em seu ambiente local:

```bash
mkdir -p ~/.gemini/skills
cp -r skills/showcase-engineer ~/.gemini/skills/
cp -r skills/session-manager ~/.gemini/skills/
```

### Opção 3: Sincronização Automática (`sync_skills.sh` / `sync_skills.ps1`)
Os scripts [`sync_skills.sh`](./sync_skills.sh) (Linux/macOS/Git Bash) e [`sync_skills.ps1`](./sync_skills.ps1) (Windows PowerShell) criam links individuais de cada skill em `./skills` para os diretórios globais dos agentes suportados:
- **Antigravity / Gemini:** `~/.gemini/config/skills` (`%USERPROFILE%\.gemini\config\skills`)
- **Codex:** `~/.codex/skills` (`%USERPROFILE%\.codex\skills`)
- **Claude Code:** `~/.claude/skills` (`%USERPROFILE%\.claude\skills`)

> No Windows, ambos os scripts utilizam **Directory Junctions** (`New-Item -ItemType Junction` no PowerShell e `mklink /J` no Git Bash/MSYS2), funcionando **sem privilégios de Administrador**.

#### Linux / macOS / Windows (Git Bash)
```bash
# Dar permissão de execução (primeira vez, Linux/macOS)
chmod +x sync_skills.sh

# Sincronizar ./skills do diretório atual (faz backup .bak de pastas reais existentes)
./sync_skills.sh

# Atualizar o repositório com git pull antes de criar os links
./sync_skills.sh -p

# Remover pastas antigas no destino sem criar backup (.bak)
./sync_skills.sh -f

# Informar um caminho customizado para a pasta de skills
./sync_skills.sh /caminho/para/agentic-forge/skills
```

#### Windows (PowerShell)
```powershell
# Sincronizar .\skills do diretório atual (faz backup .bak de pastas reais existentes)
.\sync_skills.ps1

# Atualizar o repositório com git pull antes de criar os links
.\sync_skills.ps1 -Pull

# Remover pastas antigas no destino sem criar backup (.bak)
.\sync_skills.ps1 -Force

# Informar um caminho customizado para a pasta de skills
.\sync_skills.ps1 C:\dev\agentic-forge\skills
```

| Opção (`sh` / `ps1`) | Descrição |
|---|---|
| `-p`, `--pull` / `-Pull` | Executa `git pull` no repositório antes de criar os links. |
| `-f`, `--force` / `-Force` | Remove pastas antigas no destino sem criar backup (`.bak.<timestamp>`). |
| `-h`, `--help` / `-Help` | Exibe a ajuda de uso do script. |

O agente identificará as habilidades automaticamente através do arquivo `SKILL.md` e as ativará sob demanda conforme a tarefa solicitada (como criação/revisão de showcases ou gestão de sessão, tarefas, decisões e handoffs).

---

## 🧪 Testes e Verificação

Para executar a suíte de testes de cada skill:

```bash
# Showcase Engineer
python -m unittest discover -s skills/showcase-engineer/scripts/tests

# Session Manager
python -B -m unittest discover -s skills/session-manager/tests -v
python -B skills/session-manager/scripts/validate_skill.py
```

---

## 📄 Licença

Distribuído sob a licença **MIT**. Consulte o arquivo [LICENSE](./LICENSE) para obter detalhes.

---

## 🤝 Colaboradores

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/MarissaBorges">
        <img src="https://github.com/MarissaBorges.png?size=100" width="100px;" alt="Foto de Marissa Borges"/><br>
        <sub>
          <b>Marissa Borges</b>
        </sub>
      </a>
    </td>
  </tr>
</table>

---

<p align="center">
  <sub>Agentic Forge — Forja de habilidades modulares e governança para a era agêntica.</sub>
</p>
