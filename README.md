<p align="center"><img src="logo.png" width="96" alt="SG Studio logosu"></p>

# SG Studio

*(eski adı: Shorts Growth Studio)*

Windows masaüstü uygulaması. YouTube kanallarını otomatik büyütür:

- **Birden fazla kanal:** Her kanalın kendi konusu, video dili (12 dil), sesi, yükleme saatleri ve verileri var. Üstteki menüden tek tıkla geçersin. Teknoloji kanalına başka konuda video üretmez.
- **Trend takibi:** Kanalına benzer kanallarda, bir Short'un kendi kanalının normalini kaça katladığına bakar. Birden fazla kanalda tutan konular öne çıkar.
- **Akıllı üretim:** Yapay zekâ trendlere, kanalın verilerine ve öğrendiği stratejiye bakıp konu, kanca, senaryo, başlık, açıklama, hashtag ve etiketleri yazar.
- **Animasyonlu video:** Uygulamanın kendi çizdiği piksel, vektör veya kağıt animasyon ya da gerçek görüntü. Her konuya en uygun tarz otomatik seçilir, çizim konuşmaya göre zamanlanır, videonun sonu başına bağlanır. Seslendirme ve gerçek görüntü için [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) kullanılır.
- **Otomatik yükleme:** Her gün belirlediğin saatlerde yükler. Varsayılan günde 5 video: saatleri uygulama, izleyicinin yoğun olduğu zamana göre seçer ve senin saatinle gösterir. İki video arasında en az 2 saat olur. Bilgisayar uykudaysa açıldığında 3 saat içinde telafi eder.
- **Analiz ve kendini geliştirme:** İzlenme, beğeni, yorum, izlenme oranı ve aboneleri toplar, yorumları okur. Her gün rapor yazar ve stratejiyi günceller. İzleyici istekleri konu listesine düşer.
- **Seçilebilir servisler:** Yapay zekâ için Gemini, Groq, OpenRouter, Claude, OpenAI, DeepSeek, Mistral, Ollama veya özel sunucu. Stok video için Pixabay, Pexels veya Coverr.
- **10 dilde arayüz**, koyu/açık mod, 6 renk teması, vurgu rengi ve boyut seçimi. Panelde sistem durumu satırı ve tek tuşla "tümünü duraklat".
- **Güvenli ve tutumlu:** Anahtarlar şifreli saklanır. Video motoru sadece gerektiğinde çalışır, pildeyken üretim bekler, eski videolar temizlenir, YouTube kotası takip edilir.
- **Hata bildir:** Hatalar otomatik toplanır, tek tıkla geliştiriciye gider.
- **Ücretsiz ya da en iyisi:** Metin için Gemini (ücretsiz) veya Claude; ses için hazır sesler (ücretsiz) veya ElevenLabs. Ayrıca yorum yönetimi, gelen kutusu, haber Shorts'ları, web panel ve Google Drive yedeği (Ayarlar → Araçlar).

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

Uygulama günde 5 video için ücretsiz sınıra göre ayarlı: küçük işleri sınırı yüksek olan modele verir, bir model dolarsa diğerine geçer. Google sınırları değiştirebilir; hepsi dolarsa video sınır yenilenince devam eder. Kart bilgisi istemez.

