<!-- BADGES -->

<p align="center">
  <img src="https://img.shields.io/badge/Status-Est%C3%A1vel-brightgreen?style=for-the-badge" alt="Status: Estável">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3670A0?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Multiplataforma-Antigravity%20%7C%20Claude%20%7C%20Codex-4285F4?style=for-the-badge" alt="Multiplataforma">
  <img src="https://img.shields.io/badge/AI%20Skill-Session%20Manager-6C5CE7?style=for-the-badge" alt="AI Skill: Session Manager">
</p>

<h1 align="center">Session Manager 🧠</h1>

<p align="center">
  <strong>Skill multiplataforma para gerenciar contexto de projeto, tarefas com agrupamento por arquivo, handoffs, decisões arquiteturais (ADRs), compactação e auditoria de integridade.</strong>
</p>

<p align="center">
  <a href="#-visão-geral">Visão geral</a> •
  <a href="#-início-rápido">Início rápido</a> •
  <a href="#-comandos">Comandos</a> •
  <a href="#-os-seis-módulos">Módulos</a> •
  <a href="#-orçamentos-de-contexto-e-leitura-cirúrgica">Orçamentos</a> •
  <a href="#-arquitetura-e-estrutura">Arquitetura</a> •
  <a href="#-como-executar">Como executar</a> •
  <a href="#-garantias-e-boas-práticas">Boas práticas</a> •
  <a href="#-colaboradores">Colaboradores</a>
</p>

---

## 📌 Visão geral

A **Session Manager** (`session-manager`) é uma skill multiplataforma para agentes autônomos de codificação projetada para manter a continuidade de projetos longos sem forçar o carregamento do repositório inteiro na janela de contexto.

- **Alvos:** Antigravity · Claude Code · Codex · outros agentes compatíveis
- **Persistência:** Markdown como fonte de verdade + índice SQLite reconstruível + histórico Git
- **Autonomia:** autônoma para operações locais reversíveis; aprovação explícita para ações destrutivas ou externas
- **Interação:** adaptativa (executa, planeja ou esclarece conforme ambiguidade e risco)

### Por que ela existe

Sessões longas de desenvolvimento perdem contexto entre chats e agentes, ou acabam inflando arquivos de resumo e consumindo a janela de contexto. A Session Manager torna o estado do projeto explícito, enxuto e portátil com orçamentos rígidos de tamanho, compactação automática e agrupamento de tarefas por afinidade de arquivo.

---

## 🚀 Início rápido

1. Copie `session-manager/` para o diretório de skills do seu agente (ex.: `.agents/skills/` ou `~/.gemini/skills/`) ou configure a descoberta da pasta.
2. Abra o projeto no agente de codificação.
3. Execute `/session-manager init` ou peça: *"Inicialize o Session Manager aqui."*
4. Inicie uma tarefa mapeando os arquivos-alvo: `/session-manager task start "<objetivo>" --file "<caminho[:linhas|#simbolo]>"`.
5. Antes de encerrar o chat, execute `/session-manager handoff`.

A sintaxe com barra (`/session-manager ...`) é interpretada pelo agente quando a skill está carregada. O registro nativo de comandos slash varia por plataforma; consulte [adapters/README.md](./adapters/README.md).

---

## 📋 Comandos

