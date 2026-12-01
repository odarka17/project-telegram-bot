import asyncio
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, \
    BotCommand, MenuButtonCommands, BotCommandScopeChat,Voice, MenuButtonDefault
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes
import io

import edge_tts
from faster_whisper import WhisperModel
import av

_orig_av_open = av.open
def _patched_av_open(*args, **kwargs):
    kwargs.pop("metadata_errors", None)
    return _orig_av_open(*args, **kwargs)
av.open = _patched_av_open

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


# надсилає в чат текстове повідомлення, та додає до нього кнопки

##########  my button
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
    return await context.bot.send_message(
        update.effective_message.chat_id,
        text=text, reply_markup=reply_markup,
        message_thread_id=update.effective_message.message_thread_id)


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


# видаляємо команди для конкретного чату
# async def hide_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     await context.bot.delete_my_commands(
#         scope=BotCommandScopeChat(chat_id=update.effective_chat.id))
#     await context.bot.set_chat_menu_button(menu_button=MenuButtonDefault(),
#                                            chat_id=update.effective_chat.id)


# завантажує повідомлення з папки /resources/messages/
def load_message(name):
    with open("resources/messages/" + name + ".txt", "r",
              encoding="utf8") as file:
        return file.read()


# завантажує промпт з папки /resources/prompts/
def load_prompt(name,context:ContextTypes.DEFAULT_TYPE|None = None):
    with open("resources/prompts/" + name + ".txt", "r",
              encoding="utf8") as file:
        file_read = file.read()
        if context is not None:
            context.user_data["prompt"] = file_read
        return file_read


# async def default_callback_handler(update: Update,
#                                    context: ContextTypes.DEFAULT_TYPE):
#     await update.callback_query.answer()
#     query = update.callback_query.data
#     await send_html(update, context, f'You have pressed button with {query} callback')

async def button_handler(update: Update,
                                   context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['last_button'] = query.data
    return query.data

async def user_answer_handler(update: Update,
                                   context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    if message.text:
        # print('text')
        return message.text
    if message.voice:
        # print("voice")
        return message.voice
    return None

def recognize_speech(file_bytes:io.BytesIO) -> str:
    segments, _ = model.transcribe(file_bytes, beam_size=5,language="uk",vad_filter=True)
    return "".join(segment.text for segment in segments).strip()

async def voice_to_text(update: Update,context: ContextTypes.DEFAULT_TYPE,voice_message:Voice):
    voice_file = await context.bot.get_file(voice_message.file_id)
    # await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    # with tempfile.NamedTemporaryFile(delete=False,suffix=".ogg") as temp_file:
    #     temp_path = temp_file.name

    audio_bytes = await voice_file.download_as_bytearray()
    audio_stream = io.BytesIO(audio_bytes)

    try:
        # await voice_file.download_to_drive(temp_path)
        # text = await asyncio.to_thread(recognize_speech,temp_path)
        text = await asyncio.to_thread(recognize_speech,audio_stream)

        if text:
            # await update.effective_message.reply_text(text)
            return text
        else:
            # await update.effective_message.reply_text("Не удалось разобрать слова.")
            return "Не удалось разобрать слова."
    except Exception as e:
        # await update.effective_message.reply_text(f"Произошла ошибка: {e}")
        return f"Произошла ошибка: {e}"

    finally:
        audio_stream.close()
        # if os.path.exists(temp_path):
        #     os.remove(temp_path)

async def text_to_voice(update: Update,context: ContextTypes.DEFAULT_TYPE,voice_message:str):
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="record_voice")
    communicate = edge_tts.Communicate(voice_message, voice="uk-UA-PolinaNeural")

    voice_stream = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            voice_stream.write(chunk["data"])

    voice_stream.seek(0)  # Перематываем поток в начало перед отправкой
    voice_stream.name = "voice.ogg"

    try:
        await update.effective_message.reply_voice(voice=voice_stream)#,caption=voice_message[:1024])-текстовое описание голосового
        return voice_stream
    finally:
        voice_stream.close()






class Dialog:
    pass