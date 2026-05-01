import sqlite3
from datetime import datetime, date
from functools import wraps
from pathlib import Path

from flask import (
    Flask, g, render_template, request, redirect,
    url_for, session, flash, jsonify
)

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "tarefas.db"

USERNAME = "elirigobeli"
PASSWORD = "geracaoai"

app = Flask(__name__)
app.secret_key = "troque-esta-chave-em-producao-2026"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tarefas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                descricao TEXT,
                prioridade TEXT NOT NULL CHECK (prioridade IN ('p1','p2','p3')),
                vencimento DATE NOT NULL,
                concluida INTEGER NOT NULL DEFAULT 0,
                criada_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("logged_in"):
        return redirect(url_for("index"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")
        if usuario == USERNAME and senha == PASSWORD:
            session["logged_in"] = True
            session["usuario"] = usuario
            return redirect(url_for("index"))
        flash("Usuário ou senha inválidos.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    db = get_db()
    filtro = request.args.get("filtro", "todas")
    prioridade = request.args.get("prioridade", "")
    busca = request.args.get("busca", "").strip()

    query = "SELECT * FROM tarefas WHERE 1=1"
    params = []

    if filtro == "pendentes":
        query += " AND concluida = 0"
    elif filtro == "concluidas":
        query += " AND concluida = 1"

    if prioridade in ("p1", "p2", "p3"):
        query += " AND prioridade = ?"
        params.append(prioridade)

    if busca:
        query += " AND (nome LIKE ? OR descricao LIKE ?)"
        params.extend([f"%{busca}%", f"%{busca}%"])

    query += """
        ORDER BY concluida ASC,
                 CASE prioridade WHEN 'p1' THEN 1 WHEN 'p2' THEN 2 ELSE 3 END,
                 vencimento ASC
    """
    tarefas = db.execute(query, params).fetchall()

    stats = db.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN concluida = 1 THEN 1 ELSE 0 END) AS concluidas,
            SUM(CASE WHEN concluida = 0 THEN 1 ELSE 0 END) AS pendentes,
            SUM(CASE WHEN concluida = 0 AND vencimento < DATE('now') THEN 1 ELSE 0 END) AS atrasadas
        FROM tarefas
        """
    ).fetchone()

    return render_template(
        "index.html",
        tarefas=tarefas,
        stats=stats,
        filtro=filtro,
        prioridade=prioridade,
        busca=busca,
        hoje=date.today().isoformat(),
    )


@app.route("/tarefas/nova", methods=["POST"])
@login_required
def criar_tarefa():
    nome = request.form.get("nome", "").strip()
    descricao = request.form.get("descricao", "").strip()
    prioridade = request.form.get("prioridade", "p2")
    vencimento = request.form.get("vencimento", "").strip()

    if not nome or not vencimento or prioridade not in ("p1", "p2", "p3"):
        flash("Preencha todos os campos obrigatórios.", "error")
        return redirect(url_for("index"))

    try:
        datetime.strptime(vencimento, "%Y-%m-%d")
    except ValueError:
        flash("Data de vencimento inválida.", "error")
        return redirect(url_for("index"))

    db = get_db()
    db.execute(
        "INSERT INTO tarefas (nome, descricao, prioridade, vencimento) VALUES (?, ?, ?, ?)",
        (nome, descricao, prioridade, vencimento),
    )
    db.commit()
    flash("Tarefa criada com sucesso!", "success")
    return redirect(url_for("index"))


@app.route("/tarefas/<int:tarefa_id>")
@login_required
def obter_tarefa(tarefa_id):
    db = get_db()
    tarefa = db.execute("SELECT * FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone()
    if not tarefa:
        return jsonify({"erro": "não encontrada"}), 404
    return jsonify(dict(tarefa))


@app.route("/tarefas/<int:tarefa_id>/editar", methods=["POST"])
@login_required
def editar_tarefa(tarefa_id):
    db = get_db()
    tarefa = db.execute("SELECT id FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone()
    if not tarefa:
        flash("Tarefa não encontrada.", "error")
        return redirect(url_for("index"))

    nome = request.form.get("nome", "").strip()
    descricao = request.form.get("descricao", "").strip()
    prioridade = request.form.get("prioridade", "p2")
    vencimento = request.form.get("vencimento", "").strip()

    if not nome or not vencimento or prioridade not in ("p1", "p2", "p3"):
        flash("Preencha todos os campos obrigatórios.", "error")
        return redirect(url_for("index"))

    try:
        datetime.strptime(vencimento, "%Y-%m-%d")
    except ValueError:
        flash("Data de vencimento inválida.", "error")
        return redirect(url_for("index"))

    db.execute(
        """
        UPDATE tarefas
           SET nome = ?, descricao = ?, prioridade = ?, vencimento = ?
         WHERE id = ?
        """,
        (nome, descricao, prioridade, vencimento, tarefa_id),
    )
    db.commit()
    flash("Tarefa atualizada com sucesso!", "success")
    return redirect(url_for("index"))


@app.route("/tarefas/<int:tarefa_id>/concluir", methods=["POST"])
@login_required
def concluir_tarefa(tarefa_id):
    db = get_db()
    tarefa = db.execute("SELECT concluida FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone()
    if not tarefa:
        flash("Tarefa não encontrada.", "error")
        return redirect(url_for("index"))

    novo_estado = 0 if tarefa["concluida"] else 1
    db.execute("UPDATE tarefas SET concluida = ? WHERE id = ?", (novo_estado, tarefa_id))
    db.commit()
    return redirect(url_for("index", **request.args))


@app.route("/tarefas/<int:tarefa_id>/excluir", methods=["POST"])
@login_required
def excluir_tarefa(tarefa_id):
    db = get_db()
    db.execute("DELETE FROM tarefas WHERE id = ?", (tarefa_id,))
    db.commit()
    flash("Tarefa excluída.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
