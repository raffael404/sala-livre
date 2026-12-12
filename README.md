# Sala Livre

API de reserva de salas de reunião. O objetivo central é **impedir que duas pessoas reservem a mesma sala no mesmo horário**, inclusive sob requisições simultâneas.

**Stack:** Python 3.13 · FastAPI · Pydantic v2 · SQLAlchemy 2 · Alembic · PostgreSQL 17 · pytest · uv · ruff · Docker Compose

---

## Como rodar

### Com Docker (recomendado)

```bash
docker compose up --build
```

Esse comando sobe o PostgreSQL e a API, e aplica as migrations automaticamente na inicialização.

- **Swagger (documentação interativa):** http://localhost:8000/docs
- **Health check:** http://localhost:8000/health

Para criar dados de exemplo (usuários e salas), com a aplicação no ar:

```bash
docker compose exec app sala-livre seed
```

| Usuário | Senha | Papel |
|---|---|---|
| `admin@exemplo.com` | `admin12345` | admin |
| `usuario@exemplo.com` | `usuario123` | user |

No Swagger, use `POST /auth/login`, copie o `access_token` e clique em **Authorize**.

Para criar um administrador com outros dados: `docker compose exec app sala-livre criar-admin --nome "Fulano" --email fulano@empresa.com`. A senha é pedida no terminal.

### Sem Docker para a API (desenvolvimento)

