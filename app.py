# app.py - Quantum (versão completa web)
# Cole em quantum_flask/app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime, timedelta
import random
import re
from difflib import get_close_matches

app = Flask(__name__)
app.secret_key = "quantum_dev_secret"  # dev only

# -------------------------
# Dados em memória (iniciais)
# -------------------------
usuarios = {
    "P001": {"nome": "Prof. Ana", "senha": "1234", "tipo": "Professor", "idade": 45, "acessos": []},
    "P002": {"nome": "Prof. Bruno", "senha": "1234", "tipo": "Professor", "idade": 38, "acessos": []},
    "F001": {"nome": "Func. Joao", "senha": "1234", "tipo": "Funcionário", "idade": 29, "acessos": []},
    "A001": {"nome": "Aluno Pedro", "senha": "1234", "tipo": "Aluno", "idade": 20, "acessos": []},
    "A002": {"nome": "Aluno Beatriz", "senha": "1234", "tipo": "Aluno", "idade": 22, "acessos": []},
}

MATERIAS = [
    "Algoritmos e Estruturas de Dados",
    "Programação Funcional",
    "Modelagem de Dados"
]

turmas = {
    "T001": {
        "nome": "Turma A - Pensamento Lógico",
        "professor": "P001",
        "alunos": ["A001","A002"],
        "aulas": [
            {"data":"10/11/2025","conteudo":"Introdução ao Pensamento Lógico","presenca":["A001","A002"]}
        ],
        "diario": [],
        "uploads": [],
        "notas": {},  # cada RA -> {materia: [notas]}
        "provas": {}
    }
}

# preencher notas vazias
for t in turmas.values():
    for ra in t["alunos"]:
        t["notas"].setdefault(ra, {m: [] for m in MATERIAS})
    base = datetime.now() + timedelta(days=7)
    for i, m in enumerate(MATERIAS):
        t["provas"][m] = (base + timedelta(days=7*i)).strftime("%d/%m/%Y")

ALUNOS_ONLINE_PENDENTES = []
ALUNOS_MATRICULADOS = []

# calendário fixo (exemplos)
aulas_fixas = [
    {"data":"11/11/2025","conteudo":"Abertura - Palestra Inaugural","tipo":"Evento"},
    {"data":"13/11/2025","conteudo":"Prova: Algoritmos","tipo":"Prova"},
    {"data":"18/11/2025","conteudo":"Aula: Programação Funcional - Revisão","tipo":"Aula"}
]

# -------------------------
# Utilitários
# -------------------------
def gerar_ra(tipo_usuario="Aluno"):
    letra = tipo_usuario.upper()[0]
    numeros = ''.join(str(random.randint(0,9)) for _ in range(4))
    ra = letra + numeros
    while ra in usuarios:
        numeros = ''.join(str(random.randint(0,9)) for _ in range(4))
        ra = letra + numeros
    return ra

def registrar_acesso(ra):
    t = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    usuarios.setdefault(ra, {}).setdefault("acessos", []).append(t)

# Busca parecida para IA
respostas_base = {
    "curso": "Oferecemos ADS, Ciência de Dados, Engenharia de Software e Gestão de TI.",
    "mensalidade": "A mensalidade fictícia usada aqui é R$ 350,00.",
    "campus": "Temos unidades no Paraíso, Anália Franco e Morumbi.",
    "professor": "Nossos professores têm experiência prática no mercado.",
    "rematrícula": "Rematrículas abrem no final do semestre."
}

