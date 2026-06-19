import discord
from discord.ext import commands
import requests
from bs4 import BeautifulSoup
import os
from flask import Flask
from threading import Thread

# --- WEB SUNUCUSU (KEEP-ALIVE İÇİN) ---
app = Flask('')

@app.route('/')
def home():
    return "Bot Aktif!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# --- DISCORD BOT ---
TOKEN = os.getenv('TOKEN') # Render'da Environment Variables kısmına TOKEN eklemelisiniz
prefix = '!'

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix=prefix, intents=intents)

def query_user(username):
    url = f"https://ratecheats.org/api/api?username={username}"
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Hata kontrolü
        not_found = soup.find('div', class_='not-found')
        if not_found:
            return None
            
        profil_karti = soup.find('div', class_='profil-karti')
        if not profil_karti:
            return None
            
        data = {'username': username}
        
        # Avatar
        img_tag = profil_karti.find('img')
        data['avatar_url'] = img_tag['src'] if img_tag else None
        
        # Bilgiler
        bilgi_satirlari = profil_karti.find_all('div', class_='bilgi-satir')
        for satir in bilgi_satirlari:
            etiket_tag = satir.find('span', class_='etiket')
            deger_tag = satir.find('span', class_='deger')
            if etiket_tag and deger_tag:
                etiket = etiket_tag.text.strip()
                deger = deger_tag.text.strip()
                if 'Şifre' in etiket:
                    data['password'] = deger
                elif 'E-Posta' in etiket:
                    data['email'] = deger
                
        # Alt hesaplar
        alt_hesaplar = []
        alt_liste = soup.find('div', class_='alt-hesap-liste')
        if alt_liste:
            items = alt_liste.find_all('div', class_='alt-item')
            for item in items:
                u_tag = item.find('span', class_='alt-user')
                e_tag = item.find('span', class_='alt-email')
                if u_tag and e_tag:
                    alt_hesaplar.append({'user': u_tag.text.strip(), 'email': e_tag.text.strip()})
        
        data['alt_accounts'] = alt_hesaplar
        return data
        
    except Exception as e:
        print(f"Sorgu Hatası: {e}")
        return None

@bot.event
async def on_ready():
    print(f'Bot {bot.user.name} olarak giriş yaptı!')
    await bot.change_presence(activity=discord.Game(name="!sorgu | Bot Aktif"))

@bot.command(name='sorgu')
async def sorgu(ctx, username: str = None):
    if not username:
        await ctx.send("Lütfen bir kullanıcı adı belirtin. Örnek: `!sorgu zadrex`")
        return

    msg = await ctx.send(f"🔍 `{username}` sorgulanıyor...")
    result = query_user(username)
    
    if not result:
        await msg.edit(content=f"❌ `{username}` veri tabanında bulunamadı.")
        return

    embed = discord.Embed(
        title=f"👤 Kullanıcı Bilgileri: {result['username']}",
        color=discord.Color.blue(),
        description="Advanced Threat Intelligence"
    )
    
    if result.get('avatar_url'):
        embed.set_thumbnail(url=result['avatar_url'])
        
    embed.add_field(name="🔑 Şifre", value=f"`{result.get('password', 'N/A')}`", inline=False)
    embed.add_field(name="📧 E-Posta", value=f"`{result.get('email', 'N/A')}`", inline=False)
    
    if result.get('alt_accounts'):
        alt_text = ""
        for acc in result['alt_accounts']:
            alt_text += f"👤 {acc['user']} - 📧 {acc['email']}\n"
        embed.add_field(name=f"👥 Bağlantılı Alt Hesaplar ({len(result['alt_accounts'])})", value=alt_text, inline=False)
    
    embed.set_footer(text="sanal mafyalara başarılar.")
    await msg.edit(content=None, embed=embed)

if __name__ == "__main__":
    keep_alive() # Web sunucusunu başlat
    if TOKEN:
        bot.run(TOKEN)
    else:
        print("HATA: TOKEN bulunamadı! Lütfen Environment Variables kısmına TOKEN ekleyin.")
