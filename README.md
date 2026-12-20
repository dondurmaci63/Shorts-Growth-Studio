<p align="center"><img src="logo.png" width="96" alt="SG Studio logosu"></p>

# SG Studio

*(eski adı: Shorts Growth Studio)*

Windows masaüstü uygulaması. YouTube kanallarını otomatik büyütür:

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
- **1.4 ile:** uzun videolar (bölümlü) + teaser + klipler, doğrulanmış haber Shorts'ları, TikTok ve Instagram Reels, yorum yönetimi (sınıflandırma, cevap taslakları, SSS), kanal sağlığı ve A/B testleri, takvim ve kuyruk, web panel, Docker, sistem tepsisinde 7/24 çalışma.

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
| Videolar | Herkese açık / Planlanmış (açılış saati ve geri sayım) / Gizli / Onay bekleyen olarak ayrılmış videolar. Düzenle (metin, ses, süre, müzik, görüntü kelimeleri) ve yeniden üret, tekrar dene, +1 saat ertele, iptal. Üretilen tüm videolar ve istatistikleri. Çift tıklayınca YouTube'da açılır, tek tıklayınca senaryo, format ve bilgi kontrolü görünür. Onay bekleyen videolar için İzle / Onayla ve yayınla / Reddet. |
| Takvim | Önümüzdeki 7 günün yükleme saatleri, planlanmış videolar, diğer platform paylaşımları ve iş kuyruğu. Saat atla, ertele, öne al, iptal, şimdi uzun video yap, uzun videodan klip çıkar. |
| Yorumlar | Sınıflandırılmış yorumlar, cevap taslakları (onayla/düzenle), işaretlenen spam, SSS ve izleyici fikirleri |
| Analiz | Kanal sağlığı puanı, karşılaştırmalar, A/B testleri, rakipler, diğer platformların durumu |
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
- **Uygulama kapalıyken yükleme yapar mı?** 1.4'ten beri pencereyi **X** ile kapatınca uygulama kapanmaz, saatin yanındaki **sistem tepsisine** iner ve otomatik pilot 7/24 çalışmaya devam eder. Tamamen kapatmak için tepsi simgesine sağ tıkla → **Çık**. **Mini pencere** ile küçük bir durum penceresi açabilirsin. Ayarlar → **Arka plan ve sistem tepsisi** kısmından **Windows ile başlat**'ı açıp kapatabilirsin (açılışta doğrudan tepside başlar). Bilgisayar tamamen kapalıysa üretim olmaz, ama YouTube'a planlı yüklenmiş videolar yine saatinde yayınlanır.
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
- **Pencere olmadan çalıştırma:** `.venv\Scripts\python cli.py run` (diğer komutlar: `channels`, `produce`, `produce --dry-run`, `longform`, `clips <dosya>`, `trends`, `stats`, `report`, `check`, `selftest`, `auth`). `--dry-run` hiçbir şeyi YouTube'a yüklemez, ne yapacağını `dry_run.jsonl` dosyasına yazar.

## Kurulum rehberi (isteğe bağlı özellikler)

