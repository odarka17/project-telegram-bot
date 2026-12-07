import os

import openai
from openai.types.beta import agent_wait_for_subagents_call_item
from telegram import Update, Voice
from telegram.ext import (ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler,
                          filters, ConversationHandler)
import credentials
from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu, voice_to_text,text_to_voice,
                  user_answer_handler, load_prompt, send_text_buttons, button_handler, clear_buttons)

chat_gpt = ChatGptService(os.getenv('OPENAI_API_KEY'))
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()

WAITING_BUTTON = 1
WAITING_ACTION_GPT = 2
WAITING_ACTION_QUIZ = 3
WAITING_ACTION_VOICE = 4
WAITING_ACTION_RECOGNIZE = 5


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = load_message('main')
    await send_image(update, context, 'main')
    await send_text(update, context, text)
    await show_main_menu(update, context, {
        'start': 'Головне меню',
        'random': 'Дізнатися випадковий цікавий факт 🧠',
        'gpt': 'Задати питання чату GPT 🤖',
        'talk': 'Поговорити з відомою особистістю 👤',
        'quiz': 'Взяти участь у квізі ❓',
        'voicegpt': 'Голосовой GPT 🗣️',
        'imagerecognized': 'Розпізнавання зображень 🔍'

        })

async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update,context)
    prompt_text = load_prompt('random')
    await send_image(update, context, 'random')
    await send_text(update, context, load_message('random'))
    chat_gpt.set_prompt(prompt_text)
    try:
        response = await chat_gpt.send_message_list()
        await send_text(update, context, response)
    except openai.RateLimitError as e:
        await send_text(update,context,'Не можу знайти,спробуй ще')
    buttons = {'quite': "Закінчити",
               'random_more': "Хочу ще факт",
               }
    await send_text_buttons(update, context, buttons)
    return WAITING_BUTTON


async def button_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    button = await button_handler(update,context)
    if button is None:
        return WAITING_ACTION_GPT
    if 'quite' in button:
            await send_text(update, context, load_message('menu'))
            return ConversationHandler.END

    elif 'random_' in button:
            await random(update,context)

    elif 'talk_' in button:
        gpt_prompt = load_prompt(button)
        chat_gpt.set_prompt(gpt_prompt)
        await send_image(update, context, button)
        response = await chat_gpt.send_message_list()
        await send_text(update, context, response)
        button_quit = {'quit': "Закінчити",
                  }
        await send_text_buttons(update, context, button_quit)
        return WAITING_ACTION_GPT

    elif 'quiz_' in button:
        context.user_data["count_questions"] +=1
        await chat_gpt.add_message(button)
        resp = await chat_gpt.send_message_list()
        await send_text(update,context,resp)
        return WAITING_ACTION_QUIZ

    elif 'other' in button:
        return await quiz(update,context)

    elif 'recognize' in button:
        # await send_text(update,context,'Додай зображення: ')
        return await image_recognized(update,context)

async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update, context)
    text = load_message('gpt')
    await send_image(update, context, 'gpt')
    await send_text(update, context, text)
    gpt_prompt = load_prompt('gpt')
    chat_gpt.set_prompt(gpt_prompt)
    return WAITING_ACTION_GPT

async def answer_gpt(update: Update,context:ContextTypes.DEFAULT_TYPE):
    user_message = await user_answer_handler(update, context)
    await chat_gpt.add_message(user_message)
    response = await chat_gpt.send_message_list()
    await send_text(update,context,response)
    button = {'quite': "Закінчити",
               }
    await send_text_buttons(update, context, button)
    return WAITING_ACTION_GPT

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update, context)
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
    return WAITING_BUTTON

async def quiz(update:Update,context: ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update, context)
    quiz_prompt = load_prompt('quiz')
    chat_gpt.set_prompt(quiz_prompt)
    context.user_data['count_questions'] = 0
    context.user_data['result'] = 0
    await send_image(update, context, 'quiz')
    await send_text(update,context,load_message('quiz'))
    buttons = {'quiz_prog':"Python",
               'quiz_math': "Математика",
               'quiz_biology': "Біологія"
               }
    await send_text_buttons(update,context,buttons)
    return WAITING_ACTION_QUIZ

