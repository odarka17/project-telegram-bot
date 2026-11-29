import os
from telegram import Update
from telegram.ext import (ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler,
                          filters, ConversationHandler)
import credentials
from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  user_answer_handler, load_prompt, send_text_buttons, button_handler)

chat_gpt = ChatGptService(os.getenv('OPENAI_API_KEY'))#(credentials.CHAT_GPT_TOKEN)
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()
WAITING_FOR_BUTTON = 1
WAITING_ACTION = 2

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = load_message('main')
    await send_image(update, context, 'main')
    await send_text(update, context, text)
    await show_main_menu(update, context, {
        'start': 'Головне меню',
        'random': 'Дізнатися випадковий цікавий факт 🧠',
        'gpt': 'Задати питання чату GPT 🤖',
        'talk': 'Поговорити з відомою особистістю 👤',
        'quiz': 'Взяти участь у квізі ❓'
        # Додати команду в меню можна так:
        # 'command': 'button text'

    })

async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt_text = load_prompt('random')
    await send_image(update, context, 'random')
    await send_text(update, context, load_message('random'))
    chat_gpt.set_prompt(prompt_text)
    response = await chat_gpt.send_message_list()
    await send_text(update, context, response)
    buttons = {'random_quite': "Закінчити",
               'random_more': "Ще факт",
               }
    await send_text_buttons(update, context, buttons)
    return WAITING_FOR_BUTTON


async def button_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    button = await button_handler(update,context)
    if 'random_quite' in button:
            await send_text(update, context, load_message('menu'))
            return ConversationHandler.END
    elif 'random_more' in button:
            await random(update,context)

    elif 'talk_' in button:
        global gpt_prompt
        gpt_prompt = load_prompt(button)
        chat_gpt.set_prompt(gpt_prompt)
        await send_image(update, context, button)
        response = await chat_gpt.send_message_list()
        await send_text(update, context, response)
        return WAITING_ACTION


async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = load_message('gpt')
    await send_image(update, context, 'gpt')
    await send_text(update, context, text)
    global gpt_prompt
    gpt_prompt = load_prompt('gpt')
    return WAITING_ACTION

async def answer_gpt(update: Update,context:ContextTypes.DEFAULT_TYPE):
    chat_gpt.set_prompt(gpt_prompt)
    user_message = await user_answer_handler(update, context)
    await chat_gpt.add_message(user_message)
    response = await chat_gpt.send_message_list()
    await send_text(update,context,response)
    button = {'random_quite': "Закінчити",
               }
    await send_text_buttons(update, context, button)
    # await send_text(update, context, load_message('menu'))
    return WAITING_ACTION

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = load_message('talk')
    await send_image(update, context, 'talk')
    await send_text(update,context,text)
    famous = {
        'talk_cobain': 'Курт Кобейн',
        'talk_queen': 'Єлизавета II',
        'talk_tolkien': 'Джон Толкін',
        'talk_nietzsche': 'Фрідріх Ніцше',
        'talk_hawking': 'Стівен Гокінг'}
    await send_text_buttons(update, context,
                            buttons=famous)

    return WAITING_FOR_BUTTON

# async def quiz(update:Update,context: ContextTypes.DEFAULT_TYPE):
#     await send_image(update, context, 'quiz')
#     await send_text(update, context, load_message('quiz'))
#     buttons = {'quiz_prog': "Python",
#                'quiz_math': "Математика",
#                'quiz_biology': "Біологія",
#                "quiz_more": "Ще"}
#     await send_text_buttons(update, context, buttons)
#     if not context.user_data.get('is_quiz_active'):
#         return
#     # if "more" in query_button:
#     #     query = q
#     quiz_prompt = load_prompt('quiz')
#     question = await chat_gpt.send_question(quiz_prompt, query_button)
#     await send_text(update, context, question)
#     context.user_data['is_quiz_active'] = False


common_handlers = [
    CommandHandler("start", start),
    CommandHandler("random", random),
    CommandHandler("gpt", gpt),
    CommandHandler("talk", talk),
    # CommandHandler("quiz", quiz),

]

conv_handler = ConversationHandler(
    entry_points=common_handlers,
    states={
        WAITING_ACTION: [CallbackQueryHandler(button_answer, pattern="^random_"),
                         MessageHandler(filters.TEXT & ~filters.COMMAND, answer_gpt)],
        WAITING_FOR_BUTTON: [CallbackQueryHandler(button_answer, pattern="^random_"),
                             CallbackQueryHandler(button_answer, pattern="^talk_")]
            },
    fallbacks=common_handlers,
)
app.add_handler(conv_handler)

app.run_polling()
