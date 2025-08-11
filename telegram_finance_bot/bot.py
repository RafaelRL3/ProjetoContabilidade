import logging
import os
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InputFile
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from database import (
    init_db, adicionar_transacao, obter_saldo, listar_transacoes, limpar_transacoes, definir_limite,
    gastos_por_categoria, remover_transacao, editar_transacao, estatisticas, exportar_csv, obter_limite, gasto_total_categoria
)

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
init_db()

EXEMPLOS = {
    "adicionar": "/adicionar receita salario 1000 mês de agosto\nou\n/adicionar despesa transporte 5 ônibus",
    "remover": "/remover 3",
    "editar": "/editar 3 200.50",
    "gastos_categoria": "/gastos_categoria",
    "estatisticas": "/estatisticas",
    "exportar": "/exportar",
    "saldo": "/saldo",
    "extrato": "/extrato",
    "limpar": "/limpar",
    "ajuda": "/ajuda",
    "limite": "/limite transporte 200"
}

logging.basicConfig(level=logging.INFO)

async def exemplo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) == 0:
        await update.message.reply_text(
            "Use /exemplo <comando> para ver um exemplo de uso.\n"
            "Exemplos: " + ", ".join(EXEMPLOS.keys())
        )
        return

    comando = context.args[0].lower()
    exemplo = EXEMPLOS.get(comando)
    if exemplo:
        await update.message.reply_text(f"Exemplo de uso do comando /{comando}:\n{exemplo}")
    else:
        await update.message.reply_text(f"❌ Comando '{comando}' não encontrado. Use /exemplo para ver comandos disponíveis.")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Olá, eu sou o Tio Patinhas, seu assistente financeiro!\nDigite /ajuda para ver os comandos disponíveis.")

async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    comandos = """
📌 Comandos disponíveis:
/adicionar <receita/despesa> <categoria> <valor> <descricao> – Adiciona uma transação
/saldo – Mostra seu saldo atual
/extrato – Lista suas últimas transações
/gastos_categoria – Gasto total por categoria
/remover <ID> – Remove uma transação
/editar <ID> <novo_valor> – Edita uma transação
/limpar – Remove TODAS as transações
/estatisticas – Estatísticas gerais
/exportar – Exporta para CSV
/limite <categoria> <valor> – Define um limite de gasto mensal

Além disso, você pode usar /exemplo <comando> para ver exemplos de uso de cada comando.
"""
    await update.message.reply_text(comandos)

async def gastos_categoria(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    resultado = gastos_por_categoria(user_id)
    if not resultado:
        await update.message.reply_text("Nenhuma despesa registrada.")
        return
    msg = "💸 Gastos por categoria:\n"
    msg += "\n".join([f"{cat}: R$ {valor:.2f}" for cat, valor in resultado])
    await update.message.reply_text(msg)

async def remover(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if len(context.args) != 1 or not context.args[0].isdigit():
        await update.message.reply_text("❌ Uso: /remover <id>")
        return
    id = int(context.args[0])
    remover_transacao(user_id, id)
    await update.message.reply_text(f"🗑️ Transação {id} removida (se existia).")

async def editar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if len(context.args) != 2:
        await update.message.reply_text("❌ Uso: /editar <id> <novo_valor>")
        return
    id, novo_valor = context.args
    if not id.isdigit():
        await update.message.reply_text("❌ ID deve ser um número.")
        return
    try:
        novo_valor = float(novo_valor)
    except ValueError:
        await update.message.reply_text("❌ Novo valor inválido.")
        return
    editar_transacao(user_id, int(id), novo_valor)
    await update.message.reply_text(f"✏️ Transação {id} atualizada para R$ {novo_valor:.2f}.")

async def estatisticas_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    receitas, despesas, saldo = estatisticas(user_id)
    msg = (f"📊 Estatísticas:\n"
           f"Receitas: R$ {receitas:.2f}\n"
           f"Despesas: R$ {despesas:.2f}\n"
           f"Saldo: R$ {saldo:.2f}")
    await update.message.reply_text(msg)

async def exportar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    nome_arquivo = exportar_csv(user_id)
    with open(nome_arquivo, 'rb') as f:
        await update.message.reply_document(document=InputFile(f, filename=nome_arquivo))
    os.remove(nome_arquivo)

async def adicionar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    try:
        tipo, categoria, valor, *descricao = context.args
        valor = float(valor)
        descricao = " ".join(descricao)
        data = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        adicionar_transacao(user_id, tipo, categoria, valor, descricao, data)
        await update.message.reply_text("✅ Transação adicionada com sucesso!")

        if tipo.lower() == "despesa":
            limite = obter_limite(user_id, categoria)
            if limite is not None:
                total_gasto = gasto_total_categoria(user_id, categoria)
                if total_gasto >= limite:
                    await update.message.reply_text(f"⚠ Você ultrapassou o limite de {limite:.2f} na categoria '{categoria}'. Total gasto: {total_gasto:.2f}")
                elif total_gasto >= 0.8 * limite:
                    await update.message.reply_text(f"⚠ Você já gastou {total_gasto:.2f} ({(total_gasto/limite)*100:.0f}%) do seu limite na categoria '{categoria}'.")
                else:
                    await update.message.reply_text(f"✅ Você gastou {total_gasto:.2f} do seu limite de {limite:.2f} na categoria '{categoria}'.")

    except Exception as e:
        await update.message.reply_text("❌ Uso: /adicionar tipo categoria valor descricao")

async def saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    saldo = obter_saldo(user_id)
    await update.message.reply_text(f"💰 Saldo atual: R$ {saldo:.2f}")

async def extrato(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    transacoes = listar_transacoes(user_id)
    print(transacoes)  # Debugging line to check fetched transactions
    if not transacoes:
        await update.message.reply_text("📭 Nenhuma transação encontrada.")
    else:
        msg = "\n".join([
            f"{t[0]} - {t[2]} {t[3]} R${float(t[4]):.2f} | {t[5]} ({t[6]})"
            for t in transacoes
        ])
        await update.message.reply_text("📒 Últimas transações:\n" + msg)

async def limpar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    limpar_transacoes(user_id)
    await update.message.reply_text("🗑️ Todas as transações foram removidas.")

async def set_limit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        categoria = context.args[0]
        limite = float(context.args[1])
        user_id = update.effective_user.id
        definir_limite(user_id, categoria, limite)
        await update.message.reply_text(f"✅ Limite de R$ {limite:.2f} definido para categoria '{categoria}'.")
    except (IndexError, ValueError):
        await update.message.reply_text("❌ Uso correto: /limite <categoria> <valor>")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ajuda", ajuda))
    app.add_handler(CommandHandler("adicionar", adicionar))
    app.add_handler(CommandHandler("saldo", saldo))
    app.add_handler(CommandHandler("extrato", extrato))
    app.add_handler(CommandHandler("limpar", limpar))

    app.add_handler(CommandHandler("gastos_categoria", gastos_categoria))
    app.add_handler(CommandHandler("remover", remover))
    app.add_handler(CommandHandler("editar", editar))
    app.add_handler(CommandHandler("estatisticas", estatisticas_cmd))
    app.add_handler(CommandHandler("exportar", exportar))
    app.add_handler(CommandHandler("exemplo", exemplo))
    app.add_handler(CommandHandler("limite", set_limit))

    print("Bot rodando...")
    app.run_polling()