| Comando | Finalidade |
|---|---|
| `help` | Exibe comandos disponíveis e regras de segurança |
| `init` | Inspeciona o workspace e cria os arquivos ausentes do Session Manager |
| `recover` | Reconstrói o estado atual do projeto/sessão (fatos confirmados, inferências e lacunas) |
| `status` | Mostra branch, tarefas ativas e estado da sessão |
| `task start <descrição>` | Cria e inicia uma tarefa (suporta `--file <caminho[:linhas\|#simbolo]>`) |
| `task list` | Lista tarefas ativas, bloqueadas ou encerradas |
| `task show <id>` | Mostra detalhes completos, critérios de aceite e arquivos-alvo da tarefa |
| `task update <id> ...` | Atualiza status, progresso, evidências, bloqueios, arquivos-alvo (`--file`) ou links de decisão |
| `task batches [--active-only]` | Agrupa tarefas abertas por afinidade de arquivo em lotes de execução única e sinaliza arquivos grandes (`>300` linhas) para leitura cirúrgica |
| `task complete <id>` | Verifica critérios de aceite e conclui/arquiva a tarefa |
| `task cancel <id>` | Cancela uma tarefa registrando o motivo |
| `handoff` | Coleta estado de Git/tarefas/decisões e grava um snapshot enxuto e verificado em `SESSION.md` |
| `compact [--dry-run]` | Arquiva tarefas encerradas excedentes, apara históricos inflados e sinaliza arquivos acima do orçamento |
| `optimize <sintoma>` | Diagnostica lentidão ou sobrecarga de contexto com medições, planos SQL e baselines |
| `audit [--fix]` | Valida arquivos, links, segredos, ADRs, orçamentos de tamanho/tokens, contradições e drift do SQLite |
| `decision record <texto>` | Registra um ADR numerado, detecta conflitos e vincula tarefas/contexto |
| `decision list` | Lista os ADRs registrados |
| `decision show <id>` | Exibe o conteúdo completo de um ADR |
| `decision status <id> <status>` | Altera o status do ADR (`proposed`, `accepted`, `superseded`, `deprecated`) |
| `index rebuild` / `index query` | Reconstrói ou consulta o índice SQLite versionado |
| `route <texto>` | Classifica a intenção (slash ou linguagem natural) e a fronteira de risco |
| `adapter status` / `adapter install` | Inspeciona ou instala adaptadores finos de plataforma |

O roteador aceita aliases comuns e erros de digitação, incluindo `optmize` → `optimize` e `compac` → `compact`, além de linguagem natural em PT-BR e EN.

---

## 🧩 Os seis módulos

1. **Context Recovery (`recover`)** — recuperação seletiva de estado mínimo.
2. **Task Tracking (`task`)** — ciclo de vida de tarefas com mapeamento de arquivos e lotes por afinidade.
3. **Session Handoff (`handoff`)** — passagem de bastão concisa entre sessões e novos chats.
4. **Context Optimization (`optimize`)** — diagnóstico baseado em evidências antes de refatorações.
5. **Decision Tracking (`decision`)** — registro durável de ADRs com detecção de sobreposição.
6. **Context Integrity (`audit`)** — validação estrutural, segurança, orçamentos e sincronismo com SQLite.

Consulte [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) para detalhes de arquitetura e [docs/SAFETY.md](./docs/SAFETY.md) para a política de autonomia e aprovação.

---

## 📏 Orçamentos de contexto e leitura cirúrgica

Para garantir que os arquivos de contexto **economizem** tokens em vez de consumir a janela do modelo, o `config.json` impõe limites padrão:

| Artefato | Orçamento padrão | Aplicação |
|---|---|---|
| `PROJECT_CONTEXT.md` | `<= 180` linhas / `<= 10 KB` | Sinalizado por `recover`, `audit`, `optimize` e `compact` |
| `.session-manager/SESSION.md` | `<= 100` linhas / `<= 6 KB` | Seções limitadas no `handoff`; sinalizado em `recover`/`audit` |
| `.session-manager/TASKS.md` | `<= 180` linhas / `<= 10 KB` | Janela deslizante de 5 itens em progresso/evidência; arquiva automaticamente >5 tarefas encerradas |
| `.session-manager/decisions/*.md` | `<= 120` linhas / `<= 8 KB` | Sinalizado por `audit`, `optimize` e `compact` |
| Leitura combinada de recuperação | `<= 4500` tokens est. | Sinalizado quando `PROJECT_CONTEXT.md` + `SESSION.md` + `TASKS.md` excedem o teto |
| Leitura completa de código-fonte | `<= 300` linhas (`max_full_read_lines`) | `task batches` marca arquivos maiores com `surgical_read: true` |

---

## 🏗️ Arquitetura e estrutura

```text
session-manager/
├── SKILL.md            # Contrato de instruções, roteador, módulos e regras anti-bloat
├── README.md           # Documentação da skill
├── CHANGELOG.md        # Histórico de versões
├── LICENSE
├── pyproject.toml
├── adapters/           # Adaptadores finos (Antigravity, Claude Code, Codex, genérico)
├── docs/               # Arquitetura (ARCHITECTURE.md) e limites de segurança (SAFETY.md)
├── scripts/            # CLI determinístico (session_manager.py, sm_*.py, validate_skill.py)
├── templates/          # Modelos (PROJECT_CONTEXT.md, SESSION.md, TASKS.md, ADR.md, config.json)
└── tests/              # Suíte de testes unitários e de integração
```