# -------------------------
# ROTAS PÚBLICAS
# -------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/matricula", methods=["GET","POST"])
def matricula():
    if request.method == "POST":
        # campos do formulário
        nome = request.form.get("name","").strip()
        email = request.form.get("email","").strip()
        celular = request.form.get("phone","").strip()
        data_nasc = request.form.get("birth","").strip()
        cpf = request.form.get("cpf","").strip()
        cep = request.form.get("cep","").strip()
        endereco = request.form.get("address","").strip()
        curso = request.form.get("course","").strip()
        horario = request.form.get("schedule","").strip()

        pendente = {
            "nome_completo": nome, "email": email, "celular": celular, "data_nasc": data_nasc,
            "CPF": cpf, "CEP": cep, "endereco": endereco, "curso_interesse": curso,
            "horario_interesse": horario, "timestamp": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        }
        ALUNOS_ONLINE_PENDENTES.append(pendente)

        # gerar RA e criar usuário temporário em memória
        ra_new = gerar_ra("Aluno")
        senha_default = "1234"
        usuarios[ra_new] = {"nome": nome or f"Aluno {ra_new}", "senha": senha_default, "tipo": "Aluno", "acessos": []}
        aluno_matriculado = {
            "RA": ra_new, "NomeCompleto": nome, "Curso": curso, "Horario": horario,
            "Faltas": 0, "Notas": {m:[] for m in MATERIAS},
            "InformacoesPessoais": {"Email": email, "CPF": cpf, "CEP": cep, "Endereco": endereco}
        }
        ALUNOS_MATRICULADOS.append(aluno_matriculado)

        flash(f"Matrícula registrada! RA: {ra_new} • Senha temporária: {senha_default}.", "success")
        return redirect(url_for("matricula"))
    cursos = ["Análise e Desenvolvimento de Sistemas","Ciência de Dados","Engenharia de Software","Gestão de TI"]
    return render_template("matricula.html", cursos=cursos)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        ra = request.form.get("ra","").strip()
        senha = request.form.get("senha","").strip()
        tipo = request.form.get("tipo","").strip()
        user = usuarios.get(ra)
        if user and user.get("senha") == senha and user.get("tipo") == tipo:
            session["ra"] = ra
            session["papel"] = tipo
            registrar_acesso(ra)
            flash("Login bem-sucedido.", "success")
            if tipo == "Professor":
                return redirect(url_for("professor_dashboard"))
            elif tipo == "Aluno":
                return redirect(url_for("aluno_dashboard"))
            else:
                return redirect(url_for("secretaria_dashboard"))
        else:
            flash("RA, senha ou tipo incorretos.", "danger")
            return redirect(url_for("login"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Você saiu.", "info")
    return redirect(url_for("index"))

@app.route("/assistente-ia", methods=["GET","POST"])
@app.route("/ia", methods=["GET","POST"])
def assistente_ia():
    answer = None
    question = ""
    if request.method == "POST":
        question = request.form.get("question","").lower().strip()
        palavras = re.findall(r"\w+", question)
        for p in palavras:
            if p in respostas_base:
                answer = respostas_base[p]
                break
        if not answer:
            chaves = list(respostas_base.keys())
            parecidas = get_close_matches(question, chaves, n=1, cutoff=0.5)
            if parecidas:
                answer = respostas_base[parecidas[0]]
        if not answer:
            answer = "Desculpe, não entendi. Tente outra pergunta."
    return render_template("ia.html", question=question, answer=answer)

# -------------------------
# PROFESSOR
# -------------------------
@app.route("/professor", methods=["GET","POST"])
def professor_dashboard():
    if session.get("papel") != "Professor":
        flash("Acesso restrito: faça login como Professor.", "warning")
        return redirect(url_for("login"))
    ra_prof = session.get("ra")
    turmas_prof = {k:v for k,v in turmas.items() if v["professor"] == ra_prof}
    if request.method == "POST":
        action = request.form.get("action")
        # criar turma
        if action == "criar_turma":
            nome_turma = request.form.get("nome_turma","").strip()
            codigo = f"T{len(turmas)+1:03d}"
            turmas[codigo] = {
                "nome": nome_turma, "professor": ra_prof, "alunos": [], "aulas": [], "diario": [], "uploads": [], "notas": {}, "provas": {}
            }
            base = datetime.now() + timedelta(days=7)
            for i, m in enumerate(MATERIAS):
                turmas[codigo]["provas"][m] = (base + timedelta(days=7*i)).strftime("%d/%m/%Y")
            flash(f"Turma '{nome_turma}' criada! Código: {codigo}", "success")
            return redirect(url_for("professor_dashboard"))

        # adicionar aluno
        if action == "adicionar_aluno":
            turma_codigo = request.form.get("turma")
            ra_aluno = request.form.get("ra_aluno")
            if ra_aluno not in usuarios or usuarios[ra_aluno]["tipo"] != "Aluno":
                flash("RA inválido ou usuário não é aluno.", "danger")
            else:
                if ra_aluno in turmas[turma_codigo]["alunos"]:
                    flash("Aluno já na turma.", "warning")
                else:
                    turmas[turma_codigo]["alunos"].append(ra_aluno)
                    turmas[turma_codigo]["notas"].setdefault(ra_aluno, {m:[] for m in MATERIAS})
                    flash("Aluno adicionado.", "success")
            return redirect(url_for("professor_dashboard"))

        # registrar aula
        if action == "registrar_aula":
            turma_codigo = request.form.get("turma")
            conteudo = request.form.get("conteudo","").strip()
            data_str = request.form.get("data","").strip()
            if data_str:
                try:
                    dt = datetime.strptime(data_str, "%Y-%m-%d")
                    data_formatada = dt.strftime("%d/%m/%Y")
                except:
                    data_formatada = datetime.now().strftime("%d/%m/%Y %H:%M")
            else:
                data_formatada = datetime.now().strftime("%d/%m/%Y %H:%M")
            presenca = []
            if turmas[turma_codigo]["alunos"]:
                presenca = turmas[turma_codigo]["alunos"].copy()
            registro = {"data": data_formatada, "conteudo": conteudo, "presenca": presenca, "criada_em": datetime.now().strftime("%d/%m/%Y %H:%M")}
            turmas[turma_codigo]["aulas"].append(registro)
            flash("Aula registrada.", "success")
            return redirect(url_for("professor_dashboard"))

        # lancar nota
        if action == "lancar_nota":
            turma_codigo = request.form.get("turma")
            ra_aluno = request.form.get("ra_aluno")
            materia = request.form.get("materia")
            nota = request.form.get("nota")
            try:
                valor = float(nota.replace(",",".")) 
                turmas[turma_codigo]["notas"].setdefault(ra_aluno, {m:[] for m in MATERIAS})
                turmas[turma_codigo]["notas"][ra_aluno].setdefault(materia, []).append(valor)
                flash("Nota lançada.", "success")
            except:
                flash("Erro ao lançar nota.", "danger")
            return redirect(url_for("professor_dashboard"))

    # montar calendário (fixo + aulas próprias)
    calendario = aulas_fixas.copy()
    for codigo,t in turmas_prof.items():
        for aula in t.get("aulas",[]):
            calendario.append({"data": aula.get("data"), "conteudo": f"{aula.get('conteudo')} (Turma {codigo})", "tipo": "Aula"})
    # ordenar tentativa de converter data
    def to_dt(item):
        try:
            return datetime.strptime(item["data"], "%d/%m/%Y")
        except:
            try:
                return datetime.strptime(item["data"], "%d/%m/%Y %H:%M")
            except:
                return datetime.max
    calendario = sorted(calendario, key=to_dt)
    return render_template("professor.html", turmas=turmas_prof, materias=MATERIAS, usuarios=usuarios, calendario=calendario)

# -------------------------
# ALUNO
# -------------------------
@app.route("/aluno", methods=["GET","POST"])
def aluno_dashboard():
    if session.get("papel") != "Aluno":
        flash("Acesso restrito: faça login como Aluno.", "warning")
        return redirect(url_for("login"))
    ra = session.get("ra")
    turmas_aluno = {k:v for k,v in turmas.items() if ra in v["alunos"]}
    turma_codigo = next(iter(turmas_aluno.keys()), None)
    turma = turmas.get(turma_codigo) if turma_codigo else None
    notas_do_aluno = {}
    if turma and turma.get("notas"):
        notas_do_aluno = turma["notas"].get(ra, {})
    calendario = aulas_fixas.copy()
    if turma:
        for aula in turma.get("aulas",[]):
            calendario.append({"data": aula.get("data"), "conteudo": aula.get("conteudo"), "tipo": "Aula"})
    def to_dt_item(item):
        try:
            return datetime.strptime(item["data"], "%d/%m/%Y")
        except:
            try:
                return datetime.strptime(item["data"], "%d/%m/%Y %H:%M")
            except:
                return datetime.max
    calendario = sorted(calendario, key=to_dt_item)
    nome = usuarios[ra]["nome"] if ra in usuarios else "—"
    return render_template("aluno.html", ra=ra, nome=nome, turma_codigo=turma_codigo, turma=turma, notas=notas_do_aluno, calendario=calendario)

# -------------------------
# SECRETARIA (simples)
# -------------------------
@app.route("/secretaria", methods=["GET","POST"])
def secretaria_dashboard():
    if session.get("papel") not in ["Funcionário","Secretaria"]:
        flash("Acesso restrito: faça login como Funcionário/Secretaria.", "warning")
        return redirect(url_for("login"))
    if request.method == "POST":
        idx = request.form.get("finalizar_idx")
        try:
            idx = int(idx)
            pend = ALUNOS_ONLINE_PENDENTES.pop(idx)
            flash(f"Cadastro de {pend.get('nome_completo')} finalizado.", "success")
        except:
            flash("Erro ao finalizar cadastro.", "danger")
        return redirect(url_for("secretaria_dashboard"))
    return render_template("secretaria.html", pendentes=ALUNOS_ONLINE_PENDENTES, matriculados=ALUNOS_MATRICULADOS)

# -------------------------
# DEBUG / estado
# -------------------------
@app.route("/debug/state")
def debug_state():
    return jsonify({
        "usuarios": list(usuarios.keys()),
        "turmas": {k: {"nome":v["nome"], "professor":v["professor"], "alunos":len(v["alunos"])} for k,v in turmas.items()},
        "pendentes": len(ALUNOS_ONLINE_PENDENTES),
        "matriculados": len(ALUNOS_MATRICULADOS)
    })

# -------------------------
# Execução
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
