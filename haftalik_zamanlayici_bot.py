import os, json, time, threading
from datetime import datetime
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters

BOT_TOKEN = "7208718039:AAEs_IHFcAakd3czMNhHkUVmAGLRhbUNtS4"  # Bot tokenınızı buraya girin
GRUP_CHAT_ID = -1002416447190  # Grup ID'nizi buraya girin

# Dosya adları
GUNLUK_DOSYA = "gunluk_planlar.json"
HAFTALIK_DOSYA = "haftalik_planlar.json"
TARIHLI_DOSYA = "tarihli_planlar.json"
ETIKET_DOSYA = "etiketli_kullanicilar.json"
YETKILI_DOSYA = "yetkili_kullanicilar.json"

GEÇICI_MESAJLAR = {}
def json_yukle(dosya):
    if os.path.exists(dosya):
        with open(dosya, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def json_kaydet(dosya, veri):
    with open(dosya, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
GUNLUK_PLANLAR = json_yukle(GUNLUK_DOSYA)
HAFTALIK_PLANLAR = json_yukle(HAFTALIK_DOSYA)
TARIHLI_PLANLAR = json_yukle(TARIHLI_DOSYA)
ETIKETLI_KULLANICILAR = json_yukle(ETIKET_DOSYA)
YETKILI_KULLANICILAR = json_yukle(YETKILI_DOSYA)
ETIKETLI_KULLANICILAR = [
    k if isinstance(k, dict) else {"id": k, "ad": None}
    for k in ETIKETLI_KULLANICILAR
]
for sabit_id in [7670531310, 7266932288]:
    if sabit_id not in YETKILI_KULLANICILAR:
        YETKILI_KULLANICILAR.append(sabit_id)
        json_kaydet(YETKILI_DOSYA, YETKILI_KULLANICILAR)
def mesajlari_etiketle(mesaj):
    etiketli_mesajlar = []
    for k in ETIKETLI_KULLANICILAR:
        if k.get("id") and k.get("ad"):
            etiket = f"<a href='tg://user?id={k['id']}'>📢 {k['ad']}</a>"
        elif k.get("id"):
            etiket = f"<a href='tg://user?id={k['id']}'>📢</a>"
        elif k.get("ad"):
            etiket = f"📢 {k['ad']}"
        else:
            continue
        etiketli_mesajlar.append(f"{etiket} {mesaj}")
    return etiketli_mesajlar
def yetkili_mi(uid):
    return uid in YETKILI_KULLANICILAR
def hazirla(update, context):
    uid = update.effective_user.id
    if not yetkili_mi(uid):
        update.message.reply_text("❌ Yetkiniz yok.")
        return
    mesaj = " ".join(context.args).replace("\\n", "\n")
    GEÇICI_MESAJLAR[uid] = mesaj
    butonlar = [
        [InlineKeyboardButton("🟢 Etiketli Gönder", callback_data="etiketli")],
        [InlineKeyboardButton("🔵 Etiketsiz Gönder", callback_data="etiketsiz")]
    ]
    update.message.reply_text("📨 Mesaj hazır. Nasıl göndermek istersiniz?", reply_markup=InlineKeyboardMarkup(butonlar))
    import time  # En üste eklemeyi unutma
def buton_cevapla(update, context):
    query = update.callback_query
    query.answer()
    uid = query.from_user.id
    mesaj = GEÇICI_MESAJLAR.get(uid)
    if not mesaj:
        query.edit_message_text("⚠️ Gönderilecek mesaj bulunamadı.")
        return
    if query.data == "etiketli":
        for m in mesajlari_etiketle(mesaj):
            context.bot.send_message(chat_id=GRUP_CHAT_ID, text=m, parse_mode="HTML" )
            time.sleep(25)
    else:
        context.bot.send_message(chat_id=GRUP_CHAT_ID, text=mesaj)
    query.edit_message_text("✅ Mesaj gönderildi.")
def etiket_ekle_id(update, context): 
    if not yetkili_mi(update.effective_user.id):
        update.message.reply_text("❌ Yetkiniz yok.")
        return
    try:
        yeni_id = int(context.args[0])
        if any(k.get("id") == yeni_id for k in ETIKETLI_KULLANICILAR):
            update.message.reply_text("ℹ️ Bu ID zaten listede.")
            return
        ETIKETLI_KULLANICILAR.append({"id": yeni_id, "ad": None})
        json_kaydet(ETIKET_DOSYA, ETIKETLI_KULLANICILAR)
        update.message.reply_text(f"✅ ID eklendi: {yeni_id}")
    except:
        update.message.reply_text("⚠️ Geçersiz ID.")
def etiket_ekle_ad(update, context):
    if not yetkili_mi(update.effective_user.id):
        update.message.reply_text("❌ Yetkiniz yok.")
        return
    ad = context.args[0]
    if not ad.startswith("@"):
        ad = f"@{ad}"
    if any(k.get("ad") == ad for k in ETIKETLI_KULLANICILAR):
        update.message.reply_text("ℹ️ Bu kullanıcı adı zaten listede.")
        return
    ETIKETLI_KULLANICILAR.append({"id": None, "ad": ad})
    json_kaydet(ETIKET_DOSYA, ETIKETLI_KULLANICILAR)
    update.message.reply_text(f"✅ Kullanıcı adı eklendi: {ad}")
def etiket_liste(update, context):
    if not yetkili_mi(update.effective_user.id):
        update.message.reply_text("❌ Yetkiniz yok.")
        return
    if not ETIKETLI_KULLANICILAR:
        update.message.reply_text("📭 Etiketli kullanıcı yok.")
        return
    liste = "\n".join([
        f"- {k['ad']} ({k['id']})" if k.get("ad") and k.get("id") else
        f"- {k['ad']}" if k.get("ad") else
        f"- {k['id']}"
        for k in ETIKETLI_KULLANICILAR
    ])
    update.message.reply_text(f"📣 Etiketli Kullanıcılar:\n{liste}")
def yetkili_ekle(update, context):
    uid = update.effective_user.id
    if not yetkili_mi(uid):
        update.message.reply_text("❌ Yetkiniz yok.")
        return
    try:
        yeni_id = int(context.args[0])
        if yeni_id in YETKILI_KULLANICILAR:
            update.message.reply_text("ℹ️ Bu kullanıcı zaten yetkili.")
            return
        YETKILI_KULLANICILAR.append(yeni_id)
        json_kaydet(YETKILI_DOSYA, YETKILI_KULLANICILAR)
        update.message.reply_text(f"✅ {yeni_id} yetkili olarak eklendi.")
    except:
        update.message.reply_text("⚠️ Geçersiz kullanıcı ID.")
def yetkili_sil(update, context):
    uid = update.effective_user.id
    if not yetkili_mi(uid):
        update.message.reply_text("❌ Yetkiniz yok.")
        return
    try:
        silinecek_id = int(context.args[0])
        if silinecek_id in YETKILI_KULLANICILAR:
            YETKILI_KULLANICILAR.remove(silinecek_id)
            json_kaydet(YETKILI_DOSYA, YETKILI_KULLANICILAR)
            update.message.reply_text(f"❌ {silinecek_id} yetkili listesinden çıkarıldı.")
        else:
            update.message.reply_text("⚠️ Bu kullanıcı yetkili değil.")
    except:
        update.message.reply_text("⚠️ Geçersiz kullanıcı ID.")
def yetkili_liste(update, context):
    if not yetkili_mi(update.effective_user.id):
        update.message.reply_text("❌ Yetkiniz yok.")
        return
    if not YETKILI_KULLANICILAR:
        update.message.reply_text("📭 Yetkili kullanıcı yok.")
        return
    liste = "\n".join([f"- {uid}" for uid in YETKILI_KULLANICILAR])
    update.message.reply_text(f"🔐 Yetkili Kullanıcılar:\n{liste}")
def yeni_uye_ekle(update, context):
    for uye in update.message.new_chat_members:
        uid = uye.id
        ad = uye.username or uye.first_name or None
        if not any(k.get("id") == uid for k in ETIKETLI_KULLANICILAR):
            ETIKETLI_KULLANICILAR.append({
                "id": uid,
                "ad": f"@{ad}" if ad and not ad.startswith("@") else ad
            })
            json_kaydet(ETIKET_DOSYA, ETIKETLI_KULLANICILAR)
            context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"👋 Hoş geldin {ad or uid}! Etiket listesine eklendin."
            )
def mesaj_yazani_tani(update, context):
    user = update.effective_user
    uid = user.id
    ad = user.username or user.first_name or None
    if not any(k.get("id") == uid for k in ETIKETLI_KULLANICILAR):
        ETIKETLI_KULLANICILAR.append({
            "id": uid,
            "ad": f"@{ad}" if ad and not ad.startswith("@") else ad
        })
        json_kaydet(ETIKET_DOSYA, ETIKETLI_KULLANICILAR)
def planla(update, context):
    uid = update.effective_user.id
    if not yetkili_mi(uid):
        update.message.reply_text("❌ Yetkiniz yok.")
        return

    if len(context.args) < 3:
        update.message.reply_text("Kullanım:\n/planla günlük HH:MM mesaj\n/planla haftalık Gün HH:MM mesaj\n/planla tarih YYYY-MM-DD HH:MM mesaj")
        return

    tur = context.args[0].lower()
    if tur == "günlük":
        saat = context.args[1]
        mesaj = " ".join(context.args[2:])
        GUNLUK_PLANLAR[saat] = mesaj
        json_kaydet(GUNLUK_DOSYA, GUNLUK_PLANLAR)
        update.message.reply_text(f"✅ Her gün {saat} için planlandı.")

    elif tur == "haftalık":
        gun = context.args[1].capitalize()
        saat = context.args[2]
        mesaj = " ".join(context.args[3:])
        anahtar = f"{gun} {saat}"
        HAFTALIK_PLANLAR[anahtar] = mesaj
        json_kaydet(HAFTALIK_DOSYA, HAFTALIK_PLANLAR)
        update.message.reply_text(f"✅ Her {anahtar} için planlandı.")

    elif tur == "tarih":
        tarih = context.args[1]
        saat = context.args[2]
        mesaj = " ".join(context.args[3:])
        anahtar = f"{tarih} {saat}"
        TARIHLI_PLANLAR[anahtar] = mesaj
        json_kaydet(TARIHLI_DOSYA, TARIHLI_PLANLAR)
        update.message.reply_text(f"✅ {anahtar} için planlandı.")
    else:
        update.message.reply_text("⚠️ Tür 'günlük', 'haftalık' veya 'tarih' olmalı.")
def kontrol_et_gunluk(bot):
    while True:
        simdi = datetime.now().strftime("%H:%M")
        if simdi in GUNLUK_PLANLAR:
            for m in mesajlari_etiketle(GUNLUK_PLANLAR[simdi]):
                bot.send_message(chat_id=GRUP_CHAT_ID, text=m, parse_mode="HTML")
        time.sleep(60)
def kontrol_et_haftalik(bot):
    while True:
        simdi = datetime.now()
        gun_tr = {
            "Monday": "Pazartesi", "Tuesday": "Salı", "Wednesday": "Çarşamba",
            "Thursday": "Perşembe", "Friday": "Cuma", "Saturday": "Cumartesi", "Sunday": "Pazar"
        }[simdi.strftime("%A")]
        saat = simdi.strftime("%H:%M")
        anahtar = f"{gun_tr} {saat}"
        if anahtar in HAFTALIK_PLANLAR:
            for m in mesajlari_etiketle(HAFTALIK_PLANLAR[anahtar]):
                bot.send_message(chat_id=GRUP_CHAT_ID, text=m, parse_mode="HTML")
        time.sleep(60)
def kontrol_et_tarihli(bot):
    while True:
        simdi = datetime.now().strftime("%Y-%m-%d %H:%M")
        if simdi in TARIHLI_PLANLAR:
            for m in mesajlari_etiketle(TARIHLI_PLANLAR[simdi]):
                bot.send_message(chat_id=GRUP_CHAT_ID, text=m, parse_mode="HTML")
            TARIHLI_PLANLAR.pop(simdi)
            json_kaydet(TARIHLI_DOSYA, TARIHLI_PLANLAR)
        time.sleep(60)
updater = Updater(BOT_TOKEN, use_context=True)
dp = updater.dispatcher

# Komutlar
dp.add_handler(CommandHandler("hazirla", hazirla))
dp.add_handler(CallbackQueryHandler(buton_cevapla))
dp.add_handler(CommandHandler("planla", planla))
dp.add_handler(CommandHandler("etiket_ekle_id", etiket_ekle_id))
dp.add_handler(CommandHandler("etiket_ekle_ad", etiket_ekle_ad))
dp.add_handler(CommandHandler("etiket_liste", etiket_liste))
dp.add_handler(CommandHandler("yetkili_ekle", yetkili_ekle))
dp.add_handler(CommandHandler("yetkili_sil", yetkili_sil))
dp.add_handler(CommandHandler("yetkili_liste", yetkili_liste))

# Yeni üye ve mesaj yazanı tanıma
dp.add_handler(MessageHandler(Filters.status_update.new_chat_members, yeni_uye_ekle))
dp.add_handler(MessageHandler(Filters.text & Filters.chat_type.groups, mesaj_yazani_tani))

# Zamanlayıcılar
threading.Thread(target=kontrol_et_gunluk, args=(updater.bot,), daemon=True).start()
threading.Thread(target=kontrol_et_haftalik, args=(updater.bot,), daemon=True).start()
threading.Thread(target=kontrol_et_tarihli, args=(updater.bot,), daemon=True).start()

# Başlat
print("Bot başlatılıyor...")
updater.start_polling()
updater.idle()
