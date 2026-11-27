from flask import Flask, flash, redirect, render_template, request, session, url_for

import banco

banco.criar_banco()

app = Flask(__name__)
app.secret_key = "studyup-chave-secreta"

CURSOS = [
    ("direito", "Direito"),
    ("sistemas", "Sistemas de Informação"),
    ("medicina", "Medicina"),
]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/caminho")
def caminho():
    return render_template("caminho.html")


@app.route("/habilidades")
def habilidades():
    return render_template("habilidades.html")


@app.route("/mentores")
def mentores():
    return render_template("mentores.html", mentores=banco.listar_mentores())


@app.route("/vagas")
def vagas():
    return render_template("vagas.html", vagas=banco.listar_vagas())


@app.route("/oportunidade/<int:vaga_id>", methods=["GET", "POST"])
def oportunidade(vaga_id):
    vaga = banco.buscar_vaga(vaga_id)
    if vaga is None:
        flash("Vaga não encontrada.")
        return redirect(url_for("vagas"))

    nome = session.get("nome", "")
    email = ""
    sobre_voce = ""
    enviada = False

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip()
        sobre_voce = request.form.get("sobre_voce", "").strip()

        if not nome or not email:
            flash("Preencha seu nome completo e e-mail.")
        else:
            banco.salvar_inscricao_oportunidade(
                vaga_id, nome, email, sobre_voce, session.get("usuario_id")
            )
            enviada = True
            flash("Candidatura enviada e salva com sucesso!")

    return render_template(
        "oportunidade.html",
        vaga=vaga,
        nome=nome,
        email=email,
        sobre_voce=sobre_voce,
        enviada=enviada,
    )


@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")
        confirmar = request.form.get("confirmar", "")
        curso = request.form.get("curso", "")

        if not (nome and email and senha and curso in dict(CURSOS)):
            flash("Preencha todos os campos.")
        elif senha != confirmar:
            flash("As senhas não conferem.")
        elif banco.cadastrar_usuario(nome, email, senha, curso) is None:
            flash("Este e-mail já está cadastrado.")
        else:
            flash("Conta criada! Faça login para continuar.")
            return redirect(url_for("login"))
    return render_template("cadastro.html", cursos=CURSOS)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = banco.autenticar(request.form.get("email", ""), request.form.get("senha", ""))
        if usuario is None:
            flash("E-mail ou senha incorretos.")
        else:
            session["usuario_id"] = usuario["id"]
            session["nome"] = usuario["nome"]
            flash(f"Bem-vindo, {usuario['nome']}!")
            return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/esqueci-senha", methods=["GET", "POST"])
def esqueci_senha():
    link_recuperacao = None
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        if not email:
            flash("Informe seu e-mail.")
        else:
            token = banco.criar_token_recuperacao(email)
            if token is None:
                flash("E-mail não encontrado.")
            else:
                link_recuperacao = url_for("redefinir_senha", token=token)
                flash("Solicitação registrada! Use o link abaixo para definir uma nova senha.")
    return render_template("esqueci_senha.html", link_recuperacao=link_recuperacao)


@app.route("/redefinir-senha/<token>", methods=["GET", "POST"])
def redefinir_senha(token):
    if banco.validar_token_recuperacao(token) is None:
        flash("Link de recuperação inválido ou expirado.")
        return redirect(url_for("esqueci_senha"))

    if request.method == "POST":
        senha = request.form.get("senha", "")
        confirmar = request.form.get("confirmar", "")
        if not senha or not confirmar:
            flash("Preencha todos os campos.")
        elif senha != confirmar:
            flash("As senhas não conferem.")
        elif banco.redefinir_senha_por_token(token, senha):
            flash("Senha redefinida com sucesso! Faça login para continuar.")
            return redirect(url_for("login"))
        else:
            flash("Link de recuperação inválido ou expirado.")
            return redirect(url_for("esqueci_senha"))

    return render_template("redefinir_senha.html", token=token)


@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    banco.criar_banco()
    app.run(debug=True)
