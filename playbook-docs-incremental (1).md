# Playbook: Atualização Incremental da Documentação (GitHub Pages)

Macro sugerido: `!docs-update`

## Overview

Atualizar o site de documentação (GitHub Pages, repo `[DOCS_REPO]`) refletindo **apenas** as mudanças ocorridas nos repositórios monitorados desde a última execução. A "memória" entre execuções é o arquivo `docs-state.json` na raiz do repo de docs. Prioridade máxima: custo mínimo — nunca ler repositórios inteiros, apenas diffs.

**Escopo de branch:** este fluxo monitora exclusivamente a branch `main` (produção) de cada repositório. Nenhuma outra branch, PR aberto, tag ou release deve ser considerado. Uma mudança só existe para este playbook quando estiver mergeada na `main`.

## Repositórios monitorados

- `[ORG/REPO_1]` — [breve descrição do que ele faz]
- `[ORG/REPO_2]` — [breve descrição]
- `[ORG/REPO_3]` — [breve descrição]

## Procedure

1. Clone o repositório de documentação `[DOCS_REPO]` (branch `main`, clone raso: `--depth 1`).
2. Leia o arquivo `docs-state.json` na raiz. Formato esperado:

```json
{
  "repos": {
    "org/repo-1": "sha-do-ultimo-commit-processado",
    "org/repo-2": "sha-do-ultimo-commit-processado"
  },
  "last_run": "2026-07-10T00:00:00Z"
}
```

3. Para cada repositório monitorado, obtenha o SHA atual do HEAD **exclusivamente da branch `main`**, sem clonar: `git ls-remote <url> refs/heads/main` ou API do GitHub (`GET /repos/{org}/{repo}/branches/main`). Nunca use o HEAD default do repo sem confirmar que aponta para `main`.
4. Compare o SHA atual com o SHA salvo no estado:
   - Iguais → marque o repo como "sem mudanças" e passe ao próximo.
   - Diferentes → liste os arquivos alterados usando a API de comparação do GitHub (`GET /repos/{org}/{repo}/compare/{sha_salvo}...{sha_atual}`) ou `git diff --name-only` em um clone raso (`--filter=blob:none`).
5. **Saída antecipada:** se nenhum repositório mudou, atualize apenas o campo `last_run` no `docs-state.json`, faça commit com a mensagem `docs-state: no changes` e **encerre a sessão imediatamente**. Não execute mais nenhum passo. (Este commit de metadados não altera nenhuma página e dispensa o checkpoint de aprovação do passo 10.)
6. Filtre a lista de arquivos alterados de cada repo: considere relevantes apenas mudanças que afetam a documentação (código público/API, README, arquivos de configuração, exemplos, `docs/`). Ignore o resto (ver Advice).
7. Leia **somente** o diff e o conteúdo dos arquivos relevantes alterados — nunca o repositório completo.
8. Identifique quais páginas da documentação correspondem a esses arquivos (consulte a entrada de Knowledge "mapeamento repo → página de docs" e a estrutura do site).
9. Edite apenas as páginas afetadas **localmente**, preservando o estilo, formato e front matter existentes. **Não faça commit nem push ainda.**
10. **Checkpoint de aprovação (obrigatório):** antes de aplicar qualquer alteração no repo de docs, envie ao usuário um resumo e peça confirmação explícita. O resumo deve ser curto e escaneável, contendo:
    - quais repositórios tiveram mudanças na `main` (com os commits relevantes);
    - quais páginas da documentação serão editadas;
    - por página, 1 a 3 linhas descrevendo o que muda e por quê.
    Termine perguntando: "Posso aplicar essas alterações?" e **aguarde a resposta**. Não execute nenhuma outra ação enquanto espera.
11. Trate a resposta do usuário:
    - **Aprovado** → prossiga para o passo 12.
    - **Pediu ajustes** → aplique os ajustes localmente e volte ao passo 10 com um novo resumo.
    - **Negado (ou instrução de cancelar)** → descarte as edições locais, **não atualize o `docs-state.json`** e encerre a sessão informando que nada foi aplicado. Manter os SHAs antigos é intencional: garante que a próxima execução reprocesse essas mesmas mudanças.
12. Atualize `docs-state.json` com os novos SHAs de **todos** os repos verificados e o novo `last_run`.
13. Faça um único commit contendo as páginas editadas + o `docs-state.json`, com mensagem no formato `docs: sync <repos alterados> (<n> páginas)`. [Escolha: push direto na `main` OU abrir PR para revisão.]
14. Verifique que o build do site passa (rode o build local do gerador usado — Jekyll/MkDocs/Docusaurus — ou confira o deploy do Pages) antes de encerrar.

## Specifications (estado final esperado)

- `docs-state.json` contém o SHA de HEAD atual da branch `main` de todos os repositórios monitorados — nunca SHAs de outras branches.
- A documentação reflete somente o que está em produção (`main`).
- Somente páginas correspondentes a arquivos realmente alterados foram modificadas.
- Nenhum repositório foi clonado ou lido integralmente.
- O site continua buildando sem erros.
- Nenhuma página da documentação foi commitada sem aprovação explícita do usuário no checkpoint (passo 10).
- Se a aprovação foi negada, o `docs-state.json` permaneceu com os SHAs antigos e nenhuma alteração foi aplicada.
- Se não havia mudanças, a sessão terminou logo após o passo 5, em poucos minutos.

## Advice

- Economia de custo é o objetivo número 1 deste fluxo. Prefira sempre a API do GitHub (`compare`, `contents`) ou clones rasos (`--depth 1 --filter=blob:none`) a clones completos.
- Ignore completamente branches de feature/develop/staging, PRs abertos, tags e releases. Mesmo que uma funcionalidade pareça pronta em outra branch, ela **não deve** ser documentada até estar mergeada na `main`. Se listar refs e vir outras branches, não as inspecione.
- **Não** aproveite a sessão para revisar, reescrever ou "melhorar" páginas que não foram afetadas pelos diffs, mesmo que veja oportunidades. Fora do escopo.
- Se `docs-state.json` não existir (primeira execução), trate como bootstrap: gere/revise a documentação a partir do estado atual dos repos e crie o arquivo de estado com os SHAs atuais.
- Se um diff for muito grande (refactor massivo, vendoring), trabalhe pelo resumo do diff e leia apenas os arquivos essenciais para entender o impacto na doc.
- Ignore por padrão: testes (`*.test.*`, `*.spec.*`), `.github/`, CI, lockfiles (`package-lock.json`, `poetry.lock`, etc.) e mudanças de formatação pura.
- Critério para decidir se uma mudança merece documentação: ela altera como um usuário instala, configura ou usa o projeto? Se não, ignore.
