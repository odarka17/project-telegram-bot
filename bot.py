import telegram
from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler

import credentials
from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons, button_callback_handler)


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
    promt_text = load_prompt('random')
    chat_gpt.set_prompt(promt_text)
    response = await chat_gpt.send_message_list()
    await send_image(update,context,'random')
    await send_text(update,context,response)

async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = load_message('gpt')
    await send_image(update,context,'gpt')
    await send_text(update,context,text)
    # message = chat_gpt.add_message(update.message)
    # resp = await chat_gpt.send_message_list()
    # await send_text(update,context,message)

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = load_message('talk')
    await send_text(update,context,text)
    await send_image(update,context,'talk')
    d = {
        'talk_cobain': 'Курт Кобейн',
        'talk_queen': 'Єлизавета II',
        'talk_tolkien': 'Джон Толкін',
        'talk_nietzsche': 'Фрідріх Ніцше',
        'talk_hawking': 'Стівен Гокінг'}
    await send_text_buttons(update, context,
                            buttons=d,text='Обери:' )

chat_gpt = ChatGptService(credentials.CHAT_GPT_TOKEN)
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()
# Зареєструвати обробник команди можна так:
app.add_handler(CommandHandler('start', start))
app.add_handler(CommandHandler('random',random))
# app.add_handler(CommandHandler('gpt',gpt))
app.add_handler(CommandHandler('talk',talk))

# Зареєструвати обробник колбеку можна так:
app.add_handler(CallbackQueryHandler(button_callback_handler))#, pattern='^app_.*'))
# app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
