# Índice de Documentação técnica — RACK+

Este diretório centraliza toda a documentação estratégica, técnica e de design do projeto. A nomenclatura dos arquivos segue o padrão definido no [Guia de Governança](./DOC_guia-de-governanca-e-padronizacao_v01.docx).

## Gestão e Planejamento

| # | Sigla | Arquivo | Descrição |
|---|-------|---------|-----------|
| 01 | `DOC` | [Guia de Governança](./DOC_guia-de-governanca-e-padronizacao_v02.docx) | Padrões de Git Flow, Commits, Siglas e Nomenclatura |
| 02 | `DOC` | [Cronograma de Sprints](./DOC_cronograma-sprints_v02.docx) | Planejamento temporal das entregas (Maio/Junho) |
| 03 | `DOC` | [Backlog Refinado](./DOC_backlog-refinado_v01.docx) | Histórias de Usuário (Stories) detalhadas do MVP |
| 04 | `DOC` | [Backlog de Tasks](./DOC_tasks_v04.docx) | Quebra técnica de tarefas por História de Usuário |

## Arquitetura e Design

| # | Sigla | Arquivo | Descrição |
|---|-------|---------|-----------|
| 05 | `BD` | [Diagrama de Dados (DER)](./BD_diagrama-entidade-relacionamento_v01.png) | Modelagem lógica do banco de dados (Salas, Racks, Devices) |
| 06 | `FE` | [Wireframes](./FE_wireframe_v01.pdf) | Protótipo de baixa fidelidade das interfaces do sistema |

---

# Nomenclatura de Arquivos

Todo arquivo na pasta `/docs` deve seguir o padrão  
```SIGLA_nome-do-arquivo-em-kebab-case_vXX.extensão```

**Exemplos:**
- `DOC_cronograma-sprints_v01.docx`
- `BD_diagrama-er_v02.png`
- `FE_wireframe-tela-login_v03.pdf`

---

# Siglas de Documentação (nome do arquivo em `/docs`)

| Sigla | Categoria | Descrição |
|-------|-----------|-----------|
| `DOC` | Documentação Geral | Planejamento, cronogramas, termos de abertura e atas |
| `BD` | Banco de Dados | Diagramas ER, dicionários de dados e scripts de inicialização |
| `API` | Backend / Interface | Documentação de endpoints, contratos JSON e autenticação |
| `FE` | Frontend | Wireframes, protótipos, guias de estilo e fluxogramas de tela |
| `SCR` | Scripts | Manuais e arquitetura do Agente Local (psutil) |
| `QA` | Qualidade | Planos de teste, relatórios de bugs e checklists de homologação |