### Tüm veriler Google Drive'a (1.5)
1. [Google Drive API](https://console.cloud.google.com/apis/library/drive.googleapis.com)'yi YouTube için kullandığın Cloud projesinde **Enable** yap.
2. Ayarlar → **Hesaplar & Drive** → **Google hesabı seç**. Tarayıcıda verilerin saklanacağı hesabı seç (YouTube hesabından farklı, depolaması büyük bir hesap olabilir) ve izin ver.
3. Raporlar, analizler, istatistikler, gelen kutusu özetleri, marka dosyaları ve (istersen) videolar o hesabın Drive'ında **SG Studio Veri** klasörüne, kanal adına göre alt klasörlere gider. Uygulama sadece kendi oluşturduğu dosyaları görür. Klasörü Drive'da istediğin yere taşıyabilirsin.
4. **Yedekten sonra diskte yer aç** açıksa, video Drive'a güvenle geçince bilgisayardan silinir (yayını bekleyen videolar silinmez).

### Gelen kutusu (Gmail) (1.5)
1. [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com)'yi aynı Cloud projesinde **Enable** yap.
2. OAuth izin ekranında uygulama "Testing" durumundaysa kanalın e-posta hesabını **Test users**'a ekle.
3. **Gelen kutusu** sekmesi → **Gmail bağla**. Sadece okuma izni istenir; uygulama asla mail göndermez veya silmez. Cevap taslakları Gmail'de yeni mail olarak açılır, gönderen her zaman sensin.
4. "Google bu uygulamayı doğrulamadı" uyarısı çıkarsa: **Gelişmiş** → **devam et** (kendi uygulaman olduğu için güvenli).

### Kanal markası (1.5)
Hesap yönetimi → **Marka**: banner, profil resmi ve SEO açıklaması üretilir. **Banner'ı YouTube'a yükle** ve **Açıklamayı YouTube'a yükle** senin onayınla gönderir. Profil resmini YouTube API'si değiştirmeye izin vermediği için YouTube Studio → Özelleştirme'den elle yüklersin (buton klasörü ve sayfayı açar).

### TikTok
1. [developers.tiktok.com](https://developers.tiktok.com/) → uygulama oluştur → **Login Kit** ve **Content Posting API** ekle, **Direct Post**'u aç.
2. Redirect URI: `http://127.0.0.1:8899/callback/`. Client key ve secret'ı Ayarlar → **Diğer platform anahtarları**'na yapıştır.
3. Kanallar → **Diğer platformlar** → TikTok'u aç → **TikTok'u bağla**.
4. TikTok uygulamanı denetlemeden (audit) önce paylaşımlar sadece **gizli (SELF_ONLY)** olabilir. Herkese açık paylaşım için TikTok'tan denetim iste.

### Instagram Reels
1. Instagram hesabını **profesyonel** (işletme veya içerik üreticisi) yap.
2. [developers.facebook.com](https://developers.facebook.com/) → uygulama oluştur → **Instagram API (Instagram girişi ile)** → `instagram_business_content_publish` izni. Başkalarının hesabı için Meta uygulama incelemesi gerekir, kendi hesabın için gerekmez.
3. Oluşturduğun erişim token'ını Kanallar → **Instagram'ı bağla**'ya yapıştır. App id/secret girersen token 60 günlük olur ve kendiliğinden yenilenir.

Videolar YouTube'dan belirlediğin süre sonra (varsayılan TikTok 60, Instagram 120 dk) diğer platformlara gider. Başka platformun filigranını taşıyan videolar gönderilmez. Uzun videolar sadece YouTube'a gider.

### Haftalık rapor (Telegram veya e-posta)
- **Telegram:** @BotFather → `/newbot` → token'ı Ayarlar → **Bildirimler**'e yapıştır. Botuna bir mesaj at, `https://api.telegram.org/bot<token>/getUpdates` adresinden **chat id**'yi al.
- **E-posta:** Gmail için Google hesabı → Güvenlik → **Uygulama şifreleri**'nden bir şifre al. SMTP: `smtp.gmail.com`, port `587`.

### Web panel
Ayarlar → **Web panel** → aç ve kaydet → **Web paneli aç**. Kuyruk, takvim, onaylar, yorumlar ve analiz tarayıcıda. Telefondan girmek için **Aynı Wi-Fi'daki telefonlara izin ver**'i aç ve telefonda `http://<bilgisayarın IP'si>:8765` adresini aç. Panel şifresini kimseyle paylaşma.

### Docker (sunucu / NAS)
`docker compose up -d` uygulamayı pencere olmadan (otomatik pilot + web panel) ve video motorunu ayrı bir kapsayıcıda çalıştırır. Panel şifresi `docker compose logs sgstudio` çıktısında yazar. Google girişi tarayıcı istediği için kurulumu önce bilgisayardaki uygulamada yap, sonra `%APPDATA%\ShortsGrowthStudio` klasörünü `sgdata` birimine kopyala. Aynı kanalları aynı anda hem bilgisayarda hem Docker'da çalıştırma.

### Önemli notlar
- **CTR (tıklama oranı):** YouTube API'si kapak gösterimi ve tıklama oranını vermiyor. A/B testleri bu yüzden saatlik izlenmeyi karşılaştırır. CTR'yi YouTube Studio'da görebilirsin.
- **Analiz sadece herkese açık videolarda:** Gizli ve planlanmış videolar ayrı listelenir, istatistiklere ve stratejiye karışmaz. Planlanmış videoların açılış saati (hem senin saatinle hem izleyici saatiyle) ve geri sayımı Videolar ve Takvim sekmelerinde görünür.
- **Haberler:** Sadece en az 2 güvenilir kaynağın doğruladığı haberler, kendi cümlelerimizle, kaynak ve tarih açıklamada olacak şekilde hazırlanır ve her zaman senin onayını bekler.

## Güncelleme
Her sürüm indirilebilir (aşağıdaki **Tüm sürümler** tablosu). Uygulamada Ayarlar → **Tüm sürümler**'den istediğin sürüme geçebilirsin. Yeni sürüm çıktığında uygulamanın üst kısmında yeşil bir **⬆ Güncelleme var** butonu belirir. Butona bas. Uygulama yeni sürümü indirir, kapanır, kendini günceller ve yeniden açılır. Elle kontrol etmek için Ayarlar → **Güncellemeleri kontrol et** butonunu kullan.

Güncelleme ayarlarına, anahtarlarına, YouTube girişine ve toplanan verilere dokunmaz. Bunlar uygulama klasöründen ayrı bir yerde durur ve her güncellemeden önce veritabanının yedeği alınır. Gerekirse video motoru (MoneyPrinterTurbo) da kendi ayarları korunarak güncellenir.

### Tüm sürümler
| Sürüm | Tarih | İndir |
|---|---|---|
| 1.5.0 (en yeni) | 2026-12-20 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/refs/heads/desktop-app.zip) |
| 1.4.0 | 2026-12-20 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/88b27cca0af59beff5e1365da952f532263b0ab3.zip) |
| 1.3.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/bc5eb662e858097b36702a7a69eaefbcc9941bf9.zip) |
| 1.2.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/a3f87e3c56fe27737fe758f95e1913aa678ac6ce.zip) |
| 1.1.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/074a631629f1b58a0fc870860e0b9d82d601d0a5.zip) |
| 1.0.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/36cf11d84186c98580fb64652305b4b8eaaf3cec.zip) |

Her sürümün yenilikleri [CHANGELOG.md](CHANGELOG.md) dosyasında.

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