---

## 💻 Como executar

A skill pode operar apenas com as ferramentas nativas do agente. Os scripts em Python 3.10+ (apenas biblioteca padrão, schema SQLite v3 reconstruível a partir do Markdown) oferecem operações determinísticas:

```bash
python -B scripts/session_manager.py init
python -B scripts/session_manager.py recover
python -B scripts/session_manager.py task start "Investigar correspondência de itens" --file "src/llm.py:120-165"
python -B scripts/session_manager.py task batches
python -B scripts/session_manager.py task list
python -B scripts/session_manager.py decision record "Usar índice SQLite reconstruível"
python -B scripts/session_manager.py handoff
python -B scripts/session_manager.py compact --dry-run
python -B scripts/session_manager.py optimize "Slow query" --save-baseline
python -B scripts/session_manager.py audit --fix
```

### Testes e validação

Execute a suíte nativa e a validação estrutural (usando `-B` para evitar artefatos `__pycache__`):

```bash
python -B -m unittest discover -s tests -v
python -B scripts/validate_skill.py
```

---

## 🔒 Garantias e boas práticas

### Garantias de design

- Markdown é a fonte de verdade; `index.sqlite` é apenas cache local reconstruível (`index rebuild`).
- Nenhuma operação destrutiva é executada silenciosamente.
- Instruções existentes do projeto (`AGENTS.md`, `CLAUDE.md`, etc.) e alterações do usuário são preservadas.
- Os scripts não executam comandos arbitrários de shell nem editam código-fonte da aplicação.
- Evidências ausentes são reportadas explicitamente, nunca fabricadas.

### Dicas e boas práticas

- **Comece toda sessão com `recover`:** evita ler o repositório inteiro; carrega apenas `SESSION.md`, `PROJECT_CONTEXT.md`, tarefas ativas e estado Git.
- **Mapeie arquivos-alvo no planejamento e use `task batches`:** informe `--file <caminho[:linhas|#simbolo]>` ao criar tarefas a partir de um plano, agrupe tarefas do mesmo arquivo em uma única passada com `task batches` e nunca abra arquivos maiores que `max_full_read_lines` (`300`) inteiros para edições pontuais.
- **Mantenha `SESSION.md` curto:** trate-o como passagem de bastão (`<= 100` linhas / `<= 6 KB`: tarefa atual, arquivos alterados, verificações, bloqueios e próximas 1–3 ações), nunca como enciclopédia do projeto.
- **Mantenha `PROJECT_CONTEXT.md` factual e destilado:** substitua itens obsoletos no lugar, atualize `Last verified` ao mudar stack ou fluxos e mova especificações longas ou logs para `.session-manager/notes/`.
- **Rode `compact` quando houver alerta:** arquiva sem perdas tarefas encerradas antigas em `.session-manager/archive/`, apara listas infladas e aponta arquivos que precisam de condensação.
- **Verifique critérios antes de `task complete`:** registre evidências concretas (`unittest`, `phpstan`, `curl`, etc.) antes de fechar tarefas.
- **Use `handoff` + novo chat em conversas longas:** quando um chat ficar longo ou ruidoso, aprove a sugestão de rodar `handoff` e abrir um novo chat com o prompt `/session-manager recover` gerado.
- **Execute `audit --fix` periodicamente:** detecta links quebrados, snapshots inflados, segredos acidentais e drift entre SQLite e Markdown.
- **Mantenha `index.sqlite` fora do Git:** ele é um cache local reconstruível.
- **Commite e dê push em alterações aprovadas com Conventional Commits:** sempre que uma alteração for aprovada, faça commit apenas dos arquivos do escopo usando Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`), execute `git push` após o commit ou lote de commits e informe os commits e o resultado do push ao usuário.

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
  <sub>Session Manager — documentação baseada no estado verificado da implementação.</sub>
</p>
