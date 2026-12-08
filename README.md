# API Mostra de Cursos — AEC UEMG



API RESTful desenvolvida em **Flask** e **PostgreSQL** para o gerenciamento da Mostra de Cursos da UEMG (Unidade Carangola), contemplando cadastro de cursos, locais, visitantes (com adequação à LGPD), atividades e inscrições.



---



## Tecnologias Utilizadas



- **Python 3.11+ / Flask**

- **PostgreSQL 16** + **SQLAlchemy** + **Flask-Migrate (Alembic)**

- **Marshmallow** (validação e serialização)

- **Flask-JWT-Extended** (autenticação)

- **Flasgger** (documentação interativa Swagger)

- **Pytest** (testes automatizados)

- **Docker** e **Docker Compose**



---



## Modelagem do Banco de Dados



![Modelagem do Banco de Dados](docs/modelo_simulado.png)



> As 6 tabelas (`usuario`, `curso`, `local`, `visitante`, `atividade`, `inscricao`) já estão modeladas em `app/models.py` e com a migration inicial pronta.



---



## Como Rodar o Projeto Localmente



1. **Clone o repositório e acesse a pasta:**

   ```bash

   git clone <url-do-repositorio>

   cd <pasta-do-projeto>

   ```



2. **Crie o arquivo `.env` a partir do exemplo:**

   ```bash

   cp .env.example .env

   ```



3. **Suba os containers com Docker:**

   ```bash

   docker compose up -d --build

   ```



4. **Aplique as migrations e popule o banco de dados:**

   ```bash

   docker compose exec web flask db upgrade

   docker compose exec web python seed.py

   ```



5. **Acesse a aplicação:**

   - Health Check: `http://localhost:5000/health`

   - Documentação Swagger: `http://localhost:5000/apidocs/`

   - Login padrão (seed): `admin@uemg.br` / `Admin123`



---



## Guia Rápido para Implementar seu CRUD



Cada integrante é responsável por **1 tabela** definida no GitHub Projects. Como os models e o seed já existem, ninguém depende de outro colega para começar.



### O que você deve criar/editar

1. **Schema** (`app/schemas/<entidade>_schema.py`): validação dos campos de entrada com Marshmallow.

2. **Rotas** (`app/routes/<entidade>_routes.py`): Blueprint com o CRUD completo (`GET`, `GET/<id>`, `POST`, `PUT`/`PATCH`, `DELETE`), proteção com `@jwt_required()` nas rotas indicadas no card e docstrings do Swagger.

3. **Testes** (`tests/test_<entidade>.py`): usando as fixtures já prontas em `tests/conftest.py` (`client`, `db_session` e `admin_token_headers`).

4. **Registro do Blueprint** (`app/__init__.py`): importar e registrar o seu blueprint na área indicada pelo `# TODO`.



### Dicas importantes

- **Não altere `app/models.py` nem a pasta `migrations/`** sem alinhar antes com o grupo (evita quebrar o banco de todo mundo).

- **Use a rota `app/routes/auth_routes.py` como referência** de estrutura, tratamento de `ValidationError` (`400`) e formato de docstring do Swagger.

- **Testando no Swagger:** faça `POST /api/login`, copie o `access_token`, clique em **Authorize** no topo do `/apidocs/` e cole no formato `Bearer <seu_token>`.

- **Rode os testes sempre dentro do container:**

  ```bash

  docker compose exec web pytest -v

  ```

- **Atenção aos status HTTP:**

  - `200` (OK) / `201` (Criado)

  - `400` (Erro de validação / regra de negócio)

  - `401` (Sem token JWT)

  - `404` (Registro não encontrado)

  - `409` (Conflito / dado duplicado / vínculo existente)



---



## Fluxo de Git e Como Abrir um Pull Request (PR)



Siga o padrão de commits definido em [`docs/padrao_de_commits.md`](docs/padrao_de_commits.md).



1. **Atualize sua branch principal antes de começar:**

   ```bash

   git checkout main

   git pull origin main

   ```



2. **Crie uma branch exclusiva para a sua tarefa:**

   ```bash

   git checkout -b feat/crud-cursos

   ```



3. **Faça commits pequenos e descritivos:**

   ```bash

   git add .

   git commit -m "feat(cursos): adiciona schema, rotas CRUD e testes"

   ```



4. **Antes de subir, confira se todos os testes passam:**

   ```bash

   docker compose exec web pytest -v

   ```



5. **Envie sua branch para o GitHub:**

   ```bash

   git push -u origin feat/crud-cursos

   ```



6. **Abra o Pull Request no GitHub:**

   - Acesse o repositório e clique em **Compare & pull request**.

   - Confira se a base do PR está correta (`main` ou `dev`, conforme combinado).

   - Na descrição do PR, informe:

     - Qual card/issue está fechando (ex.: `Closes #1`).

     - Quais rotas foram criadas.

     - Confirmação de que o `pytest` passou.

   - Aguarde a revisão antes de fazer o merge. **Nunca dê `push` direto na `main`.**