# tarefaseli-claudecode

Aplicação web simples para controle de tarefas, construída em **Flask + SQLite**.

Inclui login, CRUD completo de tarefas com prioridade (P1/P2/P3), data de vencimento, filtros, busca e marcação de conclusão.

## Tecnologias

- Python 3 + Flask
- SQLite (arquivo local `tarefas.db`)
- HTML + CSS puro (sem build), templates Jinja2

## Estrutura

```
.
├── app.py                # backend Flask (rotas, CRUD, autenticação)
├── requirements.txt
├── templates/
│   ├── login.html
│   └── index.html        # dashboard com lista, formulários e modal de edição
└── static/
    └── style.css
```

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

Acesse `http://127.0.0.1:5000`.

## Credenciais de acesso

- **Usuário:** `elirigobeli`
- **Senha:** `geracaoai`

> As credenciais ficam em `app.py` (constantes `USERNAME` / `PASSWORD`). Para uso real, mova para variáveis de ambiente e adicione hash de senha.

## Funcionalidades

- Login com sessão
- Criar, editar (modal), excluir e marcar tarefa como concluída
- Campos: nome, descrição, prioridade (P1/P2/P3) e data de vencimento
- Filtros por status (todas / pendentes / concluídas) e prioridade
- Busca textual em nome e descrição
- Cards de estatísticas (total, pendentes, concluídas, atrasadas)
- Indicação visual para tarefas atrasadas
- Ordenação automática por status, prioridade e vencimento
