import asyncio
import base64
import re
from io import BytesIO

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, \
    BotCommand, MenuButtonCommands, BotCommandScopeChat,Voice, MenuButtonDefault
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes
import io

import edge_tts
from faster_whisper import WhisperModel
import av

# удаление параметра metadata_errors для новой версии функции распознования речи,
# замена на исправлненную функцию
_orig_av_open = av.open
def _patched_av_open(*args, **kwargs):
    kwargs.pop("metadata_errors", None)
    return _orig_av_open(*args, **kwargs)
av.open = _patched_av_open

# загружает локальную модель распознавания речи через библиотеку faster-whisper
model = WhisperModel("small", device="cpu", compute_type="int8")


# конвертує об'єкт user в рядок
def dialog_user_info_to_str(user_data) -> str:
    mapper = {'language_from': 'Мова оригіналу', 'language_to': 'Мова перекладу',
              'text_to_translate': 'Текст для перекладу'}
    return '\n'.join(map(lambda k, v: (mapper[k], v), user_data.items()))


# надсилає в чат текстове повідомлення
async def send_text(update: Update, context: ContextTypes.DEFAULT_TYPE,
                    text: str) -> Message:
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    if text.count('_') % 2 != 0:
        message = f"Рядок '{text}' є невалідним з точки зору markdown. Скористайтеся методом send_html()"
        print(message)
        return await update.effective_message.reply_text(message)

    text = text.encode('utf16', errors='surrogatepass').decode('utf16')

    msg = await context.bot.send_message(chat_id=update.effective_chat.id,
                                          text=text,
                                          parse_mode=ParseMode.MARKDOWN)
    context.user_data['last_bot_msg_id'] = msg.message_id
    return msg


# надсилає в чат html повідомлення
async def send_html(update: Update, context: ContextTypes.DEFAULT_TYPE,
                    text: str) -> Message:
    text = text.encode('utf16', errors='surrogatepass').decode('utf16')
    return await context.bot.send_message(chat_id=update.effective_chat.id,
                                          text=text, parse_mode=ParseMode.HTML)


# надсилає в чат текстове повідомлення(або без нього), та додає до нього кнопки
async def send_text_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE,
                            buttons: dict, text: io.BytesIO|str | None = None) -> Message | bool:
    chat_id = update.effective_chat.id
    thread_id = update.effective_message.message_thread_id if update.effective_message else None
    last_msg_id = context.user_data.get('last_bot_msg_id')

    keyboard = []
    for key, value in buttons.items():
        button = InlineKeyboardButton(str(value), callback_data=str(key))
        keyboard.append([button])
    reply_markup = InlineKeyboardMarkup(keyboard)

    if text is None:
        # context.user_data['button_on'] = True
        return await context.bot.edit_message_reply_markup(
        chat_id=chat_id,
        message_id=last_msg_id,
        reply_markup=reply_markup
    )
    if isinstance(text, io.BytesIO):
        try:
            sent_msg = await context.bot.send_voice(
                chat_id=chat_id,
                voice=text,
                reply_markup=reply_markup,
                message_thread_id=thread_id,
            )
            context.user_data["last_bot_msg_id"] = sent_msg.message_id
            return sent_msg
        finally:
            text.close()

    text = text.encode('utf16', errors='surrogatepass').decode('utf16')
    sent_msg =  await context.bot.send_message(
        update.effective_message.chat_id,
        text=text, reply_markup=reply_markup,
        message_thread_id=update.effective_message.message_thread_id)
    context.user_data["last_bot_msg_id"] = sent_msg.message_id
    return sent_msg

# надсилає в чат фото
async def send_image(update: Update, context: ContextTypes.DEFAULT_TYPE,
                     name: str) -> Message:
    with open(f'resources/images/{name}.jpg', 'rb') as image:
        return await context.bot.send_photo(chat_id=update.effective_chat.id,
                                            photo=image)

# відображає команду та головне меню
async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE,
                         commands: dict):
    command_list = [BotCommand(key, value) for key, value in commands.items()]
    await context.bot.set_my_commands(command_list, scope=BotCommandScopeChat(
        chat_id=update.effective_chat.id))
    await context.bot.set_chat_menu_button(menu_button=MenuButtonCommands(),
                                           chat_id=update.effective_chat.id)

