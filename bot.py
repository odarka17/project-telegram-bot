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

WAITING_ACTION = 1
WAITING_ANSWER = 2

result = 0
count_questions = 0
last_button = None
gpt_prompt = None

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
    return WAITING_ACTION


async def button_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global gpt_prompt
    global last_button
    global count_questions
    button = await button_handler(update, context)
    global gpt_prompt
    if 'quit' in button:
        await send_text(update, context, load_message('menu'))
        return ConversationHandler.END
    elif 'random_' in button:
        await random(update, context)

    elif 'talk_' in button:
        gpt_prompt = load_prompt(button)
        chat_gpt.set_prompt(gpt_prompt)
        await send_image(update, context, button)
        response = await chat_gpt.send_message_list()
        await send_text(update, context, response)
        return WAITING_ACTION

    elif 'quiz_' in button:
        quiz_prompt = load_prompt('quiz')
        if 'more' not in button:
            count_questions += 1
            last_button = button
            question = await chat_gpt.send_question(quiz_prompt, button)
        else:
            count_questions += 1
            question = await chat_gpt.send_question(quiz_prompt, last_button)
        await send_text(update, context, question)
        gpt_prompt = question
        return WAITING_ANSWER
    elif 'other' in button:
        await quiz(update,context)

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

    return WAITING_ACTION

async def quiz(update:Update,context: ContextTypes.DEFAULT_TYPE):
    global count_questions
    global result
    count_questions = 0
    result = 0
    await send_image(update, context, 'quiz')
    await send_text(update,context,load_message('quiz'))
    buttons = {'quiz_prog':"Python",
               'quiz_math': "Математика",
               'quiz_biology': "Біологія"
               }
    await send_text_buttons(update,context,buttons)
    return WAITING_ACTION

async def answer_quiz(update:Update,context:ContextTypes.DEFAULT_TYPE):
    global result
    chat_gpt.set_prompt(f'''Якщо відповідь на питання: {gpt_prompt}
                        правильна або дуже схожа на правильну , 
                        напиши "Правильно!"
                        Якщо відповідь неправильна - відповідай в наступному
                         форматі:
                        "Неправильно!" Правильна відповідь - answer", 
                        де answer - правильна відповідь. ''' )
    user_message = await user_answer_handler(update, context)
    await chat_gpt.add_message(user_message)
    response = await chat_gpt.send_message_list()
    if 'Правильно!' in response:
        result += 1
    await send_text(update, context, f'{response} \n Ваш результат:{result}/{count_questions} ')
    button = {'quit': "Закінчити",
              'quiz_more': 'Ще питання',
              'other': 'Обрати іншу тему'
              }
    await send_text_buttons(update, context, button)
    return WAITING_ACTION

common_handlers = [
    CommandHandler("start", start),
    CommandHandler("random", random),
    CommandHandler("gpt", gpt),
    CommandHandler("talk", talk),
    CommandHandler("quiz", quiz),
                    ]

conv_handler = ConversationHandler(
    entry_points=common_handlers,
    states={
        WAITING_ACTION: [CallbackQueryHandler(button_answer, pattern="^quit$"),
                         CallbackQueryHandler(button_answer, pattern="^random_"),
                         CallbackQueryHandler(button_answer, pattern="^talk_"),
                         CallbackQueryHandler(button_answer, pattern="^quiz_"),
                         CallbackQueryHandler(button_answer, pattern="^other$"),
                         MessageHandler(filters.TEXT & ~filters.COMMAND, answer_gpt)
                         ],
        WAITING_ANSWER: [MessageHandler(filters.TEXT & ~filters.COMMAND, answer_quiz)]

            },
    fallbacks=common_handlers,
)
app.add_handler(conv_handler)
app.run_polling()
