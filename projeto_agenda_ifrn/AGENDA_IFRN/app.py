
from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import date

app = Flask(__name__)
app.secret_key = "chave-local-agenda-ifrn"

BANCO = "agenda_ifrn.db"


def conectar():
    conexao = sqlite3.connect(BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao


def criar_banco():
    conexao = conectar()

    conexao.execute("""
        CREATE TABLE IF NOT EXISTS espacos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL
        )
    """)

    conexao.execute("""
        CREATE TABLE IF NOT EXISTS agendamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            solicitante TEXT NOT NULL,
            espaco_id INTEGER NOT NULL,
            data TEXT NOT NULL,
            horario TEXT NOT NULL,
            finalidade TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pendente',
            FOREIGN KEY (espaco_id) REFERENCES espacos(id)
        )
    """)

    total = conexao.execute(
        "SELECT COUNT(*) AS total FROM espacos"
    ).fetchone()["total"]

    if total == 0:
        conexao.execute(
            "INSERT INTO espacos (nome, categoria) VALUES (?, ?)",
            ("Laboratório de Informática", "Laboratório")
        )

        conexao.execute(
            "INSERT INTO espacos (nome, categoria) VALUES (?, ?)",
            ("Auditório", "Auditório")
        )

    conexao.commit()
    conexao.close()


@app.route("/")
def inicio():
    conexao = conectar()

    espacos = conexao.execute(
        "SELECT * FROM espacos ORDER BY nome"
    ).fetchall()

    total = conexao.execute(
        "SELECT COUNT(*) AS total FROM agendamentos"
    ).fetchone()["total"]

    conexao.close()

    return render_template(
        "inicio.html",
        espacos=espacos,
        total=total
    )


@app.route("/espacos")
def listar_espacos():
    conexao = conectar()

    espacos = conexao.execute(
        "SELECT * FROM espacos ORDER BY nome"
    ).fetchall()

    conexao.close()

    return render_template("espacos.html", espacos=espacos)


@app.route("/agendar", methods=["GET", "POST"])
def agendar():
    conexao = conectar()

    espacos = conexao.execute(
        "SELECT * FROM espacos ORDER BY nome"
    ).fetchall()

    if request.method == "POST":
        solicitante = request.form.get("solicitante", "").strip()
        espaco_id = request.form.get("espaco_id", "")
        data_agendamento = request.form.get("data", "")
        horario = request.form.get("horario", "")
        finalidade = request.form.get("finalidade", "").strip()

        if not solicitante or not espaco_id or not data_agendamento or not horario or not finalidade:
            flash("Preencha todos os campos antes de enviar.", "erro")

        elif data_agendamento < date.today().isoformat():
            flash("A data não pode ser anterior ao dia de hoje.", "erro")

        else:
            espaco = conexao.execute(
                "SELECT id FROM espacos WHERE id = ?",
                (espaco_id,)
            ).fetchone()

            if espaco is None:
                flash("Selecione um espaço válido.", "erro")

            else:
                conexao.execute("""
                    INSERT INTO agendamentos
                    (solicitante, espaco_id, data, horario, finalidade)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    solicitante,
                    espaco_id,
                    data_agendamento,
                    horario,
                    finalidade
                ))

                conexao.commit()
                conexao.close()

                flash("Solicitação registrada com sucesso!", "sucesso")
                return redirect(url_for("inicio"))

    conexao.close()

    return render_template("agendar.html", espacos=espacos)


@app.route("/solicitacoes")
def solicitacoes():
    conexao = conectar()

    registros = conexao.execute("""
        SELECT agendamentos.*, espacos.nome AS nome_espaco
        FROM agendamentos
        INNER JOIN espacos
        ON agendamentos.espaco_id = espacos.id
        ORDER BY agendamentos.id DESC
    """).fetchall()

    conexao.close()

    return render_template(
        "solicitacoes.html",
        registros=registros
    )


if __name__ == "__main__":
    criar_banco()
    app.run(debug=True)
