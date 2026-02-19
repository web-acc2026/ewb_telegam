import random
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from cryptography.fernet import Fernet
from appwrite.client import Client
from appwrite.services.databases import Databases
from appwrite.id import ID

# --- CONFIGURATION ---
MY_KEY = b'vY6B_m9-pX_Yw3j4_2H5kL1zV8m9N0xP7Q-R6T2u8W4=' 
cipher_suite = Fernet(MY_KEY)

BOT_TOKEN = '8459816702:AAHem332EUczVnRKYYxQvQSqRQFjD-SNo-E'
ADMIN_USER_ID = 7130966571

APPWRITE_ENDPOINT = 'https://sgp.cloud.appwrite.io/v1'
APPWRITE_PROJECT_ID = '69966fcb001a4bbbc6f1'
DATABASE_ID = '69966ff8003c2ac23852'
API_KEY = 'Standard_36d11460837f75f943871254a80a16c3eb65c3d22e871b34eb3420a2cae7dec97b4966bd04a634f75ac8245f874f9e54f47a16ea378560fbff816e6558610cc4927e8f2099367675b52d88331eff8d338ea79773b069f86b6c21a7fab679fc56debdfa74579af605c1e20773c0a0d7d7f8df91f1b2d92d781f04fe7a831ee714'

# Admin ဆောက်ထားသော Table ID (user_limits) ကို သုံးပါမည်
TABLE_ID = 'user_limits' 

client = Client()
client.set_endpoint(APPWRITE_ENDPOINT).set_project(APPWRITE_PROJECT_ID).set_key(API_KEY)
databases = Databases(client)

async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_USER_ID: return
    try:
        email, password = context.args[0].lower(), context.args[1]
        enc_pw = cipher_suite.encrypt(password.encode()).decode()
        databases.create_document(DATABASE_ID, TABLE_ID, ID.unique(), {
            'email': email, 'password': enc_pw, 'count': 0, 'last_date': '2000-01-01'
        })
        await update.message.reply_text(f"✅ သိမ်းပြီးပါပြီ- `{email}`", parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"⚠️ Error: {str(e)}")

async def get(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    today = datetime.now().strftime('%Y-%m-%d')
    try:
        try:
            user_doc = databases.get_document(DATABASE_ID, TABLE_ID, user_id)
            if user_doc['last_date'] == today:
                if user_doc['count'] >= 3:
                    await update.message.reply_text("🚫 ယနေ့အတွက် Limit (3/3) ပြည့်သွားပါပြီ။")
                    return
                new_count = user_doc['count'] + 1
            else: new_count = 1
        except: new_count = 1

        res = databases.list_documents(DATABASE_ID, TABLE_ID)
        valid_accounts = [d for d in res['documents'] if d.get('email') and '@' in d['email']]
        
        if not valid_accounts:
            await update.message.reply_text("❌ အကောင့်မရှိသေးပါ။")
            return
            
        acc = random.choice(valid_accounts)
        dec_pw = cipher_suite.decrypt(acc['password'].encode()).decode()

        data = {'count': new_count, 'last_date': today}
        try: databases.update_document(DATABASE_ID, TABLE_ID, user_id, data)
        except: databases.create_document(DATABASE_ID, TABLE_ID, user_id, data)

        await update.message.reply_text(f"🗝 **အကောင့်ထုတ်ယူမှု ({new_count}/3)**\n📧 Email: `{acc['email']}`\n🔑 Pass: `{dec_pw}`", parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"⚠️ Error: {str(e)}")

if __name__ == '__main__':
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("get", get))
    print("Bot is ready on Render!")
    app.run_polling()
