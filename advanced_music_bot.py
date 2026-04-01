import logging
import os
import re
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from yt_dlp import YoutubeDL

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Replace with your actual bot token
TOKEN = '8658732625:AAEkqcOxmcgd8VkvwF5P1RQ2WVBNNfOGp-s'

# Myanmar Messages
START_MSG = "မင်္ဂလာပါ! 🙏\nကျွန်တော်က YouTube ကနေ သီချင်းတွေကို MP3 အဖြစ် ရှာဖွေပေးမယ့် Bot ဖြစ်ပါတယ်။\n\nနားထောင်ချင်တဲ့ သီချင်းနာမည်ကို ရိုက်ပို့ပေးပါခင်ဗျာ။\nဒါမှမဟုတ် YouTube Link ကို တိုက်ရိုက်ပို့ပြီး MP3 ဒေါင်းလုဒ်လုပ်နိုင်ပါတယ်။"
SEARCHING_MSG = "🔍 \"{}\" ကို ရှာဖွေနေပါတယ်... ခဏစောင့်ပေးပါခင်ဗျာ။"
FOUND_MSG = "🎵 သီချင်းတွေ့ပါပြီ- \n\n📌 **{}**\n\nအောက်က Button ကိုနှိပ်ပြီး MP3 ဒေါင်းလုဒ်လုပ်နိုင်ပါတယ်။"
DOWNLOADING_MSG = "📥 MP3 ဖိုင်ကို ပြောင်းလဲနေပါတယ်... ခဏလေးပါ။"
ERROR_MSG = "❌ အဆင်မပြေဖြစ်သွားပါတယ်။ နောက်တစ်ကြိမ် ပြန်ကြိုးစားကြည့်ပါ သို့မဟုတ် သီချင်းနာမည်/Link ကို ပိုမိုတိကျစွာ ရိုက်ပေးပါ။"
NOT_FOUND_MSG = "😔 တောင်းပန်ပါတယ်၊ သင်ရှာတဲ့ သီချင်းကို ရှာမတွေ့ပါဘူး။ တခြားနာမည်တစ်ခုနဲ့ ထပ်ရှာကြည့်ပေးပါ။"
INVALID_LINK_MSG = "⚠️ တောင်းပန်ပါတယ်၊ သင်ပို့လိုက်တဲ့ Link က YouTube Link မဟုတ်ပါဘူး။ မှန်ကန်တဲ့ YouTube Link ကို ပို့ပေးပါ။"

# More robust Regex for YouTube URL validation
YOUTUBE_URL_REGEX = r"(?:https?://)?(?:www\.)?(?:m\.)?(?:youtube\.com|youtu\.be)/(?:watch\?v=|embed/|v/|)([^\&\?\n]{11})"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(START_MSG)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text
    
    # Check if the message is a YouTube URL
    match = re.search(YOUTUBE_URL_REGEX, text)
    if match:
        video_id = match.group(1)
        youtube_url = f"https://www.youtube.com/watch?v={video_id}"
        await process_youtube_link(update, context, youtube_url, video_id)
    else:
        await search_music(update, context, text)

async def process_youtube_link(update: Update, context: ContextTypes.DEFAULT_TYPE, url: str, video_id: str) -> None:
    status_msg = await update.message.reply_text(SEARCHING_MSG.format("YouTube Link"))

    try:
        ydl_opts = {
            'format': 'bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            if info:
                video_title = info.get('title', 'Unknown Title')
                # Ensure we store the correct URL for download, which is often webpage_url
                video_download_url = info.get('webpage_url', url)
                
                keyboard = [
                    [InlineKeyboardButton("🎵 MP3 ဒေါင်းလုဒ်လုပ်ရန်", callback_data=f"dl_{video_id}")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await status_msg.edit_text(
                    FOUND_MSG.format(video_title),
                    reply_markup=reply_markup,
                    parse_mode='Markdown'
                )
                context.bot_data[video_id] = {'url': video_download_url, 'title': video_title}
            else:
                await status_msg.edit_text(INVALID_LINK_MSG)

    except Exception as e:
        logger.error(f"Process Link Error: {e}")
        await status_msg.edit_text(ERROR_MSG)

async def search_music(update: Update, context: ContextTypes.DEFAULT_TYPE, query: str) -> None:
    status_msg = await update.message.reply_text(SEARCHING_MSG.format(query))

    try:
        ydl_opts_search = {
            'format': 'bestaudio/best',
            'noplaylist': True,
            'default_search': 'ytsearch1', 
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        
        with YoutubeDL(ydl_opts_search) as ydl:
            info = ydl.extract_info(query, download=False)
            
            if info and 'entries' in info and len(info['entries']) > 0:
                video = info['entries'][0]
                video_id = video.get('id')
                video_url = video.get('url') # This is the direct video URL from yt-dlp search
                video_title = video.get('title')
                
                keyboard = [
                    [InlineKeyboardButton("🎵 MP3 ဒေါင်းလုဒ်လုပ်ရန်", callback_data=f"dl_{video_id}")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await status_msg.edit_text(
                    FOUND_MSG.format(video_title),
                    reply_markup=reply_markup,
                    parse_mode='Markdown'
                )
                context.bot_data[video_id] = {'url': video_url, 'title': video_title}
            else:
                await status_msg.edit_text(NOT_FOUND_MSG)

    except Exception as e:
        logger.error(f"Search Error: {e}")
        await status_msg.edit_text(ERROR_MSG)

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if data.startswith("dl_"):
        video_id = data.split("_")[1]
        video_info = context.bot_data.get(video_id)
        
        if not video_info:
            await query.edit_message_text("❌ အချက်အလက်များ သက်တမ်းကုန်ဆုံးသွားပါပြီ။ ပြန်လည်ရှာဖွေပေးပါ။")
            return

        await query.edit_message_text(DOWNLOADING_MSG)
        
        temp_filename = f"music_{video_id}.mp3"
        
        try:
            ydl_opts_download = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': f"music_{video_id}.%(ext)s",
                'noplaylist': True,
                'quiet': True,
                'no_warnings': True,
            }
            
            with YoutubeDL(ydl_opts_download) as ydl:
                ydl.download([video_info['url']])
            
            if os.path.exists(temp_filename):
                with open(temp_filename, 'rb') as audio:
                    await context.bot.send_audio(
                        chat_id=update.effective_chat.id,
                        audio=audio,
                        title=video_info['title'],
                        caption=f"✅ {video_info['title']} ကို ပို့ပေးလိုက်ပါပြီ။"
                    )
                os.remove(temp_filename)
                await query.delete_message()
            else:
                await query.edit_message_text("❌ ဖိုင်ဒေါင်းလုဒ်လုပ်ရာတွင် အမှားအယွင်းရှိနေပါသည်။")
                
        except Exception as e:
            logger.error(f"Download Error: {e}")
            await query.edit_message_text(f"❌ အမှားအယွင်း: {str(e)}")
            if os.path.exists(temp_filename):
                os.remove(temp_filename)

def main() -> None:
    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(CallbackQueryHandler(button_callback))

    print("Bot is running...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
