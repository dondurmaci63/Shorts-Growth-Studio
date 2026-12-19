# Shorts Growth Studio

Windows masaüstü uygulaması. **İngilizce YouTube Shorts** kanalını otomatik büyütür:

- **Trend takibi:** YouTube'da son 72 saatte en hızlı büyüyen Shorts'ları bulur (saatlik izlenme hızına göre sıralar). Yapay zeka (ücretsiz Google Gemini) bunları analiz edip yükselen temaları ve başlık kalıplarını çıkarır.
- **Akıllı üretim:** Yapay zeka her video için trendlere, kanalının kendi verilerine ve öğrendiği stratejiye bakıp konu, kanca, senaryo, görüntü arama kelimeleri, başlık, açıklama, hashtag ve etiketleri yazar.
- **Video:** [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) ile 9:16 dikey video: İngilizce seslendirme, altyazı, stok görüntü ve müzik.
- **Otomatik yükleme:** Her gün belirlediğin saatlerde (varsayılan 09:00, 15:00 ve 21:00) 3 Short yükler. Bilgisayar uykudaysa açıldığında 3 saat içinde telafi eder.
- **Analiz ve raporlar:** İzlenme, beğeni, yorum, izlenme oranı (%), ortalama izlenme süresi ve kazanılan aboneleri toplar, yorumları okur.
- **Kendini geliştirme:** Yapay zeka her gün Türkçe bir rapor yazar: neler işe yaradı, neler yaramadı, izleyiciler ne istiyor. Ardından stratejiyi günceller. Sonraki videolar bu stratejiye göre üretilir. İzleyicilerin yorumlarda istediği konular konu listesine otomatik eklenir.

Her şey tek ekranda: **Panel** sekmesinde aboneler, son 7 günün izlenmesi, izlenme oranı, bugünkü yüklemeler, sıradaki yükleme saati, günlük izlenme grafiği, son videolar, yükselen trendler ve yapay zekanın son analizi görünür. Tek tuşla video üretebilirsin.

---

## Kurulum (bir kerelik, yaklaşık 20 dakika)

