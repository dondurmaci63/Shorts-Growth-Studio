# Shorts Growth Studio

Windows masaüstü uygulaması. YouTube Shorts kanallarını otomatik büyütür:

- **Birden fazla kanal:** Her kanalın kendi konusu, video dili (12 dil), sesi, yükleme saatleri ve verileri var. Üstteki menüden tek tıkla geçersin. Teknoloji kanalına başka konuda video üretmez.
- **Trend takibi:** Kanalın konusunda ve bölgesinde son 72 saatte en hızlı büyüyen Shorts'ları bulur, yapay zekâ yükselen temaları ve başlık kalıplarını çıkarır.
- **Akıllı üretim:** Yapay zekâ trendlere, kanalın verilerine ve öğrendiği stratejiye bakıp konu, kanca, senaryo, başlık, açıklama, hashtag ve etiketleri yazar.
- **Video:** [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) ile 9:16 dikey video: seslendirme, altyazı, stok görüntü ve müzik.
- **Otomatik yükleme:** Her gün belirlediğin saatlerde (varsayılan 09:00, 15:00, 21:00) yükler. Bilgisayar uykudaysa açıldığında 3 saat içinde telafi eder.
- **Analiz ve kendini geliştirme:** İzlenme, beğeni, yorum, izlenme oranı ve aboneleri toplar, yorumları okur. Her gün rapor yazar ve stratejiyi günceller. İzleyici istekleri konu listesine düşer.
- **Seçilebilir servisler:** Yapay zekâ için Gemini, Groq, OpenRouter, Claude, OpenAI, DeepSeek, Mistral, Ollama veya özel sunucu. Stok video için Pixabay, Pexels veya Coverr.
- **10 dilde arayüz**, koyu/açık mod, 6 renk teması, vurgu rengi ve boyut seçimi. Panelde sistem durumu satırı ve tek tuşla "tümünü duraklat".
- **Güvenli ve tutumlu:** Anahtarlar şifreli saklanır. Video motoru sadece gerektiğinde çalışır, pildeyken üretim bekler, eski videolar temizlenir, YouTube kotası takip edilir.
- **Hata bildir:** Hatalar otomatik toplanır, tek tıkla geliştiriciye gider.

---

## Kurulum (bir kerelik)

