<p align="center"><img src="logo.png" width="96" alt="SG Studio logosu"></p>

# SG Studio 2.2

*(eski adı: Shorts Growth Studio)*

YouTube kanallarına otomatik Shorts üretip yükleyen Windows uygulaması. Arayüz Türkçe ve İngilizce.

## Ne yapar?

- **Birden fazla kanal:** her kanalın kendi konusu, video dili, sesi, saatleri ve verileri var. Birinde sorun çıkarsa diğerleri çalışmaya devam eder.
- **Yeni kanal:** YouTube'da kanalı açıp **Kanal ekle**'ye bas. Uygulama kanallarında olmayan sıradaki konuyu seçer; YouTube'u bağlayınca İngilizce açıklama, banner ve logoyu hazırlar.
- **Üretim:** trendlere ve kanalın sonuçlarına bakıp konu, senaryo, başlık ve açıklama yazar. Videoyu dört tarzdan biriyle yapar: piksel, vektör, kağıt animasyon ya da gerçek görüntü.
- **Yükleme:** her kanalda günde 3 video (Ayarlar'dan 1-5 arası seçebilirsin, **Otomatik** seçiliyse sayıyı uygulama belirler). Bütün kanallar toplam günde en fazla 24 video. Saatleri izleyicinin yoğun olduğu zamana göre seçer ve bilgisayarının saatiyle gösterir.
- **Onay:** yeni kanalın ilk 5 videosu onayını bekler. İstersen her videoyu onaylatabilirsin.
- **Sonrası:** izlenme ve yorumları toplar, cevap taslağı hazırlar, başlık ve kapak dener (A/B), tutan videonun devamını önerir, stratejisini günceller.

## Kurulum

1. [ZIP dosyasını indir](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/refs/heads/desktop-app.zip) ve bir klasöre çıkar, ör. `C:\ShortsStudio`.
2. **`install.bat`** dosyasına çift tıkla. Python kurman gerekmez. Yarıda kalırsa tekrar çalıştır; hata olursa `kurulum_log.txt` açılır.
3. **Gemini anahtarı (ücretsiz):** [aistudio.google.com/apikey](https://aistudio.google.com/apikey) → **Create API key**. İstersen ücretli Claude anahtarı da girebilirsin.
4. **Pixabay anahtarı (ücretsiz):** [pixabay.com](https://pixabay.com/) hesabı aç, anahtarını [pixabay.com/api/docs](https://pixabay.com/api/docs/) sayfasından kopyala.
5. **Google giriş dosyası:** [console.cloud.google.com](https://console.cloud.google.com/) adresinde proje aç:
   - **APIs & Services → Library:** **YouTube Data API v3** ve **YouTube Analytics API** için **Enable**.
   - **OAuth consent screen:** User type **External**, Google hesabını test kullanıcısı olarak ekle, sonra **Publish app** (yoksa giriş 7 günde bir düşer). Girişte "doğrulanmamış uygulama" uyarısı çıkarsa **Advanced → Go to ...**.
   - **Credentials → OAuth client ID → Desktop app**, JSON dosyasını indir.
6. Masaüstündeki **SG Studio** simgesine tıkla. İlk açılışta kanalını tanımla, iki anahtarı yapıştır, JSON dosyasını seç, **YouTube'u bağla**.
7. İlk deneme için **Kanallar** sayfasında **Şimdi video yap**'a bas. Video, **Videolar** sayfasında onayını bekler.

## Sayfalar

| Sayfa | Ne var |
|---|---|
| Kanallar | Her kanalın durumu, sıradaki videosu, bugünün planı, **Şimdi video yap**, **Hepsini durdur** |
| Karşılaştır | Kanalların sayıları yan yana |
| Kanal | Banner, logo, filigran, açıklama, anahtar kelimeler, ülke, dil, tanıtım videosu; en iyisini uygulama seçer |
| Videolar | Onay bekleyen, sıradaki, yayındaki ve yapılamayan videolar |
| Fikirler | Trend konular, konu sıran, yorumlardan fikirler |
| Yorumlar | Yorumlar ve cevap taslakları |
| Topluluk | Uygulamanın yazdığı gönderiler, anketler ve duyurular. **Hallet** düğmesi elle yapılacak işleri sırayla açar |
| Ayarlar | Kanal ayarları, anahtarlar, görünüm, kayıtlar, hata bildirme, güncelleme, yedek, Google Drive |

## Bilmen gerekenler

- Pencereyi **X** ile kapatınca uygulama saatin yanında çalışmaya devam eder. Tam kapatmak için simgeye sağ tıkla → **Çıkış**.
- Bilgisayar kapalıyken video üretilmez. YouTube'a önceden planlı yüklenmiş videolar yine saatinde yayınlanır. Laptop pildeyken üretim şarj aletini bekler.
- Gemini anahtarı ve YouTube kotası bütün kanallarda ortaktır. Sınır dolarsa işler sonra devam eder.
- Drive bağlıysa yedekler ve günlük istatistikler kendi Google Drive'ına gider. GitHub anahtarı girersen yeni hata raporları geliştiriciye gönderilir; anahtarların ve şifrelerin rapora girmez.
- YouTube logo ve kanal adını uygulamalara açmıyor, gönderi paylaşmayı da şimdilik yalnızca seçili ortaklara açıyor. Bunlarda uygulama her şeyi hazırlar, son tıklama sende kalır.
- YouTube tekrar eden ya da düşük emekli videoları para kazanmaya kabul etmeyebilir. Videolarını ara ara kontrol et.
- Pencere olmadan: `.venv\Scripts\python cli.py run`. Diğer komutlar `cli.py` dosyasının başında yazar. `produce --dry-run` internetsiz, örnek bir video ile dener; hiçbir şey yüklenmez.

## Güncelleme

**Ayarlar → Güncelleme ara**. Ayarların, anahtarların, kanalların ve veritabanların korunur. Değişiklikler [CHANGELOG.md](CHANGELOG.md) dosyasında.

## Verilerin nerede?

`%APPDATA%\ShortsGrowthStudio` klasöründe:

- `config.json`: ayarlar, şifrelenmiş anahtarlar, kanal listesi
- `client_secret.json`: Google giriş dosyası
- `channels/<kanal>/`: YouTube girişi (`token.json`), veritabanı (`shortsbot.db`), videolar
- `backups/`: veritabanı ve ayar yedekleri

Bu klasörü kimseyle paylaşma. Anahtarlar Windows kullanıcına özel şifrelenir; başka bilgisayarda yeniden girmen gerekir.

---
Yapımcı: **Konserve**
