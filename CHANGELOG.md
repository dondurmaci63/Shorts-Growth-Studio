# Yenilikler

## 1.1.0
- 🛟 Gemini "503 / aşırı yoğunluk" hatası çözüldü: bot önce birkaç kez bekleyip yeniden deniyor, olmazsa otomatik olarak başka bir Gemini modeline geçiyor. O da olmazsa 20 dakika sonra işi kendisi tekrar deniyor (en fazla 3 kez). Bu geçici hatalar artık hata raporuna da düşmüyor.
- 🔌 YouTube'a bağlı olmayan kanalda video üretmeye çalışınca anlaşılır bir uyarı çıkıyor ve Kanallar sekmesi açılıyor. Bağlı olmayan kanalda otomatik yükleme saati boşa harcanmıyor.
- 🎯 Trendler artık sadece kanalın YouTube kategorisinden taranıyor (ör. Bilim ve Teknoloji). Konu dışı videolar analize girmiyor.
- 🎵 Telif güvenli müzik: varsayılan artık **müziksiz**. İstersen kendi müzik klasörünü (ör. YouTube Ses Kitaplığı'ndan indirdiğin parçalar) ya da motorun hazır müziklerini seçebilirsin.
- 🧩 Tekrarlayan içerik koruması (para kazanma için): her video 8 farklı formattan biriyle (liste, efsane mi gerçek mi, karşılaştırma, hikâye...) sırayla üretiliyor. Eski bir videoya çok benzeyen konu otomatik değiştiriliyor, aynı girişler tekrar kullanılmıyor.
- ✅ Bilgi doğrulama: yapay zekâ her metni ikinci kez kontrol ediyor, küçük hataları düzeltiyor, riskli videoları yayınlamadan durduruyor.
- 👀 "Yayından önce onayla" modu: videolar sen izleyip onaylayana kadar Videolar sekmesinde bekliyor (İzle / Onayla ve yayınla / Reddet).
- 💸 Analiz ve raporlar daha tasarruflu: yapay zekâya ham veri yerine özetlenmiş tablolar gidiyor, tekrar eden yorumlar birleşiyor, raporlar daha kısa ve net. Daha az kota, daha hızlı cevap.
- 🐞 Hata bildir tek tıkla: Ayarlar'a GitHub token eklersen rapor tarayıcı açmadan gönderiliyor. İstersen yeni hatalar arka planda otomatik gidiyor. Aynı hata ikinci kez gelirse yeni kayıt açılmıyor, eskisine ekleniyor.
- 🛠 Gelen hata raporundaki (#1) sorunlar düzeltildi.

## 1.0.0
- 📺 Birden fazla YouTube kanalı: üstteki menüden tek tıkla geçiş. Her kanalın kendi konusu, video dili, sesi, yükleme saatleri ve verileri var. Bot kanalın konusu dışına çıkmıyor.
- 🌍 Videolar 12 dilde üretilebiliyor: İngilizce, Türkçe, İspanyolca, Almanca, Fransızca, Portekizce, İtalyanca, Endonezce, Rusça, Hintçe, Japonca, Çince.
- 🗣 Uygulama 10 dilde: Türkçe, English, Deutsch, Español, Français, Português, Italiano, Русский, 日本語, 中文.
- 🤖 Yapay zekâ sağlayıcısı seçilebiliyor: Gemini ve Groq (ücretsiz), OpenRouter, Claude, OpenAI, DeepSeek, Mistral, Ollama (bilgisayarında) ya da özel sunucu. Stok video için Pixabay, Pexels veya Coverr.
- 🎨 Yeni görünüm: koyu, açık ya da sistem teması, 7 vurgu rengi, boyut ayarı. Detaylı kanal ve uygulama ayarları.
- 🐞 Hata bildir butonu: hatalar otomatik toplanıyor, butonda sayısı görünüyor. Tek tıkla geliştiriciye rapor gidiyor. Anahtar ve şifreler rapordan otomatik siliniyor. Güncellemeden sonra eski sürümün hataları temizleniyor.
- 🎨 6 hazır renk teması (Klasik, Gece mavisi, Grafit, Okyanus, Orman, Gün batımı). Tüm butonlar seçtiğin vurgu rengine uyuyor.
- 🚦 Panelde sistem durumu satırı: yapay zekâ, stok video, YouTube, motor ve günlük YouTube kotası tek bakışta.
- ⏸ Tek tuşla tüm kanalları duraklat / sürdür.
- 🔐 Güvenlik: API anahtarları Windows şifrelemesiyle saklanıyor (dosya kopyalansa bile okunamaz). Güncellemeler indirildikten sonra doğrulanıyor, bozuksa kurulmuyor. Video motoru sadece bu bilgisayardan erişilebilir.
- 🌿 Enerji tasarrufu: video motoru sadece video üretirken çalışıyor, boşta kendini kapatıyor ve düşük öncelikle çalışıyor. Dizüstünde pildeyken üretim şarja takılana kadar bekliyor. İş sırasında bilgisayar uykuya geçmiyor. Simge durumundayken arayüz kendini daha az yeniliyor.
- 🔁 Video üretilip yükleme başarısız olursa, bir sonraki seferde yeniden üretmeden sadece yükleniyor.
- 📉 YouTube kota takibi: trend taraması yüklemeleri riske atmadan duruyor. Rapor öncesi gereksiz API çağrıları kaldırıldı.
- 🧹 Yüklenen eski video dosyaları belirlediğin günden sonra siliniyor (disk tasarrufu). Veritabanı daha hızlı ve elektrik kesintisine daha dayanıklı.
- 🛟 Ayar dosyası bozulursa son sağlam kopyadan otomatik kurtarılıyor.
- 💾 Her gün otomatik veritabanı yedeği (son 7 gün).
- 👤 Yapımcı: Konserve.
- ⚙ Kurulum kendi Python 3.12'sini kuruyor. Bilgisayardaki Python sürümü artık önemli değil. İndirme çok daha hızlı, yarıda kalırsa kaldığı yerden devam ediyor, hata olursa kayıt dosyası açılıyor.
- 📈 Trend takibi, akıllı üretim, günde 3 otomatik yükleme, istatistik ve yorum analizi, günlük rapor ve kendini geliştiren strateji.
- ⬆ Tek tıkla güncelleme. Ayarlar, anahtarlar ve veriler korunuyor.
