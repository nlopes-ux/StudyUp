import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

CAMINHO = Path(__file__).with_name("studyup.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS areas (
    id   INTEGER PRIMARY KEY,
    nome TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS mentores (
    id        INTEGER PRIMARY KEY,
    nome      TEXT NOT NULL,
    profissao TEXT NOT NULL,
    foto      TEXT,
    telefone  TEXT,
    area_id   INTEGER NOT NULL REFERENCES areas(id)
);

CREATE TABLE IF NOT EXISTS vagas (
    id         INTEGER PRIMARY KEY,
    titulo     TEXT NOT NULL,
    area_id    INTEGER NOT NULL REFERENCES areas(id),
    modalidade TEXT NOT NULL,
    local      TEXT NOT NULL,
    descricao  TEXT NOT NULL,
    link       TEXT
);

CREATE TABLE IF NOT EXISTS usuarios (
    id         INTEGER PRIMARY KEY,
    nome       TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL,
    curso      TEXT,
    criado_em  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS candidaturas (
    id         INTEGER PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    vaga_id    INTEGER NOT NULL REFERENCES vagas(id),
    status     TEXT NOT NULL DEFAULT 'enviada',
    criado_em  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (usuario_id, vaga_id)
);

CREATE TABLE IF NOT EXISTS mentorias (
    id         INTEGER PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    mentor_id  INTEGER NOT NULL REFERENCES mentores(id),
    mensagem   TEXT,
    status     TEXT NOT NULL DEFAULT 'pendente',
    criado_em  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (usuario_id, mentor_id)
);

CREATE TABLE IF NOT EXISTS recuperacao_senha (
    id         INTEGER PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    token      TEXT NOT NULL UNIQUE,
    expira_em  TEXT NOT NULL,
    usado      INTEGER NOT NULL DEFAULT 0,
    criado_em  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inscricoes_oportunidades (
    id         INTEGER PRIMARY KEY,
    vaga_id    INTEGER REFERENCES vagas(id),
    usuario_id INTEGER REFERENCES usuarios(id),
    nome       TEXT NOT NULL,
    email      TEXT NOT NULL,
    sobre_voce TEXT,
    criado_em  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

LINK = "https://docs.google.com/forms/d/e/1FAIpQLSdlfEIOhSxA9qEKjRyr7GLQ93oLHKOa8ITt6DkHw6OkXezInw/viewform?usp=publish-editor"

AREAS = [
    (1, "Tecnologia"),
    (2, "Mecânica Automotiva"),
    (3, "Direito"),
    (4, "Saúde"),
    (5, "Agricultura"),
    (6, "Educação"),
]

MENTORES = [
    ("Luiz Bulhões", "Advogado", "advogado.jpg", "(82) 99123-4501", 3),
    ("Marcos Paixão", "Enfermeiro", "enfermeiro.jpg", "(82) 99234-5602", 4),
    ("Laelson Barbosa", "Engenheiro de Software", "engenheiro.jpg", "(82) 99345-6703", 1),
    ("Cezar Batista", "Agricultor", "agricultor.jpg", "(82) 99456-7804", 5),
    ("Glauco Ferreira", "Mecânico", "mecanico.jpg", "(82) 99567-8905", 2),
    ("Leyla Medeiros", "Professora de Língua portuguesa", "professora.jpg", "(82) 99678-9006", 6),
]

VAGAS = [
    ("Estágio em Cibersegurança", 1, "Híbrido", "Maceió - AL",
     "Oportunidade para estudantes que desejam aprender sobre segurança de sistemas e redes.", LINK),
    ("Auxiliar de Mecânico", 2, "Presencial", "Maceió - AL",
     "Oportunidade para aprender e auxiliar na manutenção, revisão e reparação de veículos.", LINK),
    ("Estágio em Direito", 3, "Presencial", "Maceió - AL",
     "Oportunidade para estudantes de Direito acompanharem processos, pesquisas jurídicas e atividades de um escritório.", LINK),
    ("Estágio em Enfermagem", 4, "Presencial", "Maceió - AL",
     "Oportunidade para estudantes desenvolverem conhecimentos práticos e acompanharem profissionais da área da saúde.", LINK),
]


def conectar():
    con = sqlite3.connect(CAMINHO)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def criar_banco():
    con = conectar()
    con.executescript(ESQUEMA)
    colunas = {linha["name"] for linha in con.execute("PRAGMA table_info(mentores)").fetchall()}
    if "telefone" not in colunas:
        con.execute("ALTER TABLE mentores ADD COLUMN telefone TEXT")
    if con.execute("SELECT COUNT(*) FROM areas").fetchone()[0] == 0:
        con.executemany("INSERT INTO areas (id, nome) VALUES (?, ?)", AREAS)
        con.executemany(
            "INSERT INTO mentores (nome, profissao, foto, telefone, area_id) VALUES (?, ?, ?, ?, ?)", MENTORES
        )
        con.executemany(
            "INSERT INTO vagas (titulo, area_id, modalidade, local, descricao, link) VALUES (?, ?, ?, ?, ?, ?)",
            VAGAS,
        )
    else:
        for nome, _, _, telefone, _ in MENTORES:
            con.execute(
                "UPDATE mentores SET telefone = ? WHERE nome = ? AND (telefone IS NULL OR telefone = '')",
                (telefone, nome),
            )
    con.commit()
    con.close()


def listar_mentores():
    con = conectar()
    linhas = con.execute(
        "SELECT m.id, m.nome, m.profissao, m.foto, m.telefone, a.nome AS area "
        "FROM mentores m JOIN areas a ON a.id = m.area_id ORDER BY m.id"
    ).fetchall()
    con.close()
    return [dict(l) for l in linhas]


def listar_vagas():
    con = conectar()
    linhas = con.execute(
        "SELECT v.id, v.titulo, a.nome AS area, v.modalidade, v.local, v.descricao, v.link "
        "FROM vagas v JOIN areas a ON a.id = v.area_id ORDER BY v.id"
    ).fetchall()
    con.close()
    return [dict(l) for l in linhas]


def buscar_vaga(vaga_id):
    con = conectar()
    linha = con.execute(
        "SELECT v.id, v.titulo, a.nome AS area, v.modalidade, v.local, v.descricao, v.link "
        "FROM vagas v JOIN areas a ON a.id = v.area_id WHERE v.id = ?",
        (vaga_id,),
    ).fetchone()
    con.close()
    return dict(linha) if linha else None


def cadastrar_usuario(nome, email, senha, curso):
    con = conectar()
    try:
        cur = con.execute(
            "INSERT INTO usuarios (nome, email, senha_hash, curso) VALUES (?, ?, ?, ?)",
            (nome.strip(), email.strip().lower(), generate_password_hash(senha), curso),
        )
        con.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        con.close()


def autenticar(email, senha):
    con = conectar()
    linha = con.execute(
        "SELECT id, nome, senha_hash FROM usuarios WHERE email = ?", (email.strip().lower(),)
    ).fetchone()
    con.close()
    if linha and check_password_hash(linha["senha_hash"], senha):
        return {"id": linha["id"], "nome": linha["nome"]}
    return None


def criar_token_recuperacao(email, validade_minutos=30):
    con = conectar()
    try:
        usuario = con.execute(
            "SELECT id FROM usuarios WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
        if usuario is None:
            return None

        token = secrets.token_urlsafe(24)
        expira_em = (datetime.now(timezone.utc) + timedelta(minutes=validade_minutos)).isoformat()
        con.execute("UPDATE recuperacao_senha SET usado = 1 WHERE usuario_id = ? AND usado = 0", (usuario["id"],))
        con.execute(
            "INSERT INTO recuperacao_senha (usuario_id, token, expira_em) VALUES (?, ?, ?)",
            (usuario["id"], token, expira_em),
        )
        con.commit()
        return token
    finally:
        con.close()


def validar_token_recuperacao(token):
    con = conectar()
    try:
        linha = con.execute(
            "SELECT usuario_id, expira_em FROM recuperacao_senha WHERE token = ? AND usado = 0",
            (token,),
        ).fetchone()
        if linha is None:
            return None
        if datetime.fromisoformat(linha["expira_em"]) <= datetime.now(timezone.utc):
            return None
        return linha["usuario_id"]
    finally:
        con.close()


def redefinir_senha_por_token(token, nova_senha):
    con = conectar()
    try:
        linha = con.execute(
            "SELECT usuario_id, expira_em FROM recuperacao_senha WHERE token = ? AND usado = 0",
            (token,),
        ).fetchone()
        if linha is None or datetime.fromisoformat(linha["expira_em"]) <= datetime.now(timezone.utc):
            return False

        con.execute(
            "UPDATE usuarios SET senha_hash = ? WHERE id = ?",
            (generate_password_hash(nova_senha), linha["usuario_id"]),
        )
        con.execute(
            "UPDATE recuperacao_senha SET usado = 1 WHERE usuario_id = ? AND usado = 0",
            (linha["usuario_id"],),
        )
        con.commit()
        return True
    finally:
        con.close()


def candidatar(usuario_id, vaga_id):
    con = conectar()
    try:
        con.execute("INSERT INTO candidaturas (usuario_id, vaga_id) VALUES (?, ?)", (usuario_id, vaga_id))
        con.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.close()


def solicitar_mentoria(usuario_id, mentor_id, mensagem=None):
    con = conectar()
    try:
        con.execute(
            "INSERT INTO mentorias (usuario_id, mentor_id, mensagem) VALUES (?, ?, ?)",
            (usuario_id, mentor_id, mensagem),
        )
        con.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.close()


def listar_candidaturas():
    con = conectar()
    linhas = con.execute(
        "SELECT u.nome, u.email, v.titulo, c.status, c.criado_em "
        "FROM candidaturas c JOIN usuarios u ON u.id = c.usuario_id "
        "JOIN vagas v ON v.id = c.vaga_id ORDER BY c.id"
    ).fetchall()
    con.close()
    return [dict(l) for l in linhas]


def listar_mentorias():
    con = conectar()
    linhas = con.execute(
        "SELECT u.nome, u.email, m.nome AS mentor, t.mensagem, t.status, t.criado_em "
        "FROM mentorias t JOIN usuarios u ON u.id = t.usuario_id "
        "JOIN mentores m ON m.id = t.mentor_id ORDER BY t.id"
    ).fetchall()
    con.close()
    return [dict(l) for l in linhas]


def salvar_inscricao_oportunidade(vaga_id, nome, email, sobre_voce, usuario_id=None):
    con = conectar()
    try:
        cur = con.execute(
            "INSERT INTO inscricoes_oportunidades (vaga_id, usuario_id, nome, email, sobre_voce) "
            "VALUES (?, ?, ?, ?, ?)",
            (vaga_id, usuario_id, nome.strip(), email.strip().lower(), sobre_voce.strip()),
        )
        con.commit()
        return cur.lastrowid
    finally:
        con.close()


def listar_inscricoes_oportunidades():
    con = conectar()
    linhas = con.execute(
        "SELECT i.id, i.vaga_id, v.titulo AS vaga, i.usuario_id, i.nome, i.email, i.sobre_voce, i.criado_em "
        "FROM inscricoes_oportunidades i LEFT JOIN vagas v ON v.id = i.vaga_id ORDER BY i.id"
    ).fetchall()
    con.close()
    return [dict(l) for l in linhas]


if __name__ == "__main__":
    criar_banco()
    print("Banco criado:", CAMINHO)
    print("Mentores:", len(listar_mentores()))
    print("Vagas:", len(listar_vagas()))