Pré-requisitos: [uv](https://docs.astral.sh/uv/) e um PostgreSQL. O banco pode vir do próprio compose, com `docker compose up -d db`.

```bash
cp .env.example .env          # e defina um JWT_SECRET próprio
uv sync
uv run alembic upgrade head
uv run uvicorn sala_livre.main:app --reload
```

## Como rodar os testes

```bash
docker compose up -d db       # os testes usam um PostgreSQL real
uv run pytest
```

- Os testes **criam e usam um banco separado**, o `sala_livre_test`, e aplicam nele as **mesmas migrations** de produção. Os dados de desenvolvimento nunca são tocados.
- Cada teste começa com as tabelas vazias.
- Para apontar para outro servidor, defina `TEST_DATABASE_URL`.
- Lint e formatação: `uv run ruff check .` e `uv run ruff format --check .`

O pipeline de CI (`.github/workflows/ci.yml`) roda lint, formatação e testes a cada push, com um PostgreSQL como serviço.

### O que os testes cobrem

| Arquivo | Tipo | Conteúdo |
|---|---|---|
| `test_regras_reserva.py` | unitário, sem banco | Limites exatos de R2 a R7 (30 min e 4 h, 07:00 e 20:00, 1 h de antecedência, fuso) |
| `test_reservas_api.py` | integração (HTTP + banco) | Cada regra de R1 a R7 pela API, visibilidade entre usuários, filtros, paginação e disponibilidade |
| `test_concorrencia.py` | integração | **R1 sob concorrência:** 8 threads, cada uma com sua conexão, reservam o mesmo horário ao mesmo tempo, e só 1 reserva é criada. Também verifica que o **banco** rejeita sobreposição mesmo sem passar pelo service. |
| `test_disponibilidade.py` | unitário | Algoritmo de intervalos livres (sobrepostos, contidos, encostados, fora de ordem) |
| `test_auth_api.py`, `test_salas_api.py` | integração | Cadastro, login, papéis, CRUD de salas |
| `test_erros.py` | integração, sem banco | Formato padronizado de erro (400, 401, 404, 405, 422, 500) |

O teste de concorrência foi validado também em sentido inverso: **com a constraint removida, ele falha**, porque as 8 reservas sobrepostas são criadas.

---

## Endpoints

A documentação completa, com schemas e os erros possíveis de cada rota, está no Swagger (`/docs`).

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| POST | `/auth/registro` | público | Cadastro (sempre com papel `user`) |
| POST | `/auth/login` | público | Devolve o JWT |
| GET | `/auth/me` | autenticado | Usuário do token |
| GET | `/salas?ativa=&pagina=&tamanho=` | autenticado | Lista salas, com paginação |
| GET | `/salas/{id}` | autenticado | Detalhe da sala |
| POST | `/salas` | admin | Cria sala |
| PATCH | `/salas/{id}` | admin | Edita ou desativa (`{"ativa": false}`) |
| GET | `/salas/{id}/disponibilidade?data=AAAA-MM-DD` | autenticado | Intervalos livres do dia |
| POST | `/reservas` | autenticado | Cria reserva |
| GET | `/reservas?sala_id=&usuario_id=&de=&ate=&pagina=&tamanho=` | autenticado | `user` vê as próprias reservas; `admin` vê todas e pode filtrar |
| GET | `/reservas/{id}` | autenticado | Detalhe da reserva |
| POST | `/reservas/{id}/cancelar` | autenticado | Cancela a reserva (muda o status, não apaga) |

### Formato de erro

Todos os erros, inclusive os de validação, de rota inexistente e os 500, têm o mesmo formato:

```json
{
  "codigo": "validacao",
  "mensagem": "Dados de entrada inválidos",
  "detalhes": [{ "campo": "body.fim", "mensagem": "Input should have timezone info" }]
}
```

| Status | `codigo` | Quando |
|---|---|---|
| 400 | `json_invalido` | Corpo não é um JSON válido |
| 401 | `nao_autenticado` | Token ausente, inválido ou expirado; login incorreto |
| 403 | `proibido` | Usuário comum em rota de admin |
| 404 | `nao_encontrado` | Recurso inexistente, ou reserva de outro usuário |
| 409 | `conflito` | Conflito com o **estado atual**: R1, R5, R6, R7, nome ou email duplicado |
| 422 | `validacao` | Entrada malformada (tipos, campos obrigatórios, datas sem fuso) |
| 422 | `regra_de_negocio` | Entrada bem formada, mas inválida **por si só**: R2, R3, R4 |
| 500 | `erro_interno` | Erro inesperado. Não expõe detalhes; o traceback vai para o log do servidor. |

---

## Regras de negócio: onde cada uma é garantida

| Regra | Onde | Status |
|---|---|---|
| **R1** sem sobreposição | **Exclusion constraint no PostgreSQL** (ver abaixo) | 409 |
| **R2** sem horário no passado | `regras_reserva.validar_inicio_no_futuro` | 422 |
| **R3** de 30 min a 4 h | `regras_reserva.validar_duracao` | 422 |
| **R4** entre 07:00 e 20:00, no mesmo dia | `regras_reserva.validar_horario_de_funcionamento`, no fuso `America/Sao_Paulo` | 422 |
| **R5** no máximo 3 reservas ativas futuras | `regras_reserva.validar_limite_de_reservas_futuras` + `SELECT ... FOR UPDATE` na linha do usuário | 409 |
| **R6** cancelamento com 1 h de antecedência | `regras_reserva.validar_cancelamento` (vale também para admin) | 409 |
| **R7** sala inativa não aceita reservas | `regras_reserva.validar_sala_ativa` | 409 |

Cada regra de R2 a R7 é uma **função pura** em `services/regras_reserva.py`. Elas não acessam banco nem relógio, e recebem o "agora" como parâmetro, o que permite testar os limites exatos sem infraestrutura. O "agora" da aplicação vem de `core/relogio.py`, que os testes substituem por um instante fixo.

## Concorrência da R1

**O problema.** Verificar com um `SELECT` se o horário está livre e depois fazer o `INSERT` não funciona sob concorrência. Duas requisições simultâneas fazem o `SELECT` ao mesmo tempo, as duas veem o horário livre, e as duas inserem. Também não adianta bloquear linhas com `SELECT ... FOR UPDATE`: a reserva conflitante **ainda não existe**, e não dá para bloquear uma linha que não existe.

**A solução: a regra vive no banco.** A tabela `reservas` tem uma *exclusion constraint* do PostgreSQL:

```sql
ALTER TABLE reservas ADD CONSTRAINT ex_reservas_sem_sobreposicao
  EXCLUDE USING gist (sala_id WITH =, tstzrange(inicio, fim, '[)') WITH &&)
  WHERE (status = 'ativa');
```

Em português: não podem existir duas linhas com o **mesmo `sala_id`** (`=`) cujos intervalos **se sobreponham** (`&&`), considerando apenas reservas **ativas**.

- O intervalo `[)` é fechado no início e aberto no fim. Assim, 10:00–11:00 e 11:00–12:00 **não** se sobrepõem, e reservas encostadas são permitidas.
- O `WHERE status = 'ativa'` faz com que reservas canceladas liberem o horário.
- A extensão `btree_gist` é necessária para usar `=` sobre um inteiro em um índice GiST. Ela é criada na própria migration.

**Por que isso resolve a concorrência.** A constraint é verificada pelo PostgreSQL no momento do `INSERT`, usando o índice. Se duas transações inserem reservas conflitantes ao mesmo tempo, a segunda **espera** a primeira terminar. Se a primeira confirmar, a segunda falha com violação de constraint. Não existe janela entre "verificar" e "inserir", porque as duas coisas são uma operação só do banco. A aplicação captura o `IntegrityError`, confere o nome da constraint e responde **409**.

**Demonstração.** Além do teste automatizado, `scripts/teste_concorrencia.py` dispara N requisições HTTP simultâneas, de N usuários diferentes, contra a API rodando:

```
$ uv run python scripts/teste_concorrencia.py 10 --n 20
20 usuários reservando a sala 10 em 2026-12-13T10:00:00-03:00:
  1x HTTP 201: reserva criada
  19x HTTP 409: A sala já possui uma reserva neste horário
```

Para comparação: durante o desenvolvimento, uma versão "ingênua" (verificação em Python antes do `INSERT`, sem a constraint) deixou passar **4 reservas sobrepostas em 4 requisições simultâneas**.

**Alternativas consideradas e descartadas:**
- **Isolamento `SERIALIZABLE`.** Funciona, mas obriga a tratar falhas de serialização com retry em toda transação, e a garantia fica dependente da configuração da sessão, não do schema.
- **`SELECT ... FOR UPDATE` na linha da sala.** Serializa todas as reservas de uma sala, inclusive as que não conflitam. Além disso, só protege quem lembrar de pegar o lock. A constraint protege **qualquer** escrita, até um `INSERT` manual.
- **Advisory locks.** Mesma limitação: dependem de disciplina no código.

**A R5 também tem uma corrida.** Um usuário poderia disparar 4 requisições simultâneas e passar do limite de 3 reservas futuras. Como "contar reservas" não cabe em uma constraint, a criação de reserva faz `SELECT ... FOR UPDATE` na **linha do usuário** antes de contar. Requisições do mesmo usuário ficam serializadas, e as de usuários diferentes não se bloqueiam.

---

## Arquitetura

```
src/sala_livre/
├── api/            # rotas HTTP (FastAPI), dependências de autenticação e tratadores de erro
├── schemas/        # modelos Pydantic de entrada e saída (validação e contrato da API)
├── services/       # casos de uso e regras de negócio
├── repositories/   # consultas ao banco (SQLAlchemy)
├── models/         # tabelas (SQLAlchemy ORM)
└── core/           # configuração, banco, segurança (JWT/bcrypt), exceções, relógio
migrations/         # Alembic (schema versionado)
tests/
```

- **Camadas:** `api → services → repositories → models`. As rotas só traduzem HTTP: recebem schemas, chamam um service e devolvem um schema. As regras ficam nos services e não conhecem HTTP. Elas lançam exceções de domínio (`ConflitoError`, `NaoEncontradoError`...), que um tratador central converte em status e corpo padronizados.
- **Repositories como funções de módulo**, não classes: não há estado a guardar, e a sessão do banco é passada explicitamente.
- **Sessão por requisição** via dependência do FastAPI (`get_session`), com o commit feito no service.
- **Rotas síncronas (`def`):** o driver de banco é síncrono, e o FastAPI executa rotas `def` em um pool de threads. Usar `async` sem um driver assíncrono bloquearia o event loop.

## Decisões

- **422 ou 409.** O 422 é usado quando a requisição é inválida **por si só**: o mesmo corpo seria sempre rejeitado (R2, R3, R4). O 409 é usado quando ela conflita com o **estado atual** do sistema e poderia ser aceita em outro momento (R1, R5, R6, R7, duplicidades).
- **Reserva de outro usuário retorna 404, não 403.** Assim a API não revela que a reserva existe.
- **R6 vale também para o admin.** O enunciado diz "admin cancela qualquer uma", o que interpretei como permissão sobre **de quem** é a reserva, não como uma exceção à regra de antecedência.
- **Fuso horário.** A R4 (07:00–20:00) é avaliada no fuso da empresa (`America/Sao_Paulo`, configurável). A API **exige** horários com fuso (`2027-03-11T10:00:00-03:00` ou `...Z`). Um horário sem fuso é ambíguo e é rejeitado com 422. No banco, tudo fica em `timestamptz`.
- **Cancelamento é `POST /reservas/{id}/cancelar`**, não `DELETE`: o registro não é apagado (o status muda para `cancelada` e `cancelada_em` é registrado), e `DELETE` sugeriria remoção.
- **Salas não são apagadas, só desativadas** (`PATCH {"ativa": false}`). Reservas existentes continuam válidas.
- **Cadastro público sempre cria `user`.** Um campo `papel` enviado no corpo é ignorado. Administradores são criados pela linha de comando (`sala-livre criar-admin`), para que ninguém se autopromova pela API.
- **R5 conta reservas ativas com início no futuro.** Uma reserva em andamento não conta mais.
- **Disponibilidade:**
  - Devolve os trechos livres entre 07:00 e 20:00 no fuso da empresa.
  - Para o dia de hoje, começa no horário atual, porque horários passados não podem ser reservados.
  - Dia passado e sala inativa devolvem uma lista vazia.
  - Trechos menores que 30 minutos **são** devolvidos: o endpoint responde "o que está livre", não "o que é reservável".
- **Login com email inexistente ou senha errada devolve a mesma mensagem**, para não permitir descobrir quais emails estão cadastrados.
- **Senhas com bcrypt.** O bcrypt só considera os primeiros 72 bytes da senha, então senhas maiores são rejeitadas no cadastro em vez de truncadas silenciosamente.
- **Nomes do domínio em português** (`Sala`, `Reserva`, `regras_reserva`), seguindo a linguagem do enunciado e do negócio.

## Trade-offs aceitos conscientemente

- **Acoplamento ao PostgreSQL.** A exclusion constraint com `tstzrange` e `btree_gist` não existe em MySQL ou SQLite. Aceitei isso em troca de uma garantia de R1 feita pelo banco, que é o requisito mais importante do desafio.
- **Mensagens de validação do Pydantic em inglês** ("Field required"). As mensagens das regras de negócio estão em português. Traduzir todas exigiria mapear dezenas de tipos de erro do Pydantic.
- **Um `codigo` de erro por tipo, não por regra.** R1 e R5 devolvem ambos `conflito`, diferenciados pela `mensagem`. Se um cliente precisasse reagir de forma diferente a cada regra, a evolução seria passar códigos específicos.
- **Formato de erro próprio em vez do RFC 9457 (Problem Details).** É mais simples para uma API interna. O RFC seria a escolha para uma API pública.
- **Migrations aplicadas na inicialização do container.** É prático para avaliação. Em produção, com várias réplicas, seria um passo separado do deploy.
- **JWT sem refresh token nem revogação.** O token expira em 60 minutos (configurável). Desativar um usuário não invalida tokens já emitidos.
- **Testes de integração com PostgreSQL real, não SQLite em memória.** São mais lentos (cerca de 20 s), mas a R1 depende de recursos do PostgreSQL, e testá-la em outro banco não provaria nada.

## O que ficou de fora e o que eu faria com mais tempo

- **Bônus não implementados:**
  - Logs estruturados (JSON): o health check existe, mas não verifica o banco.
  - Rate limiting no login.
  - Cache da disponibilidade.
  - Deploy público.
  - Frontend.
- **Rate limiting no login:** um limite por IP e por email (por exemplo, com Redis), devolvendo 429.
- **Horário de funcionamento configurável no banco:**
  - Hoje a janela de 07:00 às 20:00 da R4 é uma constante no código (`HORA_ABERTURA` e `HORA_FECHAMENTO` em `regras_reserva.py`), e mudá-la exige um novo deploy.
  - O ideal seria guardá-la no banco, editável por um admin, e eventualmente por sala ou por dia da semana (por exemplo, um auditório que abre mais tarde ou o sábado com horário reduzido).
  - A mesma ideia vale para os outros limites hoje fixos: duração mínima e máxima (R3), limite de reservas futuras (R5) e antecedência do cancelamento (R6).
  - As funções de regra continuariam puras: o service leria a configuração e a passaria como parâmetro, assim como já faz com o "agora".
  - Mudar o horário valeria só para novas reservas. As reservas existentes fora da nova janela continuariam válidas, como acontece com as salas desativadas.
- **Cache de disponibilidade:** cache por `(sala, dia)`, invalidado na criação ou no cancelamento de reservas daquela sala e daquele dia, e com expiração curta, porque o "agora" muda o resultado do dia corrente.
- **Health check de prontidão** (`/health/ready`), executando `SELECT 1` no banco.
- **Gestão de usuários:** promover ou desativar usuários, troca de senha.
- **Paginação por cursor** para listagens grandes de reservas.

## Uso de IA

Usei o **Claude (Anthropic)** como tutor e par de programação ao longo de todo o desafio. Eu não conhecia Python antes deste projeto (minha experiência é com Java).

- **Aprendizado:** a IA conduziu o projeto em etapas, explicando a sintaxe e as convenções de Python, FastAPI, SQLAlchemy, Alembic e pytest, com comparações com Java e Spring.
- **Desenho:** a escolha da stack, a estratégia da R1 (exclusion constraint) e a da R5 (lock na linha do usuário) foram propostas pela IA e discutidas comigo antes da implementação.
- **Código:** na maior parte das etapas, a IA forneceu o código com explicações linha a linha. Eu o incorporei ao projeto, executei, testei manualmente e tirei as dúvidas antes de seguir. Algumas partes foram implementadas por mim como exercícios e revisadas pela IA, por exemplo:
  - a dependência `exigir_admin`
  - o filtro `ativa` das salas
  - a consulta de reserva por id
  - o algoritmo `calcular_intervalos_livres`, em que a revisão encontrou um bug com intervalos contidos e um teste novo foi adicionado
- **Reta final:** por causa do prazo, a IA escreveu diretamente:
  - a documentação dos erros no Swagger
  - a suíte de testes de integração e concorrência
  - Dockerfile e compose, CI e seed
  - o rascunho deste README

  Revisei esse material e me preparei para explicar cada parte.
