# YouTube Shorts Auto Bot (English)

Bu bot, [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) ile **İngilizce dikey (9:16) Shorts** üretir ve resmi **YouTube Data API v3** ile kanalına otomatik yükler.

Her çalışmada şunu yapar:
1. `topics.txt` içinden kullanılmamış bir konu seçer (liste biterse LLM ile yeni konular üretir).
2. MoneyPrinterTurbo'ya video ürettirir: İngilizce senaryo, İngilizce seslendirme (Edge TTS), altyazı, stok video (Pexels), müzik.
3. MoneyPrinterTurbo'nun LLM'i ile başlık, açıklama ve hashtag yazar (başlığa `#Shorts` ekler).
4. Videoyu YouTube'a yükler ve `state.json`'a kaydeder; aynı konu bir daha kullanılmaz.

## Gerekenler
- Windows, Python 3.11+ ve [FFmpeg](https://www.gyan.dev/ffmpeg/builds/)
- Çalışan bir MoneyPrinterTurbo (API, `http://127.0.0.1:8080`)
- Bir LLM API anahtarı (ör. OpenAI, DeepSeek, Gemini, Moonshot…) ve ücretsiz bir [Pexels API anahtarı](https://www.pexels.com/api/)
- Bir Google Cloud projesi (YouTube yüklemesi için, ücretsiz)

## 1. MoneyPrinterTurbo'yu kur
```bat
git clone https://github.com/harry0703/MoneyPrinterTurbo.git
cd MoneyPrinterTurbo
pip install -r requirements.txt
copy config.example.toml config.toml
```
`config.toml` içinde:
- `llm_provider` ve o sağlayıcının `..._api_key` alanını doldur (ör. `llm_provider = "openai"`, `openai_api_key = "sk-..."`).
- `pexels_api_keys = ["PEXELS_ANAHTARIN"]`

API'yi başlat ve açık bırak:
```bat
python main.py
```
Kontrol: tarayıcıda `http://127.0.0.1:8080/docs` açılıyorsa hazır.

## 2. YouTube API izni (bir kerelik)
1. [Google Cloud Console](https://console.cloud.google.com/) → yeni proje oluştur.
2. **APIs & Services → Library** → **YouTube Data API v3** → *Enable*.
3. **OAuth consent screen** → *External* → uygulama adı ve e-postanı gir → **Test users** kısmına kanalın Google hesabını ekle.
4. **Credentials → Create credentials → OAuth client ID → Desktop app** → JSON'u indir.
5. İndirdiğin dosyayı bu klasöre **`client_secret.json`** adıyla koy.

> İpucu: Consent ekranı "Testing" modunda kalırsa giriş anahtarı 7 günde bir düşer. Kalıcı olması için consent ekranında **Publish app** de (kendi kullanımın için Google doğrulaması gerekmez, sadece uyarı ekranı çıkar).

## 3. Botu kur
```bat
setup.bat
```
Sonra `config.json`'u düzenle (aşağıya bak) ve YouTube'a bir kez giriş yap:
```bat
run_auth.bat
```
Tarayıcı açılır, kanal hesabını seç, izin ver. `token.json` oluşur.

## 4. Çalıştır
| Komut | Ne yapar |
|---|---|
| `python bot.py --dry-run` | Video üretir, **yüklemez** (`output/` klasörüne bakıp test et) |
| `python bot.py --once` / `run_once.bat` | Hemen 1 Short üretir ve yükler |
| `python bot.py --loop` / `run_loop.bat` | Sürekli çalışır, `schedule.times` saatlerinde yükler |

İlk denemede `--dry-run` yap, videoyu izle, sonra `--once` ile gerçek yüklemeyi dene.

### Bilgisayar açılınca otomatik başlasın
`Win + R` → `shell:startup` → açılan klasöre `run_loop.bat` için bir kısayol koy. (MoneyPrinterTurbo'nun `python main.py` komutu için de bir .bat yapıp aynı yere koyabilirsin.)
Ya da **Görev Zamanlayıcı** ile günde birkaç kez `run_once.bat` çalıştır.

## config.json ayarları
| Ayar | Açıklama |
|---|---|
| `niche` | Kanalının konusu. Konu listesi bitince yeni konular buna göre üretilir. |
| `topics_file` | Konu listesi, her satır bir video. |
| `video.voice_name` | İngilizce ses. Örnekler: `en-US-AndrewNeural-Male`, `en-US-ChristopherNeural-Male`, `en-US-JennyNeural-Female`, `en-US-AriaNeural-Female`, `en-GB-RyanNeural-Male` |
| `video.voice_rate` | Konuşma hızı (Shorts için 1.1 iyi). |
| `video.video_source` | Stok video kaynağı: `pexels` veya `pixabay`. |
| `youtube.privacy_status` | `public`, `unlisted` veya `private`. İlk testlerde `private` önerilir. |
| `youtube.category_id` | `27` Eğitim, `24` Eğlence, `28` Bilim & Teknoloji. |
| `youtube.contains_synthetic_media` | YouTube'un "yapay/değiştirilmiş içerik" beyanı. AI seslendirme kullandığımız için `true` kalsın. |
| `schedule.times` | `--loop` modunda günlük yükleme saatleri (bilgisayarın saatine göre). |

## Dosyalar
- `bot.log` — tüm çalışmaların kaydı
- `state.json` — kullanılan konular ve yüklenen videolar (YouTube linkleriyle)
- `output/` — üretilen videolar

## Kanal büyütme notları
- Günde 1–3 Short, her gün aynı saatlerde yüklemek tutarlılık sağlar.
- Bir niş seç ve ona sadık kal; `topics.txt`'yi kendi fikirlerinle zenginleştir.
- YouTube, tamamen tekrar eden/düşük emekli ("reused / repetitive") içeriği para kazanmaya kabul etmeyebilir. Senaryoları özgün tut, konuları çeşitlendir, ara ara videoları kontrol et.
- Ücretsiz YouTube API kotası günde çok sayıda yüklemeye yeter, bu bot için sorun olmaz.