async def answer_quiz(update:Update,context:ContextTypes.DEFAULT_TYPE):
    user_message = await user_answer_handler(update, context)
    prompt_check = (
        f"Моя відповідь на твоє останнє питання: '{user_message}'. "
        f"Оціни її строго: якщо вірно — почни зі слова 'Правильно!', "
        f"якщо ні — почни зі слів 'Неправильно! Правильна відповідь — ...'. "
        f"Не задавай нове питання зараз!"
    )
    await chat_gpt.add_message(prompt_check)
    response = await chat_gpt.send_message_list()
    if 'Правильно!' in response:
        context.user_data['result'] += 1
    await send_text(update, context, f'{response} \nВаш результат:{context.user_data.get("result")}/{context.user_data.get("count_questions")} ')
    button = {'quite': "Закінчити",
              'quiz_more': 'Ще питання',
              'other': 'Обрати іншу тему'
              }
    await send_text_buttons(update, context, button)
    return WAITING_ACTION_QUIZ

async def voice_gpt(update:Update,context:ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update, context)
    await send_image(update,context,'voice')
    await send_text(update,context,"Що б ви хотіли дізнатись? ")
    chat_gpt.set_prompt(load_prompt('voice'))
    return WAITING_ACTION_VOICE

async def voice_answer(update:Update,context:ContextTypes.DEFAULT_TYPE):
    user_input = await user_answer_handler(update, context)
    button = {'quite': "Завершити",
              }

    user_input_text = await voice_to_text(update,context,user_input)
    if not user_input_text:
        return WAITING_ACTION_VOICE
    await chat_gpt.add_message(user_input_text)
    response = await chat_gpt.send_message_list()
    await text_to_voice(update,context,response)
    await send_text_buttons(update, context, button, "Продовжуйте або завершіть діалог")
    return WAITING_ACTION_VOICE

async def image_recognized(update:Update,context:ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update, context)
    await send_image(update,context,'recognize')
    await send_text(update, context,'Додай зображення:')
    return WAITING_ACTION_RECOGNIZE

async def image_description(update:Update,context:ContextTypes.DEFAULT_TYPE):
    image = await user_answer_handler(update,context)
    prompt = load_prompt('photo')
    response = await chat_gpt.send_image_description(prompt,image)
    await send_text(update,context,response)
    button = {'quite': "Закінчити",
              'recognize': 'Розпізнати ще'
              }
    await send_text_buttons(update, context, button)
    return WAITING_ACTION_RECOGNIZE

common_handlers = [
    CommandHandler("start", start),
    CommandHandler("random", random),
    CommandHandler("gpt", gpt),
    CommandHandler("talk", talk),
    CommandHandler("quiz", quiz),
    CommandHandler('voicegpt',voice_gpt),
    CommandHandler('imagerecognized',image_recognized)
                    ]

conv_handler = ConversationHandler(
    entry_points=common_handlers,
    states={
        WAITING_BUTTON: [CallbackQueryHandler(button_answer,pattern="^quite$"),
                         CallbackQueryHandler(button_answer,pattern="^random_"),
                         CallbackQueryHandler(button_answer,pattern="^talk_"),

                         ],
        WAITING_ACTION_GPT:[CallbackQueryHandler(button_answer,pattern="^quite$"),
                            MessageHandler(filters.TEXT & ~filters.COMMAND, answer_gpt)
                           ],
        WAITING_ACTION_QUIZ:[CallbackQueryHandler(button_answer,pattern="^quite$"),
            CallbackQueryHandler(button_answer,pattern="^quiz_"),
                             CallbackQueryHandler(button_answer,pattern="^other$"),
                             MessageHandler(filters.TEXT & ~filters.COMMAND, answer_quiz)],
        WAITING_ACTION_VOICE:[CallbackQueryHandler(button_answer,pattern="^quite$"),
            MessageHandler(filters.VOICE & ~filters.COMMAND,voice_answer)],
        WAITING_ACTION_RECOGNIZE:[CallbackQueryHandler(button_answer,pattern="^quite$"),
            CallbackQueryHandler(button_answer,pattern="^recognize$"),
                                  MessageHandler(filters.PHOTO & ~filters.COMMAND,image_description)]
            },
    fallbacks=common_handlers
)
app.add_handler(conv_handler)
app.run_polling()