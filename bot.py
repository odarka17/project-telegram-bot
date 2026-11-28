import telegram
from telegram import Update
from telegram.ext import (ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler,
                          filters, ConversationHandler)

import credentials
from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons, button_handler)

chat_gpt = ChatGptService(credentials.CHAT_GPT_TOKEN)
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()
WAITING_FOR_BUTTON = 1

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
    button = await button_handler(update, context)
    if 'random_quite' in button:
        await send_text(update, context, load_message('menu'))
        # await start(update,context)
        return ConversationHandler.END
    elif 'random_more' in button:
        await random(update, context)

# async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     context.user_data['is_gpt_active'] = True
#     text = load_message('gpt')
#     await send_image(update, context, 'gpt')
#     await send_text(update, context, text)
#     gpt_prompt = load_prompt('gpt')
#     chat_gpt.set_prompt(gpt_prompt)
#
# async def answer_gpt(update: Update,context:ContextTypes.DEFAULT_TYPE):
#     if not context.user_data.get('is_gpt_active'):
#         return
#     context.user_data['is_gpt_active'] = False
#     await chat_gpt.add_message(update.message.text)
#     response = await chat_gpt.send_message_list()
#     await send_text(update,context,response)

# async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     text = load_message('talk')
#     await send_image(update, context, 'talk')
#     await send_text(update, context, text)
#     famous = {
#         'talk_cobain': 'Курт Кобейн',
#         'talk_queen': 'Єлизавета II',
#         'talk_tolkien': 'Джон Толкін',
#         'talk_nietzsche': 'Фрідріх Ніцше',
#         'talk_hawking': 'Стівен Гокінг'}
#     await send_text_buttons(update, context,
#                             buttons=famous)
#     if not context.user_data.get('is_talk_active'):
#         return
#
#     talk_prompt = load_prompt(query_button)
#     chat_gpt.set_prompt(talk_prompt)
#     await send_image(update, context, query_button)
#     response = await chat_gpt.send_message_list()
#     await send_text(update, context, response)
#     await show_main_menu(update, context, menu)
#     context.user_data['is_talk_active'] = False
#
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
    # CommandHandler("gpt", gpt),
    # CommandHandler("talk", talk),
    # CommandHandler("quiz", quiz),

]

conv_handler = ConversationHandler(
    # 1. Любая из этих команд или кнопок может начать диалог
    entry_points=common_handlers,

    # 2. Состояния (шаги) внутри диалога
    states={
        # WAITING_FOR_GPT: [
        #     MessageHandler(filters.TEXT & ~filters.COMMAND, answer_gpt)
        # ],
        # Сюда же позже можно добавить состояния для talk и quiz, например:
        # WAITING_FOR_TALK: [MessageHandler(filters.TEXT & ~filters.COMMAND, answer_talk)],
        WAITING_FOR_BUTTON:[CallbackQueryHandler(button_answer,pattern="^random_")]#"^random_"
    },

    # 3. Если пользователь ввёл другую команду или нажал кнопку во время ожидания ответа GPT —
    # бот корректно переключится на новый режим
    fallbacks=common_handlers,
)

app.add_handler(conv_handler)

# # Зареєструвати обробник команди можна так:
# app.add_handler(CommandHandler('start', start))
# app.add_handler(CommandHandler('random',random))
# app.add_handler(CommandHandler('gpt',gpt))
# app.add_handler(CommandHandler('talk',talk))
# app.add_handler(CommandHandler('quiz',quiz))
#
# # Зареєструвати обробник колбеку можна так:
# app.add_handler(CallbackQueryHandler(button_callback_handler) )
# app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,answer_gpt))
# # app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