# завантажує повідомлення з папки /resources/messages/
def load_message(name):
    with open("resources/messages/" + name + ".txt", "r",
              encoding="utf8") as file:
        return file.read()

# завантажує промпт з папки /resources/prompts/
def load_prompt(name):
    with open("resources/prompts/" + name + ".txt", "r",
              encoding="utf8") as file:
        file_read = file.read()
        return file_read

# відаляє кнопки після того,як користувач обрав дію для запобігання повторного запиту
async def clear_buttons(update: Update,context: ContextTypes.DEFAULT_TYPE):
    lst_msg_bot_id = context.user_data.get('last_bot_msg_id')
    if lst_msg_bot_id:
        try:
            await context.bot.edit_message_reply_markup(chat_id=update.effective_chat.id,
                                                        message_id=lst_msg_bot_id,
                                                        reply_markup=None)
        except Exception:
            pass

# обробник кнопок
async def button_handler(update: Update,context: ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update,context)
    query = update.callback_query
    await query.answer()
    print(query.data)
    context.user_data['last_button'] = query.data
    return query.data

# обробка повідомлень від користувача
async def user_answer_handler(update: Update,
                                   context: ContextTypes.DEFAULT_TYPE):
    await clear_buttons(update,context)
    message = update.effective_message
    if message.text:
        return message.text
    if message.voice:
        # print(lst_msg_bot_id)
        return message.voice
    if message.photo:
        photo = message.photo[-1]
        tg_file = await photo.get_file()
        buf = BytesIO()
        await tg_file.download_to_memory(buf)
        base64_image = base64.b64encode(buf.getvalue()).decode("utf-8")
        return base64_image

# розпізнавання голосових повідомлень
def recognize_speech(file_bytes:io.BytesIO) -> str:
    segments, _ = model.transcribe(file_bytes, beam_size=5,language="uk",vad_filter=True)
    return "".join(segment.text for segment in segments).strip()

# голосове повідомлення перетворює в текст
async def voice_to_text(update: Update,context: ContextTypes.DEFAULT_TYPE,voice_message:Voice):
    voice_file = await context.bot.get_file(voice_message.file_id)
    audio_bytes = await voice_file.download_as_bytearray()
    audio_stream = io.BytesIO(audio_bytes)
    try:
        text = await asyncio.to_thread(recognize_speech,audio_stream)
        if text:
            return text
        else:
            await update.effective_message.reply_text("Нажаль не можу розібрати слова.Спробуй ще раз:")
            return None
    except Exception as e:
        print(f"Ошибка распознавания голоса: {e}")
        await update.effective_message.reply_text("Произошла ошибка при обработке голосового сообщения.")
        return None
    finally:
        audio_stream.close()

# чистить відповідь від чата GPT від нечитабельних символів
def clean_response_gpt(msg:str):
    # видаляє Markdown (*, _, #, `)
    msg = re.sub(r'[*_#`~>\[\]()]', '', msg)
    # залишає тільки літери , цифри ,знаки пунктуації
    msg = re.sub(r'[^\w\s.,!?;:\-—–\'’"«»]', '', msg)
    return msg

# перевертає текст на голосове повідомлення
async def text_to_voice(update: Update,context: ContextTypes.DEFAULT_TYPE,voice_message:str):
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="record_voice")
    communicate = edge_tts.Communicate(clean_response_gpt(voice_message), voice="uk-UA-PolinaNeural")
    voice_stream = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            voice_stream.write(chunk["data"])
    voice_stream.seek(0)  # Перематываем поток в начало перед отправкой
    voice_stream.name = "voice.mp3"
    try:
        await update.effective_message.reply_voice(voice=voice_stream)#,caption=voice_message[:1024])-текстовое описание голосового
        return voice_stream
    except Exception:
        await update.effective_message.reply_text(update,context,f"Зараз не можу розмовляти, тому відповім текстом: {voice_message}")
    finally:
        voice_stream.close()

class Dialog:
    pass