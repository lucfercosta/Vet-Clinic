from flask import render_template, request, redirect, url_for, session, flash
from database import get_connection
import mysql.connector
import requests

def manage_routes(app):

    # Index
    @app.route("/", methods=["GET"])
    def index():
        return render_template("index.html", title="Clínica Veterinária - Página Inicial") # -> Renderiza a página

    # Área do Utilizador/Login
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST": # -> Verifica se há pedidos POST
            # Guarda valores que vieram do form HTML para serem usados posteriormente
            username = request.form.get("username", "").strip() # -> Se get() retornar nulo, strip é feito no "" e evita AttributeError
            password = request.form.get("password") 

            # Inicia conexão com a base de dados
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            try: # -> Tenta efetuar uma consulta à base de dados

                cursor.execute("SELECT id, username, password, role, cliente_id FROM users WHERE username = %s", (username, )) 
                utilizador = cursor.fetchone() # -> Armazena o resultado da consulta

            except mysql.connector.Error: # -> Comunica ao utilizador se houverem erros de conexão
                flash("Não foi possível efetuar o login. Tente novamente")
            
            finally: # -> Fecha a conexão com a base de dados
                cursor.close() 
                connection.close()

            if utilizador and utilizador["password"] == password: # -> Verifica se resultado da query existe e se a password que o utilizador introduziu é igual a password da base de dados
                # Armazena valores vindos do form HTML
                session["user_id"] = utilizador["id"]
                session["username"] = utilizador["username"]
                session["role"] = utilizador["role"]
                session["cliente_id"] = utilizador["cliente_id"]
                
                flash(f"Bem vindo {utilizador['username']}")
                return redirect(url_for("dashboard"))

            else: # -> Se a password introduzida pelo utilizador não for igual a da base de dados, comunica ao utilizador
                flash("Campos introduzidos inválidos. Tente novamente.")


        return render_template("login.html", title="Clínica Veterinária - Login") # -> Renderiza a página    
    
    # Logout
    @app.route("/logout", methods=["GET"])
    def logout(): 
        session.clear() # -> Encerra a sessão 
        return redirect(url_for("index"))

    # Informações    
    @app.route("/informacoes", methods=["GET"])
    def informacoes():
        return render_template("informacoes.html", title="Clínica Veterinária - Informações") # -> Renderiza a página
    
    # Dashboard
    @app.route("/inicio", methods=["GET"])
    def dashboard():
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para a página de login
            return redirect(url_for("login")) 

        return render_template("dashboard.html", title="Clínica Veterinária - Home") # -> Renderiza a página
    
   # Clientes
    @app.route("/clientes", methods=["GET", "POST"])
    def listar_clientes():
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para página de login
            return redirect(url_for("login"))

        if session.get("role") not in ["admin", "staff"]: # -> Verifica se o utilizador é admin ou staff, se não for, redireciona para a página dashboard
            return redirect(url_for("dashboard"))
        
        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        clientes = [] # -> Inicializa lista clientes
        

        try: # -> Tenta efetuar uma consulta à base de dados
            cursor.execute("SELECT * FROM clientes ORDER BY id DESC")
            clientes = cursor.fetchall() # -> Armazena o resultado da consulta

        except mysql.connector.Error: # -> Comunica ao utilizador se houverem erros de conexão
            flash("Não foi possível obter a lista de clientes")
            
        finally: # -> Fecha a conexão com a base de dados
            cursor.close()
            connection.close()

        return render_template("listar_clientes.html", clientes=clientes, title="Clínica Veterinária - Clientes") # -> Renderiza a página

    # Registar
    @app.route("/clientes/registar-cliente", methods=["GET","POST"])
    def registar_cliente():
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para página de login
            return redirect(url_for("login"))

        if session.get("role") not in ["admin", "staff"]: # -> Verifica se o utilizador é admin ou staff, se não for, redireciona para a página dashboard
            return redirect(url_for("dashboard"))

        # Abre conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try: # -> Tenta efetuar uma conexão à base de dados
            if request.method == "POST": # -> Se houver um pedido do tipo POST vindo da página HTML

                # Armazena valores vindo do formulário HTML 
                nome = request.form.get("nome")
                telefone = request.form.get("telefone")
                email = request.form.get("email")
                morada = request.form.get("morada")

                cursor.execute("INSERT INTO clientes (nome, telefone, email, morada) VALUES (%s, %s, %s, %s)", (nome, telefone, email, morada))
                connection.commit() # -> Envia as mudanças feitas para a base de dados
                
                cliente_id = cursor.lastrowid # -> Guarda a chave primária da última linha inserida na tabela por esse cursor
                cursor.execute("INSERT INTO users (username, password, role, cliente_id) VALUES (%s, '1234', 'cliente', %s)", (email, cliente_id))
                connection.commit() # -> Envia as mudanças feitas para a base de dados
                
                flash("Cliente registado com sucesso!")
                return redirect(url_for("listar_clientes"))
            
        except mysql.connector.IntegrityError: # -> Se email já estiver em uso, comunica ao utilizador
            flash("E-mail já está em uso. Por favor, utilize um e-mail diferente")

        except mysql.connector.Error: # -> Comunica ao utilizador se houverem erros de conexão
            flash("Não foi possível fazer o registar o cliente. Tente novamente")

        finally: # -> Fecha a conexão com a base de dados
            connection.close()
            cursor.close()

        return render_template("registar_cliente.html", title="Clínica Veterinária - Registo") # -> Renderiza a página
    
    # Editar Clientes
    @app.route("/clientes/editar/<int:id>", methods=["GET", "POST"]) # -> <int:id> Traz uma variável criada na página HTML e converte em inteiro para ser usada na sequencia
    def editar_cliente(id):
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, se não houver, redireciona para a página de login
            return redirect(url_for("login"))
        
        if session.get("role") not in ["admin", "staff"]: # -> Verifica se utilizador é admin ou staff, se não for, redireciona para a página dashboard
            return redirect(url_for("dashboard"))

        # Abre conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try: # -> Tenta fazer uma consulta à base de dados
            cursor.execute("SELECT * FROM clientes WHERE id=%s", (id,))
            cliente = cursor.fetchone() # -> Armazena dados da consulta

            if not cliente: # -> Se consulta voltar vazia, comunica utilizador que cliente não existe (protege contra URLs invalidos ex: /9999)
                flash("Cliente não encontrado.")
                return redirect(url_for("listar_clientes"))

            
            if request.method == "POST": # -> Verifica se há pedidos do tipo POST
                
                # Armazena informações vindas do form HTML
                nome = request.form.get("nome")
                telefone = request.form.get("telefone")
                email = request.form.get("email")
                morada = request.form.get("morada")
                
                try: # -> Tenta fazer um UPDATE na base de dados
                    cursor.execute("UPDATE clientes SET nome=%s, telefone=%s, email=%s, morada=%s WHERE id=%s", (nome, telefone, email, morada, id))
                    cursor.execute("UPDATE users SET username=%s WHERE cliente_id=%s", (email, cliente["id"]))
                    connection.commit()
                    flash("Informações atualizadas com sucesso!")
                    return redirect(url_for("listar_clientes"))

                except mysql.connector.IntegrityError: # -> Comunica ao utilizador se email já estiver em uso
                    flash("E-mail já está em uso. Por favor, escolha um e-mail diferente.")

        except mysql.connector.Error: # -> Comunica ao utilizador se houverem erros de conexão
            flash("Não foi possível editar o cliente. Tente novamente mais tarde.")

        finally: # -> Fecha comunicação com a base de dados
            cursor.close()
            connection.close()
        
        return render_template("editar_cliente.html", title="Clínica Veterinária - Editar Cliente", cliente=cliente) # -> Renderiza a página

    # Remover Cliente
    @app.route("/clientes/remover/<int:id>", methods=["GET", "POST"])
    def remover_cliente(id):
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para a página de login
            return redirect(url_for("login"))

        if session.get("role") != "admin": # -> Verifica se utilizador é admin ou staff, caso não seja, redireciona para página de login
            return redirect(url_for("login"))
        
        # Inicia conexão com à base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try: # -> Tenta fazer consulta à base de dados
            cursor.execute("SELECT * FROM clientes WHERE id = %s", (id,))
            cliente = cursor.fetchone() # -> Armazena dados da consulta

            if not cliente: # -> Se cliente não existir, comunica ao utilizador
                flash("Cliente não encontrado.")
                return redirect(url_for("listar_clientes"))

            if request.method == "POST": # -> Verifica se há pedidos do tipo POST


                cursor.execute("DELETE FROM animais WHERE cliente_id = %s",(id,)) # -> Remove animais


                cursor.execute("DELETE FROM users WHERE cliente_id = %s",(id,)) # -> Remove utilizador


                cursor.execute("DELETE FROM clientes WHERE id = %s",(id,)) # -> Remove cliente

                connection.commit()
                flash("Cliente removido com sucesso.")
                return redirect(url_for("listar_clientes"))

        except mysql.connector.Error: # -> Comunica ao utilizador se houver erros de conexão
            connection.rollback() # -> Desfaz alterações feitas à base de dados
            flash("Não foi possível remover o cliente. Tente novamente")

        finally: # -> Encerra a conexão com a base de dados
            cursor.close()
            connection.close()

        return render_template("remover_cliente.html", cliente=cliente, title="Clínica Veterinária - Remover Cliente")
 
    # Animais
    @app.route("/animais")
    def listar_animais():
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, se não houver, redireciona para a página de login
            return redirect(url_for("login"))
        
        # Inicia comunicação com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        animais = [] # -> Inicializa a lista animais vazia
        
        try: # -> Tenta fazer consultas à base de dados

            if session.get("role") == "cliente": # -> Se for um utilizador comum, mostra os animais referentes a esse cliente
                cliente_id = session.get("cliente_id")
                cursor.execute("SELECT * FROM animais WHERE cliente_id = %s ORDER BY id DESC", (cliente_id, ))
                animais = cursor.fetchall() # -> Armazena dados da consulta

            elif session.get("role") in ["admin", "staff"]: # -> Se for um utilizador com privilégios, mostra todos os animais da base de dados
                cursor.execute("SELECT * FROM animais ORDER BY id DESC")
                animais = cursor.fetchall() # -> Armazena dados da consulta

        except mysql.connector.Error: # -> Comunica ao utilizador se houver erros de conexão
            flash("Não foi possível obter a lista de animais. Tente novamente.")
            
        finally: # -> Fecha a conexão com a base de dados
            cursor.close()
            connection.close()

        return render_template("listar_animais.html", animais=animais, title="Clínica Veterinária - Animais") # -> Renderiza a página

    # Adicionar animais
    @app.route("/animais/adicionar-animal", methods=["GET", "POST"])
    def adicionar_animal():
        if "user_id" not in session:  # -> Verifica se há utilizadores em sessão, se não houver, redireciona para a página de login
            return redirect(url_for("login"))

        if session.get("role") not in ["admin", "staff"]: # -> Verifica se utilizador é admin ou staff, se não for, redireciona para a página animais
            return redirect(url_for("listar_animais"))

        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        clientes = [] # -> Inicializa a lista com valor vazio

        try: # -> Tenta fazer uma consulta na base de dados
            cursor.execute("SELECT id, nome FROM clientes")
            clientes = cursor.fetchall()

            if request.method == "POST": # -> Verifica se há pedidos do tipo POST
                # Armazena informações vindas da consulta para serem usadas em sequencia
                nome = request.form.get("nome")
                especie = request.form.get("especie")
                raca = request.form.get("raca")
                nascimento = request.form.get("nascimento")
                cliente_id = request.form.get("cliente_id")

                if not all([nome, especie, raca, nascimento, cliente_id]): # -> Comunica ao utilizador se houverem campos vazios
                    flash("Preencha todos os campos obrigatórios.")

                try: # -> Tenta fazer uma inserção na base de dados
                    cursor.execute("INSERT INTO animais (cliente_id, nome, especie, raca, data_nascimento) VALUES (%s, %s, %s, %s, %s)", (cliente_id, nome, especie, raca, nascimento))
                    connection.commit()
                    flash("Animal registado com sucesso!")
                    return redirect(url_for("listar_animais"))

                except mysql.connector.Error: # -> Comunica ao utilizador se houver erros de conexão
                    connection.rollback() # -> Desfaz alterações feitas na base de dados
                    flash(f"Não foi possível adicionar o animal. Tente novamente.")

        finally: # -> Fecha conexão com a base de dados
            cursor.close()
            connection.close()

        return render_template("adicionar_animal.html", clientes=clientes, title="Clínica Veterinária - Adicionar Animal") # -> Renderiza a página

    # Editar Animais
    @app.route("/animais/editar/<int:id>", methods=["GET", "POST"]) # -> <int:id> Traz uma variável criada na página HTML e converte em inteiro para ser usada em sequencia
    def editar_animal(id): 
        if "user_id" not in session: # -> Verifica se há algum utilizador em sessão, caso não haja, redireciona para a página de login
            return redirect(url_for("login"))

        if session.get("role") not in ["admin", "staff"]: # -> Verifica se utilizador é admin ou staff, caso não seja, redireciona para a página dashboard
            return redirect(url_for("dashboard"))

        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try: # -> Tenta fazer uma consulta à base de dados
            cursor.execute("SELECT id, nome FROM clientes")
            clientes = cursor.fetchall() # -> Armazena dados da consulta

            cursor.execute("SELECT * FROM animais WHERE id=%s", (id,))
            animal = cursor.fetchone() # -> Armazena dados da consulta utilizando id para mostrar apenas os dados referentes a aquele cliente

            if animal is None: # -> Comunica ao utilizador se não houver animal
                flash("Animal não encontrado")
                return redirect(url_for("listar_animais"))


            if request.method == "POST": # -> Verifica se há algum pedido do tipo POST
                # Armazena valores vindos do form HTML para usar posteriormente
                nome = request.form.get("nome")
                especie = request.form.get("especie")
                raca = request.form.get("raca")
                nascimento = request.form.get("nascimento")
                cliente_id = request.form.get("cliente_id")

                cursor.execute("UPDATE animais SET cliente_id=%s, nome=%s, especie=%s, raca=%s, data_nascimento=%s WHERE id=%s", (cliente_id, nome, especie, raca, nascimento, id))
                connection.commit()
                flash("Informações atualizadas com sucesso!")
                return redirect(url_for("listar_animais"))
            
        except mysql.connector.Error: # -> Comunica ao utilizador se houver erros de conexão com a base de dados
            connection.rollback() # -> Desfaz mudanças do último commit
            flash("Não foi possível editar o animal. Tente novamente.")

        finally: # -> Fecha a conexão com a base de dados
            cursor.close()
            connection.close()

        return render_template("editar_animal.html", clientes=clientes, animal=animal, title="Clínica Veterinária - Editar Animal") # -> Renderiza a página


    # Remover Animais
    @app.route("/animais/remover/<int:id>", methods=["GET", "POST"])
    def remover_animal(id):
        if "user_id" not in session: # -> Verifica se existe algum utilizador em sessão
            return redirect(url_for("login"))
        

        if session.get("role") != "admin": # -> Verifica se utilizador é admin, se não for redireciona para a página animais
            return redirect(url_for("listar_animais"))

        # Inicia conexão com a base de dados 
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
            
        try: # -> Tenta fazer uma consulta à base de dados
            cursor.execute("SELECT * FROM animais WHERE id=%s", (id,))
            animal = cursor.fetchone() # -> Armazena informações da consulta

            if not animal: # -> Comunica ao utilizador se não houver animais
                flash("Animal não encontrado")
                return redirect(url_for("listar_animais"))
            
            if request.method == "POST": # -> Verifica se há algum pedido do tipo POST, remove e redireciona para a página animais
                cursor.execute("DELETE FROM animais WHERE id=%s", (id, ))
                connection.commit()
                return redirect(url_for("listar_animais"))

            
            cursor.execute("SELECT * FROM animais WHERE id=%s", (id,))
            animal = cursor.fetchone()

        except mysql.connector.Error: # -> Verifica se há erros de conexão e comunica ao utilizador
            connection.rollback() # -> Desfaz mudanças do último commit
            flash("Não foi possível remover o animal. Tente novamente.")
            

        finally: # -> Fecha a conexão com à base de dados
            cursor.close()
            connection.close()
                
        return render_template("remover_animal.html", title="Clínica Veterinária - Remover Animal", animal=animal) # -> Renderiza a página

    # Listar Consultas
    @app.route("/consultas", methods=["GET", "POST"])
    def listar_consultas():
        if "user_id" not in session: # -> Verifica se há utilizadores em session
            return redirect(url_for("login"))
        
        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)
        consultas = []

        try: # -> Tenta fazer consultas na base de dados
            user_id = session.get("user_id")
            role = session.get("role")

            if role == "cliente": # -> Testa se utilizador é cliente
                cursor.execute("""SELECT con.id AS id, c.nome AS cliente, a.nome AS animal,
                        con.data_hora, con.motivo, con.notas, con.created_at FROM consultas con INNER JOIN animais a ON con.animal_id = a.id
                    INNER JOIN clientes c ON a.cliente_id = c.id INNER JOIN users u ON u.cliente_id = c.id WHERE u.id = %s ORDER BY id DESC""",(user_id,))
                consultas = cursor.fetchall() # Armazena informações da consulta

            elif role in ["admin", "staff"]: # -> Testa se utilizador é admin ou staff
                cursor.execute(""" SELECT con.id AS id, c.nome AS cliente, a.nome AS animal, con.data_hora, con.motivo,
                        con.notas, con.created_at FROM consultas con INNER JOIN animais a ON con.animal_id = a.id INNER JOIN clientes c ON a.cliente_id = c.id ORDER BY id DESC""")
                consultas = cursor.fetchall() # Armazena informações da consulta
            
            else: # -> Caso não seja nenhum dos dois, comunica ao utilizador e redireciona para a página dashboard
                return redirect(url_for("dashboard"))

        except mysql.connector.Error: # -> Comunica ao utilizador se houver erros de conexão
            flash(f"Não foi possível obter a lista de consulta.")
            

        finally: # -> Fecha a comunicação com a base de dados
            cursor.close()
            connection.close()


        return render_template("listar_consultas.html", consultas=consultas, title="Clínica Veterinária - Consultas") # -> Renderiza a página

    @app.route("/consultas/agendar", methods=["GET", "POST"])
    def agendar_consulta():
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para a página login
            return redirect(url_for("login"))
        if session.get("role") not in ["admin", "staff"]: # -> Verifica se utilizador é admin ou staff, caso não seja, redireciona para a página consultas
            return redirect(url_for("listar_consultas"))
        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)
        cliente_id = request.args.get("cliente_id") # -> Captura id vindo do URL 
        data = ""
        hora = ""
        clientes = []
        animais = []
        try:
            if request.method == "POST": # -> Verifica se há pedidos do tipo POST
                # Armazena variáveis vindas do form HTML
                animal_id = request.form.get("animal_id")
                motivo = request.form.get("motivo")
                notas = request.form.get("notas")
                cliente_id_form = request.form.get("cliente_id")
                data = request.form.get("data")
                hora = request.form.get("hora")
                if not data or not hora: # -> Verifica se dado e hora existem
                    return redirect(url_for("agendar_consulta", cliente_id=cliente_id_form))

                if not animal_id: # -> Verifica se ID do animal existe
                    return redirect(url_for("agendar_consulta", cliente_id=cliente_id_form))
                data_hora = f"{data} {hora}:00"
                animal_id = int(animal_id)
                cursor.execute("INSERT INTO consultas (animal_id, data_hora, motivo, notas) VALUES (%s, %s, %s, %s)",(animal_id, data_hora, motivo, notas))
                connection.commit()

                flash("Consulta agendada com sucesso!")
                return redirect(url_for("listar_consultas"))

            cursor.execute("SELECT id, nome FROM clientes")
            clientes = cursor.fetchall() # -> Armazena informações da consulta
            if cliente_id: # -> Verifica se ID do cliente existe
                cursor.execute("SELECT id, nome FROM animais WHERE cliente_id = %s",(cliente_id,))
                animais = cursor.fetchall() # -> Armazena informações da consulta
        except mysql.connector.Error: # -> Comunica ao utilizador se houver erros de conexão
            connection.rollback()
            flash("Não foi possível agendar a consulta. Tente novamente")
        finally: # -> Encerra a conexão com a base de dados
            cursor.close()
            connection.close()
        return render_template("agendar_consulta.html",clientes=clientes, animais=animais, cliente_id=cliente_id, data=data, hora=hora, title="Clínica Veterinária - Agendar Consulta") # -> Renderiza a página

    # Editar Consulta
    @app.route("/consultas/editar<int:id>", methods=["GET", "POST"])
    def editar_consulta(id):
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para a página login
            return redirect(url_for("login"))
            
        if session.get("role") not in ["admin", "staff"]: # -> Verifica se utilizador é admin ou staff, caso não seja, redireciona para a página consultas
            return redirect(url_for("consultas"))
        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT data_hora, motivo, notas FROM consultas WHERE id=%s",(id,))
        consulta = cursor.fetchone() # -> Armazena informações vindas da base de dados

        # Formata a data e hora, separando em 2 variaveis
        data_hora_db = str(consulta["data_hora"])
        data, hora = data_hora_db.split(" ")
        hora = hora[:5]
        try: # -> Tenta fazer UPDATE à base de dados
            if request.method == "POST": # -> Verifica se há pedidos do tipo POST
                # Armazena dados vindos do form HTML
                data = request.form.get("data")
                hora = request.form.get("hora")
                motivo = request.form.get("motivo")
                notas = request.form.get("notas")

                if not data or not hora: # -> Comunica ao utilizador caso data e hora não existam 
                    flash("Data e hora são obrigatórias")
                    return redirect(url_for("editar_consulta", id=id))

                data_hora = f"{data} {hora}:00" # -> Formata data e hora para inserir na base de dados

                cursor.execute("UPDATE consultas SET data_hora=%s, motivo=%s, notas=%s WHERE id=%s",(data_hora, motivo, notas, id))
                connection.commit()

                flash("Informações atualizadas com sucesso!")
                return redirect(url_for("listar_consultas"))

        except mysql.connector.Error: # -> Comunica ao utilizador se houverem erros de conexão com a base de dados
            flash("Não foi possível atualizar informações sobre a consulta. Tente novamente")

        finally: # -> Encerra a conexão com a base de dados
            cursor.close()
            connection.close()
            
        return render_template("editar_consulta.html",consulta=consulta, data=data, hora=hora, title="Clínica Veterinária - Editar Consulta") # -> Renderiza a página

    
    # Remover consulta
    @app.route("/consultas/remover/<int:id>", methods=["GET", "POST"])
    def remover_consulta(id):
            if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para a página login
                return redirect(url_for("login"))
            
            if session.get("role") != "admin": # -> Verifica se utilizador é admin ou staff, caso não seja, redireciona para a página consultas
                return redirect(url_for("listar_consultas"))
            
            # Inicia conexão com a base de dados
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            try: # -> Tenta fazer DELETE à base de dados
                if request.method == "POST":
                    cursor.execute("DELETE FROM consultas WHERE id=%s", (id,))
                    connection.commit()
                    return redirect(url_for("listar_consultas"))

                    
            except mysql.connector.Error: # -> Comunica ao utilizador se houverem erros de conexão com a base de dados
                flash("Não foi possível remover a consulta. Tente novamente.")

            finally: # -> Encerra conexão com a base de dados
                cursor.close()
                connection.close()

            return render_template("remover_consulta.html", title="Clínica Veterinária - Editar Consulta") # -> Renderiza a página
    
    # Minha Conta
    @app.route("/conta", methods=["GET"])
    def minha_conta():
        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para a página login
            return redirect("login")
        
        if session.get("role") == "admin": # -> Verifica se utilizador é admin, caso não seja, redireciona para a página dashboard
            return redirect(url_for("dashboard"))
        
        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)

        cliente_id = session["user_id"]

        try: # -> Tenta fazer consulta à base de dados
            cursor.execute("SELECT c.nome, c.telefone, c.email FROM users u INNER JOIN clientes c ON c.id = u.cliente_id WHERE u.id = %s; ", (cliente_id,))
            cliente = cursor.fetchone() # Armazena informações vindas da base de dados

        except mysql.connector.Error: # -> Verifica se há erros de conexão com a base de dados
            flash("Não foi possível acessar informações da conta. Tente novamente")

        finally: # -> Encerra conexão com a base de dados
            cursor.close()
            connection.close()


        return render_template("minha_conta.html", cliente=cliente, title="Clínica Veterinária - Minha Conta") # -> Renderiza a página
    
    # Alterar Palavra-Passe
    @app.route("/alterar-palavra-passe", methods=["GET", "POST"])
    def alterar_password():

        if "user_id" not in session: # -> Verifica se há utilizadores em sessão, caso não haja, redireciona para a página login
            return redirect(url_for("login"))
        
        # Inicia conexão com a base de dados
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)
        cliente_id = session.get("user_id")

        try: # Tenta fazer consulta e UPDATE à base de dados
            if request.method == "POST": # -> Verifica se há pedidos do tipo POST
                # Armazena dados vindos do form HTML
                palavra_passe_atual = request.form.get("palavra-passe-atual")
                nova_palavra_passe = request.form.get("nova-palavra-passe")
                confirmar_palavra_passe = request.form.get("confirmar-palavra-passe")


                cursor.execute("SELECT password FROM users WHERE id=%s", (cliente_id,))
                cliente = cursor.fetchone()


                if not cliente: # -> Comunica ao utilizador caso não encontre cliente
                    flash("Cliente não encontrado.")
                    return redirect(url_for("alterar_password"))

                cliente_password = cliente["password"]

                if palavra_passe_atual != cliente_password: # -> Verifica se a palvra-passe introduzida é igual a palavra-passe da base de dados
                    flash("A palavra-passe atual está incorrecta. Tente novamente")
                    return redirect(url_for("alterar_password"))
                
                if nova_palavra_passe != confirmar_palavra_passe: # -> Verifica se a nova palavra-passe coincide com a confirmação da palavra-passe
                    flash("As palavras-passe não coincidem. Tente novamente")
                    return redirect(url_for("alterar_password"))


                cursor.execute("UPDATE users SET password=%s WHERE id=%s", (nova_palavra_passe, cliente_id))
                connection.commit()
                flash("Palavra-passe alterada com sucesso.")
                return redirect(url_for("minha_conta"))
                       
        except mysql.connector.Error: # -> Comunica ao utilizador se houverem erros de conexão com a base de dados
            flash("Não foi possível alterar a password. Tente novamente.")
            
        finally:
            cursor.close()
            connection.close()
    
        return render_template("alterar_password.html", title="Clínica Veterinária - Alterar Palavra-Passe") # -> Renderiza a página