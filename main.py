import discord
from discord.ext import commands
import requests
from bs4 import BeautifulSoup
import os
from flask import Flask
from threading import Thread

# --- WEB SUNUCUSU ---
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
TOKEN = os.getenv('TOKEN')
prefix = '!'

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix=prefix, intents=intents)

def query_user(username):
    url = f"https://ratecheats.org/api/api?username={username}"
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=15)
        
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        if "bulunamadı" in response.text.lower() or soup.find('div', class_='not-found'):
            return "NOT_FOUND"
            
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
                
        # Alt hesaplar (Sınırsız)
        alt_hesaplar = []
        alt_liste = soup.find('div', class_='alt-hesap-liste')
        if alt_liste:
            items = alt_liste.find_all('div', class_='alt-item')
            for item in items:
                u_tag = item.find('span', class_='alt-user')
                e_tag = item.find('span', class_='alt-email')
                if u_tag and e_tag:
                    alt_hesaplar.append(f"👤 {u_tag.text.strip()} - 📧 {e_tag.text.strip()}")
        
        data['alt_accounts'] = alt_hesaplar
        return data
        
    except Exception as e:
        print(f"Sorgu Hatası: {e}")
        return "ERROR"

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
    
    if result == "NOT_FOUND":
        await msg.edit(content=f"❌ `{username}` veri tabanında bulunamadı.")
        return
    elif result == "ERROR" or result is None:
        await msg.edit(content=f"⚠️ `{username}` sorgulanırken bir hata oluştu.")
        return

    # Ana Bilgiler Embed'i
    embed = discord.Embed(
        title=f"👤 Kullanıcı: {result['username']}",
        color=discord.Color.blue(),
        description="Advanced Threat Intelligence"
    )
    
    if result.get('avatar_url'):
        embed.set_thumbnail(url=result['avatar_url'])
        
    embed.add_field(name="🔑 Şifre", value=f"`{result.get('password', 'N/A')}`", inline=False)
    embed.add_field(name="📧 E-Posta", value=f"`{result.get('email', 'N/A')}`", inline=False)
    
    try:
        # Önce ana bilgileri gönder
        await ctx.author.send(embed=embed)
        
        # Alt hesaplar varsa onları parça parça gönder
        if result.get('alt_accounts'):
            alt_list = result['alt_accounts']
            total = len(alt_list)
            
            # Alt hesapları 10'arlı gruplara bölerek gönder (Mesaj sınırına takılmamak için)
            chunk_size = 15
            for i in range(0, total, chunk_size):
                chunk = alt_list[i:i + chunk_size]
                chunk_text = "\n".join(chunk)
                
                alt_embed = discord.Embed(
                    title=f"👥 Bağlantılı Alt Hesaplar ({total})",
                    description=chunk_text,
                    color=discord.Color.blue()
                )
                if i == 0:
                    alt_embed.set_footer(text="sanal mafyalara başarılar.")
                
                await ctx.author.send(embed=alt_embed)
        
        await msg.edit(content=f"✅ `{username}` sonucu DM kutuna gönderildi!")
        
    except discord.Forbidden:
        await msg.edit(content=f"⚠️ `{username}` sonucunu gönderemedim. Lütfen DM kutunu aç!")
    except Exception as e:
        print(f"Hata: {e}")
        await msg.edit(content="💥 Bir hata oluştu.")

if __name__ == "__main__":
    keep_alive()
    if TOKEN:
        bot.run(TOKEN)
