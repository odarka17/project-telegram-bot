# My Bot
![alt text](resources/images/avatar_main.jpg)
## Interactive telegram bot
A multifunctional Telegram bot powered by OpenAI 

___
### ✨ Features
- **🎲 Random Fact** *Get AI-generated random fact*
- **💬 GPT Session** *Chat session with ChatGPT*
- **🎭 Talk To a Famous Person** *AI adopts the persona and style of historical figures or celebrities*
- **🧠 Quiz** *Interactive game with questions and score tracking*
- **🎙️ Voice GPT** *Send voice messages and receive spoken AI responses*
- **🖼️ Image Recognize** *Send photos or images to the bot for description*


### 🛠️ Tech Stack
- **Python 3.10+**
- **[python-telegram-bot](https://python-telegram-bot.org)** — Asynchronous Telegram Bot API wrapper.
- **[OpenAI API](https://openai.com)** — Powers text generation and vision (image recognition).
- **[faster-whisper](https://github.com)** — Fast local Speech-to-Text (STT) transcription.
- **[edge-tts](https://github.com)** — Neural Text-to-Speech (TTS) audio generation.
- **[PyAV (`av`)](https://github.com)** — Audio/video stream processing and format conversion 

### 🚀 How to start
***Follow these steps to set up and run the bot locally:***

**1. Clone the repository [GitHub](https://www.example.com)**

**2. Create and activate a virtual environment**
```bash
python -m venv .venv
```
* **Windows:**
  ```bash
  .venv\Scripts\activate
  ```
* **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

**3. Install requirements**
```bash
pip install -r requirements.txt
```

**4. Configure API Keys & Tokens**
1. **OpenAI API Key:** Make sure `OPENAI_API_KEY` is set in your environment variables:
   * **Windows (CMD):** \
     `set OPENAI_API_KEY="your_openai_api_key"`
   * **Windows (PowerShell):** \
     `$env:OPENAI_API_KEY="your_openai_api_key"`
   * **macOS / Linux (Terminal):** \
     `export OPENAI_API_KEY="your_openai_api_key"`\
   \
   *(Note: On macOS, GUI apps like PyCharm do not inherit terminal variables from `~/.zshrc`)* 
        * **PyCharm (macOS / Windows / Linux):**
     
          - Click the **Run/Debug Configurations** >> **Edit Configurations...**.
          - Find the **Environment variables** field and click the list icon on the right.
          - Add `OPENAI_API_KEY` with your key value, click **OK**, and restart the script.
    
2. **Telegram Token:** Create `credentials.py` file in the root directory of the project and insert your Telegram Bot token (obtained from [@BotFather](https://t.me/BotFather)):
   ```python
   TELEGRAM_TOKEN = "your_telegram_bot_token"
   ```
   *(Note: Remember to add `credentials.py` to your `.gitignore` file so you don't accidentally push your token to GitHub!)*

**5. Run the bot**
```bash
python bot.py
```




