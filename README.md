# 🛡️ Discord Koruma Botu

Discord sunucunuzu korumak için tasarlanmış gelişmiş koruma botu. Ban, kick, webhook ve rol koruması sağlar.

## ✨ Özellikler

### 🔒 Koruma Sistemleri
- **Ban Koruması**: Yetkisiz ban işlemlerini tespit eder ve loglar
- **Kick Koruması**: Yetkisiz kick işlemlerini tespit eder ve loglar  
- **Webhook Koruması**: Tehlikeli webhook oluşturulmasını engeller
- **Rol Koruması**: Tehlikeli yetkili rol oluşturulmasını/düzenlenmesini tespit eder

### 📋 Beyazliste Sistemi
- Güvenilir yetkililer beyazlisteye eklenebilir
- Beyazlisteli kullanıcıların sınırı yoktur
- Sadece sunucu sahibi ve yöneticiler beyazliste yönetebilir

### 📊 İhlal Takip Sistemi
- Her yetkili için 3 hak sistemi
- İhlaller otomatik olarak takip edilir
- 3 ihlal sonrası tehlikeli yetkiler otomatik kaldırılır
- 24 saat sonra ihlaller sıfırlanır

### 📝 Detaylı Loglama
- Tüm işlemler belirtilen log kanalına kaydedilir
- Hangi yetkili, kimi, ne sebeple banladı/kickledi bilgisi
- Kalan hak sayısı gösterilir
- Beyazlisteli kullanıcılar için özel mesajlar

## 🚀 Kurulum

### 1. Gereksinimler
```bash
pip install -r requirements.txt
```

### 2. Konfigürasyon
`.env.example` dosyasını `.env` olarak kopyalayın ve düzenleyin:

```env
DISCORD_TOKEN=your_bot_token_here
LOG_CHANNEL_ID=your_log_channel_id_here
GUILD_ID=your_guild_id_here
```

### 3. Bot Yetkilerini Ayarlama
Bot davet ederken şu yetkileri verin:
- `Read Messages/View Channels`
- `Send Messages`
- `Embed Links`
- `Read Message History`
- `View Audit Log`
- `Manage Roles`
- `Manage Webhooks`

### 4. Botu Çalıştırma
```bash
python bot.py
```

## 📋 Komutlar

### Beyazliste Yönetimi
- `/whitelist-add <kullanıcı> [sebep]` - Beyazlisteye kullanıcı ekle
- `/whitelist-remove <kullanıcı>` - Beyazlisteden kullanıcı çıkar
- `/whitelist-list` - Beyazliste kullanıcılarını listele

### İhlal Yönetimi
- `/violations <kullanıcı>` - Kullanıcının ihlal durumunu görüntüle
- `/reset-violations <kullanıcı> [tür]` - Kullanıcının ihlallerini sıfırla

### Ayarlar
- `/protection-settings [log_kanalı] [ban_koruması] [kick_koruması] [webhook_koruması]` - Koruma ayarlarını yapılandır
- `/bot-info` - Bot hakkında bilgi

## 🔧 Nasıl Çalışır?

### Ban Koruması
1. Bir kullanıcı banlandığında bot bunu tespit eder
2. Banlayan yetkili beyazlistede mi kontrol edilir
3. Beyazlistede değilse ihlal sayısı artırılır
4. Log kanalına detaylı bilgi gönderilir
5. 3 ihlale ulaşılırsa tehlikeli yetkiler kaldırılır

### Kick Koruması
1. Bir kullanıcı kicklendiğinde bot bunu tespit eder
2. Kickleyen yetkili beyazlistede mi kontrol edilir
3. Beyazlistede değilse ihlal sayısı artırılır
4. Log kanalına detaylı bilgi gönderilir
5. 3 ihlale ulaşılırsa tehlikeli yetkiler kaldırılır

### Webhook Koruması
1. Yeni webhook oluşturulduğunda bot bunu tespit eder
2. Oluşturan yetkili beyazlistede mi kontrol edilir
3. Beyazlistede değilse ihlal sayısı artırılır
4. 3 ihlale ulaşılırsa webhook silinir ve yetkiler kaldırılır

### Rol Koruması
1. Tehlikeli yetkili rol oluşturulduğunda/düzenlendiğinde bot bunu tespit eder
2. İşlemi yapan yetkili beyazlistede mi kontrol edilir
3. Beyazlistede değilse ihlal sayısı artırılır
4. 3 ihlale ulaşılırsa tehlikeli yetkiler kaldırılır

## 📊 Veritabanı

Bot SQLite veritabanı kullanır ve şu tablolar oluşturur:
- `whitelist` - Beyazliste kullanıcıları
- `violations` - İhlal kayıtları
- `settings` - Sunucu ayarları

## 🛠️ Konfigürasyon

### config.py Ayarları
```python
MAX_VIOLATIONS = 3  # Maksimum ihlal sayısı
VIOLATION_RESET_TIME = 86400  # İhlal sıfırlama süresi (saniye)
```

### Tehlikeli Yetkiler
Bot şu yetkileri tehlikeli olarak kabul eder:
- `administrator`
- `ban_members`
- `kick_members`
- `manage_guild`
- `manage_roles`
- `manage_channels`
- `manage_webhooks`
- `manage_messages`
- `mention_everyone`

## 🔐 Güvenlik

- Sadece sunucu sahibi ve yöneticiler beyazliste yönetebilir
- Bot kendi işlemlerini koruma altına almaz
- Audit log yetkisi gereklidir
- Tüm işlemler loglanır

## 📞 Destek

Herhangi bir sorun yaşarsanız:
1. Bot yetkileri kontrol edin
2. Log kanalı ayarlandığından emin olun
3. Audit log yetkisi verildiğinden emin olun

## 📝 Lisans

Bu proje açık kaynak kodludur ve herkes tarafından kullanılabilir.