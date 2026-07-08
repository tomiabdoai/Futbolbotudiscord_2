# ⚽ Gelişmiş Discord Canlı Futbol Maç Simülasyon Botu

Bu bot, tamamen senkronize bir futbol maçı motoruna sahip, takımların market değerlerine göre şans oranlarını (Multiplier) hesaplayan ve zengin interaktif arayüz (Buttons/Select menus) sunan bir Discord botudur.

## ✨ Özellikler
1. **Zaman Akış Senkronizasyonu:** Gerçek hayatta 2 saniyede 1 spiker mesajı gönderilir. Her 5 mesajda 1 maç dakikası ilerler.
2. **Değer & Oran Sistemi:** - 1-50M€ -> 1 Oran Çarpanı
   - 50-100M€ -> 2 Oran Çarpanı
   - 100-150M€ -> 3 Oran Çarpanı
   - 150-200M€ -> 4 Oran Çarpanı
   - Oyuncu atanmayan veya boş kalan yerlere `NPC (Pozisyon)` yerleştirilir (Değeri sabit 1M€, Oranı 1).
3. **Gerçekçi Maç Akışı:** Top sahada paslaşmalar (kısa, uzun, ara), deparlar ve çalımlarla adım adım kaleye yaklaşır. Şut çekebilmek için kaleye en az 30m kalmış olmalıdır.
4. **Heyecan & Heyecan Yönetimi:** Şut çekildiğinde bot tam 5 saniye bekler (`Sistem Kararı Veriliyor...`) ardından pozisyonun sonucunu (Gol, Kaleci Kurtarışı veya Aut) gönderir.
5. **Dinamik Kurulum:** `!baslat @EvSahibi @Deplasman` ile başlar. Sırasıyla 10 adet taktik dizilişten birini seçtirir, ardından hem o takım rolüne hem de `Futbolcu` rolüne sahip üyeleri listeleyerek kadroyu kurdurur.
6. **Ekstra Özellikler:** Sakatlıklar, sarı/kırmızı kartlar, penaltılar, frikikler, aut atışları ve kaleci başlatmaları tam entegredir.
7. **Durdur & Devam Et:** `!durdur` ile maç dondurulup oyuncu değiştirilebilir. Devre arası (45. dk) otomatik durur ve `!baslat` ile 2. yarı tetiklenir.

## 🚀 GitHub & Render ile 7/24 Yayına Alma Rehberi

### Adım 1: GitHub Deposunu Hazırlama
1. GitHub hesabınıza giriş yapın ve yeni bir **Private (Gizli)** veya **Public (Açık)** depo (repository) oluşturun.
2. Bu klasördeki tüm dosyaları (`main.py`, `config.py`, `match_engine.py`, `ui_components.py`, `requirements.txt`) deponuza yükleyin (Push edin veya GitHub web sitesinden yükleyin).

### Adım 2: Render Üzerinde 7/24 Dağıtım (Deployment)
1. [Render.com](https://render.com) adresine gidin ve üye olun.
2. Kontrol panelinden **New +** butonuna basarak **Web Service** seçeneğini seçin.
3. GitHub hesabınızı Render'a bağlayın ve oluşturduğunuz maç botu deposunu seçin.
4. Ayarları şu şekilde yapın:
   - **Name:** `football-match-bot`
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python main.py`
5. **Advanced** butonuna tıklayarak **Environment Variables (Ortam Değişkenleri)** kısmına gelin:
   - `DISCORD_BOT_TOKEN` anahtarını ekleyin ve değer kısmına Discord Developer Portal'dan aldığınız Bot Token'ı yapıştırın.
6. **Create Web Service** butonuna basın. Botunuz kurulacak ve içindeki Flask sunucusu sayesinde Render projenizi aktif tutacaktır. 7/24 kesintisiz uyumaması için ücretsiz bir uptime servisinden (Örn: UptimeRobot) Render'ın size verdiği `https://...onrender.com` URL linkine her 5 dakikada bir ping atmasını sağlayabilirsiniz.