### 1. İndir
[**Shorts Growth Studio'yu indir (ZIP)**](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/refs/heads/desktop-app.zip) ve bir klasöre çıkar, ör. `C:\ShortsStudio`.

### 2. Kur
Klasördeki **`install.bat`** dosyasına çift tıkla. Python kurmana gerek yok: kurulum kendi Python 3.12'sini, uygulamayı ve video motorunu indirir, sonra masaüstüne **Shorts Growth Studio** simgesini koyar ve Windows başlangıcına ekler.

Yarıda kalırsa `install.bat`'i tekrar çalıştır, kaldığı yerden devam eder. Hata olursa `kurulum_log.txt` otomatik açılır.

### 3. Gemini API anahtarı (yapay zeka, ücretsiz)
1. [aistudio.google.com/apikey](https://aistudio.google.com/apikey) adresine Google hesabınla gir.
2. **Create API key** butonuna bas ve anahtarı kopyala.

Ücretsiz kota günde 3 video, trend analizi ve günlük rapor için fazlasıyla yeter. Kart bilgisi istemez.

> Ayarlar → Yapay zekâ kısmından başka bir sağlayıcı da seçebilirsin (Groq da ücretsiz). İstersen sağlayıcıyı Claude yapıp ücretli bir Claude API anahtarı da kullanabilirsin ([platform.claude.com](https://platform.claude.com/) → API Keys). Not: Claude Pro aboneliği API'yi kapsamaz, API ayrı ücretlendirilir.

### 4. Pixabay API anahtarı (ücretsiz stok video)
1. [pixabay.com](https://pixabay.com/) adresinde ücretsiz hesap aç ve giriş yap.
2. [pixabay.com/api/docs](https://pixabay.com/api/docs/) sayfasını aç. Giriş yaptıysan sayfadaki **key** kısmında anahtarın yazar, onu kopyala.

> Pexels şu an yeni API anahtarı vermiyor. Daha önceden bir Pexels anahtarın varsa onu da girebilirsin, uygulama ikisini de destekliyor.

### 5. YouTube izni (Google Cloud, ücretsiz)
1. [console.cloud.google.com](https://console.cloud.google.com/) adresinde yeni bir proje oluştur.
2. **APIs & Services → Library** bölümünde şu ikisini bulup **Enable** de:
   - **YouTube Data API v3**
   - **YouTube Analytics API**
3. **OAuth consent screen** (Google Auth Platform) bölümünde:
   - User type: **External**. Uygulama adını ve e-postanı gir.
   - **Audience / Test users** kısmına kanalının Google hesabını ekle.
   - Sonra **Publish app** de. Böylece girişin 7 günde bir düşmez. Kendi kullanımın için Google incelemesi gerekmez, sadece girişte bir "doğrulanmamış uygulama" uyarısı görürsün: **Advanced → Go to ...** ile devam et.
4. **Credentials → Create credentials → OAuth client ID → Desktop app** seç ve JSON dosyasını indir. (Dosyayı uygulamada seçeceksin, bir yere taşıman gerekmiyor.)

### 6. Uygulamayı aç ve ayarla
Masaüstündeki simgeye tıkla:
1. **Ayarlar:** Yapay zekâ anahtarını ve Pixabay anahtarını yapıştır. **client_secret.json seç**'e basıp Google Cloud'dan indirdiğin dosyayı seç. **Kaydet**, sonra **Bağlantıları test et**.
2. **Kanallar:** Kanalın konusunu, video dilini ve yükleme saatlerini ayarla, **Kanalı kaydet**. Sonra **YouTube'a bağlan**'a bas, tarayıcıda kanal hesabını seç ve izin ver.
3. Başka kanal eklemek için **＋ Yeni kanal**. Her kanal ayrı YouTube hesabına bağlanabilir.

### 7. İlk test
1. Kanallar sekmesinde **Görünürlük**'ü **Özel** yap ve kaydet.
2. Panel'de önce **Trendleri tara**, sonra **Şimdi video üret**'e bas. Üstteki çubuktan ilerlemeyi izle.
3. Video YouTube Studio'da gizli olarak görünür. Beğendiysen Görünürlük'ü **Herkese açık** yap, **Otomatik pilot** açık kalsın.

---

## Sekmeler
| Sekme | Ne var |
|---|---|
| Panel | Tüm özet, grafik ve tek tuşla işlemler |
| Videolar | Üretilen tüm videolar ve istatistikleri. Çift tıklayınca YouTube'da açılır, tek tıklayınca senaryo, format ve bilgi kontrolü görünür. Onay bekleyen videolar için İzle / Onayla ve yayınla / Reddet. |
| Trendler | En hızlı büyüyen Shorts listesi ve yapay zekanın trend yorumu |
| Raporlar | Günlük raporlar, trend analizleri ve hata kayıtları |
| Konular | Kendi konu fikirlerin ve izleyicilerden gelen istekler |
| Kanallar | Kanal ekle/sil, her kanalın konusu, dili, sesi, saatleri, YouTube bağlantısı |
| Ayarlar | Arayüz dili ve tema, yapay zekâ ve stok video servisi, video motoru, güncellemeler |
| Kayıtlar | Uygulamanın canlı işlem kaydı |

## Sık sorulanlar
- **Tamamen ücretsiz mi?** Evet: Gemini, Pixabay, YouTube API'si, seslendirme (Microsoft Edge sesleri) ve video motoru ücretsiz.
- **Bilgisayarım zayıf, sorun olur mu?** Hayır. Senaryo, ses ve görüntüler bulutta hazırlanıyor. Bilgisayarın sadece kısa videoyu birleştiriyor. Bu da birkaç dakika sürer.
- **Bilgisayarı yorar mı / elektrik harcar mı?** Video motoru sadece video üretirken çalışır ve boşta kendini kapatır. Ayarlar → Enerji ve performans kısmından çekirdek sayısını, pilde üretimi ve eski videoların silinmesini ayarlayabilirsin.
- **Uygulama kapalıyken yükleme yapar mı?** Videoyu üretmek için uygulamanın açık olması gerekir. Ama **Önceden hazırla, YouTube zamanında yayınlasın** açıkken (varsayılan) video yayın saatinden en fazla 10 saat önce hazırlanıp YouTube'a planlı yüklenir. Yayını tam saatinde YouTube kendisi yapar, o sırada bilgisayar kapalı olabilir. Kurulum uygulamayı Windows başlangıcına ekler. İstemezsen `shell:startup` klasöründeki kısayolu sil.
- **Yabancı izleyici (ör. ABD) için saatleri nasıl ayarlarım?** Kanallar → **Trend bölgesi**'ni hedef ülke yap (ör. US) → **✨ En iyi ayarlar**'a bas. Saat dilimi (ör. America/New_York), yükleme saatleri, video dili ve ses kendiliğinden ayarlanır. Saatler izleyicinin saatine göredir, yanında senin bilgisayarındaki karşılığı görünür. Elle değiştirmek için **İzleyici saat dilimi** alanını kullan.
- **Ses cansız geliyor:** Kanallar → **Sunucu ve ses** → Enerji'yi **canlı** yap, kadın/erkek seç, **🔊 Sesi dinle** ile dene. Seçtiğin ses kanalın tüm videolarında aynı kalır.
- **Logo ve kapanış kartı:** Kanalın YouTube logosu ve adı otomatik alınır. İstemezsen Kanallar → Video kısmında **Köşede kanal logosu** ve **Kapanış kartı**'nı kapat.
- **Yorumlara otomatik cevap:** Varsayılan kapalı. Kanallar → **Topluluk** → **Yorumlara otomatik cevap ver** ile aç, günlük sınırı seç. Küfürlü ve spam yorumlara cevap verilmez.
- **İlk yorum sabitlenmiyor:** YouTube API'si yorum sabitlemeye izin vermiyor. İstersen YouTube Studio'dan tek tıkla sabitleyebilirsin.
- **YouTube kotası yeter mi?** Evet. Trend taraması günde 3 kez yapılır ve ücretsiz kotanın küçük bir kısmını kullanır.
- **Para kazanma (monetization) için dikkat:** YouTube, tekrar eden ve düşük emekli içeriği para kazanmaya kabul etmeyebilir. Uygulama her videoyu özgün yazdırır ve yapay içerik beyanını (`containsSyntheticMedia`) otomatik işaretler. Yine de ara ara videolara göz at.
- **Telif sorunu olur mu?** Görüntüler Pixabay/Pexels/Coverr'dan (ticari kullanım serbest), ses Microsoft Edge seslendirmesi. Müzik varsayılan olarak kapalı. Müzik istersen Kanallar → **Arka plan müziği**'nden çevrim içi CC0 müzik (Openverse / Freesound) ya da **Kendi müzik klasörüm**'ü seç ve klasöre sadece kullanma iznin olan parçaları koy (Ayarlar'daki **Ücretsiz müzik (YouTube Ses Kitaplığı)** düğmesi oradan indirmeni sağlar).
- **Stil, efekt ve çıkartmalar:** Kanallar → **Stil ve efektler**. Stil paketini ve efekt oranını seç ya da **⭐ Önerilen**'de bırak. **🎬 Stili önizle** ile kısa bir örnek izle. Daha sade video istersen oranı **Çok az** yap ya da **Önemli kelimelerde çıkartma**'yı kapat.
- **Ses efekti ve müzik kaynakları:** Hazır sesler internetsiz çalışır. Daha çok çeşit için Ayarlar → **Ses efekti, müzik ve çıkartmalar** → **Freesound API key** (freesound.org → üye ol → API keys, ücretsiz). Pixabay'den indirdiğin sesleri ve GIF/PNG'leri **Ses efekti klasörüm** / **Çıkartma klasörüm**'e koyabilirsin. Dosya adına konuyu yaz (ör. `whoosh_1.mp3`, `rocket.gif`), uygulama ona göre seçer.
- **Thumbnail (kapak) yüklenmiyor:** YouTube özel kapağı sadece telefonla doğrulanmış kanallarda kabul ediyor. [youtube.com/verify](https://www.youtube.com/verify) adresinden kanalını doğrula, uygulama bir hafta içinde tekrar dener.
- **En iyi ayarlar ne yapar?** Ülke, konu, kanal adı, açıklama ve geçmiş videolara bakıp öneri listesi çıkarır. Hiçbir şey sen **Seçilenleri uygula** demeden değişmez. Dokunulmasını istemediğin bölümü **🔒 Kilitle**.
- **Günlük rapor nereye gidiyor?** GitHub token ekliysen her gün sadece istatistik özeti (kanal adı ve kişisel bilgi olmadan) depodaki Issues'a "report" etiketiyle gider. Depo herkese açık. İstemezsen Ayarlar → **Günlük istatistikleri geliştiriciye gönder**'i kapat.
- **Yanlış bilgi verir mi?** Kanal ayarındaki **Her metni doğrula** açıkken yapay zekâ her metni ikinci kez kontrol eder, küçük hataları düzeltir, riskli videoyu yayınlamaz. Tam kontrol istersen **Yayından önce onayla**'yı aç: videolar Videolar sekmesinde senin onayını bekler.
- **Trendler alakasız geliyor:** Kanallar → **YouTube kategorisi**'ni kanalına uygun seç (ör. teknoloji için Bilim ve Teknoloji (28)). Trend taraması sadece o kategoriye bakar.
- **"YouTube Analytics API has not been used / is disabled" uyarısı:** Google Cloud projende YouTube Analytics API açık değil (Kurulum adım 5). Uyarıdaki bağlantıyı aç ya da [console.cloud.google.com](https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com) → doğru projeyi seç → **Enable**. Birkaç dakika sonra izlenme süresi ve Partner Programı ilerlemesi gelir. O zamana kadar uygulama yine çalışır, sadece bu veriler eksik kalır.
- **"Gemini 503 / high demand" hatası:** Google'ın sunucuları anlık yoğun demek. Uygulama kendisi bekleyip tekrar dener, gerekirse başka modele geçer ve 20 dakika sonra işi yeniden dener. Senin bir şey yapman gerekmez.
- **Hata olursa ne yapayım?** Üstteki **🐞 Hata bildir** butonuna bas. Ayarlar'da GitHub token varsa rapor tek tıkla gider; yoksa raporun dolu olduğu bir GitHub sayfası açılır, **Create**'e basman yeterli. Anahtarların ve şifrelerin rapora girmez.
- **Hata raporlarını tek tıkla / otomatik göndermek için GitHub token:** github.com → sağ üstte profil → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**. Ad ver, süre seç, **Repository access**'te **Only select repositories** ile sadece bu uygulamanın deposunu seç. **Permissions** → **Issues: Read and write**. Oluşan token'ı Ayarlar → Güncellemeler → **GitHub token** alanına yapıştır ve kaydet. **Hataları otomatik gönder** açıksa yeni hatalar arka planda kendiliğinden gider. Token şifreli saklanır, kimseyle paylaşma.
- **Pencere olmadan çalıştırma:** `.venv\Scripts\python cli.py run` (diğer komutlar: `channels`, `produce`, `trends`, `stats`, `report`, `auth`).

## Güncelleme
Yeni sürüm çıktığında uygulamanın üst kısmında yeşil bir **⬆ Güncelleme var** butonu belirir. Butona bas. Uygulama yeni sürümü indirir, kapanır, kendini günceller ve yeniden açılır. Elle kontrol etmek için Ayarlar → **Güncellemeleri kontrol et** butonunu kullan.

Güncelleme ayarlarına, anahtarlarına, YouTube girişine ve toplanan verilere dokunmaz. Bunlar uygulama klasöründen ayrı bir yerde durur ve her güncellemeden önce veritabanının yedeği alınır. Gerekirse video motoru (MoneyPrinterTurbo) da kendi ayarları korunarak güncellenir.

## Verilerin nerede?
Hepsi `%APPDATA%\ShortsGrowthStudio` klasöründe (Ayarlar → **Veri klasörünü aç**):
- `config.json`: ayarlar, anahtarlar ve kanal listesi (kimseyle paylaşma)
- `client_secret.json`: Google izni
- `channels/<kanal>/`: her kanalın YouTube girişi (`token.json`), veritabanı (`shortsbot.db`) ve videoları (`videos/`)
- `backups/`: her gün ve her güncellemeden önce alınan veritabanı yedekleri
- `errors.json`: otomatik toplanan hatalar, `app.log` ve `update.log`: kayıtlar

Not: Anahtarlar bu Windows kullanıcısına özel şifrelenir. Başka bir bilgisayara taşırsan anahtarları yeniden girmen gerekir.

Uygulamayı silip yeniden kursan bile bu klasör durduğu sürece hiçbir şey kaybolmaz. Eski sürümden gelen tek kanal verileri otomatik olarak "Kanal 1"e taşınır.

---
Yapımcı: **Konserve**