> Ayarlar → Araçlar → Uygulama ayarları → Yapay zekâ kısmından başka bir sağlayıcı da seçebilirsin (Groq da ücretsiz). İstersen sağlayıcıyı Claude yapıp ücretli bir Claude API anahtarı da kullanabilirsin ([platform.claude.com](https://platform.claude.com/) → API Keys). Not: Claude Pro aboneliği API'yi kapsamaz, API ayrı ücretlendirilir.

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
1. **Ayarlar** sayfasında **client_secret.json seç**'e basıp Google Cloud'dan indirdiğin dosyayı seç, sonra **YouTube'a bağlan**. Tarayıcıda kanal hesabını seç.
2. Aynı sayfada konuyu, video dilini, günde kaç video istediğini ve Gemini anahtarını gir, **Kaydet**. Pixabay anahtarı da aynı sayfada, **Bağlantılar** kutusunda.
3. Başka kanal eklemek için üstteki **＋**. Her kanal ayrı YouTube hesabına bağlanabilir.

### 7. İlk test
1. Ayarlar'da **Yayından önce bana sor**'u aç ve kaydet.
2. Ana sayfada **Şimdi video üret**'e bas. Üstteki çubuktan ilerlemeyi izle.
3. Video **Videolar** sayfasında onayını bekler. Beğendiysen **Onayla ve yayınla**'ya bas. Sonra istersen sormayı kapat, **Otomatik pilot** açık kalsın.

---

## Sayfalar
| Sayfa | Ne var |
|---|---|
| Ana sayfa | İlgilenmen gereken tek şey, sıradaki video, **Şimdi video üret** ve dört temel sayı |
| Videolar | Videoların: onayla, düzenle, ertele. Takvim: önümüzdeki 7 gün |
| Fikirler | Şu an tutan konular ve kendi fikir listen |
| İstatistik | Sayılar ve ne anlama geldikleri, her videonun sonucu, yorumlar |
| Ayarlar | Dört kutu: Kanal, Yayın, Gerisini uygulama yapıyor, Bağlantılar. **Araçlar**: hesap yönetimi, gelen kutusu, raporlar, kayıtlar |

Bütün saatler bilgisayarının kendi saatidir.

> **Ayrıntılı ayarlar:** Aşağıda geçen **Kanallar** ve **Uygulama ayarları** sayfaları, Ayarlar'daki **En iyisini uygulama seçsin** anahtarını kapatınca **Araçlar** bölümünde açılır.

## Sık sorulanlar
- **Tamamen ücretsiz mi?** Evet: Gemini, Pixabay, YouTube API'si, seslendirme (Microsoft Edge sesleri) ve video motoru ücretsiz.
- **Bilgisayarım zayıf, sorun olur mu?** Hayır. Senaryo ve ses internette hazırlanıyor. Bilgisayarın animasyonu çiziyor ve kısa videoyu birleştiriyor. Ne kadar sürdüğü Ayarlar → Araçlar → Kayıtlar'da yazar.
- **Bilgisayarı yorar mı / elektrik harcar mı?** Video motoru sadece video üretirken çalışır ve boşta kendini kapatır. Ayarlar → Araçlar → Uygulama ayarları → Enerji ve performans kısmından çekirdek sayısını, pilde üretimi ve eski videoların silinmesini ayarlayabilirsin.
- **Uygulama kapalıyken yükleme yapar mı?** 1.4'ten beri pencereyi **X** ile kapatınca uygulama kapanmaz, saatin yanındaki **sistem tepsisine** iner ve otomatik pilot 7/24 çalışmaya devam eder. Tamamen kapatmak için tepsi simgesine sağ tıkla → **Çık**. **Mini pencere** ile küçük bir durum penceresi açabilirsin. Ayarlar → Araçlar → Uygulama ayarları → **Arka plan ve sistem tepsisi** kısmından **Windows ile başlat**'ı açıp kapatabilirsin (açılışta doğrudan tepside başlar). Bilgisayar tamamen kapalıysa üretim olmaz, ama YouTube'a planlı yüklenmiş videolar yine saatinde yayınlanır.
- **Yabancı izleyici (ör. ABD) için saatleri nasıl ayarlarım?** Ayarlar → Araçlar → Kanallar → **Trend bölgesi**'ni hedef ülke yap, sonra **✨ En iyi ayarlar**'a bas. İzleyicinin yoğun saatleri senin saatine çevrilip yazılır.
- **Ses cansız geliyor:** Ayarlar → Araçlar → Kanallar → **Sunucu ve ses** → Enerji'yi **canlı** yap, kadın/erkek seç, **🔊 Sesi dinle** ile dene. Seçtiğin ses kanalın tüm videolarında aynı kalır.
- **Logo ve kapanış kartı:** Kanalın YouTube logosu ve adı otomatik alınır. İstemezsen Ayarlar → Araçlar → Kanallar → Video kısmında **Köşede kanal logosu** ve **Kapanış kartı**'nı kapat.
- **Yorumlara otomatik cevap:** Varsayılan kapalı. Ayarlar → Araçlar → Kanallar → **Topluluk** → **Yorumlara otomatik cevap ver** ile aç, günlük sınırı seç. Küfürlü ve spam yorumlara cevap verilmez.
- **İlk yorum sabitlenmiyor:** YouTube API'si yorum sabitlemeye izin vermiyor. İstersen YouTube Studio'dan tek tıkla sabitleyebilirsin.
- **YouTube kotası yeter mi?** Evet. Trend taraması günde 3 kez yapılır ve ücretsiz kotanın küçük bir kısmını kullanır.
- **Para kazanma (monetization) için dikkat:** YouTube, tekrar eden ve düşük emekli içeriği para kazanmaya kabul etmeyebilir. Uygulama her videoyu özgün yazdırır ve yapay içerik beyanını (`containsSyntheticMedia`) otomatik işaretler. Yine de ara ara videolara göz at.
- **Telif sorunu olur mu?** Görüntüler Pixabay/Pexels/Coverr'dan (ticari kullanım serbest), ses Microsoft Edge seslendirmesi. Müzik varsayılan olarak kapalı. Müzik istersen Ayarlar → Araçlar → Kanallar → **Arka plan müziği**'nden çevrim içi CC0 müzik (Openverse / Freesound) ya da **Kendi müzik klasörüm**'ü seç ve klasöre sadece kullanma iznin olan parçaları koy (Ayarlar'daki **Ücretsiz müzik (YouTube Ses Kitaplığı)** düğmesi oradan indirmeni sağlar).
- **Stil, efekt ve çıkartmalar:** Ayarlar → Araçlar → Kanallar → **Stil ve efektler**. Stil paketini ve efekt oranını seç ya da **⭐ Önerilen**'de bırak. **🎬 Stili önizle** ile kısa bir örnek izle. Daha sade video istersen oranı **Çok az** yap ya da **Önemli kelimelerde çıkartma**'yı kapat.
- **Ses efekti ve müzik kaynakları:** Hazır sesler internetsiz çalışır. Daha çok çeşit için Ayarlar → Araçlar → Uygulama ayarları → **Ses efekti, müzik ve çıkartmalar** → **Freesound API key** (freesound.org → üye ol → API keys, ücretsiz). Pixabay'den indirdiğin sesleri ve GIF/PNG'leri **Ses efekti klasörüm** / **Çıkartma klasörüm**'e koyabilirsin. Dosya adına konuyu yaz (ör. `whoosh_1.mp3`, `rocket.gif`), uygulama ona göre seçer.
- **Thumbnail (kapak) yüklenmiyor:** YouTube özel kapağı sadece telefonla doğrulanmış kanallarda kabul ediyor. [youtube.com/verify](https://www.youtube.com/verify) adresinden kanalını doğrula, uygulama bir hafta içinde tekrar dener.
- **En iyi ayarlar ne yapar?** Ülke, konu, kanal adı, açıklama ve geçmiş videolara bakıp öneri listesi çıkarır. Hiçbir şey sen **Seçilenleri uygula** demeden değişmez. Dokunulmasını istemediğin bölümü **🔒 Kilitle**.
- **Günlük rapor nereye gidiyor?** GitHub token ekliysen her gün sadece istatistik özeti (kanal adı ve kişisel bilgi olmadan) depodaki Issues'a "report" etiketiyle gider. Depo herkese açık. İstemezsen Ayarlar → **Günlük istatistikleri geliştiriciye gönder**'i kapat.
- **Yanlış bilgi verir mi?** Kanal ayarındaki **Her metni doğrula** açıkken yapay zekâ her metni ikinci kez kontrol eder, küçük hataları düzeltir, riskli videoyu yayınlamaz. Tam kontrol istersen **Yayından önce bana sor**'u aç: videolar Videolar sayfasında senin onayını bekler.
- **Trendler alakasız geliyor:** Ayarlar → Araçlar → Kanallar → **YouTube kategorisi**'ni kanalına uygun seç (ör. teknoloji için Bilim ve Teknoloji (28)). Trend taraması sadece o kategoriye bakar.
- **"YouTube Analytics API has not been used / is disabled" uyarısı:** Google Cloud projende YouTube Analytics API açık değil (Kurulum adım 5). Uyarıdaki bağlantıyı aç ya da [console.cloud.google.com](https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com) → doğru projeyi seç → **Enable**. Birkaç dakika sonra izlenme süresi ve Partner Programı ilerlemesi gelir. O zamana kadar uygulama yine çalışır, sadece bu veriler eksik kalır.
- **"Gemini 503 / high demand" hatası:** Google'ın sunucuları anlık yoğun demek. Uygulama kendisi bekleyip tekrar dener, gerekirse başka modele geçer ve 20 dakika sonra işi yeniden dener. Senin bir şey yapman gerekmez.
- **Hata olursa ne yapayım?** Üstteki **🐞 Hata bildir** butonuna bas. Ayarlar'da GitHub token varsa rapor tek tıkla gider; yoksa raporun dolu olduğu bir GitHub sayfası açılır, **Create**'e basman yeterli. Anahtarların ve şifrelerin rapora girmez.
- **Hata raporlarını tek tıkla / otomatik göndermek için GitHub token:** github.com → sağ üstte profil → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**. Ad ver, süre seç, **Repository access**'te **Only select repositories** ile sadece bu uygulamanın deposunu seç. **Permissions** → **Issues: Read and write**. Oluşan token'ı Ayarlar → Güncellemeler → **GitHub token** alanına yapıştır ve kaydet. **Hataları otomatik gönder** açıksa yeni hatalar arka planda kendiliğinden gider. Token şifreli saklanır, kimseyle paylaşma.
- **Pencere olmadan çalıştırma:** `.venv\Scripts\python cli.py run` (diğer komutlar: `channels`, `produce`, `produce --dry-run`, `clips <dosya>`, `trends`, `stats`, `report`, `check`, `selftest`, `auth`). `--dry-run` hiçbir şeyi YouTube'a yüklemez, ne yapacağını `dry_run.jsonl` dosyasına yazar.

## Kurulum rehberi (isteğe bağlı özellikler)

### Tüm veriler Google Drive'a (1.5)
1. [Google Drive API](https://console.cloud.google.com/apis/library/drive.googleapis.com)'yi YouTube için kullandığın Cloud projesinde **Enable** yap.
2. Ayarlar → Araçlar → Uygulama ayarları → **Hesaplar & Drive** → **Google hesabı seç**. Tarayıcıda verilerin saklanacağı hesabı seç (YouTube hesabından farklı, depolaması büyük bir hesap olabilir) ve izin ver.
3. Raporlar, analizler, istatistikler, gelen kutusu özetleri, marka dosyaları ve (istersen) videolar o hesabın Drive'ında **SG Studio Veri** klasörüne, kanal adına göre alt klasörlere gider. Uygulama sadece kendi oluşturduğu dosyaları görür. Klasörü Drive'da istediğin yere taşıyabilirsin.
4. **Yedekten sonra diskte yer aç** açıksa, video Drive'a güvenle geçince bilgisayardan silinir (yayını bekleyen videolar silinmez).

### Gelen kutusu (Gmail) (1.5)
1. [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com)'yi aynı Cloud projesinde **Enable** yap.
2. OAuth izin ekranında uygulama "Testing" durumundaysa kanalın e-posta hesabını **Test users**'a ekle.
3. Ayarlar → Araçlar → **Gelen kutusu** → **Gmail bağla**. Sadece okuma izni istenir; uygulama asla mail göndermez veya silmez. Cevap taslakları Gmail'de yeni mail olarak açılır, gönderen her zaman sensin.
4. "Google bu uygulamayı doğrulamadı" uyarısı çıkarsa: **Gelişmiş** → **devam et** (kendi uygulaman olduğu için güvenli).

### Kanal markası (1.5)
Hesap yönetimi → **Marka**: banner, profil resmi ve SEO açıklaması üretilir. **Banner'ı YouTube'a yükle** ve **Açıklamayı YouTube'a yükle** senin onayınla gönderir. Profil resmini YouTube API'si değiştirmeye izin vermediği için YouTube Studio → Özelleştirme'den elle yüklersin (buton klasörü ve sayfayı açar).

### Haftalık rapor (Telegram veya e-posta)
- **Telegram:** @BotFather → `/newbot` → token'ı Ayarlar → Araçlar → Uygulama ayarları → **Bildirimler**'e yapıştır. Botuna bir mesaj at, `https://api.telegram.org/bot<token>/getUpdates` adresinden **chat id**'yi al.
- **E-posta:** Gmail için Google hesabı → Güvenlik → **Uygulama şifreleri**'nden bir şifre al. SMTP: `smtp.gmail.com`, port `587`.

### Web panel
Ayarlar → Araçlar → Uygulama ayarları → **Web panel** → aç ve kaydet → **Web paneli aç**. Kuyruk, takvim, onaylar, yorumlar ve analiz tarayıcıda. Telefondan girmek için **Aynı Wi-Fi'daki telefonlara izin ver**'i aç ve telefonda `http://<bilgisayarın IP'si>:8765` adresini aç. Panel şifresini kimseyle paylaşma.

### Docker (sunucu / NAS)
`docker compose up -d` uygulamayı pencere olmadan (otomatik pilot + web panel) ve video motorunu ayrı bir kapsayıcıda çalıştırır. Panel şifresi `docker compose logs sgstudio` çıktısında yazar. Google girişi tarayıcı istediği için kurulumu önce bilgisayardaki uygulamada yap, sonra `%APPDATA%\ShortsGrowthStudio` klasörünü `sgdata` birimine kopyala. Aynı kanalları aynı anda hem bilgisayarda hem Docker'da çalıştırma.

### Önemli notlar
- **CTR (tıklama oranı):** YouTube API'si kapak gösterimi ve tıklama oranını vermiyor. A/B testleri bu yüzden saatlik izlenmeyi karşılaştırır. CTR'yi YouTube Studio'da görebilirsin.
- **Analiz sadece herkese açık videolarda:** Gizli ve planlanmış videolar ayrı listelenir, istatistiklere ve stratejiye karışmaz. Planlanmış videoların açılış saati (senin saatinle) ve geri sayımı Videolar ve Takvim sekmelerinde görünür.
- **Haberler:** Sadece en az 2 güvenilir kaynağın doğruladığı haberler, kendi cümlelerimizle, kaynak ve tarih açıklamada olacak şekilde hazırlanır ve her zaman senin onayını bekler.

## Güncelleme
Her sürüm indirilebilir (aşağıdaki **Tüm sürümler** tablosu). Uygulamada Ayarlar → Araçlar → Uygulama ayarları → **Tüm sürümler**'den istediğin sürüme geçebilirsin. Yeni sürüm çıktığında uygulamanın üst kısmında yeşil bir **⬆ Güncelleme var** butonu belirir. Butona bas. Uygulama yeni sürümü indirir, kapanır, kendini günceller ve yeniden açılır. Elle kontrol etmek için Ayarlar → **Güncellemeleri denetle** butonunu kullan.

Güncelleme ayarlarına, anahtarlarına, YouTube girişine ve toplanan verilere dokunmaz. Bunlar uygulama klasöründen ayrı bir yerde durur ve her güncellemeden önce veritabanının yedeği alınır. Gerekirse video motoru (MoneyPrinterTurbo) da kendi ayarları korunarak güncellenir.

### Tüm sürümler
| Sürüm | Tarih | İndir |
|---|---|---|
| 2.0.1 (en yeni) | 2026-12-22 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/refs/heads/desktop-app.zip) |
| 2.0.0 | 2026-12-22 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/f9b1964357ab845792b1d00e105dedbc60295cf6.zip) |
| 1.5.0 | 2026-12-20 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/e588f025550d698c1c26cd2194abd790f1226798.zip) |
| 1.4.0 | 2026-12-20 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/88b27cca0af59beff5e1365da952f532263b0ab3.zip) |
| 1.3.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/bc5eb662e858097b36702a7a69eaefbcc9941bf9.zip) |
| 1.2.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/a3f87e3c56fe27737fe758f95e1913aa678ac6ce.zip) |
| 1.1.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/074a631629f1b58a0fc870860e0b9d82d601d0a5.zip) |
| 1.0.0 | 2026-12-19 | [ZIP](https://github.com/dondurmaci63/Shorts-Growth-Studio/archive/36cf11d84186c98580fb64652305b4b8eaaf3cec.zip) |

Her sürümün yenilikleri [CHANGELOG.md](CHANGELOG.md) dosyasında.

## Verilerin nerede?
Hepsi `%APPDATA%\ShortsGrowthStudio` klasöründe (Ayarlar → Araçlar → Uygulama ayarları → **Veri klasörünü aç**):
- `config.json`: ayarlar, anahtarlar ve kanal listesi (kimseyle paylaşma)
- `client_secret.json`: Google izni
- `channels/<kanal>/`: her kanalın YouTube girişi (`token.json`), veritabanı (`shortsbot.db`) ve videoları (`videos/`)
- `backups/`: her gün ve her güncellemeden önce alınan veritabanı yedekleri
- `errors.json`: otomatik toplanan hatalar, `app.log` ve `update.log`: kayıtlar

Not: Anahtarlar bu Windows kullanıcısına özel şifrelenir. Başka bir bilgisayara taşırsan anahtarları yeniden girmen gerekir.

Uygulamayı silip yeniden kursan bile bu klasör durduğu sürece hiçbir şey kaybolmaz. Eski sürümden gelen tek kanal verileri otomatik olarak "Kanal 1"e taşınır.

---
Yapımcı: **Konserve**