### 1. Python'u kur
[python.org/downloads](https://www.python.org/downloads/) adresinden **Python 3.12**'yi indir. Kurarken **"Add python.exe to PATH"** kutusunu işaretle.

### 2. Uygulamayı indir ve kur
1. Bu sayfada **Code → Download ZIP** ile indir ve bir klasöre çıkar, ör. `C:\ShortsStudio`.
2. Klasördeki **`install.bat`** dosyasına çift tıkla.
   Uygulamayı ve video motorunu (MoneyPrinterTurbo) kendisi indirip kurar, sonra masaüstüne **Shorts Growth Studio** simgesini koyar. Ayrıca Windows başlangıcına da ekler, böylece otomatik pilot bilgisayar açılınca çalışır.

### 3. Gemini API anahtarı (yapay zeka, ücretsiz)
1. [aistudio.google.com/apikey](https://aistudio.google.com/apikey) adresine Google hesabınla gir.
2. **Create API key** butonuna bas ve anahtarı kopyala.

Ücretsiz kota günde 3 video, trend analizi ve günlük rapor için fazlasıyla yeter. Kart bilgisi istemez.

> İstersen Ayarlar'da sağlayıcıyı `claude` yapıp ücretli bir Claude API anahtarı da kullanabilirsin ([platform.claude.com](https://platform.claude.com/) → API Keys). Not: Claude Pro aboneliği API'yi kapsamaz, API ayrı ücretlendirilir.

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
Masaüstündeki simgeye tıkla, **Ayarlar** sekmesine geç:
1. **Gemini API anahtarı** ve **Pixabay API anahtarı** alanlarını doldur, **Kaydet**'e bas.
2. **client_secret.json seç**'e basıp Google Cloud'dan indirdiğin JSON dosyasını seç. Ardından **YouTube'a Bağlan**'a bas. Tarayıcıda kanal hesabını seç ve izin ver.
3. **Bağlantıları test et**'e bas. Bütün satırlarda ✓ görmelisin.

### 7. İlk test
1. Ayarlar'da **Görünürlük** seçeneğini `private` yap ve kaydet.
2. Panel'de önce **Trendleri Tara**'ya, sonra **Şimdi Video Üret ve Yükle**'ye bas. Üstteki çubuktan ilerlemeyi izle.
3. Video YouTube Studio'da gizli olarak görünür. Beğendiysen Görünürlük'ü `public` yap, **Otomatik pilot** açık kalsın. Bundan sonrasını uygulama kendisi yapar.

---

## Sekmeler
| Sekme | Ne var |
|---|---|
| Panel | Tüm özet, grafik ve tek tuşla işlemler |
| Videolar | Üretilen tüm videolar ve istatistikleri. Çift tıklayınca YouTube'da açılır, tek tıklayınca senaryo, açıklama ve etiketler görünür. |
| Trendler | En hızlı büyüyen Shorts listesi ve yapay zekanın trend yorumu |
| Raporlar | Günlük raporlar, trend analizleri ve hata kayıtları |
| Konu Listesi | Kendi konu fikirlerin ve izleyicilerden gelen istekler |
| Ayarlar | Anahtarlar, kanal konusu, ses, yükleme saatleri |
| Kayıtlar | Uygulamanın canlı işlem kaydı |

## Sık sorulanlar
- **Tamamen ücretsiz mi?** Evet: Gemini, Pixabay, YouTube API'si, seslendirme (Microsoft Edge sesleri) ve video motoru ücretsiz.
- **Bilgisayarım zayıf, sorun olur mu?** Hayır. Senaryo, ses ve görüntüler bulutta hazırlanıyor. Bilgisayarın sadece kısa videoyu birleştiriyor. Bu da birkaç dakika sürer.
- **Uygulama kapalıyken yükleme yapar mı?** Hayır, uygulamanın açık olması gerekir. Kurulum onu Windows başlangıcına ekler. İstemezsen `shell:startup` klasöründeki kısayolu sil.
- **YouTube kotası yeter mi?** Evet. Trend taraması günde 3 kez yapılır ve ücretsiz kotanın küçük bir kısmını kullanır.
- **Para kazanma (monetization) için dikkat:** YouTube, tekrar eden ve düşük emekli içeriği para kazanmaya kabul etmeyebilir. Uygulama her videoyu özgün yazdırır ve yapay içerik beyanını (`containsSyntheticMedia`) otomatik işaretler. Yine de ara ara videolara göz at.
- **Pencere olmadan çalıştırma:** `python cli.py run` (diğer komutlar: `produce`, `trends`, `stats`, `report`, `auth`).

## Güncelleme
Yeni sürüm çıktığında uygulamanın üst kısmında yeşil bir **⬆ Güncelleme var** butonu belirir. Butona bas. Uygulama yeni sürümü indirir, kapanır, kendini günceller ve yeniden açılır. Elle kontrol etmek için Ayarlar → **Güncellemeleri kontrol et** butonunu kullan.

Güncelleme ayarlarına, anahtarlarına, YouTube girişine ve toplanan verilere dokunmaz. Bunlar uygulama klasöründen ayrı bir yerde durur ve her güncellemeden önce veritabanının yedeği alınır. Gerekirse video motoru (MoneyPrinterTurbo) da kendi ayarları korunarak güncellenir.

## Verilerin nerede?
Hepsi `%APPDATA%\ShortsGrowthStudio` klasöründe (Ayarlar → **Veri klasörünü aç**):
- `config.json`: ayarlar ve anahtarlar (kimseyle paylaşma)
- `client_secret.json` ve `data/token.json`: YouTube izni ve girişi
- `data/shortsbot.db`: videolar, istatistikler, yorumlar, trendler, raporlar ve öğrenilen strateji
- `data/videos/`: üretilen videolar
- `backups/`: güncellemeden önce alınan veritabanı yedekleri (son 10)
- `data/app.log`, `update.log`: kayıtlar

Uygulamayı silip yeniden kursan bile bu klasör durduğu sürece hiçbir şey kaybolmaz.
