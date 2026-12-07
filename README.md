# FintechGuard

API FastAPI de atendimento financeiro com autenticação, tickets e agente de
IA. O projeto também reúne análise exploratória, classificador de intenções,
testes automatizados e documentação de segurança.

## Navegação

### Guias README do repositório

| Guia | Conteúdo |
|---|---|
| [Guia completo de execução](docs/guia_execucao.md) | Pré-requisitos, configuração, execução Docker/local, testes e agente TP5. |
| [Índice de evidências](docs/evidencias/README.md) | EDA, classificação, segurança, arquitetura e testes. |
| [Evidências TP5](docs/evidencias/tp5/README.md) | Evidências separadas de memória, ferramenta tipada e comportamento do agente. |
| [Pentest](Pentest/README.md) | Estado das verificações, limites das evidências e hipóteses para a próxima etapa. |
| [JWT — algorithm confusion](Pentest/README_JWT/README_ATK_ALGORITHM_CONFUSION.md) | Registro do teste de confusão de algoritmo JWT. |
| [JWT — HS256](Pentest/README_JWT/README_ATK_HS256_CRACK.md) | Avaliação documentada da resistência da chave HS256. |
| [JWT — algoritmo none](Pentest/README_JWT/README_ATK_JWT_NONE.md) | Registro da verificação de aceitação de token sem assinatura. |
| [Alembic](alembic/README) | Informação básica da configuração de migrações. |

### Relatórios

- [Relatório técnico completo do TP5](docs/relatorios/relatorio_tp5.md)
- [Relatório consolidado do projeto](docs/relatorios/relatorio_projeto.md)

### Documentação acadêmica e técnica

- [Formalização da classificação TP3](docs/tp3_formalizacao_classificacao.md)
- [Taxonomia dos dados](docs/data_taxonomy.md)
- [Planejamento TP2](docs/t2_planejamento.md)
- [Análise CIA](docs/CIA_FINTECHGUARD.md)
- [Evidências e escopo dos testes automatizados](docs/evidencias/testes.md)

## Começar

Para obter os pré-requisitos, configurar segredos, iniciar com Docker ou
executar localmente, consulte o [guia completo de execução](docs/guia_execucao.md).
O projeto recomenda Docker Compose para iniciar a API e o Redis.

```bash
cp .env.example .env
# Preencha SECRET_KEY e SESSION_SECRET em .env antes de iniciar.
docker compose up --build -d
```

A API fica em `http://localhost:8000`; a documentação OpenAPI fica em `/docs`.
Para instalar dependências e executar os testes localmente:

```bash
pip install -r requirements.txt
pytest -q
```

## Recursos principais

- `POST /auth/token`: autenticação JWT e rate limit.
- `GET/POST /tickets`: consulta e gestão de tickets do usuário autenticado.
- `POST /agent`: conversa autenticada, opcionalmente associada a um ticket
  próprio.
- `GET /agent/conversations`: lista paginada do histórico do usuário.
- `GET /agent/conversations/{conversation_id}`: abre mensagens de uma conversa
  própria.
- `POST /classify/`: classificação autenticada de intenção.

As rotas de histórico e associação validam a identidade do usuário. A API
rejeita IDs de tickets e conversas que não pertencem à conta autenticada.

## Classificador e agente

O modelo de classificação ativo é V3. Consulte o
[relatório de evidências e métricas](docs/evidencias/README.md) para resultados,
interpretação por classe e limitações dos dados sintéticos.

O agente TP5 possui memória SQLite entre execuções no script de demonstração.
As instruções de uso estão em [Evidências TP5](docs/evidencias/tp5/README.md);
use mensagens fictícias e nunca coloque credenciais no histórico ou nas
capturas.

## Pentest e limites das evidências

Os relatórios registram verificações de reconhecimento, autenticação,
autorização, injeção, validação de entradas e segurança HTTP. Alguns cenários
continuam pendentes, e resultados negativos valem somente para os casos
efetivamente executados. O export completo de alertas do OWASP ZAP não está no
repositório; o CSV disponível é histórico de requisições, não a lista de
findings.

Consulte o [guia de Pentest](Pentest/README.md) antes de interpretar os
resultados. Não execute testes contra sistemas fora do escopo autorizado.

## Estrutura

```text
router/                 Rotas FastAPI
models/                 Modelos SQLModel
fintechguard_agents/    Agentes, ferramentas e classificador
static/ templates/      Interface web
tests/                  Testes automatizados
docs/evidencias/        Evidências organizadas
docs/relatorios/        Relatórios TP5 e do projeto
data/                   Dados e armazenamento local
Pentest/                Relatórios e evidências de segurança
```
