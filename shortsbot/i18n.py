"""Interface translations (10 languages) and number formatting.

Each row of _TABLE is: key | en | tr | de | es | fr | pt | it | ru | ja | zh
Use \\n inside a cell for a line break. Missing cells fall back to English.
"""
from __future__ import annotations

UI_LANGUAGES = {
    "tr": "Türkçe", "en": "English", "de": "Deutsch", "es": "Español", "fr": "Français",
    "pt": "Português", "it": "Italiano", "ru": "Русский", "ja": "日本語", "zh": "中文",
}
_ORDER = ["en", "tr", "de", "es", "fr", "pt", "it", "ru", "ja", "zh"]

LANGUAGE_NAMES_EN = {
    "en": "English", "tr": "Turkish", "de": "German", "es": "Spanish", "fr": "French",
    "pt": "Portuguese", "it": "Italian", "ru": "Russian", "ja": "Japanese", "zh": "Chinese",
    "id": "Indonesian", "hi": "Hindi", "pl": "Polish", "ar": "Arabic", "ko": "Korean",
}

_TABLE = r"""
tab_dashboard|Dashboard|Panel|Übersicht|Panel|Tableau de bord|Painel|Pannello|Панель|ダッシュボード|仪表盘
tab_videos|Videos|Videolar|Videos|Vídeos|Vidéos|Vídeos|Video|Видео|動画|视频
tab_trends|Trends|Trendler|Trends|Tendencias|Tendances|Tendências|Tendenze|Тренды|トレンド|趋势
tab_reports|Reports|Raporlar|Berichte|Informes|Rapports|Relatórios|Report|Отчёты|レポート|报告
tab_topics|Topics|Konular|Themen|Temas|Sujets|Temas|Argomenti|Темы|トピック|话题
tab_channels|Channels|Kanallar|Kanäle|Canales|Chaînes|Canais|Canali|Каналы|チャンネル|频道
tab_settings|Settings|Ayarlar|Einstellungen|Ajustes|Paramètres|Configurações|Impostazioni|Настройки|設定|设置
tab_logs|Log|Kayıtlar|Protokoll|Registro|Journal|Registro|Log|Журнал|ログ|日志
ready|Ready|Hazır|Bereit|Listo|Prêt|Pronto|Pronto|Готово|準備完了|就绪
ready_short|ready|hazır|bereit|listo|prêt|pronto|pronto|готово|準備完了|就绪
update_available|Update available|Güncelleme var|Update verfügbar|Actualización disponible|Mise à jour disponible|Atualização disponível|Aggiornamento disponibile|Есть обновление|アップデートあり|有可用更新
autopilot|Autopilot|Otomatik pilot|Autopilot|Piloto automático|Pilote auto|Piloto automático|Pilota automatico|Автопилот|自動運転|自动驾驶
report_bug|Report a bug|Hata bildir|Fehler melden|Informar de un error|Signaler un bug|Relatar erro|Segnala un bug|Сообщить об ошибке|不具合を報告|报告问题
kpi_subs|Subscribers|Abone|Abonnenten|Suscriptores|Abonnés|Inscritos|Iscritti|Подписчики|登録者|订阅者
kpi_views7|Views (7 days)|İzlenme (7 gün)|Aufrufe (7 Tage)|Vistas (7 días)|Vues (7 jours)|Visualizações (7 dias)|Visualizzazioni (7 giorni)|Просмотры (7 дн.)|視聴回数 (7日)|观看 (7天)
kpi_total|Total views|Toplam izlenme|Aufrufe gesamt|Vistas totales|Vues totales|Total de visualizações|Visualizzazioni totali|Всего просмотров|総視聴回数|总观看
kpi_retention|Avg. watched|Ort. izlenme oranı|Ø angesehen|Media vista|Taux de visionnage|Média assistida|Media vista|Досмотр (ср.)|平均視聴率|平均观看比例
kpi_today|Uploaded today|Bugün yüklenen|Heute hochgeladen|Subidos hoy|Publiés aujourd'hui|Enviados hoje|Caricati oggi|Загружено сегодня|今日のアップロード|今日上传
kpi_next|Next upload|Sonraki yükleme|Nächster Upload|Próxima subida|Prochaine publication|Próximo envio|Prossimo caricamento|Следующая загрузка|次のアップロード|下次上传
btn_produce|🎬 Make a video now|🎬 Şimdi video üret|🎬 Jetzt Video erstellen|🎬 Crear vídeo ahora|🎬 Créer une vidéo|🎬 Criar vídeo agora|🎬 Crea video ora|🎬 Создать видео|🎬 今すぐ動画を作成|🎬 立即制作视频
btn_trends|🔥 Scan trends|🔥 Trendleri tara|🔥 Trends scannen|🔥 Buscar tendencias|🔥 Analyser les tendances|🔥 Buscar tendências|🔥 Analizza tendenze|🔥 Сканировать тренды|🔥 トレンドを調べる|🔥 扫描趋势
btn_stats|📊 Refresh stats|📊 İstatistikleri yenile|📊 Statistiken aktualisieren|📊 Actualizar estadísticas|📊 Actualiser les stats|📊 Atualizar estatísticas|📊 Aggiorna statistiche|📊 Обновить статистику|📊 統計を更新|📊 刷新统计
btn_report|🧠 Write report|🧠 Rapor yaz|🧠 Bericht erstellen|🧠 Crear informe|🧠 Rédiger le rapport|🧠 Gerar relatório|🧠 Scrivi report|🧠 Написать отчёт|🧠 レポート作成|🧠 生成报告
chart_title|Daily views (last 14 days)|Günlük izlenme (son 14 gün)|Tägliche Aufrufe (14 Tage)|Vistas diarias (14 días)|Vues par jour (14 jours)|Visualizações diárias (14 dias)|Visualizzazioni giornaliere (14 giorni)|Просмотры по дням (14 дн.)|日別視聴回数 (14日)|每日观看 (近14天)
latest_analysis|Latest analysis|Son analiz|Neueste Analyse|Último análisis|Dernière analyse|Última análise|Ultima analisi|Последний анализ|最新の分析|最新分析
recent_videos|Recent videos|Son videolar|Neueste Videos|Vídeos recientes|Vidéos récentes|Vídeos recentes|Video recenti|Последние видео|最近の動画|最近的视频
growing_now|Growing fast right now|Şu an hızla büyüyenler|Wächst gerade schnell|Crecen rápido ahora|En forte croissance|Crescendo rápido agora|In rapida crescita|Быстро растут сейчас|今伸びている動画|正在快速增长
col_date|Date|Tarih|Datum|Fecha|Date|Data|Data|Дата|日付|日期
col_title|Title|Başlık|Titel|Título|Titre|Título|Titolo|Название|タイトル|标题
col_status|Status|Durum|Status|Estado|Statut|Status|Stato|Статус|状態|状态
col_views|Views|İzlenme|Aufrufe|Vistas|Vues|Visualiz.|Visualizz.|Просмотры|視聴|观看
col_likes|Likes|Beğeni|Likes|Me gusta|J'aime|Curtidas|Mi piace|Лайки|高評価|点赞
col_ret|Watched %|İzlenme %|Gesehen %|Visto %|Vu %|Assistido %|Visto %|Досмотр %|視聴率|观看率
col_vph|Views/h|İzl./saat|Aufr./Std.|Vistas/h|Vues/h|Visualiz./h|Visualizz./h|Просм./ч|視聴/時|观看/时
videos_hint|Double-click a video for its details.|Ayrıntılar için videoya çift tıkla.|Doppelklick auf ein Video zeigt Details.|Doble clic en un vídeo para ver detalles.|Double-cliquez sur une vidéo pour les détails.|Clique duas vezes em um vídeo para ver detalhes.|Doppio clic su un video per i dettagli.|Дважды щёлкните видео, чтобы открыть детали.|動画をダブルクリックで詳細を表示|双击视频查看详情
open_videos_folder|📁 Open videos folder|📁 Video klasörünü aç|📁 Videoordner öffnen|📁 Abrir carpeta de vídeos|📁 Ouvrir le dossier vidéos|📁 Abrir pasta de vídeos|📁 Apri cartella video|📁 Открыть папку видео|📁 動画フォルダを開く|📁 打开视频文件夹
col_topic|Topic|Konu|Thema|Tema|Sujet|Tema|Argomento|Тема|トピック|话题
col_comments|Comments|Yorum|Kommentare|Comentarios|Commentaires|Comentários|Commenti|Комментарии|コメント|评论
col_subs|Subs+|Abone+|Abos+|Subs+|Abonnés+|Inscritos+|Iscritti+|Подп.+|登録+|订阅+
hook|Hook|Kanca|Hook|Gancho|Accroche|Gancho|Gancio|Хук|フック|开场钩子
script|Script|Metin|Skript|Guion|Script|Roteiro|Copione|Сценарий|台本|脚本
description|Description|Açıklama|Beschreibung|Descripción|Description|Descrição|Descrizione|Описание|説明|描述
tags|Tags|Etiketler|Tags|Etiquetas|Tags|Tags|Tag|Теги|タグ|标签
error|Error|Hata|Fehler|Error|Erreur|Erro|Errore|Ошибка|エラー|错误
trends_title|Trending Shorts in your niche|Konundaki trend Shorts'lar|Trend-Shorts in deiner Nische|Shorts en tendencia en tu nicho|Shorts tendance dans votre niche|Shorts em alta no seu nicho|Shorts di tendenza nella tua nicchia|Трендовые Shorts в вашей нише|あなたのジャンルの人気Shorts|你所在领域的热门 Shorts
col_channel|Channel|Kanal|Kanal|Canal|Chaîne|Canal|Canale|Канал|チャンネル|频道
col_age|Age (h)|Yaş (saat)|Alter (Std.)|Edad (h)|Âge (h)|Idade (h)|Età (h)|Возраст (ч)|経過 (時間)|发布 (小时)
trend_comment|AI trend analysis|Yapay zekâ trend yorumu|KI-Trendanalyse|Análisis de tendencias con IA|Analyse IA des tendances|Análise de tendências por IA|Analisi IA delle tendenze|ИИ-анализ трендов|AIのトレンド分析|AI 趋势分析
col_kind|Type|Tür|Art|Tipo|Type|Tipo|Tipo|Тип|種類|类型
topics_hint|Add topic ideas here. The bot uses them first, one by one. Viewer requests from comments also land here automatically.|Buraya konu fikirleri ekle. Bot önce bunları sırayla kullanır. Yorumlardaki izleyici istekleri de buraya otomatik düşer.|Füge hier Themenideen hinzu. Der Bot nutzt sie zuerst, eine nach der anderen. Zuschauerwünsche aus Kommentaren landen automatisch hier.|Añade ideas de temas aquí. El bot las usa primero, una a una. Las peticiones de los comentarios también llegan aquí solas.|Ajoutez des idées de sujets ici. Le bot les utilise en premier, une par une. Les demandes des spectateurs dans les commentaires arrivent aussi ici.|Adicione ideias de temas aqui. O bot as usa primeiro, uma por uma. Pedidos dos comentários também chegam aqui automaticamente.|Aggiungi qui idee per gli argomenti. Il bot le usa per prime, una alla volta. Le richieste dai commenti arrivano qui in automatico.|Добавьте сюда идеи тем. Бот использует их первыми, по очереди. Запросы зрителей из комментариев тоже попадают сюда.|ここにトピック案を追加すると、ボットが順番に優先して使います。コメントの視聴者リクエストも自動で追加されます。|在这里添加话题想法，机器人会优先依次使用。评论里的观众请求也会自动加入。
topic_placeholder|e.g. 5 phone settings you should turn off|ör. Kapatman gereken 5 telefon ayarı|z. B. 5 Handy-Einstellungen, die du ausschalten solltest|p. ej. 5 ajustes del móvil que deberías desactivar|ex. 5 réglages du téléphone à désactiver|ex.: 5 configurações do celular para desligar|es. 5 impostazioni del telefono da disattivare|напр. 5 настроек телефона, которые стоит отключить|例: オフにすべきスマホ設定5つ|例如：你应该关闭的5个手机设置
add|Add|Ekle|Hinzufügen|Añadir|Ajouter|Adicionar|Aggiungi|Добавить|追加|添加
delete_selected|Delete selected|Seçileni sil|Auswahl löschen|Eliminar selección|Supprimer la sélection|Excluir selecionado|Elimina selezionati|Удалить выбранное|選択を削除|删除所选
col_source|Source|Kaynak|Quelle|Fuente|Source|Origem|Fonte|Источник|出典|来源
my_channels|My channels|Kanallarım|Meine Kanäle|Mis canales|Mes chaînes|Meus canais|I miei canali|Мои каналы|マイチャンネル|我的频道
col_name|Name|Ad|Name|Nombre|Nom|Nome|Nome|Имя|名前|名称
col_lang|Language|Dil|Sprache|Idioma|Langue|Idioma|Lingua|Язык|言語|语言
add_channel|＋ New channel|＋ Yeni kanal|＋ Neuer Kanal|＋ Nuevo canal|＋ Nouvelle chaîne|＋ Novo canal|＋ Nuovo canale|＋ Новый канал|＋ 新しいチャンネル|＋ 新频道
delete|Delete|Sil|Löschen|Eliminar|Supprimer|Excluir|Elimina|Удалить|削除|删除
connect_youtube|▶ Connect YouTube|▶ YouTube'a bağlan|▶ YouTube verbinden|▶ Conectar YouTube|▶ Connecter YouTube|▶ Conectar YouTube|▶ Collega YouTube|▶ Подключить YouTube|▶ YouTubeに接続|▶ 连接 YouTube
disconnect|Disconnect|Bağlantıyı kes|Trennen|Desconectar|Déconnecter|Desconectar|Scollega|Отключить|接続解除|断开连接
sec_content|Content|İçerik|Inhalt|Contenido|Contenu|Conteúdo|Contenuti|Контент|コンテンツ|内容
f_channel_name|Channel name|Kanal adı|Kanalname|Nombre del canal|Nom de la chaîne|Nome do canal|Nome del canale|Название канала|チャンネル名|频道名称
f_niche|Topic / niche|Konu / niş|Thema / Nische|Tema / nicho|Thème / niche|Tema / nicho|Tema / nicchia|Тема / ниша|テーマ / ジャンル|主题 / 领域
h_niche|The bot only makes videos on this topic, e.g. "technology and gadgets".|Bot sadece bu konuda video üretir, ör. "teknoloji ve gadget".|Der Bot macht nur Videos zu diesem Thema, z. B. "Technik und Gadgets".|El bot solo crea vídeos de este tema, p. ej. "tecnología y gadgets".|Le bot ne fait des vidéos que sur ce thème, ex. "technologie et gadgets".|O bot só faz vídeos sobre este tema, ex.: "tecnologia e gadgets".|Il bot crea video solo su questo tema, es. "tecnologia e gadget".|Бот делает видео только на эту тему, напр. «технологии и гаджеты».|ボットはこのテーマの動画だけを作ります。例:「テクノロジーとガジェット」|机器人只制作该主题的视频，例如“科技与数码”。
f_audience|Target audience|Hedef kitle|Zielgruppe|Público objetivo|Public cible|Público-alvo|Pubblico|Целевая аудитория|ターゲット層|目标受众
f_content_lang|Video language|Video dili|Videosprache|Idioma del vídeo|Langue des vidéos|Idioma do vídeo|Lingua dei video|Язык видео|動画の言語|视频语言
h_content_lang|Script, voice, subtitles, title and tags use this language.|Metin, ses, altyazı, başlık ve etiketler bu dilde olur.|Skript, Stimme, Untertitel, Titel und Tags sind in dieser Sprache.|Guion, voz, subtítulos, título y etiquetas usan este idioma.|Script, voix, sous-titres, titre et tags utilisent cette langue.|Roteiro, voz, legendas, título e tags usam este idioma.|Copione, voce, sottotitoli, titolo e tag usano questa lingua.|Сценарий, голос, субтитры, название и теги будут на этом языке.|台本・音声・字幕・タイトル・タグがこの言語になります。|脚本、配音、字幕、标题和标签都使用此语言。
f_region|Trend region|Trend bölgesi|Trend-Region|Región de tendencias|Région des tendances|Região de tendências|Regione delle tendenze|Регион трендов|トレンド地域|趋势地区
f_trend_queries|Trend search words|Trend arama kelimeleri|Trend-Suchbegriffe|Palabras de búsqueda|Mots-clés de recherche|Palavras de busca|Parole di ricerca|Слова для поиска трендов|トレンド検索ワード|趋势搜索词
h_comma|Separate with commas.|Virgülle ayır.|Mit Kommas trennen.|Separa con comas.|Séparez par des virgules.|Separe com vírgulas.|Separa con virgole.|Через запятую.|カンマで区切ります。|用逗号分隔。
sec_video|Video|Video|Video|Vídeo|Vidéo|Vídeo|Video|Видео|動画|视频
f_voice|Voice|Ses|Stimme|Voz|Voix|Voz|Voce|Голос|音声|配音
f_voice_rate|Voice speed|Ses hızı|Sprechtempo|Velocidad de voz|Vitesse de la voix|Velocidade da voz|Velocità voce|Скорость голоса|話す速さ|语速
len_short|Short (20-30 s)|Kısa (20-30 sn)|Kurz (20-30 s)|Corto (20-30 s)|Court (20-30 s)|Curto (20-30 s)|Breve (20-30 s)|Короткое (20-30 с)|短い (20-30秒)|短 (20-30秒)
len_medium|Medium (35-50 s)|Orta (35-50 sn)|Mittel (35-50 s)|Medio (35-50 s)|Moyen (35-50 s)|Médio (35-50 s)|Medio (35-50 s)|Среднее (35-50 с)|普通 (35-50秒)|中 (35-50秒)
len_long|Long (55-75 s)|Uzun (55-75 sn)|Lang (55-75 s)|Largo (55-75 s)|Long (55-75 s)|Longo (55-75 s)|Lungo (55-75 s)|Длинное (55-75 с)|長い (55-75秒)|长 (55-75秒)
f_length|Video length|Video süresi|Videolänge|Duración|Durée|Duração|Durata|Длина видео|動画の長さ|视频时长
pos_top|Top|Üst|Oben|Arriba|Haut|Topo|Alto|Сверху|上|顶部
pos_center|Center|Orta|Mitte|Centro|Centre|Centro|Centro|По центру|中央|居中
pos_bottom|Bottom|Alt|Unten|Abajo|Bas|Base|Basso|Снизу|下|底部
f_subtitle_pos|Subtitle position|Altyazı konumu|Untertitel-Position|Posición de subtítulos|Position des sous-titres|Posição da legenda|Posizione sottotitoli|Положение субтитров|字幕の位置|字幕位置
f_font_size|Subtitle size|Altyazı boyutu|Untertitelgröße|Tamaño de subtítulos|Taille des sous-titres|Tamanho da legenda|Dimensione sottotitoli|Размер субтитров|字幕サイズ|字幕大小
f_music_volume|Music volume|Müzik sesi|Musiklautstärke|Volumen de música|Volume de la musique|Volume da música|Volume musica|Громкость музыки|BGM音量|音乐音量
f_clip_duration|Clip length (s)|Klip süresi (sn)|Cliplänge (s)|Duración de clip (s)|Durée des plans (s)|Duração do clipe (s)|Durata clip (s)|Длина клипа (с)|クリップ長 (秒)|片段时长 (秒)
h_clip|How often the background footage changes.|Arka plan görüntüsünün ne sıklıkla değiştiği.|Wie oft das Hintergrundmaterial wechselt.|Cada cuánto cambia el vídeo de fondo.|Fréquence de changement des images de fond.|Com que frequência o vídeo de fundo muda.|Ogni quanto cambia il video di sfondo.|Как часто меняется фоновое видео.|背景映像が切り替わる間隔。|背景素材切换的频率。
f_delete_after|Delete the video file after upload|Yükledikten sonra video dosyasını sil|Videodatei nach Upload löschen|Borrar el archivo tras subirlo|Supprimer le fichier après publication|Excluir o arquivo após o envio|Elimina il file dopo il caricamento|Удалять файл после загрузки|アップロード後に動画ファイルを削除|上传后删除视频文件
sec_publish|Publishing|Yayınlama|Veröffentlichung|Publicación|Publication|Publicação|Pubblicazione|Публикация|公開|发布
f_upload_times|Upload times|Yükleme saatleri|Upload-Zeiten|Horas de subida|Heures de publication|Horários de envio|Orari di caricamento|Время загрузки|アップロード時刻|上传时间
h_times|e.g. 09:00, 15:00, 21:00 (3 a day)|ör. 09:00, 15:00, 21:00 (günde 3)|z. B. 09:00, 15:00, 21:00 (3 pro Tag)|p. ej. 09:00, 15:00, 21:00 (3 al día)|ex. 09:00, 15:00, 21:00 (3 par jour)|ex.: 09:00, 15:00, 21:00 (3 por dia)|es. 09:00, 15:00, 21:00 (3 al giorno)|напр. 09:00, 15:00, 21:00 (3 в день)|例: 09:00, 15:00, 21:00 (1日3本)|例如 09:00, 15:00, 21:00 (每天3个)
f_report_time|Daily report time|Günlük rapor saati|Uhrzeit Tagesbericht|Hora del informe diario|Heure du rapport quotidien|Horário do relatório diário|Orario report giornaliero|Время ежедневного отчёта|日次レポートの時刻|每日报告时间
pv_public|Public|Herkese açık|Öffentlich|Público|Public|Público|Pubblico|Открытый|公開|公开
pv_unlisted|Unlisted|Liste dışı|Nicht gelistet|Oculto|Non répertorié|Não listado|Non in elenco|По ссылке|限定公開|不公开
pv_private|Private|Özel|Privat|Privado|Privé|Privado|Privato|Закрытый|非公開|私享
f_privacy|Visibility|Görünürlük|Sichtbarkeit|Visibilidad|Visibilité|Visibilidade|Visibilità|Доступ|公開設定|可见性
h_privacy|Test with Private first, then switch to Public.|Önce Özel ile dene, sonra Herkese açık yap.|Erst mit Privat testen, dann auf Öffentlich stellen.|Prueba primero en Privado y luego pasa a Público.|Testez d'abord en Privé, puis passez en Public.|Teste primeiro como Privado, depois mude para Público.|Prova prima con Privato, poi passa a Pubblico.|Сначала проверьте с «Закрытый», потом включите «Открытый».|まず非公開でテストし、その後公開にしてください。|先用私享测试，再改为公开。
cat_education|Education|Eğitim|Bildung|Educación|Éducation|Educação|Istruzione|Образование|教育|教育
cat_entertainment|Entertainment|Eğlence|Unterhaltung|Entretenimiento|Divertissement|Entretenimento|Intrattenimento|Развлечения|エンターテイメント|娱乐
cat_science|Science & Technology|Bilim ve Teknoloji|Wissenschaft & Technik|Ciencia y tecnología|Science et technologie|Ciência e tecnologia|Scienza e tecnologia|Наука и техника|科学と技術|科学技术
cat_people|People & Blogs|Kişiler ve Bloglar|Menschen & Blogs|Gente y blogs|People et blogs|Pessoas e blogs|Persone e blog|Люди и блоги|ブログ|人物和博客
cat_howto|Howto & Style|Nasıl Yapılır ve Stil|Praktische Tipps & Styling|Consejos y estilo|Vie pratique et style|Guias e estilo|Fai da te e stile|Хобби и стиль|ハウツーとスタイル|DIY 和生活
cat_sports|Sports|Spor|Sport|Deportes|Sport|Esportes|Sport|Спорт|スポーツ|体育
cat_gaming|Gaming|Oyun|Gaming|Videojuegos|Jeux vidéo|Jogos|Videogiochi|Игры|ゲーム|游戏
cat_music|Music|Müzik|Musik|Música|Musique|Música|Musica|Музыка|音楽|音乐
f_category|YouTube category|YouTube kategorisi|YouTube-Kategorie|Categoría de YouTube|Catégorie YouTube|Categoria do YouTube|Categoria YouTube|Категория YouTube|YouTubeカテゴリ|YouTube 类别
f_kids|Made for kids|Çocuklara yönelik|Speziell für Kinder|Creado para niños|Conçu pour les enfants|Feito para crianças|Destinato ai bambini|Для детей|子ども向け|面向儿童
f_synthetic|Mark as AI-generated|Yapay zekâ ile üretildi olarak işaretle|Als KI-generiert kennzeichnen|Marcar como generado con IA|Marquer comme généré par IA|Marcar como gerado por IA|Segna come generato con IA|Отметить как созданное ИИ|AI生成としてマーク|标记为 AI 生成
h_synthetic|YouTube asks for this label on realistic AI content.|YouTube gerçekçi yapay zekâ içeriği için bu etiketi ister.|YouTube verlangt diese Kennzeichnung bei realistischen KI-Inhalten.|YouTube pide esta etiqueta para contenido realista hecho con IA.|YouTube demande ce label pour les contenus IA réalistes.|O YouTube pede este rótulo para conteúdo realista feito com IA.|YouTube richiede questa etichetta per contenuti IA realistici.|YouTube требует эту отметку для реалистичного ИИ-контента.|リアルなAIコンテンツにはYouTubeがこの表示を求めています。|YouTube 要求对逼真的 AI 内容添加此标签。
save_channel|💾 Save channel|💾 Kanalı kaydet|💾 Kanal speichern|💾 Guardar canal|💾 Enregistrer la chaîne|💾 Salvar canal|💾 Salva canale|💾 Сохранить канал|💾 チャンネルを保存|💾 保存频道
err_time|Times must look like 09:00 and be separated by commas.|Saatler 09:00 gibi olmalı ve virgülle ayrılmalı.|Zeiten müssen wie 09:00 aussehen und durch Kommas getrennt sein.|Las horas deben tener el formato 09:00 y separarse con comas.|Les heures doivent ressembler à 09:00 et être séparées par des virgules.|Os horários devem ser como 09:00 e separados por vírgulas.|Gli orari devono essere come 09:00 e separati da virgole.|Время должно быть как 09:00 и разделяться запятыми.|時刻は 09:00 の形式でカンマ区切りにしてください。|时间格式应为 09:00，并用逗号分隔。
saved|Saved|Kaydedildi|Gespeichert|Guardado|Enregistré|Salvo|Salvato|Сохранено|保存しました|已保存
channel_saved|Channel settings saved.|Kanal ayarları kaydedildi.|Kanaleinstellungen gespeichert.|Ajustes del canal guardados.|Paramètres de la chaîne enregistrés.|Configurações do canal salvas.|Impostazioni del canale salvate.|Настройки канала сохранены.|チャンネル設定を保存しました。|频道设置已保存。
new_channel_name|Name of the new channel:|Yeni kanalın adı:|Name des neuen Kanals:|Nombre del nuevo canal:|Nom de la nouvelle chaîne :|Nome do novo canal:|Nome del nuovo canale:|Название нового канала:|新しいチャンネルの名前:|新频道名称：
cannot_delete_last|You need at least one channel.|En az bir kanal olmalı.|Mindestens ein Kanal ist nötig.|Necesitas al menos un canal.|Il faut au moins une chaîne.|É preciso ter pelo menos um canal.|Serve almeno un canale.|Нужен хотя бы один канал.|チャンネルは最低1つ必要です。|至少需要一个频道。
confirm_delete_channel|Delete "{name}"? Its data is moved to a backup folder, not erased.|"{name}" silinsin mi? Verileri silinmez, yedek klasörüne taşınır.|"{name}" löschen? Die Daten werden in einen Sicherungsordner verschoben, nicht gelöscht.|¿Eliminar "{name}"? Sus datos se mueven a una carpeta de copia, no se borran.|Supprimer « {name} » ? Ses données sont déplacées dans un dossier de sauvegarde.|Excluir "{name}"? Os dados vão para uma pasta de backup, não são apagados.|Eliminare "{name}"? I dati vengono spostati in una cartella di backup, non cancellati.|Удалить «{name}»? Данные не стираются, а переносятся в резервную папку.|「{name}」を削除しますか？データは消えずにバックアップフォルダへ移動します。|删除“{name}”？数据不会被清除，而是移到备份文件夹。
need_client_secret|First pick your Google client_secret.json in Settings.|Önce Ayarlar'dan Google client_secret.json dosyanı seç.|Wähle zuerst deine Google client_secret.json in den Einstellungen.|Primero elige tu client_secret.json de Google en Ajustes.|Choisissez d'abord votre client_secret.json Google dans les Paramètres.|Primeiro escolha seu client_secret.json do Google nas Configurações.|Prima scegli il tuo client_secret.json di Google nelle Impostazioni.|Сначала выберите Google client_secret.json в Настройках.|まず設定でGoogleの client_secret.json を選んでください。|请先在设置中选择 Google 的 client_secret.json。
connected|Connected|Bağlı|Verbunden|Conectado|Connecté|Conectado|Collegato|Подключено|接続済み|已连接
confirm_disconnect|Disconnect YouTube from this channel?|Bu kanalın YouTube bağlantısı kesilsin mi?|YouTube von diesem Kanal trennen?|¿Desconectar YouTube de este canal?|Déconnecter YouTube de cette chaîne ?|Desconectar o YouTube deste canal?|Scollegare YouTube da questo canale?|Отключить YouTube от этого канала?|このチャンネルのYouTube接続を解除しますか？|断开此频道的 YouTube 连接？
sec_interface|Interface|Arayüz|Oberfläche|Interfaz|Interface|Interface|Interfaccia|Интерфейс|画面|界面
f_ui_lang|App language|Uygulama dili|App-Sprache|Idioma de la app|Langue de l'app|Idioma do app|Lingua dell'app|Язык приложения|アプリの言語|应用语言
ap_dark|Dark|Koyu|Dunkel|Oscuro|Sombre|Escuro|Scuro|Тёмная|ダーク|深色
ap_light|Light|Açık|Hell|Claro|Clair|Claro|Chiaro|Светлая|ライト|浅色
ap_system|System|Sistem|System|Sistema|Système|Sistema|Sistema|Системная|システム|跟随系统
f_appearance|Theme|Tema|Design|Tema|Thème|Tema|Tema|Тема|テーマ|主题
color_red|Red|Kırmızı|Rot|Rojo|Rouge|Vermelho|Rosso|Красный|赤|红色
color_blue|Blue|Mavi|Blau|Azul|Bleu|Azul|Blu|Синий|青|蓝色
color_green|Green|Yeşil|Grün|Verde|Vert|Verde|Verde|Зелёный|緑|绿色
color_purple|Purple|Mor|Lila|Morado|Violet|Roxo|Viola|Фиолетовый|紫|紫色
color_orange|Orange|Turuncu|Orange|Naranja|Orange|Laranja|Arancione|Оранжевый|オレンジ|橙色
color_pink|Pink|Pembe|Pink|Rosa|Rose|Rosa|Rosa|Розовый|ピンク|粉色
color_teal|Teal|Turkuaz|Petrol|Turquesa|Turquoise|Turquesa|Verde acqua|Бирюзовый|ティール|青绿色
f_accent|Accent color|Vurgu rengi|Akzentfarbe|Color de acento|Couleur d'accent|Cor de destaque|Colore principale|Цвет акцента|アクセントカラー|强调色
f_scale|Size|Boyut|Größe|Tamaño|Taille|Tamanho|Dimensione|Масштаб|サイズ|缩放
sec_ai|AI (writes scripts and reports)|Yapay zekâ (metin ve rapor yazar)|KI (schreibt Skripte und Berichte)|IA (escribe guiones e informes)|IA (écrit scripts et rapports)|IA (escreve roteiros e relatórios)|IA (scrive copioni e report)|ИИ (пишет сценарии и отчёты)|AI (台本とレポートを作成)|AI (撰写脚本和报告)
free|free|ücretsiz|kostenlos|gratis|gratuit|grátis|gratis|бесплатно|無料|免费
f_provider|Provider|Sağlayıcı|Anbieter|Proveedor|Fournisseur|Provedor|Fornitore|Провайдер|プロバイダー|服务商
f_api_key|API key|API anahtarı|API-Schlüssel|Clave API|Clé API|Chave de API|Chiave API|API-ключ|APIキー|API 密钥
f_model|Model|Model|Modell|Modelo|Modèle|Modelo|Modello|Модель|モデル|模型
h_model|Leave empty for the recommended model.|Önerilen model için boş bırak.|Leer lassen für das empfohlene Modell.|Déjalo vacío para usar el recomendado.|Laissez vide pour le modèle recommandé.|Deixe vazio para o modelo recomendado.|Lascia vuoto per il modello consigliato.|Оставьте пустым для рекомендуемой модели.|空欄なら推奨モデルを使います。|留空则使用推荐模型。
f_base_url|Server address|Sunucu adresi|Serveradresse|Dirección del servidor|Adresse du serveur|Endereço do servidor|Indirizzo server|Адрес сервера|サーバーアドレス|服务器地址
h_base_url|Only needed for Custom or Ollama.|Sadece Özel veya Ollama için gerekli.|Nur für Benutzerdefiniert oder Ollama nötig.|Solo para Personalizado u Ollama.|Seulement pour Personnalisé ou Ollama.|Só para Personalizado ou Ollama.|Solo per Personalizzato o Ollama.|Нужно только для «Свой» или Ollama.|カスタムまたはOllamaの場合のみ。|仅自定义或 Ollama 需要。
get_key|🔑 Get a key|🔑 Anahtar al|🔑 Schlüssel holen|🔑 Obtener clave|🔑 Obtenir une clé|🔑 Obter chave|🔑 Ottieni chiave|🔑 Получить ключ|🔑 キーを取得|🔑 获取密钥
list_models|List models|Modelleri listele|Modelle anzeigen|Ver modelos|Lister les modèles|Listar modelos|Elenca modelli|Список моделей|モデル一覧|列出模型
sec_stock|Stock video|Stok video|Stockvideos|Vídeo de archivo|Vidéos libres|Vídeos de banco|Video stock|Стоковое видео|ストック動画|素材视频
f_stock_source|Source|Kaynak|Quelle|Fuente|Source|Fonte|Fonte|Источник|提供元|来源
sec_google|Google / YouTube|Google / YouTube|Google / YouTube|Google / YouTube|Google / YouTube|Google / YouTube|Google / YouTube|Google / YouTube|Google / YouTube|Google / YouTube
pick_client_secret|📄 Pick client_secret.json|📄 client_secret.json seç|📄 client_secret.json wählen|📄 Elegir client_secret.json|📄 Choisir client_secret.json|📄 Escolher client_secret.json|📄 Scegli client_secret.json|📄 Выбрать client_secret.json|📄 client_secret.json を選択|📄 选择 client_secret.json
sec_engine|Video engine (MoneyPrinterTurbo)|Video motoru (MoneyPrinterTurbo)|Video-Engine (MoneyPrinterTurbo)|Motor de vídeo (MoneyPrinterTurbo)|Moteur vidéo (MoneyPrinterTurbo)|Motor de vídeo (MoneyPrinterTurbo)|Motore video (MoneyPrinterTurbo)|Видеодвижок (MoneyPrinterTurbo)|動画エンジン (MoneyPrinterTurbo)|视频引擎 (MoneyPrinterTurbo)
f_mpt_url|Engine address|Motor adresi|Engine-Adresse|Dirección del motor|Adresse du moteur|Endereço do motor|Indirizzo motore|Адрес движка|エンジンのアドレス|引擎地址
f_mpt_folder|Engine folder|Motor klasörü|Engine-Ordner|Carpeta del motor|Dossier du moteur|Pasta do motor|Cartella motore|Папка движка|エンジンのフォルダ|引擎文件夹
f_mpt_python|Engine Python|Motor Python'u|Engine-Python|Python del motor|Python du moteur|Python do motor|Python del motore|Python движка|エンジンのPython|引擎 Python
f_mpt_autostart|Start the engine automatically|Motoru otomatik başlat|Engine automatisch starten|Iniciar el motor automáticamente|Démarrer le moteur automatiquement|Iniciar o motor automaticamente|Avvia il motore automaticamente|Запускать движок автоматически|エンジンを自動起動|自动启动引擎
f_mpt_timeout|Max render time (min)|En uzun üretim süresi (dk)|Max. Renderzeit (Min.)|Tiempo máx. de render (min)|Durée max. de rendu (min)|Tempo máx. de renderização (min)|Tempo max di render (min)|Макс. время рендера (мин)|最大レンダリング時間 (分)|最长渲染时间 (分钟)
f_trend_hours|Scan trends every (hours)|Trend tarama sıklığı (saat)|Trends scannen alle (Std.)|Buscar tendencias cada (h)|Analyser les tendances toutes les (h)|Buscar tendências a cada (h)|Analizza tendenze ogni (ore)|Сканировать тренды каждые (ч)|トレンド確認の間隔 (時間)|趋势扫描间隔 (小时)
f_stats_hours|Refresh stats every (hours)|İstatistik yenileme sıklığı (saat)|Statistiken aktualisieren alle (Std.)|Actualizar estadísticas cada (h)|Actualiser les stats toutes les (h)|Atualizar estatísticas a cada (h)|Aggiorna statistiche ogni (ore)|Обновлять статистику каждые (ч)|統計更新の間隔 (時間)|统计刷新间隔 (小时)
sec_updates|Updates|Güncellemeler|Updates|Actualizaciones|Mises à jour|Atualizações|Aggiornamenti|Обновления|アップデート|更新
installed_version|Installed version|Yüklü sürüm|Installierte Version|Versión instalada|Version installée|Versão instalada|Versione installata|Установленная версия|インストール済みバージョン|已安装版本
check_updates|🔄 Check for updates|🔄 Güncellemeleri denetle|🔄 Nach Updates suchen|🔄 Buscar actualizaciones|🔄 Rechercher des mises à jour|🔄 Verificar atualizações|🔄 Cerca aggiornamenti|🔄 Проверить обновления|🔄 アップデートを確認|🔄 检查更新
release_notes|📝 Release notes|📝 Sürüm notları|📝 Versionshinweise|📝 Notas de la versión|📝 Notes de version|📝 Notas da versão|📝 Note di rilascio|📝 Что нового|📝 リリースノート|📝 版本说明
open_data_folder|📁 Open data folder|📁 Veri klasörünü aç|📁 Datenordner öffnen|📁 Abrir carpeta de datos|📁 Ouvrir le dossier des données|📁 Abrir pasta de dados|📁 Apri cartella dati|📁 Открыть папку данных|📁 データフォルダを開く|📁 打开数据文件夹
data_folder_note|Your data is kept in {path} and survives updates.|Verilerin {path} klasöründe durur, güncellemede silinmez.|Deine Daten liegen in {path} und bleiben bei Updates erhalten.|Tus datos están en {path} y se conservan al actualizar.|Vos données sont dans {path} et restent lors des mises à jour.|Seus dados ficam em {path} e são mantidos nas atualizações.|I tuoi dati sono in {path} e restano dopo gli aggiornamenti.|Ваши данные хранятся в {path} и сохраняются при обновлениях.|データは {path} に保存され、アップデートでも消えません。|你的数据保存在 {path}，更新时不会丢失。
f_check_on_start|Check for updates at start|Açılışta güncelleme denetle|Beim Start nach Updates suchen|Buscar actualizaciones al iniciar|Vérifier les mises à jour au démarrage|Verificar atualizações ao iniciar|Controlla aggiornamenti all'avvio|Проверять обновления при запуске|起動時にアップデートを確認|启动时检查更新
f_github_token|GitHub token (optional)|GitHub token (isteğe bağlı)|GitHub-Token (optional)|Token de GitHub (opcional)|Jeton GitHub (facultatif)|Token do GitHub (opcional)|Token GitHub (facoltativo)|Токен GitHub (необязательно)|GitHubトークン (任意)|GitHub 令牌 (可选)
h_github_token|Lets the bug button send reports in one click (no browser). Create a fine-grained token with "Issues: read and write" on the app's repository only. Also needed if the repository is private.|Hata düğmesinin raporu tek tıkla (tarayıcı açmadan) göndermesini sağlar. Sadece uygulamanın deposu için "Issues: read and write" izinli ince ayarlı (fine-grained) bir token oluştur. Depo gizliyse de gerekir.|Damit der Fehler-Button Berichte mit einem Klick sendet (ohne Browser). Erstelle einen Fine-grained-Token mit „Issues: read and write" nur für das Repository der App. Auch nötig, wenn das Repository privat ist.|Permite que el botón de errores envíe informes con un clic (sin navegador). Crea un token fine-grained con "Issues: read and write" solo para el repositorio de la app. También si el repositorio es privado.|Permet au bouton de bug d'envoyer les rapports en un clic (sans navigateur). Créez un jeton fine-grained avec « Issues: read and write » sur le seul dépôt de l'app. Aussi nécessaire si le dépôt est privé.|Faz o botão de erro enviar relatórios com um clique (sem navegador). Crie um token fine-grained com "Issues: read and write" só no repositório do app. Também necessário se o repositório for privado.|Permette al pulsante bug di inviare i report con un clic (senza browser). Crea un token fine-grained con "Issues: read and write" solo sul repository dell'app. Serve anche se il repository è privato.|Позволяет кнопке ошибок отправлять отчёты в один клик (без браузера). Создайте fine-grained токен с правом «Issues: read and write» только для репозитория приложения. Также нужен, если репозиторий закрыт.|バグボタンからワンクリックで送信できるようになります (ブラウザ不要)。アプリのリポジトリのみに「Issues: read and write」権限を付けたfine-grainedトークンを作成してください。非公開リポジトリの場合にも必要です。|让错误按钮一键发送报告（无需浏览器）。请创建仅对本应用仓库具有“Issues: read and write”权限的 fine-grained 令牌。仓库为私有时也需要。
save|💾 Save|💾 Kaydet|💾 Speichern|💾 Guardar|💾 Enregistrer|💾 Salvar|💾 Salva|💾 Сохранить|💾 保存|💾 保存
test_connections|🔌 Test connections|🔌 Bağlantıları test et|🔌 Verbindungen testen|🔌 Probar conexiones|🔌 Tester les connexions|🔌 Testar conexões|🔌 Prova connessioni|🔌 Проверить подключения|🔌 接続をテスト|🔌 测试连接
select|Select|Seç|Auswählen|Elegir|Choisir|Escolher|Scegli|Выбрать|選択|选择
restart_needed|Restart the app now so the new look applies?|Yeni görünüm için uygulama şimdi yeniden başlatılsın mı?|App jetzt neu starten, damit das neue Aussehen gilt?|¿Reiniciar la app ahora para aplicar el nuevo aspecto?|Redémarrer l'app pour appliquer le nouvel aspect ?|Reiniciar o app agora para aplicar o novo visual?|Riavviare l'app ora per applicare il nuovo aspetto?|Перезапустить приложение, чтобы применить новый вид?|新しい見た目を反映するため今すぐ再起動しますか？|立即重启应用以应用新外观？
settings_saved|Settings saved.|Ayarlar kaydedildi.|Einstellungen gespeichert.|Ajustes guardados.|Paramètres enregistrés.|Configurações salvas.|Impostazioni salvate.|Настройки сохранены.|設定を保存しました。|设置已保存。
ai_works|AI works|Yapay zekâ çalışıyor|KI funktioniert|La IA funciona|L'IA fonctionne|A IA funciona|L'IA funziona|ИИ работает|AIは正常です|AI 正常
stock_key_ok|Stock video key is set|Stok video anahtarı girildi|Stockvideo-Schlüssel ist gesetzt|Clave de vídeo de archivo configurada|Clé vidéo configurée|Chave de vídeo configurada|Chiave video stock impostata|Ключ стокового видео задан|ストック動画のキーは設定済み|素材视频密钥已设置
stock_key_missing|Stock video key is missing|Stok video anahtarı eksik|Stockvideo-Schlüssel fehlt|Falta la clave de vídeo de archivo|Clé vidéo manquante|Chave de vídeo ausente|Chiave video stock mancante|Нет ключа стокового видео|ストック動画のキーがありません|缺少素材视频密钥
engine_ok|Video engine is running|Video motoru çalışıyor|Video-Engine läuft|El motor de vídeo funciona|Le moteur vidéo fonctionne|O motor de vídeo está rodando|Il motore video è attivo|Видеодвижок работает|動画エンジンは動作中|视频引擎运行中
engine_down|Video engine is not running (it starts when needed)|Video motoru kapalı (gerektiğinde açılır)|Video-Engine läuft nicht (startet bei Bedarf)|El motor de vídeo está apagado (se inicia cuando hace falta)|Le moteur vidéo est arrêté (il démarre au besoin)|O motor de vídeo está parado (inicia quando preciso)|Il motore video è spento (si avvia quando serve)|Видеодвижок не запущен (запустится при необходимости)|動画エンジンは停止中 (必要時に起動)|视频引擎未运行 (需要时自动启动)
bad_client_secret|This is not a Desktop-app client_secret.json from Google Cloud.|Bu dosya Google Cloud'dan alınmış bir Masaüstü uygulaması client_secret.json dosyası değil.|Das ist keine client_secret.json für Desktop-Apps aus Google Cloud.|No es un client_secret.json de app de escritorio de Google Cloud.|Ce n'est pas un client_secret.json d'application de bureau Google Cloud.|Este não é um client_secret.json de app para computador do Google Cloud.|Non è un client_secret.json per app desktop di Google Cloud.|Это не client_secret.json для настольного приложения из Google Cloud.|Google Cloudのデスクトップアプリ用 client_secret.json ではありません。|这不是 Google Cloud 桌面应用的 client_secret.json。
client_secret_saved|client_secret.json saved. Now connect YouTube on the Channels tab.|client_secret.json kaydedildi. Şimdi Kanallar sekmesinden YouTube'a bağlan.|client_secret.json gespeichert. Verbinde jetzt YouTube im Tab Kanäle.|client_secret.json guardado. Ahora conecta YouTube en la pestaña Canales.|client_secret.json enregistré. Connectez YouTube dans l'onglet Chaînes.|client_secret.json salvo. Agora conecte o YouTube na aba Canais.|client_secret.json salvato. Ora collega YouTube nella scheda Canali.|client_secret.json сохранён. Теперь подключите YouTube на вкладке «Каналы».|client_secret.json を保存しました。チャンネルタブでYouTubeに接続してください。|client_secret.json 已保存。请在“频道”标签页连接 YouTube。
queued|Queued|Sırada|In Warteschlange|En cola|En file d'attente|Na fila|In coda|В очереди|待機中|已排队
already_queued|This job is already waiting in the queue.|Bu iş zaten sırada bekliyor.|Diese Aufgabe wartet bereits.|Esta tarea ya está en cola.|Cette tâche est déjà en attente.|Esta tarefa já está na fila.|Questa attività è già in coda.|Эта задача уже в очереди.|この作業はすでに待機中です。|该任务已在队列中。
bug_hint|Describe what went wrong. With a GitHub token in Settings the report is sent in one click; without one a GitHub page opens and you press "Create". Keys and passwords are removed from the log automatically.|Ne olduğunu yaz. Ayarlarda GitHub token varsa rapor tek tıkla gönderilir; yoksa GitHub sayfası açılır ve "Create"e basarsın. Anahtar ve şifreler kayıttan otomatik silinir.|Beschreibe, was schiefging. Mit GitHub-Token in den Einstellungen wird der Bericht mit einem Klick gesendet; sonst öffnet sich eine GitHub-Seite und du klickst „Create". Schlüssel und Passwörter werden automatisch entfernt.|Describe qué falló. Con un token de GitHub en Ajustes el informe se envía con un clic; si no, se abre GitHub y pulsas "Create". Las claves se quitan del registro automáticamente.|Décrivez le problème. Avec un jeton GitHub dans les Réglages, le rapport part en un clic ; sinon une page GitHub s'ouvre et vous cliquez sur « Create ». Les clés sont retirées automatiquement.|Descreva o que deu errado. Com um token do GitHub nas Configurações o relatório é enviado com um clique; sem ele abre-se o GitHub e você clica em "Create". Chaves e senhas são removidas automaticamente.|Descrivi cosa è andato storto. Con un token GitHub nelle Impostazioni il report parte con un clic; altrimenti si apre GitHub e premi "Create". Chiavi e password vengono rimosse dal log.|Опишите, что пошло не так. С токеном GitHub в настройках отчёт отправляется в один клик; без него откроется GitHub, где нужно нажать «Create». Ключи и пароли удаляются автоматически.|何が起きたか書いてください。設定にGitHubトークンがあればワンクリックで送信、なければGitHubページが開くので「Create」を押します。キーやパスワードは自動で消されます。|描述出现的问题。设置中有 GitHub 令牌时一键发送；没有时会打开 GitHub 页面，点击“Create”即可。密钥和密码会自动移除。
bug_auto|{n} errors were collected automatically and will be attached:|{n} hata otomatik toplandı, rapora eklenecek:|{n} Fehler wurden automatisch gesammelt und werden angehängt:|Se recogieron {n} errores automáticamente y se adjuntarán:|{n} erreurs ont été collectées automatiquement et seront jointes :|{n} erros foram coletados automaticamente e serão anexados:|{n} errori raccolti automaticamente verranno allegati:|Автоматически собрано ошибок: {n}, они будут приложены:|自動で{n}件のエラーを収集しました。添付されます:|已自动收集 {n} 个错误，将一并附上：
bug_include_logs|Attach the last log lines|Son kayıt satırlarını ekle|Letzte Protokollzeilen anhängen|Adjuntar las últimas líneas del registro|Joindre les dernières lignes du journal|Anexar as últimas linhas do registro|Allega le ultime righe del log|Приложить последние строки журнала|最新のログを添付|附上最近的日志
bug_send|🐞 Send report|🐞 Raporu gönder|🐞 Bericht senden|🐞 Enviar informe|🐞 Envoyer le rapport|🐞 Enviar relato|🐞 Invia report|🐞 Отправить отчёт|🐞 レポートを送信|🐞 发送报告
copy|📋 Copy|📋 Kopyala|📋 Kopieren|📋 Copiar|📋 Copier|📋 Copiar|📋 Copia|📋 Копировать|📋 コピー|📋 复制
copied|Copied to clipboard.|Panoya kopyalandı.|In die Zwischenablage kopiert.|Copiado al portapapeles.|Copié dans le presse-papiers.|Copiado para a área de transferência.|Copiato negli appunti.|Скопировано в буфер обмена.|クリップボードにコピーしました。|已复制到剪贴板。
up_to_date|You have the latest version.|En güncel sürümü kullanıyorsun.|Du hast die neueste Version.|Tienes la última versión.|Vous avez la dernière version.|Você já tem a versão mais recente.|Hai l'ultima versione.|У вас последняя версия.|最新バージョンです。|已是最新版本。
busy_wait|A job is running. Try again when it finishes.|Şu an bir iş çalışıyor. Bitince tekrar dene.|Gerade läuft eine Aufgabe. Versuche es danach erneut.|Hay una tarea en curso. Inténtalo cuando termine.|Une tâche est en cours. Réessayez après.|Uma tarefa está em andamento. Tente quando terminar.|È in corso un'attività. Riprova quando finisce.|Сейчас выполняется задача. Попробуйте после её завершения.|作業中です。終わってからもう一度お試しください。|有任务正在运行，请稍后再试。
whats_new|What's new|Yenilikler|Neuigkeiten|Novedades|Nouveautés|Novidades|Novità|Что нового|新機能|新功能
new_version|New version|Yeni sürüm|Neue Version|Nueva versión|Nouvelle version|Nova versão|Nuova versione|Новая версия|新しいバージョン|新版本
update_confirm|Update now? Your data, keys and channels are kept. The app restarts by itself.|Şimdi güncellensin mi? Verilerin, anahtarların ve kanalların korunur. Uygulama kendini yeniden başlatır.|Jetzt aktualisieren? Daten, Schlüssel und Kanäle bleiben erhalten. Die App startet neu.|¿Actualizar ahora? Se conservan tus datos, claves y canales. La app se reinicia sola.|Mettre à jour maintenant ? Vos données, clés et chaînes sont conservées. L'app redémarre seule.|Atualizar agora? Seus dados, chaves e canais são mantidos. O app reinicia sozinho.|Aggiornare ora? Dati, chiavi e canali restano. L'app si riavvia da sola.|Обновить сейчас? Данные, ключи и каналы сохранятся. Приложение перезапустится само.|今すぐ更新しますか？データ・キー・チャンネルはそのまま残り、アプリは自動で再起動します。|立即更新？你的数据、密钥和频道都会保留，应用会自动重启。
downloading_update|Downloading the update…|Güncelleme indiriliyor…|Update wird heruntergeladen…|Descargando la actualización…|Téléchargement de la mise à jour…|Baixando a atualização…|Download dell'aggiornamento…|Загрузка обновления…|アップデートをダウンロード中…|正在下载更新…
updated_to|Updated to|Güncellendi:|Aktualisiert auf|Actualizado a|Mis à jour vers|Atualizado para|Aggiornato a|Обновлено до|更新しました:|已更新至
hint_ai|Settings → AI: paste a free Gemini key (aistudio.google.com/apikey).|Ayarlar → Yapay zekâ: ücretsiz Gemini anahtarını yapıştır (aistudio.google.com/apikey).|Einstellungen → KI: kostenlosen Gemini-Schlüssel einfügen (aistudio.google.com/apikey).|Ajustes → IA: pega una clave gratis de Gemini (aistudio.google.com/apikey).|Paramètres → IA : collez une clé Gemini gratuite (aistudio.google.com/apikey).|Configurações → IA: cole uma chave grátis do Gemini (aistudio.google.com/apikey).|Impostazioni → IA: incolla una chiave Gemini gratuita (aistudio.google.com/apikey).|Настройки → ИИ: вставьте бесплатный ключ Gemini (aistudio.google.com/apikey).|設定 → AI: 無料のGeminiキーを貼り付け (aistudio.google.com/apikey)|设置 → AI：粘贴免费的 Gemini 密钥 (aistudio.google.com/apikey)
hint_stock|Settings → Stock video: paste a free Pixabay key.|Ayarlar → Stok video: ücretsiz Pixabay anahtarını yapıştır.|Einstellungen → Stockvideos: kostenlosen Pixabay-Schlüssel einfügen.|Ajustes → Vídeo de archivo: pega una clave gratis de Pixabay.|Paramètres → Vidéos libres : collez une clé Pixabay gratuite.|Configurações → Vídeos de banco: cole uma chave grátis do Pixabay.|Impostazioni → Video stock: incolla una chiave Pixabay gratuita.|Настройки → Стоковое видео: вставьте бесплатный ключ Pixabay.|設定 → ストック動画: 無料のPixabayキーを貼り付け|设置 → 素材视频：粘贴免费的 Pixabay 密钥
hint_client_secret|Settings → Google: pick your client_secret.json.|Ayarlar → Google: client_secret.json dosyanı seç.|Einstellungen → Google: client_secret.json wählen.|Ajustes → Google: elige tu client_secret.json.|Paramètres → Google : choisissez votre client_secret.json.|Configurações → Google: escolha seu client_secret.json.|Impostazioni → Google: scegli il tuo client_secret.json.|Настройки → Google: выберите client_secret.json.|設定 → Google: client_secret.json を選択|设置 → Google：选择你的 client_secret.json
hint_connect|Channels → press "Connect YouTube".|Kanallar → "YouTube'a bağlan"a bas.|Kanäle → "YouTube verbinden" klicken.|Canales → pulsa "Conectar YouTube".|Chaînes → cliquez sur « Connecter YouTube ».|Canais → clique em "Conectar YouTube".|Canali → premi "Collega YouTube".|Каналы → нажмите «Подключить YouTube».|チャンネル → 「YouTubeに接続」を押す|频道 → 点击“连接 YouTube”
welcome|Welcome!|Hoş geldin!|Willkommen!|¡Bienvenido!|Bienvenue !|Bem-vindo!|Benvenuto!|Добро пожаловать!|ようこそ！|欢迎！
welcome_text|A few steps are left before the first video:|İlk videodan önce birkaç adım kaldı:|Vor dem ersten Video fehlen noch ein paar Schritte:|Faltan unos pasos antes del primer vídeo:|Il reste quelques étapes avant la première vidéo :|Faltam alguns passos antes do primeiro vídeo:|Mancano pochi passi al primo video:|До первого видео осталось несколько шагов:|最初の動画まであと少しです:|发布第一个视频前还差几步：
quit|Quit|Çıkış|Beenden|Salir|Quitter|Sair|Esci|Выход|終了|退出
quit_busy|A job is still running. Quit anyway?|Hâlâ çalışan bir iş var. Yine de çıkılsın mı?|Eine Aufgabe läuft noch. Trotzdem beenden?|Aún hay una tarea en curso. ¿Salir igualmente?|Une tâche est en cours. Quitter quand même ?|Ainda há uma tarefa em andamento. Sair mesmo assim?|C'è ancora un'attività in corso. Uscire comunque?|Задача ещё выполняется. Всё равно выйти?|作業中です。それでも終了しますか？|仍有任务在运行，确定退出？
in_queue|waiting|sırada|wartend|en espera|en attente|na fila|in attesa|в очереди|待機|排队
not_connected|Not connected|Bağlı değil|Nicht verbunden|No conectado|Non connecté|Não conectado|Non collegato|Не подключено|未接続|未连接
off|Off|Kapalı|Aus|Apagado|Désactivé|Desligado|Spento|Выкл.|オフ|关闭
tomorrow|tomorrow|yarın|morgen|mañana|demain|amanhã|domani|завтра|明日|明天
no_chart_data|No views yet. The chart fills in after the first uploads.|Henüz izlenme yok. İlk yüklemelerden sonra grafik dolacak.|Noch keine Aufrufe. Das Diagramm füllt sich nach den ersten Uploads.|Aún no hay vistas. El gráfico se llenará tras las primeras subidas.|Pas encore de vues. Le graphique se remplira après les premières vidéos.|Ainda sem visualizações. O gráfico enche após os primeiros envios.|Ancora nessuna visualizzazione. Il grafico si riempie dopo i primi caricamenti.|Пока нет просмотров. График заполнится после первых загрузок.|まだ視聴データがありません。最初のアップロード後に表示されます。|暂无观看数据，首次上传后图表会显示。
status_planned|Planned|Planlandı|Geplant|Planificado|Planifié|Planejado|Pianificato|Запланировано|予定|已计划
status_generating|Rendering|Üretiliyor|Wird erstellt|Generando|En création|Gerando|In creazione|Создаётся|作成中|生成中
status_ready|Ready|Hazır|Bereit|Listo|Prêt|Pronto|Pronto|Готово|準備完了|就绪
status_uploaded|Uploaded|Yüklendi|Hochgeladen|Subido|Publié|Enviado|Caricato|Загружено|アップロード済み|已上传
status_failed|Failed|Başarısız|Fehlgeschlagen|Falló|Échec|Falhou|Fallito|Ошибка|失敗|失败
no_trends_yet|No trend data yet. Press "Scan trends".|Henüz trend verisi yok. "Trendleri tara"ya bas.|Noch keine Trenddaten. Klicke "Trends scannen".|Aún no hay tendencias. Pulsa "Buscar tendencias".|Pas encore de tendances. Cliquez sur « Analyser les tendances ».|Ainda sem tendências. Clique em "Buscar tendências".|Ancora nessuna tendenza. Premi "Analizza tendenze".|Пока нет данных о трендах. Нажмите «Сканировать тренды».|トレンドデータはまだありません。「トレンドを調べる」を押してください。|暂无趋势数据，请点击“扫描趋势”。
kind_daily|Daily report|Günlük rapor|Tagesbericht|Informe diario|Rapport quotidien|Relatório diário|Report giornaliero|Ежедневный отчёт|日次レポート|每日报告
kind_trend|Trend analysis|Trend analizi|Trendanalyse|Análisis de tendencias|Analyse des tendances|Análise de tendências|Analisi tendenze|Анализ трендов|トレンド分析|趋势分析
no_report_yet|No report yet. The first one is written in the evening, or press "Write report".|Henüz rapor yok. İlki akşam yazılır ya da "Rapor yaz"a bas.|Noch kein Bericht. Der erste kommt am Abend, oder klicke "Bericht erstellen".|Aún no hay informes. El primero se crea por la tarde, o pulsa "Crear informe".|Pas encore de rapport. Le premier arrive le soir, ou cliquez sur « Rédiger le rapport ».|Ainda sem relatório. O primeiro sai à noite, ou clique em "Gerar relatório".|Ancora nessun report. Il primo arriva la sera, oppure premi "Scrivi report".|Отчётов пока нет. Первый появится вечером, или нажмите «Написать отчёт».|レポートはまだありません。夜に自動作成されるか「レポート作成」を押してください。|暂无报告。第一份会在晚上生成，或点击“生成报告”。
src_comment|Comment|Yorum|Kommentar|Comentario|Commentaire|Comentário|Commento|Комментарий|コメント|评论
src_you|You|Sen|Du|Tú|Vous|Você|Tu|Вы|あなた|你
used|Used|Kullanıldı|Verwendet|Usado|Utilisé|Usado|Usato|Использовано|使用済み|已使用
waiting|Waiting|Bekliyor|Wartet|Pendiente|En attente|Aguardando|In attesa|Ожидает|待機中|等待中
job_produce|making a video|video üretimi|Videoerstellung|creación de vídeo|création de vidéo|criação de vídeo|creazione video|создание видео|動画作成|视频制作
job_trends|trend scan|trend taraması|Trendscan|búsqueda de tendencias|analyse des tendances|busca de tendências|analisi tendenze|сканирование трендов|トレンド調査|趋势扫描
job_stats|stats refresh|istatistik yenileme|Statistik-Update|actualización de estadísticas|actualisation des stats|atualização de estatísticas|aggiornamento statistiche|обновление статистики|統計更新|统计刷新
job_report|report|rapor|Bericht|informe|rapport|relatório|report|отчёт|レポート|报告
st_checking|Checking the video engine…|Video motoru kontrol ediliyor…|Video-Engine wird geprüft…|Comprobando el motor de vídeo…|Vérification du moteur vidéo…|Verificando o motor de vídeo…|Controllo del motore video…|Проверка видеодвижка…|動画エンジンを確認中…|正在检查视频引擎…
err_no_ai|No AI key yet. Add one in Settings → AI.|Henüz yapay zekâ anahtarı yok. Ayarlar → Yapay zekâ kısmından ekle.|Noch kein KI-Schlüssel. Füge einen unter Einstellungen → KI hinzu.|Aún no hay clave de IA. Añádela en Ajustes → IA.|Pas encore de clé IA. Ajoutez-en une dans Paramètres → IA.|Ainda sem chave de IA. Adicione em Configurações → IA.|Nessuna chiave IA. Aggiungila in Impostazioni → IA.|Нет ключа ИИ. Добавьте его в Настройки → ИИ.|AIキーがありません。設定 → AI で追加してください。|还没有 AI 密钥，请在设置 → AI 中添加。
st_long_plan|Planning the long video…|Uzun video planlanıyor…|Langes Video wird geplant…|Planificando el vídeo largo…|Préparation de la vidéo longue…|Planejando o vídeo longo…|Pianificazione del video lungo…|Планирование длинного видео…|長尺動画を企画中…|正在策划长视频…
st_long_render|Rendering chapter|Bölüm hazırlanıyor|Kapitel wird erstellt|Creando capítulo|Création du chapitre|Criando capítulo|Creazione capitolo|Создание главы|チャプターを作成中|正在制作章节
st_long_join|Joining the chapters…|Bölümler birleştiriliyor…|Kapitel werden zusammengefügt…|Uniendo capítulos…|Assemblage des chapitres…|Juntando capítulos…|Unione dei capitoli…|Склейка глав…|チャプターを結合中…|正在合并章节…
st_clips_find|Finding the best moments…|En iyi anlar aranıyor…|Beste Momente werden gesucht…|Buscando los mejores momentos…|Recherche des meilleurs moments…|Procurando os melhores momentos…|Ricerca dei momenti migliori…|Поиск лучших моментов…|ベストシーンを検索中…|正在寻找精彩片段…
st_clips_cut|Cutting clip|Klip kesiliyor|Clip wird geschnitten|Cortando clip|Découpe du clip|Cortando clipe|Taglio clip|Нарезка клипа|クリップを切り出し中|正在剪辑片段
st_clips_done|{n} clips ready for review|{n} klip onaya hazır|{n} Clips zur Prüfung bereit|{n} clips listos para revisar|{n} clips prêts à valider|{n} clipes prontos para revisão|{n} clip pronti da approvare|{n} клипов ждут проверки|{n}本のクリップが確認待ち|{n} 个片段待审核
st_news|Checking the news…|Haberler taranıyor…|Nachrichten werden geprüft…|Revisando noticias…|Vérification des actualités…|Verificando notícias…|Controllo delle notizie…|Проверка новостей…|ニュースを確認中…|正在查看新闻…
st_news_done|{n} verified stories found|{n} doğrulanmış haber bulundu|{n} geprüfte Meldungen gefunden|{n} noticias verificadas|{n} actualités vérifiées|{n} notícias verificadas|{n} notizie verificate|Найдено проверенных новостей: {n}|確認済みニュース {n} 件|找到 {n} 条已核实新闻
st_posts_done|Other platforms checked|Diğer platformlar kontrol edildi|Andere Plattformen geprüft|Otras plataformas revisadas|Autres plateformes vérifiées|Outras plataformas verificadas|Altre piattaforme controllate|Другие платформы проверены|他のプラットフォームを確認済み|已检查其他平台
st_thumbs_done|{n} thumbnails uploaded|{n} kapak görseli yüklendi|{n} Thumbnails hochgeladen|{n} miniaturas subidas|{n} miniatures envoyées|{n} miniaturas enviadas|{n} miniature caricate|Загружено обложек: {n}|サムネイル {n} 件をアップロード|已上传 {n} 个封面
warn_quota_high|YouTube quota is 80% used today; only uploads continue.|YouTube kotasının %80'i bugün kullanıldı; sadece yüklemeler sürüyor.|80 % des YouTube-Kontingents heute verbraucht; nur Uploads laufen weiter.|Se usó el 80 % de la cuota de YouTube hoy; solo siguen las subidas.|80 % du quota YouTube utilisé aujourd'hui ; seuls les envois continuent.|80% da cota do YouTube usada hoje; só os envios continuam.|L'80% della quota YouTube è stato usato oggi; continuano solo i caricamenti.|Квота YouTube на сегодня использована на 80 %; работают только загрузки.|本日のYouTube割り当ての80%を使用。アップロードのみ続行します。|今日已用 80% YouTube 配额，仅继续上传。
warn_quota_full|YouTube quota is used up for today; work continues after midnight (Pacific time).|YouTube kotası bugün doldu; iş gece yarısından (Pasifik saati) sonra devam eder.|YouTube-Kontingent für heute aufgebraucht; weiter nach Mitternacht (Pazifikzeit).|Cuota de YouTube agotada hoy; se sigue tras la medianoche (hora del Pacífico).|Quota YouTube épuisé pour aujourd'hui ; reprise après minuit (heure du Pacifique).|Cota do YouTube esgotada hoje; continua após a meia-noite (horário do Pacífico).|Quota YouTube esaurita oggi; si riprende dopo mezzanotte (ora del Pacifico).|Квота YouTube на сегодня исчерпана; работа продолжится после полуночи (тихоокеанское время).|本日のYouTube割り当てを使い切りました。太平洋時間の深夜0時以降に再開します。|今日 YouTube 配额已用完；太平洋时间午夜后继续。
st_planning|Planning the video…|Video planlanıyor…|Video wird geplant…|Planificando el vídeo…|Préparation de la vidéo…|Planejando o vídeo…|Pianificazione del video…|Планирование видео…|動画を企画中…|正在策划视频…
st_rendering|Rendering|Video üretiliyor|Wird erstellt|Generando|Création|Gerando|Creazione|Создание|作成中|生成中
st_uploading|Uploading to YouTube…|YouTube'a yükleniyor…|Wird auf YouTube hochgeladen…|Subiendo a YouTube…|Publication sur YouTube…|Enviando ao YouTube…|Caricamento su YouTube…|Загрузка на YouTube…|YouTubeにアップロード中…|正在上传到 YouTube…
st_uploaded|Uploaded|Yüklendi|Hochgeladen|Subido|Publié|Enviado|Caricato|Загружено|アップロード完了|已上传
st_trends|Scanning trends…|Trendler taranıyor…|Trends werden gescannt…|Buscando tendencias…|Analyse des tendances…|Buscando tendências…|Analisi delle tendenze…|Сканирование трендов…|トレンドを調査中…|正在扫描趋势…
st_trends_found|{n} trending Shorts found, analysing…|{n} trend Shorts bulundu, analiz ediliyor…|{n} Trend-Shorts gefunden, Analyse läuft…|{n} Shorts en tendencia encontrados, analizando…|{n} Shorts tendance trouvés, analyse…|{n} Shorts em alta encontrados, analisando…|{n} Shorts di tendenza trovati, analisi…|Найдено {n} трендовых Shorts, анализ…|人気Shortsを{n}本発見、分析中…|找到 {n} 个热门 Shorts，正在分析…
st_trends_done|Trend scan finished.|Trend taraması bitti.|Trendscan abgeschlossen.|Búsqueda de tendencias terminada.|Analyse des tendances terminée.|Busca de tendências concluída.|Analisi tendenze completata.|Сканирование трендов завершено.|トレンド調査が完了しました。|趋势扫描完成。
st_stats|Refreshing stats…|İstatistikler yenileniyor…|Statistiken werden aktualisiert…|Actualizando estadísticas…|Actualisation des stats…|Atualizando estatísticas…|Aggiornamento statistiche…|Обновление статистики…|統計を更新中…|正在刷新统计…
st_comments|Reading comments…|Yorumlar okunuyor…|Kommentare werden gelesen…|Leyendo comentarios…|Lecture des commentaires…|Lendo comentários…|Lettura dei commenti…|Чтение комментариев…|コメントを読み込み中…|正在读取评论…
st_stats_done|Stats are up to date.|İstatistikler güncel.|Statistiken sind aktuell.|Estadísticas al día.|Stats à jour.|Estatísticas atualizadas.|Statistiche aggiornate.|Статистика обновлена.|統計は最新です。|统计已是最新。
st_report|Writing the report…|Rapor yazılıyor…|Bericht wird erstellt…|Escribiendo el informe…|Rédaction du rapport…|Escrevendo o relatório…|Scrittura del report…|Пишу отчёт…|レポートを作成中…|正在撰写报告…
st_report_done|Report ready.|Rapor hazır.|Bericht fertig.|Informe listo.|Rapport prêt.|Relatório pronto.|Report pronto.|Отчёт готов.|レポートが完成しました。|报告已完成。
trend_analysis|Trend analysis|Trend analizi|Trendanalyse|Análisis de tendencias|Analyse des tendances|Análise de tendências|Analisi tendenze|Анализ трендов|トレンド分析|趋势分析
rep_hot_themes|Hot themes|Popüler temalar|Heiße Themen|Temas en auge|Thèmes en vogue|Temas em alta|Temi caldi|Горячие темы|人気テーマ|热门主题
rep_title_patterns|Title patterns that work|İşe yarayan başlık kalıpları|Funktionierende Titelmuster|Patrones de título que funcionan|Modèles de titres qui marchent|Padrões de título que funcionam|Schemi di titolo efficaci|Работающие шаблоны названий|効果的なタイトルの型|有效的标题模式
rep_topic_ideas|Topic ideas|Konu fikirleri|Themenideen|Ideas de temas|Idées de sujets|Ideias de temas|Idee per argomenti|Идеи тем|トピック案|话题想法
rep_top_trends|Top trending Shorts|En çok yükselen Shorts'lar|Top-Trend-Shorts|Shorts más en tendencia|Shorts les plus tendance|Shorts mais em alta|Shorts più di tendenza|Самые трендовые Shorts|急上昇Shorts|最热门 Shorts
views|views|izlenme|Aufrufe|vistas|vues|visualizações|visualizzazioni|просмотров|回視聴|次观看
hour|h|sa|Std.|h|h|h|h|ч|時間|小时
subscribers|subscribers|abone|Abonnenten|suscriptores|abonnés|inscritos|iscritti|подписчиков|登録者|订阅者
rep_last30|Last 30 days: {n} videos, {views} views|Son 30 gün: {n} video, {views} izlenme|Letzte 30 Tage: {n} Videos, {views} Aufrufe|Últimos 30 días: {n} vídeos, {views} vistas|30 derniers jours : {n} vidéos, {views} vues|Últimos 30 dias: {n} vídeos, {views} visualizações|Ultimi 30 giorni: {n} video, {views} visualizzazioni|За 30 дней: {n} видео, {views} просмотров|過去30日: 動画{n}本、{views}回視聴|近30天：{n} 个视频，{views} 次观看
rep_wins|What worked|İşe yarayanlar|Was funktioniert hat|Lo que funcionó|Ce qui a marché|O que funcionou|Cosa ha funzionato|Что сработало|うまくいったこと|有效的做法
rep_problems|Problems|Sorunlar|Probleme|Problemas|Problèmes|Problemas|Problemi|Проблемы|課題|问题
rep_audience|What viewers say|İzleyiciler ne diyor|Was Zuschauer sagen|Lo que dicen los espectadores|Ce que disent les spectateurs|O que os espectadores dizem|Cosa dicono gli spettatori|Что говорят зрители|視聴者の声|观众怎么说
rep_actions|Next steps|Sonraki adımlar|Nächste Schritte|Próximos pasos|Prochaines étapes|Próximos passos|Prossimi passi|Следующие шаги|次のアクション|下一步
rep_strategy|Strategy for the next videos|Sonraki videolar için strateji|Strategie für die nächsten Videos|Estrategia para los próximos vídeos|Stratégie pour les prochaines vidéos|Estratégia para os próximos vídeos|Strategia per i prossimi video|Стратегия для следующих видео|次の動画の戦略|后续视频策略
rep_focus|Focus on|Odaklan|Fokus auf|Enfocarse en|Se concentrer sur|Focar em|Puntare su|Сосредоточиться на|注力する|重点
rep_avoid|Avoid|Kaçın|Vermeiden|Evitar|Éviter|Evitar|Evitare|Избегать|避ける|避免
rep_hooks|Hook styles|Kanca tarzları|Hook-Stile|Estilos de gancho|Styles d'accroche|Estilos de gancho|Stili di gancio|Стили хуков|フックのスタイル|开场风格
made_by|Made by|Yapımcı|Entwickelt von|Creado por|Créé par|Criado por|Creato da|Автор|制作|制作者
pause_all|Pause all|Tümünü duraklat|Alle pausieren|Pausar todo|Tout mettre en pause|Pausar tudo|Metti tutto in pausa|Приостановить всё|すべて一時停止|全部暂停
resume_all|Resume all|Tümünü sürdür|Alle fortsetzen|Reanudar todo|Tout reprendre|Retomar tudo|Riprendi tutto|Возобновить всё|すべて再開|全部恢复
paused_all|All channels paused|Tüm kanallar duraklatıldı|Alle Kanäle pausiert|Todos los canales en pausa|Toutes les chaînes en pause|Todos os canais pausados|Tutti i canali in pausa|Все каналы на паузе|全チャンネル一時停止中|所有频道已暂停
on_battery|On battery: waiting for the charger|Pilde: şarj bekleniyor|Akkubetrieb: wartet auf Netzteil|Con batería: esperando el cargador|Sur batterie : en attente du chargeur|Na bateria: aguardando o carregador|A batteria: in attesa del caricatore|От батареи: ждём зарядку|バッテリー駆動: 充電待ち|使用电池：等待接通电源
autopilot_on|Autopilot on|Otomatik pilot açık|Autopilot an|Piloto automático activo|Pilote auto activé|Piloto automático ligado|Pilota automatico attivo|Автопилот включён|自動運転オン|自动驾驶已开启
h_ai|AI|Yapay zekâ|KI|IA|IA|IA|IA|ИИ|AI|AI
h_stock|Stock|Stok|Stock|Archivo|Vidéos|Banco|Stock|Сток|素材|素材
h_engine|Engine|Motor|Engine|Motor|Moteur|Motor|Motore|Движок|エンジン|引擎
h_quota|YouTube quota|YouTube kotası|YouTube-Kontingent|Cuota de YouTube|Quota YouTube|Cota do YouTube|Quota YouTube|Квота YouTube|YouTubeクォータ|YouTube 配额
running|running|çalışıyor|läuft|activo|actif|ativo|attivo|работает|稼働中|运行中
sleeping|sleeping (starts when needed)|uykuda (gerekince açılır)|ruht (startet bei Bedarf)|en reposo (se inicia si hace falta)|en veille (démarre au besoin)|em repouso (inicia quando preciso)|in pausa (si avvia quando serve)|спит (запустится при необходимости)|休止中 (必要時に起動)|休眠 (需要时启动)
f_theme|Color theme|Renk teması|Farbschema|Tema de color|Thème de couleur|Tema de cores|Tema colori|Цветовая тема|カラーテーマ|配色主题
theme_classic|Classic|Klasik|Klassisch|Clásico|Classique|Clássico|Classico|Классика|クラシック|经典
theme_midnight|Midnight|Gece mavisi|Mitternacht|Medianoche|Minuit|Meia-noite|Mezzanotte|Полночь|ミッドナイト|午夜
theme_graphite|Graphite|Grafit|Graphit|Grafito|Graphite|Grafite|Grafite|Графит|グラファイト|石墨
theme_ocean|Ocean|Okyanus|Ozean|Océano|Océan|Oceano|Oceano|Океан|オーシャン|海洋
theme_forest|Forest|Orman|Wald|Bosque|Forêt|Floresta|Foresta|Лес|フォレスト|森林
theme_sunset|Sunset|Gün batımı|Sonnenuntergang|Atardecer|Coucher de soleil|Pôr do sol|Tramonto|Закат|サンセット|日落
sec_eco|Energy and performance|Enerji ve performans|Energie und Leistung|Energía y rendimiento|Énergie et performances|Energia e desempenho|Energia e prestazioni|Энергия и производительность|省エネとパフォーマンス|节能与性能
f_threads|Render threads|Üretim çekirdeği|Render-Threads|Hilos de render|Threads de rendu|Threads de renderização|Thread di render|Потоки рендера|レンダリングスレッド|渲染线程
h_threads|Fewer = cooler and quieter PC, but slower.|Az = daha serin ve sessiz bilgisayar, ama daha yavaş.|Weniger = kühler und leiser, aber langsamer.|Menos = PC más fresco y silencioso, pero más lento.|Moins = PC plus frais et silencieux, mais plus lent.|Menos = PC mais fresco e silencioso, porém mais lento.|Meno = PC più fresco e silenzioso, ma più lento.|Меньше = холоднее и тише, но медленнее.|少ないほど静かで低温、ただし遅くなります。|越少越安静凉爽，但更慢。
f_idle_stop|Stop engine after idle (min)|Boştaki motoru kapat (dk)|Engine nach Leerlauf stoppen (Min.)|Parar motor inactivo (min)|Arrêter le moteur inactif (min)|Parar motor ocioso (min)|Ferma motore inattivo (min)|Останавливать движок после простоя (мин)|アイドル後にエンジン停止 (分)|空闲后停止引擎 (分钟)
h_idle_stop|0 = keep it running all the time.|0 = sürekli açık kalsın.|0 = immer laufen lassen.|0 = mantenerlo siempre activo.|0 = toujours actif.|0 = manter sempre ligado.|0 = sempre attivo.|0 = работать постоянно.|0 = 常に起動したまま。|0 = 一直运行。
f_pause_battery|Don't render on battery|Pildeyken video üretme|Im Akkubetrieb nicht rendern|No generar con batería|Ne pas créer sur batterie|Não renderizar na bateria|Non creare a batteria|Не рендерить от батареи|バッテリー駆動中は作成しない|使用电池时不渲染
f_keep_awake|Prevent sleep during a job|İş sırasında uykuya geçmesin|Ruhezustand während Aufgaben verhindern|Evitar suspensión durante una tarea|Empêcher la veille pendant une tâche|Evitar suspensão durante tarefas|Impedisci sospensione durante un lavoro|Не засыпать во время задачи|作業中はスリープしない|任务期间阻止睡眠
f_keep_days|Keep uploaded video files (days)|Yüklenen video dosyalarını sakla (gün)|Hochgeladene Videodateien behalten (Tage)|Conservar vídeos subidos (días)|Garder les vidéos publiées (jours)|Manter vídeos enviados (dias)|Conserva video caricati (giorni)|Хранить загруженные видео (дней)|アップロード済み動画の保存日数|保留已上传视频 (天)
h_keep_days|Saves disk space. 0 = keep forever.|Disk alanı kazandırır. 0 = hep sakla.|Spart Speicherplatz. 0 = für immer.|Ahorra espacio. 0 = para siempre.|Économise de l'espace. 0 = pour toujours.|Economiza espaço. 0 = para sempre.|Risparmia spazio. 0 = per sempre.|Экономит место. 0 = хранить всегда.|ディスク節約。0 = 無期限。|节省磁盘空间。0 = 永久保留。
f_quota|YouTube API daily limit|YouTube API günlük limiti|YouTube-API-Tageslimit|Límite diario de la API|Limite quotidienne de l'API|Limite diário da API|Limite giornaliero API|Дневной лимит API YouTube|YouTube API 1日の上限|YouTube API 每日上限
h_quota_limit|Default is 10,000. Trend scans stop before uploads are at risk.|Varsayılan 10.000. Trend taraması yüklemeleri riske atmadan durur.|Standard 10.000. Trendscans stoppen, bevor Uploads gefährdet sind.|Por defecto 10.000. Las búsquedas paran antes de poner en riesgo las subidas.|Par défaut 10 000. Les analyses s'arrêtent avant de gêner les publications.|Padrão 10.000. As buscas param antes de afetar os envios.|Predefinito 10.000. Le analisi si fermano prima di rischiare i caricamenti.|По умолчанию 10 000. Сканирование остановится раньше, чем пострадают загрузки.|既定は10,000。アップロードに影響する前にトレンド調査を止めます。|默认 10,000。在影响上传前停止趋势扫描。
rep_experiment|Next experiment|Sıradaki deneme|Nächstes Experiment|Próximo experimento|Prochaine expérience|Próximo experimento|Prossimo esperimento|Следующий эксперимент|次の実験|下一个实验
job_analyze|trend analysis|trend analizi|Trendanalyse|análisis de tendencias|analyse des tendances|análise de tendências|analisi delle tendenze|анализ трендов|トレンド分析|趋势分析
job_approve|publishing an approved video|onaylı video yayını|Veröffentlichung eines freigegebenen Videos|publicación de un vídeo aprobado|publication d'une vidéo approuvée|publicação de vídeo aprovado|pubblicazione di un video approvato|публикация одобренного видео|承認済み動画の公開|发布已批准的视频
will_retry|I'll try again automatically in 20 minutes.|20 dakika sonra otomatik tekrar denenecek.|Ich versuche es in 20 Minuten automatisch erneut.|Lo intentaré de nuevo automáticamente en 20 minutos.|Nouvel essai automatique dans 20 minutes.|Vou tentar de novo automaticamente em 20 minutos.|Riproverò automaticamente tra 20 minuti.|Повторю попытку автоматически через 20 минут.|20分後に自動で再試行します。|将在 20 分钟后自动重试。
err_not_connected|This channel isn't connected to YouTube yet. Open the Channels tab and press "Connect YouTube".|Bu kanal henüz YouTube'a bağlı değil. Kanallar sekmesini aç ve "YouTube'a bağlan"a bas.|Dieser Kanal ist noch nicht mit YouTube verbunden. Öffne den Tab Kanäle und klicke "Mit YouTube verbinden".|Este canal aún no está conectado a YouTube. Abre la pestaña Canales y pulsa "Conectar YouTube".|Cette chaîne n'est pas encore connectée à YouTube. Ouvrez l'onglet Chaînes et cliquez sur « Connecter YouTube ».|Este canal ainda não está conectado ao YouTube. Abra a aba Canais e clique em "Conectar YouTube".|Questo canale non è ancora collegato a YouTube. Apri la scheda Canali e premi "Collega YouTube".|Этот канал ещё не подключён к YouTube. Откройте вкладку «Каналы» и нажмите «Подключить YouTube».|このチャンネルはまだYouTubeに接続されていません。「チャンネル」タブで「YouTubeに接続」を押してください。|此频道尚未连接 YouTube。请打开“频道”标签并点击“连接 YouTube”。
st_fact_check|Checking the facts…|Bilgiler doğrulanıyor…|Fakten werden geprüft…|Comprobando los datos…|Vérification des faits…|Verificando os fatos…|Verifica dei fatti…|Проверка фактов…|事実を確認中…|正在核实事实…
st_waiting_review|Waiting for your approval|Onayını bekliyor|Wartet auf deine Freigabe|Esperando tu aprobación|En attente de votre validation|Aguardando sua aprovação|In attesa della tua approvazione|Ждёт вашего одобрения|承認待ち|等待你的批准
status_review|Needs approval|Onay bekliyor|Freigabe nötig|Pendiente de aprobación|À valider|Aguardando aprovação|Da approvare|Ждёт одобрения|承認待ち|待批准
status_rejected|Rejected|Reddedildi|Abgelehnt|Rechazado|Refusé|Rejeitado|Rifiutato|Отклонено|却下|已拒绝
music_none|No music (safest)|Müziksiz (en güvenli)|Ohne Musik (am sichersten)|Sin música (lo más seguro)|Sans musique (le plus sûr)|Sem música (mais seguro)|Senza musica (più sicuro)|Без музыки (безопаснее всего)|音楽なし (最も安全)|无音乐 (最安全)
music_own|My music folder|Kendi müzik klasörüm|Mein Musikordner|Mi carpeta de música|Mon dossier de musique|Minha pasta de músicas|La mia cartella musica|Моя папка с музыкой|自分の音楽フォルダ|我的音乐文件夹
music_engine|Engine's built-in music|Motorun hazır müzikleri|Eingebaute Musik der Engine|Música incluida en el motor|Musique intégrée du moteur|Música embutida do motor|Musica integrata del motore|Встроенная музыка движка|エンジン内蔵の音楽|引擎自带音乐
f_music|Background music|Arka plan müziği|Hintergrundmusik|Música de fondo|Musique de fond|Música de fundo|Musica di sottofondo|Фоновая музыка|BGM|背景音乐
h_music|Safe choices: no music, free online CC0 / public domain music, Freesound (CC0) or your own folder with tracks you may use. The engine's built-in music has an unclear licence.|Güvenli seçenekler: müziksiz, ücretsiz çevrim içi CC0 / kamu malı müzik, Freesound (CC0) ya da kullanma iznin olan parçaların olduğu kendi klasörün. Motorun hazır müziklerinin lisansı belirsiz.|Sichere Wahl: keine Musik, kostenlose CC0-/gemeinfreie Online-Musik, Freesound (CC0) oder dein Ordner mit erlaubten Titeln. Die Musik der Engine hat eine unklare Lizenz.|Opciones seguras: sin música, música CC0 / dominio público gratis, Freesound (CC0) o tu carpeta con pistas permitidas. La música del motor tiene licencia dudosa.|Choix sûrs : sans musique, musique CC0 / domaine public gratuite, Freesound (CC0) ou ton dossier de titres autorisés. La musique du moteur a une licence floue.|Opções seguras: sem música, música CC0 / domínio público grátis, Freesound (CC0) ou sua pasta com faixas permitidas. A música do motor tem licença incerta.|Scelte sicure: niente musica, musica CC0 / pubblico dominio gratis, Freesound (CC0) o la tua cartella con brani consentiti. La musica del motore ha licenza incerta.|Безопасно: без музыки, бесплатная музыка CC0 / общественное достояние, Freesound (CC0) или своя папка с разрешёнными треками. У музыки движка неясная лицензия.|安全な選択: 音楽なし、無料の CC0・パブリックドメイン音楽、Freesound (CC0)、使用許可のある曲の自分のフォルダー。エンジン内蔵音楽はライセンスが不明確です。|安全选择：无音乐、免费 CC0 / 公有领域音乐、Freesound（CC0）或存放授权曲目的文件夹。引擎内置音乐授权不明。
sec_quality|Quality and safety|Kalite ve güvenlik|Qualität und Sicherheit|Calidad y seguridad|Qualité et sécurité|Qualidade e segurança|Qualità e sicurezza|Качество и безопасность|品質と安全|质量与安全
f_fact_check|Fact check every script|Her metni doğrula|Jedes Skript faktenprüfen|Verificar cada guion|Vérifier chaque script|Verificar cada roteiro|Verifica ogni copione|Проверять факты в каждом сценарии|台本ごとに事実確認|核查每个脚本
h_fact_check|A second AI pass checks names, numbers and claims, fixes small mistakes and stops risky videos. Uses a little more AI quota.|İkinci bir yapay zekâ turu isim, sayı ve iddiaları kontrol eder, küçük hataları düzeltir, riskli videoları durdurur. Biraz daha fazla yapay zekâ kotası kullanır.|Ein zweiter KI-Durchgang prüft Namen, Zahlen und Aussagen, korrigiert kleine Fehler und stoppt riskante Videos. Braucht etwas mehr KI-Kontingent.|Una segunda pasada de IA revisa nombres, cifras y afirmaciones, corrige errores pequeños y detiene vídeos arriesgados. Usa algo más de cuota de IA.|Une seconde passe IA vérifie noms, chiffres et affirmations, corrige les petites erreurs et bloque les vidéos risquées. Consomme un peu plus de quota IA.|Uma segunda passada de IA confere nomes, números e afirmações, corrige erros pequenos e barra vídeos arriscados. Usa um pouco mais de cota de IA.|Un secondo passaggio IA controlla nomi, numeri e affermazioni, corregge piccoli errori e blocca i video rischiosi. Usa un po' più di quota IA.|Второй проход ИИ проверяет имена, числа и утверждения, исправляет мелкие ошибки и останавливает рискованные видео. Расходует чуть больше квоты ИИ.|AIがもう一度、名前・数字・主張を確認し、小さな誤りを直し、危険な動画を止めます。AIの利用枠を少し多く使います。|AI 会再检查一遍人名、数字和说法，修正小错误并拦下有风险的视频。会多用一点 AI 配额。
f_review|Approve before publishing|Yayından önce onayla|Vor dem Veröffentlichen freigeben|Aprobar antes de publicar|Valider avant publication|Aprovar antes de publicar|Approva prima di pubblicare|Одобрять перед публикацией|公開前に承認する|发布前审核
h_review|Finished videos wait in the Videos tab until you watch and approve them. Risky videos always wait.|Hazır videolar sen izleyip onaylayana kadar Videolar sekmesinde bekler. Riskli videolar her zaman bekler.|Fertige Videos warten im Tab Videos, bis du sie ansiehst und freigibst. Riskante Videos warten immer.|Los vídeos terminados esperan en la pestaña Vídeos hasta que los veas y apruebes. Los arriesgados siempre esperan.|Les vidéos terminées attendent dans l'onglet Vidéos jusqu'à votre validation. Les vidéos risquées attendent toujours.|Vídeos prontos esperam na aba Vídeos até você assistir e aprovar. Vídeos arriscados sempre esperam.|I video pronti aspettano nella scheda Video finché non li guardi e approvi. Quelli rischiosi aspettano sempre.|Готовые видео ждут во вкладке «Видео», пока вы их не посмотрите и не одобрите. Рискованные ждут всегда.|完成した動画は、確認して承認するまで「動画」タブで待機します。危険な動画は常に待機します。|做好的视频会在“视频”标签中等待你观看并批准。有风险的视频总会等待。
f_music_folder|My music folder|Müzik klasörüm|Mein Musikordner|Mi carpeta de música|Mon dossier de musique|Minha pasta de músicas|La mia cartella musica|Моя папка с музыкой|音楽フォルダ|我的音乐文件夹
h_music_folder|MP3 files you may use (e.g. from the YouTube Audio Library). Used by channels set to "My music folder".|Kullanma iznin olan MP3'ler (ör. YouTube Ses Kitaplığı'ndan). "Kendi müzik klasörüm" seçili kanallar kullanır.|MP3s, die du nutzen darfst (z. B. aus der YouTube-Audio-Mediathek). Für Kanäle mit „Mein Musikordner".|MP3 que puedes usar (p. ej. de la Biblioteca de audio de YouTube). Para canales con "Mi carpeta de música".|MP3 que vous avez le droit d'utiliser (ex. bibliothèque audio YouTube). Pour les chaînes réglées sur « Mon dossier de musique ».|MP3 que você pode usar (ex.: Biblioteca de áudio do YouTube). Para canais com "Minha pasta de músicas".|MP3 che puoi usare (es. dalla Libreria audio di YouTube). Per i canali con "La mia cartella musica".|MP3, которые вам разрешено использовать (например, из Фонотеки YouTube). Для каналов с режимом «Моя папка с музыкой».|使用が許可されたMP3 (YouTubeオーディオライブラリなど)。「自分の音楽フォルダ」に設定したチャンネルが使います。|你有权使用的 MP3（如 YouTube 音频库）。供设为“我的音乐文件夹”的频道使用。
pick_folder|Choose…|Seç…|Wählen…|Elegir…|Choisir…|Escolher…|Scegli…|Выбрать…|選択…|选择…
audio_library|Free music (YouTube Audio Library)|Ücretsiz müzik (YouTube Ses Kitaplığı)|Freie Musik (YouTube-Audio-Mediathek)|Música gratis (Biblioteca de audio de YouTube)|Musique gratuite (bibliothèque audio YouTube)|Música grátis (Biblioteca de áudio do YouTube)|Musica gratis (Libreria audio di YouTube)|Бесплатная музыка (Фонотека YouTube)|無料音楽 (YouTubeオーディオライブラリ)|免费音乐 (YouTube 音频库)
watch|Watch|İzle|Ansehen|Ver|Regarder|Assistir|Guarda|Смотреть|視聴|观看
approve|Approve and publish|Onayla ve yayınla|Freigeben und veröffentlichen|Aprobar y publicar|Valider et publier|Aprovar e publicar|Approva e pubblica|Одобрить и опубликовать|承認して公開|批准并发布
reject|Reject|Reddet|Ablehnen|Rechazar|Refuser|Rejeitar|Rifiuta|Отклонить|却下|拒绝
select_video|Select a video in the list first.|Önce listeden bir video seç.|Wähle zuerst ein Video in der Liste.|Primero selecciona un vídeo de la lista.|Sélectionnez d'abord une vidéo dans la liste.|Selecione primeiro um vídeo na lista.|Seleziona prima un video nell'elenco.|Сначала выберите видео в списке.|先にリストから動画を選んでください。|请先在列表中选择一个视频。
no_file|The video file is no longer on this PC.|Video dosyası artık bu bilgisayarda yok.|Die Videodatei ist nicht mehr auf diesem PC.|El archivo de vídeo ya no está en este PC.|Le fichier vidéo n'est plus sur ce PC.|O arquivo de vídeo não está mais neste PC.|Il file video non è più su questo PC.|Файла видео больше нет на этом ПК.|動画ファイルはもうこのPCにありません。|该视频文件已不在这台电脑上。
not_in_review|This video isn't waiting for approval.|Bu video onay beklemiyor.|Dieses Video wartet nicht auf Freigabe.|Este vídeo no está pendiente de aprobación.|Cette vidéo n'attend pas de validation.|Este vídeo não está aguardando aprovação.|Questo video non è in attesa di approvazione.|Это видео не ждёт одобрения.|この動画は承認待ちではありません。|该视频不在待批准状态。
confirm_reject|Reject this video and delete its file?|Bu video reddedilip dosyası silinsin mi?|Dieses Video ablehnen und die Datei löschen?|¿Rechazar este vídeo y borrar su archivo?|Refuser cette vidéo et supprimer son fichier ?|Rejeitar este vídeo e apagar o arquivo?|Rifiutare questo video ed eliminarne il file?|Отклонить это видео и удалить файл?|この動画を却下してファイルを削除しますか？|拒绝此视频并删除其文件？
fact_check_result|Fact check|Bilgi kontrolü|Faktencheck|Verificación|Vérification|Verificação|Verifica|Проверка фактов|事実確認|事实核查
format|Format|Format|Format|Formato|Format|Formato|Formato|Формат|形式|形式
bug_sending|Sending…|Gönderiliyor…|Wird gesendet…|Enviando…|Envoi…|Enviando…|Invio…|Отправка…|送信中…|正在发送…
bug_sent|Thanks! The report was sent to the developer.|Teşekkürler! Rapor geliştiriciye gönderildi.|Danke! Der Bericht wurde an den Entwickler gesendet.|¡Gracias! El informe se envió al desarrollador.|Merci ! Le rapport a été envoyé au développeur.|Obrigado! O relatório foi enviado ao desenvolvedor.|Grazie! Il report è stato inviato allo sviluppatore.|Спасибо! Отчёт отправлен разработчику.|ありがとうございます！レポートを開発者に送信しました。|谢谢！报告已发送给开发者。
f_auto_report|Send errors automatically|Hataları otomatik gönder|Fehler automatisch senden|Enviar errores automáticamente|Envoyer les erreurs automatiquement|Enviar erros automaticamente|Invia errori automaticamente|Отправлять ошибки автоматически|エラーを自動送信|自动发送错误
h_auto_report|Needs the GitHub token above. New errors are sent as GitHub issues in the background (keys and personal data removed).|Yukarıdaki GitHub token gerekir. Yeni hatalar arka planda GitHub issue olarak gönderilir (anahtarlar ve kişisel bilgiler silinir).|Benötigt den GitHub-Token oben. Neue Fehler werden im Hintergrund als GitHub-Issues gesendet (ohne Schlüssel und persönliche Daten).|Necesita el token de GitHub de arriba. Los errores nuevos se envían en segundo plano como issues de GitHub (sin claves ni datos personales).|Nécessite le jeton GitHub ci-dessus. Les nouvelles erreurs sont envoyées en arrière-plan comme issues GitHub (sans clés ni données personnelles).|Precisa do token do GitHub acima. Erros novos são enviados em segundo plano como issues do GitHub (sem chaves nem dados pessoais).|Richiede il token GitHub sopra. I nuovi errori vengono inviati in background come issue GitHub (senza chiavi né dati personali).|Нужен токен GitHub выше. Новые ошибки отправляются в фоне как issues на GitHub (без ключей и личных данных).|上のGitHubトークンが必要です。新しいエラーはバックグラウンドでGitHub issueとして送信されます (キーや個人情報は除去)。|需要上方的 GitHub 令牌。新错误会在后台作为 GitHub issue 发送（已移除密钥和个人信息）。
err_ai_busy|The AI service is very busy right now (not a problem on your side).|Yapay zekâ servisi şu an çok yoğun (senden kaynaklı bir sorun yok).|Der KI-Dienst ist gerade stark ausgelastet (kein Problem auf deiner Seite).|El servicio de IA está muy saturado ahora mismo (no es un problema tuyo).|Le service d'IA est très sollicité en ce moment (rien à voir avec vous).|O serviço de IA está muito ocupado agora (não é um problema seu).|Il servizio IA è molto occupato in questo momento (non è un problema tuo).|Сервис ИИ сейчас сильно перегружен (проблема не на вашей стороне).|AIサービスが現在とても混雑しています (あなた側の問題ではありません)。|AI 服务当前非常繁忙（不是你这边的问题）。
best_settings|Best settings|En iyi ayarlar|Beste Einstellungen|Mejores ajustes|Meilleurs réglages|Melhores configurações|Impostazioni migliori|Лучшие настройки|おすすめ設定|最佳设置
h_best_settings|One click: time zone, upload times, language and voice for the selected target country.|Tek tık: seçili hedef ülkeye göre saat dilimi, yükleme saatleri, dil ve ses.|Ein Klick: Zeitzone, Upload-Zeiten, Sprache und Stimme für das gewählte Zielland.|Un clic: zona horaria, horas de subida, idioma y voz para el país objetivo.|Un clic : fuseau horaire, heures de publication, langue et voix pour le pays cible.|Um clique: fuso horário, horários, idioma e voz para o país-alvo.|Un clic: fuso orario, orari, lingua e voce per il paese scelto.|Один клик: часовой пояс, время загрузки, язык и голос для выбранной страны.|ワンクリックで対象国に合わせたタイムゾーン、投稿時間、言語、声を設定。|一键设置目标国家的时区、上传时间、语言和声音。
confirm_best_settings|Apply the recommended settings for {region}? Your niche, name and keys stay as they are.|{region} için önerilen ayarlar uygulansın mı? Konu, isim ve anahtarların değişmez.|Empfohlene Einstellungen für {region} übernehmen? Thema, Name und Schlüssel bleiben.|¿Aplicar los ajustes recomendados para {region}? Tu tema, nombre y claves no cambian.|Appliquer les réglages recommandés pour {region} ? Thème, nom et clés restent inchangés.|Aplicar as configurações recomendadas para {region}? Tema, nome e chaves continuam iguais.|Applicare le impostazioni consigliate per {region}? Tema, nome e chiavi restano invariati.|Применить рекомендуемые настройки для {region}? Тема, название и ключи не изменятся.|{region} 向けのおすすめ設定を適用しますか？テーマ、名前、キーはそのままです。|应用 {region} 的推荐设置？主题、名称和密钥保持不变。
best_settings_done|Done for {region}: time zone {tz}, video language {lang}, upload times {times} (on this PC: {local}). Lively voice, short captions, logo, fact check and quality loop are on.|{region} için hazır: saat dilimi {tz}, video dili {lang}, yükleme saatleri {times} (bu bilgisayarda: {local}). Canlı ses, kısa altyazı, logo, bilgi kontrolü ve kalite döngüsü açık.|Fertig für {region}: Zeitzone {tz}, Videosprache {lang}, Upload-Zeiten {times} (auf diesem PC: {local}). Lebhafte Stimme, kurze Untertitel, Logo, Faktencheck und Qualitätsschleife sind an.|Listo para {region}: zona {tz}, idioma {lang}, horas {times} (en este PC: {local}). Voz animada, subtítulos cortos, logo, verificación y bucle de calidad activados.|Fait pour {region} : fuseau {tz}, langue {lang}, heures {times} (sur ce PC : {local}). Voix vive, sous-titres courts, logo, vérification et boucle qualité activés.|Pronto para {region}: fuso {tz}, idioma {lang}, horários {times} (neste PC: {local}). Voz animada, legendas curtas, logo, verificação e ciclo de qualidade ativados.|Fatto per {region}: fuso {tz}, lingua {lang}, orari {times} (su questo PC: {local}). Voce vivace, sottotitoli brevi, logo, verifica e ciclo qualità attivi.|Готово для {region}: пояс {tz}, язык {lang}, время {times} (на этом ПК: {local}). Живой голос, короткие субтитры, логотип, проверка фактов и цикл качества включены.|{region} 向けに設定しました：タイムゾーン {tz}、言語 {lang}、投稿時間 {times}（このPC: {local}）。元気な声、短い字幕、ロゴ、事実確認、品質ループがオンです。|已为 {region} 设置：时区 {tz}，视频语言 {lang}，上传时间 {times}（本机：{local}）。已开启活泼声音、短字幕、标志、事实核查和质量循环。
sec_host|Host and voice|Sunucu ve ses|Moderator und Stimme|Presentador y voz|Présentateur et voix|Apresentador e voz|Presentatore e voce|Ведущий и голос|ホストと声|主持人与声音
f_host_name|Host name|Sunucu adı|Name des Moderators|Nombre del presentador|Nom du présentateur|Nome do apresentador|Nome del presentatore|Имя ведущего|ホストの名前|主持人名字
h_host_name|Optional. The host can introduce themselves with this name.|İsteğe bağlı. Sunucu kendini bu isimle tanıtabilir.|Optional. Der Moderator kann sich so vorstellen.|Opcional. El presentador puede presentarse con este nombre.|Facultatif. Le présentateur peut se présenter avec ce nom.|Opcional. O apresentador pode se apresentar com esse nome.|Facoltativo. Il presentatore può presentarsi con questo nome.|Необязательно. Ведущий может так представляться.|任意。ホストがこの名前で自己紹介できます。|可选。主持人可以用这个名字介绍自己。
f_host_personality|Personality|Kişilik|Persönlichkeit|Personalidad|Personnalité|Personalidade|Personalità|Характер|キャラクター|性格
h_host_personality|How the host talks, e.g. "funny tech nerd who explains like a friend". Stays the same in every video.|Sunucunun konuşma tarzı, ör. "arkadaşça anlatan esprili teknoloji meraklısı". Her videoda aynı kalır.|Wie der Moderator spricht, z. B. „witziger Tech-Nerd, erklärt wie ein Freund". Bleibt in jedem Video gleich.|Cómo habla, p. ej. "friki de la tecnología divertido que explica como un amigo". Igual en cada vídeo.|Sa façon de parler, ex. « geek tech drôle qui explique comme un ami ». Identique dans chaque vidéo.|Como ele fala, ex.: "nerd de tecnologia divertido que explica como um amigo". Igual em todo vídeo.|Come parla, es. "nerd della tecnologia simpatico che spiega come un amico". Uguale in ogni video.|Как говорит ведущий, напр. «весёлый технарь, объясняет как друг». Одинаково в каждом видео.|話し方。例：「友達のように説明する面白いテックオタク」。全動画で同じです。|主持人的说话风格，例如“像朋友一样讲解的幽默科技迷”。每个视频都一样。
f_host_signoff|Sign-off line|Kapanış sözü|Abschiedsspruch|Frase de despedida|Phrase de fin|Frase de encerramento|Frase di chiusura|Фирменная фраза в конце|締めのセリフ|结束语
h_host_signoff|Optional catchphrase at the end of every video.|İsteğe bağlı, her videonun sonunda söylenen slogan.|Optionaler Spruch am Ende jedes Videos.|Frase opcional al final de cada vídeo.|Phrase facultative à la fin de chaque vidéo.|Bordão opcional no fim de cada vídeo.|Frase facoltativa alla fine di ogni video.|Необязательная фраза в конце каждого видео.|各動画の最後に言う決めゼリフ (任意)。|可选，每个视频结尾的口头禅。
f_voice_gender|Voice|Ses cinsiyeti|Stimme|Voz|Voix|Voz|Voce|Голос|声の性別|声音性别
gender_male|Male|Erkek|Männlich|Masculina|Masculine|Masculina|Maschile|Мужской|男性|男声
gender_female|Female|Kadın|Weiblich|Femenina|Féminine|Feminina|Femminile|Женский|女性|女声
f_voice_energy|Energy|Enerji|Energie|Energía|Énergie|Energia|Energia|Энергия|テンション|活力
h_voice_energy|Lively = faster, more exciting delivery and script style.|Canlı = daha hızlı, daha heyecanlı anlatım ve metin tarzı.|Lebhaft = schneller, mitreißender Stil.|Animada = más rápida y emocionante.|Vive = plus rapide et plus entraînante.|Animada = mais rápida e empolgante.|Vivace = più veloce ed entusiasmante.|Живая = быстрее и эмоциональнее.|元気 = 速めで盛り上がる話し方と台本。|活泼 = 语速更快、更有感染力。
energy_calm|Calm|Sakin|Ruhig|Tranquila|Calme|Calma|Calma|Спокойная|落ち着き|平静
energy_balanced|Balanced|Dengeli|Ausgewogen|Equilibrada|Équilibrée|Equilibrada|Equilibrata|Сбалансированная|普通|适中
energy_lively|Lively|Canlı|Lebhaft|Animada|Vive|Animada|Vivace|Живая|元気|活泼
voice_auto|Automatic (best for language and gender)|Otomatik (dile ve cinsiyete en uygun)|Automatisch (passend zu Sprache und Stimme)|Automática (la mejor para idioma y voz)|Automatique (la meilleure pour la langue)|Automática (a melhor para o idioma)|Automatica (la migliore per la lingua)|Автоматически (лучший для языка)|自動 (言語と性別に最適)|自动（最适合语言和性别）
h_voice|"Multilingual" voices sound the most natural and lively. The channel always keeps the same voice.|"Multilingual" sesler en doğal ve canlı olanlar. Kanal her zaman aynı sesi kullanır.|„Multilingual"-Stimmen klingen am natürlichsten. Der Kanal behält immer dieselbe Stimme.|Las voces "Multilingual" suenan más naturales. El canal siempre usa la misma voz.|Les voix « Multilingual » sont les plus naturelles. La chaîne garde toujours la même voix.|As vozes "Multilingual" soam mais naturais. O canal sempre usa a mesma voz.|Le voci "Multilingual" sono le più naturali. Il canale usa sempre la stessa voce.|Голоса «Multilingual» звучат естественнее всего. Канал всегда использует один голос.|「Multilingual」の声が最も自然で生き生きしています。チャンネルは常に同じ声です。|“Multilingual”声音最自然生动。频道始终使用同一个声音。
preview_voice|Preview voice|Sesi dinle|Stimme anhören|Escuchar voz|Écouter la voix|Ouvir a voz|Ascolta la voce|Прослушать голос|声を試聴|试听声音
preview_making|Preparing…|Hazırlanıyor…|Wird vorbereitet…|Preparando…|Préparation…|Preparando…|Preparazione…|Подготовка…|準備中…|准备中…
f_captions|Captions|Altyazı|Untertitel|Subtítulos|Sous-titres|Legendas|Sottotitoli|Субтитры|字幕|字幕
h_captions|Short = 2-4 words at a time, big and readable. Word = one word at a time.|Kısa = aynı anda 2-4 kelime, büyük ve okunaklı. Kelime = tek tek kelime.|Kurz = 2-4 Wörter auf einmal. Wort = ein Wort nach dem anderen.|Corto = 2-4 palabras a la vez. Palabra = una a una.|Court = 2 à 4 mots à la fois. Mot = un mot à la fois.|Curta = 2-4 palavras por vez. Palavra = uma por vez.|Brevi = 2-4 parole alla volta. Parola = una alla volta.|Короткие = по 2-4 слова. По словам = по одному слову.|短い = 2〜4語ずつ。単語 = 1語ずつ。|短句 = 每次 2-4 个词。逐词 = 一次一个词。
captions_short|Short phrases|Kısa ifadeler|Kurze Phrasen|Frases cortas|Phrases courtes|Frases curtas|Frasi brevi|Короткие фразы|短いフレーズ|短句
captions_word|Word by word|Kelime kelime|Wort für Wort|Palabra a palabra|Mot à mot|Palavra a palavra|Parola per parola|По словам|1語ずつ|逐词
f_match_visuals|Footage matches each sentence|Görüntü her cümleye uysun|Bilder passend zu jedem Satz|Imágenes acordes a cada frase|Images adaptées à chaque phrase|Imagens de acordo com cada frase|Immagini per ogni frase|Видео под каждое предложение|文ごとに合う映像|画面匹配每句话
h_match_visuals|One clip per sentence, in order. Off-topic clips are filtered out.|Her cümle için sırayla bir klip. Konu dışı görüntüler elenir.|Ein Clip pro Satz, der Reihe nach. Unpassende Clips werden aussortiert.|Un clip por frase, en orden. Se filtran los clips sin relación.|Un clip par phrase, dans l'ordre. Les clips hors sujet sont écartés.|Um clipe por frase, em ordem. Clipes fora do tema são filtrados.|Una clip per frase, in ordine. Le clip fuori tema vengono scartate.|Один клип на предложение по порядку. Неподходящие отсеиваются.|文ごとに順番に1クリップ。無関係な映像は除外されます。|每句一个片段，按顺序。无关片段会被过滤。
f_watermark|Channel logo in the corner|Köşede kanal logosu|Kanallogo in der Ecke|Logo del canal en la esquina|Logo de la chaîne dans le coin|Logo do canal no canto|Logo del canale nell'angolo|Логотип канала в углу|隅にチャンネルロゴ|角落显示频道标志
h_watermark|Your YouTube channel picture, taken automatically.|YouTube kanal resmin otomatik alınır.|Dein YouTube-Kanalbild, automatisch übernommen.|La foto de tu canal, tomada automáticamente.|La photo de ta chaîne, récupérée automatiquement.|A foto do seu canal, pega automaticamente.|L'immagine del canale, presa automaticamente.|Фото вашего канала, берётся автоматически.|チャンネル画像を自動で使用します。|自动使用你的频道头像。
f_outro|End card (subscribe)|Kapanış kartı (abone ol)|Abspann (Abonnieren)|Tarjeta final (suscríbete)|Carte de fin (abonne-toi)|Cartão final (inscreva-se)|Scheda finale (iscriviti)|Финальная заставка (подписка)|終了カード (登録)|结尾卡片（订阅）
h_outro|The last 2.5 seconds show your logo, channel name and a subscribe line.|Son 2,5 saniyede logon, kanal adın ve abone ol yazısı görünür.|Die letzten 2,5 Sekunden zeigen Logo, Kanalname und Abo-Hinweis.|Los últimos 2,5 s muestran tu logo, nombre y "suscríbete".|Les 2,5 dernières secondes montrent logo, nom et « abonne-toi ».|Os últimos 2,5 s mostram logo, nome e "inscreva-se".|Gli ultimi 2,5 s mostrano logo, nome e "iscriviti".|Последние 2,5 с: логотип, название и призыв подписаться.|最後の2.5秒にロゴ、チャンネル名、登録の一言を表示。|最后 2.5 秒显示标志、频道名和订阅提示。
f_timezone|Audience time zone|İzleyici saat dilimi|Zeitzone des Publikums|Zona horaria del público|Fuseau horaire du public|Fuso horário do público|Fuso orario del pubblico|Часовой пояс зрителей|視聴者のタイムゾーン|观众时区
h_timezone|Upload and report times are in this time zone (e.g. America/New_York for a US audience).|Yükleme ve rapor saatleri bu saat dilimindedir (ör. ABD için America/New_York).|Upload- und Berichtszeiten gelten in dieser Zone (z. B. America/New_York für die USA).|Las horas de subida e informe son de esta zona (p. ej. America/New_York para EE. UU.).|Les heures de publication et de rapport suivent ce fuseau (ex. America/New_York pour les USA).|Horários de envio e relatório seguem este fuso (ex.: America/New_York para os EUA).|Orari di caricamento e report in questo fuso (es. America/New_York per gli USA).|Время загрузки и отчёта в этом поясе (напр. America/New_York для США).|投稿・レポート時間はこのタイムゾーンです (米国向けは America/New_York)。|上传和报告时间按此时区（如美国观众用 America/New_York）。
tz_local|This PC's time|Bu bilgisayarın saati|Zeit dieses PCs|Hora de este PC|Heure de ce PC|Hora deste PC|Ora di questo PC|Время этого ПК|このPCの時刻|本机时间
local_equiv|On this PC: {times}|Bu bilgisayarda: {times}|Auf diesem PC: {times}|En este PC: {times}|Sur ce PC : {times}|Neste PC: {times}|Su questo PC: {times}|На этом ПК: {times}|このPCでは: {times}|本机时间：{times}
f_auto_times|Learn the best upload hours|En iyi yükleme saatini öğren|Beste Upload-Zeiten lernen|Aprender las mejores horas|Apprendre les meilleures heures|Aprender os melhores horários|Impara gli orari migliori|Подбирать лучшее время|最適な投稿時間を学習|学习最佳上传时间
h_auto_times|Once a week, upload times move to the 3 hours where your videos grew fastest (needs ~6 videos).|Haftada bir, yükleme saatleri videolarının en hızlı büyüdüğü 3 saate kayar (~6 video gerekir).|Einmal pro Woche wandern die Zeiten zu den 3 besten Stunden (ca. 6 Videos nötig).|Una vez por semana, las horas pasan a las 3 mejores (hacen falta ~6 vídeos).|Une fois par semaine, les heures passent aux 3 meilleures (~6 vidéos nécessaires).|Uma vez por semana, os horários vão para as 3 melhores horas (~6 vídeos).|Una volta a settimana gli orari passano alle 3 ore migliori (servono ~6 video).|Раз в неделю время переносится на 3 лучших часа (нужно ~6 видео).|週1回、最も伸びた3つの時間帯に投稿時間を移動 (約6本必要)。|每周一次，把上传时间调到增长最快的 3 个小时（约需 6 个视频）。
f_quality_loop|Quality score and rewrite|Kalite puanı ve yeniden yazma|Qualitätswertung und Überarbeitung|Puntuación de calidad y reescritura|Note de qualité et réécriture|Nota de qualidade e reescrita|Punteggio qualità e riscrittura|Оценка качества и доработка|品質スコアと書き直し|质量评分与改写
h_quality_loop|The editor scores hook, value and retention; weak scripts are rewritten (max 2 rounds to save AI quota).|Editör kanca, değer ve izlenme süresini puanlar; zayıf metinler yeniden yazılır (yapay zekâ kotası için en fazla 2 tur).|Der Editor bewertet Hook, Mehrwert und Bindung; schwache Skripte werden überarbeitet (max. 2 Runden).|El editor puntúa gancho, valor y retención; los guiones flojos se reescriben (máx. 2 rondas).|L'éditeur note accroche, valeur et rétention ; les scripts faibles sont réécrits (2 tours max).|O editor avalia gancho, valor e retenção; roteiros fracos são reescritos (máx. 2 rodadas).|L'editor valuta gancio, valore e ritenzione; i copioni deboli vengono riscritti (max 2 giri).|Редактор оценивает зацепку, пользу и удержание; слабые сценарии переписываются (не более 2 раз).|編集者がフック・価値・視聴維持を採点し、弱い台本は書き直します (最大2回)。|编辑会给开头、价值和留存打分；较弱的脚本会被改写（最多 2 轮）。
f_research|Learn from similar hits|Benzer başarılı videolardan öğren|Von ähnlichen Hits lernen|Aprender de éxitos similares|Apprendre des succès similaires|Aprender com sucessos parecidos|Impara da successi simili|Учиться у похожих хитов|似た人気動画から学ぶ|向同类爆款学习
h_research|Before writing, similar successful Shorts are checked (from trend scans first, then a cached search).|Yazmadan önce benzer başarılı Shorts'lara bakılır (önce trend taramalarından, sonra önbellekli arama).|Vor dem Schreiben werden ähnliche erfolgreiche Shorts geprüft (erst aus Trendscans, dann zwischengespeicherte Suche).|Antes de escribir se revisan Shorts similares exitosos (primero de tendencias, luego búsqueda en caché).|Avant d'écrire, des Shorts similaires à succès sont examinés (tendances d'abord, puis recherche en cache).|Antes de escrever, Shorts parecidos de sucesso são analisados (primeiro das tendências, depois busca em cache).|Prima di scrivere si guardano Shorts simili di successo (prima dalle tendenze, poi ricerca in cache).|Перед написанием смотрятся похожие успешные Shorts (сначала из трендов, потом кэшированный поиск).|書く前に似た人気Shortsを確認します (まずトレンドから、次にキャッシュ検索)。|写之前先参考同类成功 Shorts（先用趋势数据，再用缓存搜索）。
f_series|Series (Part 2)|Seri videolar (2. bölüm)|Serien (Teil 2)|Series (Parte 2)|Séries (Partie 2)|Séries (Parte 2)|Serie (Parte 2)|Серии (часть 2)|シリーズ (パート2)|系列（第 2 集）
h_series|When a video clearly beats your average, a follow-up "Part 2" may be made.|Bir video ortalamanın belirgin üstüne çıkarsa devamı ("2. bölüm") yapılabilir.|Schlägt ein Video deinen Schnitt deutlich, kann ein „Teil 2" folgen.|Si un vídeo supera claramente tu media, puede hacerse una "Parte 2".|Si une vidéo dépasse nettement ta moyenne, une « Partie 2 » peut suivre.|Se um vídeo superar bem a média, pode vir uma "Parte 2".|Se un video supera nettamente la media, può seguire una "Parte 2".|Если видео заметно лучше среднего, может выйти «часть 2».|平均を大きく上回った動画には「パート2」を作ることがあります。|若某视频明显高于平均，可能会做“第 2 集”。
f_profanity|Profanity filter|Küfür filtresi|Schimpfwortfilter|Filtro de palabrotas|Filtre de grossièretés|Filtro de palavrões|Filtro parolacce|Фильтр мата|不適切語フィルター|脏话过滤
h_profanity|Removes swear words from scripts, titles and replies (keeps videos advertiser-friendly).|Metin, başlık ve cevaplardaki küfürleri temizler (videolar reklamverene uygun kalır).|Entfernt Schimpfwörter aus Skripten, Titeln und Antworten (werbefreundlich).|Quita palabrotas de guiones, títulos y respuestas (apto para anunciantes).|Retire les grossièretés des scripts, titres et réponses (adapté aux annonceurs).|Remove palavrões de roteiros, títulos e respostas (bom para anunciantes).|Rimuove parolacce da copioni, titoli e risposte (adatto agli inserzionisti).|Убирает мат из сценариев, названий и ответов (безопасно для рекламы).|台本・タイトル・返信から不適切な言葉を除去します (広告主向け)。|去除脚本、标题和回复中的脏话（适合广告主）。
sec_community|Community|Topluluk|Community|Comunidad|Communauté|Comunidade|Community|Сообщество|コミュニティ|社区
f_first_comment|Question as first comment|İlk yorum olarak soru|Frage als erster Kommentar|Pregunta como primer comentario|Question en premier commentaire|Pergunta como primeiro comentário|Domanda come primo commento|Вопрос первым комментарием|最初のコメントで質問|首条评论提问
h_first_comment|After upload, the channel asks viewers a question in the comments. YouTube doesn't allow apps to pin it; pin it in YouTube Studio if you like.|Yüklemeden sonra kanal yorumlarda izleyicilere bir soru sorar. YouTube uygulamaların sabitlemesine izin vermiyor; istersen YouTube Studio'dan sabitle.|Nach dem Upload stellt der Kanal eine Frage in den Kommentaren. Anheften geht nur im YouTube Studio.|Tras subir, el canal hace una pregunta en los comentarios. Fijarlo solo se puede en YouTube Studio.|Après la mise en ligne, la chaîne pose une question en commentaire. L'épinglage se fait dans YouTube Studio.|Após o envio, o canal faz uma pergunta nos comentários. Fixar só pelo YouTube Studio.|Dopo il caricamento il canale fa una domanda nei commenti. Fissarla si può solo in YouTube Studio.|После загрузки канал задаёт вопрос в комментариях. Закрепить можно только в YouTube Studio.|投稿後、チャンネルがコメントで質問します。固定はYouTube Studioで行ってください。|上传后频道会在评论区提问。置顶只能在 YouTube Studio 中操作。
f_auto_reply|Reply to comments automatically|Yorumlara otomatik cevap ver|Kommentare automatisch beantworten|Responder comentarios automáticamente|Répondre aux commentaires automatiquement|Responder comentários automaticamente|Rispondi ai commenti automaticamente|Отвечать на комментарии автоматически|コメントに自動返信|自动回复评论
h_auto_reply|The host answers new comments kindly. Insults, spam and swearing are skipped, never answered.|Sunucu yeni yorumlara nazikçe cevap verir. Hakaret, spam ve küfürlü yorumlar atlanır, cevaplanmaz.|Der Moderator antwortet freundlich. Beleidigungen, Spam und Schimpfwörter werden übersprungen.|El presentador responde con amabilidad. Insultos, spam y palabrotas se ignoran.|Le présentateur répond gentiment. Insultes, spam et grossièretés sont ignorés.|O apresentador responde com gentileza. Insultos, spam e palavrões são ignorados.|Il presentatore risponde gentilmente. Insulti, spam e parolacce vengono ignorati.|Ведущий вежливо отвечает. Оскорбления, спам и мат пропускаются.|ホストが丁寧に返信します。悪口・スパム・不適切な言葉は無視します。|主持人会友好地回复。辱骂、垃圾信息和脏话会被跳过。
f_reply_limit|Replies per day|Günlük cevap sayısı|Antworten pro Tag|Respuestas por día|Réponses par jour|Respostas por dia|Risposte al giorno|Ответов в день|1日の返信数|每日回复数
h_reply_limit|Each reply uses 50 YouTube quota units.|Her cevap 50 YouTube kota birimi kullanır.|Jede Antwort kostet 50 YouTube-Kontingenteinheiten.|Cada respuesta usa 50 unidades de cuota de YouTube.|Chaque réponse utilise 50 unités de quota YouTube.|Cada resposta usa 50 unidades de cota do YouTube.|Ogni risposta usa 50 unità di quota YouTube.|Каждый ответ тратит 50 единиц квоты YouTube.|返信1件でYouTubeの割り当てを50ユニット使います。|每条回复消耗 50 个 YouTube 配额单位。
st_branding|Adding logo and end card…|Logo ve kapanış kartı ekleniyor…|Logo und Abspann werden hinzugefügt…|Añadiendo logo y tarjeta final…|Ajout du logo et de la carte de fin…|Adicionando logo e cartão final…|Aggiunta di logo e scheda finale…|Добавляю логотип и заставку…|ロゴと終了カードを追加中…|正在添加标志和结尾卡片…
rep_formula|What works in this category|Bu kategoride işe yarayanlar|Was in dieser Kategorie funktioniert|Lo que funciona en esta categoría|Ce qui marche dans cette catégorie|O que funciona nesta categoria|Cosa funziona in questa categoria|Что работает в этой категории|このカテゴリで効果的なこと|这个类别的成功要素
rep_money|Monetization|Para kazanma|Monetarisierung|Monetización|Monétisation|Monetização|Monetizzazione|Монетизация|収益化|变现
ypp_title|Partner Program|Partner Programı|Partnerprogramm|Programa de socios|Programme Partenaire|Programa de Parcerias|Programma partner|Партнёрская программа|パートナープログラム|合作伙伴计划
ypp_lite|first level at {n}|ilk seviye {n}|erste Stufe bei {n}|primer nivel con {n}|premier niveau à {n}|primeiro nível com {n}|primo livello a {n}|первый уровень с {n}|最初の段階は {n}|第一级 {n}
ypp_views90|Shorts views (90 days)|Shorts izlenmesi (90 gün)|Shorts-Aufrufe (90 Tage)|vistas de Shorts (90 días)|vues Shorts (90 jours)|views de Shorts (90 dias)|visualizzazioni Shorts (90 giorni)|просмотров Shorts (90 дней)|Shorts視聴回数 (90日)|Shorts 观看次数（90 天）
warn_analytics_off|YouTube Analytics API is turned off in your Google Cloud project, so watch time and Partner Program progress can't be read. Turn it on here (Enable), then wait a few minutes: {url}|Google Cloud projende YouTube Analytics API kapalı, bu yüzden izlenme süresi ve Partner Programı ilerlemesi okunamıyor. Şuradan aç (Enable), birkaç dakika bekle: {url}|Die YouTube Analytics API ist in deinem Google-Cloud-Projekt deaktiviert, daher können Wiedergabezeit und Partnerprogramm-Fortschritt nicht gelesen werden. Hier aktivieren (Enable) und ein paar Minuten warten: {url}|La YouTube Analytics API está desactivada en tu proyecto de Google Cloud, así que no se pueden leer el tiempo de visualización ni el progreso del Programa de Socios. Actívala aquí (Enable) y espera unos minutos: {url}|L'API YouTube Analytics est désactivée dans ton projet Google Cloud : la durée de visionnage et la progression du Programme Partenaire ne peuvent pas être lues. Active-la ici (Enable) puis attends quelques minutes : {url}|A YouTube Analytics API está desativada no seu projeto do Google Cloud, então o tempo de exibição e o progresso do Programa de Parcerias não podem ser lidos. Ative aqui (Enable) e espere alguns minutos: {url}|La YouTube Analytics API è disattivata nel tuo progetto Google Cloud, quindi tempo di visualizzazione e progressi del Programma partner non sono leggibili. Attivala qui (Enable) e attendi qualche minuto: {url}|YouTube Analytics API отключён в вашем проекте Google Cloud, поэтому время просмотра и прогресс партнёрской программы недоступны. Включите его здесь (Enable) и подождите несколько минут: {url}|Google Cloud プロジェクトで YouTube Analytics API がオフのため、総再生時間とパートナープログラムの進捗を読み取れません。ここで有効化 (Enable) し、数分待ってください: {url}|你的 Google Cloud 项目中 YouTube Analytics API 未启用，因此无法读取观看时长和合作伙伴计划进度。请在此启用 (Enable) 并等待几分钟：{url}
ypp_analytics_off|Turn on YouTube Analytics API in Google Cloud to see this (details in Logs).|Bunu görmek için Google Cloud'da YouTube Analytics API'yi aç (ayrıntı Kayıtlar'da).|Aktiviere die YouTube Analytics API in Google Cloud, um dies zu sehen (Details im Protokoll).|Activa la YouTube Analytics API en Google Cloud para ver esto (detalles en Registros).|Active l'API YouTube Analytics dans Google Cloud pour voir ceci (détails dans le journal).|Ative a YouTube Analytics API no Google Cloud para ver isto (detalhes nos Registros).|Attiva la YouTube Analytics API in Google Cloud per vederlo (dettagli nei Log).|Включите YouTube Analytics API в Google Cloud, чтобы увидеть это (подробности в журнале).|表示するには Google Cloud で YouTube Analytics API を有効にしてください (詳細はログ)。|请在 Google Cloud 中启用 YouTube Analytics API 以查看此项（详情见日志）。
ypp_waiting|Progress appears after the next stats refresh.|İlerleme bir sonraki istatistik yenilemesinden sonra görünür.|Fortschritt erscheint nach dem nächsten Statistik-Update.|El progreso aparece tras la próxima actualización.|La progression apparaît après la prochaine mise à jour.|O progresso aparece após a próxima atualização.|L'avanzamento appare dopo il prossimo aggiornamento.|Прогресс появится после следующего обновления.|次の統計更新後に表示されます。|下次刷新统计后显示进度。
best_hours|Best hours|En iyi saatler|Beste Stunden|Mejores horas|Meilleures heures|Melhores horários|Ore migliori|Лучшие часы|最適な時間|最佳时段
f_schedule_publish|Prepare early, YouTube publishes on time|Önceden hazırla, YouTube zamanında yayınlasın|Früh vorbereiten, YouTube veröffentlicht pünktlich|Preparar antes, YouTube publica a la hora|Préparer en avance, YouTube publie à l'heure|Preparar antes, o YouTube publica na hora|Prepara prima, YouTube pubblica in orario|Готовить заранее, YouTube опубликует вовремя|事前に作成し、YouTubeが時間通りに公開|提前制作，YouTube 准时发布
h_schedule_publish|Videos are made up to 10 hours before each time and uploaded as scheduled. Your PC doesn't need to be on at the publish time (great for other time zones).|Videolar her saatten 10 saate kadar önce yapılır ve zamanlanmış olarak yüklenir. Yayın saatinde bilgisayarın açık olması gerekmez (farklı saat dilimleri için ideal).|Videos entstehen bis zu 10 Stunden vorher und werden geplant hochgeladen. Der PC muss zur Veröffentlichung nicht laufen.|Los vídeos se hacen hasta 10 horas antes y se suben programados. El PC no tiene que estar encendido a la hora de publicación.|Les vidéos sont faites jusqu'à 10 h avant et mises en ligne programmées. Le PC n'a pas besoin d'être allumé à l'heure de publication.|Os vídeos são feitos até 10 horas antes e enviados agendados. O PC não precisa estar ligado na hora da publicação.|I video vengono creati fino a 10 ore prima e caricati programmati. Il PC non deve essere acceso all'ora di pubblicazione.|Видео делаются до 10 часов заранее и загружаются с отложенной публикацией. ПК не обязан быть включён в момент публикации.|各時刻の最大10時間前に作成し、予約投稿します。公開時にPCが起動している必要はありません。|视频会在每个时间点前最多 10 小时制作并定时上传。发布时电脑无需开机。
st_scheduled|Scheduled on YouTube for {time}|YouTube'da {time} için zamanlandı|Auf YouTube geplant für {time}|Programado en YouTube para {time}|Programmé sur YouTube pour {time}|Agendado no YouTube para {time}|Programmato su YouTube per {time}|Запланировано на YouTube на {time}|YouTubeで {time} に予約しました|已在 YouTube 定时到 {time}
st_editing|Editing: captions, effects and sound…|Kurgu: altyazı, efekt ve ses…|Schnitt: Untertitel, Effekte und Ton…|Edición: subtítulos, efectos y sonido…|Montage : sous-titres, effets et son…|Edição: legendas, efeitos e som…|Montaggio: sottotitoli, effetti e audio…|Монтаж: субтитры, эффекты и звук…|編集中: 字幕・エフェクト・サウンド…|剪辑中：字幕、特效和声音…
st_qc|Checking the video…|Video kontrol ediliyor…|Video wird geprüft…|Revisando el video…|Vérification de la vidéo…|Verificando o vídeo…|Controllo del video…|Проверка видео…|動画をチェック中…|正在检查视频…
warn_thumb_verify|Custom thumbnails need a verified channel. Verify your phone number at youtube.com/verify, the app will try again in a week.|Özel thumbnail için kanalın doğrulanmış olması gerekiyor. youtube.com/verify adresinden telefonunu doğrula, uygulama bir hafta sonra tekrar dener.|Eigene Thumbnails brauchen einen verifizierten Kanal. Bestätige deine Telefonnummer unter youtube.com/verify, die App versucht es in einer Woche erneut.|Las miniaturas personalizadas requieren un canal verificado. Verifica tu teléfono en youtube.com/verify; la app lo intentará de nuevo en una semana.|Les miniatures personnalisées exigent une chaîne validée. Valide ton numéro sur youtube.com/verify, l'app réessaiera dans une semaine.|Miniaturas personalizadas exigem um canal verificado. Verifique seu telefone em youtube.com/verify; o app tenta de novo em uma semana.|Le miniature personalizzate richiedono un canale verificato. Verifica il telefono su youtube.com/verify, l'app riproverà tra una settimana.|Для своих значков нужен подтверждённый канал. Подтвердите номер на youtube.com/verify, приложение попробует снова через неделю.|カスタムサムネイルには確認済みチャンネルが必要です。youtube.com/verify で電話番号を確認してください。1週間後に再試行します。|自定义缩略图需要已验证的频道。请在 youtube.com/verify 验证手机号，应用将在一周后重试。
advice_new|{n} new settings suggestions|{n} yeni ayar önerisi|{n} neue Einstellungsvorschläge|{n} nuevas sugerencias de ajustes|{n} nouvelles suggestions de réglages|{n} novas sugestões de configuração|{n} nuovi suggerimenti di impostazioni|Новых предложений настроек: {n}|新しい設定の提案: {n} 件|{n} 条新的设置建议
sec_style|Style and effects|Stil ve efektler|Stil und Effekte|Estilo y efectos|Style et effets|Estilo e efeitos|Stile ed effetti|Стиль и эффекты|スタイルとエフェクト|风格与特效
rec_auto|Recommended|Önerilen|Empfohlen|Recomendado|Recommandé|Recomendado|Consigliato|Рекомендуется|おすすめ|推荐
pack_clean|Clean|Temiz|Klar|Limpio|Épuré|Limpo|Pulito|Чистый|クリーン|简洁
pack_energetic|Energetic|Enerjik|Energisch|Enérgico|Énergique|Enérgico|Energico|Энергичный|エネルギッシュ|活力
pack_neon|Neon|Neon|Neon|Neón|Néon|Neon|Neon|Неон|ネオン|霓虹
pack_cinematic|Cinematic|Sinematik|Filmisch|Cinemático|Cinématique|Cinematográfico|Cinematografico|Кинематографичный|シネマティック|电影感
pack_minimal|Minimal|Sade|Minimal|Minimalista|Minimal|Minimalista|Minimal|Минимализм|ミニマル|极简
pack_playful|Playful|Eğlenceli|Verspielt|Divertido|Ludique|Divertido|Giocoso|Игривый|ポップ|俏皮
f_style_pack|Style pack|Stil paketi|Stilpaket|Paquete de estilo|Pack de style|Pacote de estilo|Pacchetto stile|Пакет стиля|スタイルパック|风格包
h_style_pack|Colours, font, caption look, music genre and narration tone. Recommended picks one for the channel's concept.|Renkler, yazı tipi, altyazı görünümü, müzik türü ve anlatım tonu. Önerilen, kanalın konseptine göre seçer.|Farben, Schrift, Untertitel-Look, Musikgenre und Erzählton. Empfohlen wählt passend zum Kanalkonzept.|Colores, fuente, aspecto de subtítulos, género musical y tono. Recomendado elige según el concepto del canal.|Couleurs, police, look des sous-titres, genre musical et ton. Recommandé choisit selon le concept de la chaîne.|Cores, fonte, visual das legendas, gênero musical e tom. Recomendado escolhe pelo conceito do canal.|Colori, font, aspetto dei sottotitoli, genere musicale e tono. Consigliato sceglie in base al concetto del canale.|Цвета, шрифт, вид субтитров, жанр музыки и тон. «Рекомендуется» подбирает по концепции канала.|色・フォント・字幕の見た目・音楽ジャンル・語り口。おすすめはチャンネルのコンセプトから選びます。|颜色、字体、字幕样式、音乐类型和解说语气。推荐会按频道定位选择。
fx_minimal|Very little|Çok az|Sehr wenig|Muy poco|Très peu|Muito pouco|Pochissimo|Очень мало|ごく少なめ|很少
fx_low|Little|Az|Wenig|Poco|Peu|Pouco|Poco|Мало|少なめ|少
fx_balanced|Balanced|Dengeli|Ausgewogen|Equilibrado|Équilibré|Equilibrado|Bilanciato|Сбалансировано|バランス|均衡
fx_high|Intense|Yoğun|Intensiv|Intenso|Intense|Intenso|Intenso|Насыщенно|多め|丰富
f_fx_level|Stickers, effects and edits|Çıkartma, efekt ve edit oranı|Sticker, Effekte und Schnitte|Stickers, efectos y edición|Stickers, effets et montage|Figurinhas, efeitos e edição|Sticker, effetti e tagli|Стикеры, эффекты и монтаж|ステッカー・エフェクト・編集の量|贴纸、特效与剪辑强度
h_fx_level|How busy the video feels. Recommended: more for fun channels, less for serious ones like finance or tech.|Videonun ne kadar hareketli olacağı. Önerilen: eğlence kanalında daha çok, borsa veya teknoloji gibi ciddi kanalda daha az.|Wie lebhaft das Video wirkt. Empfohlen: mehr bei Fun-Kanälen, weniger bei ernsten wie Finanzen oder Technik.|Qué tan movido se siente. Recomendado: más en canales de humor, menos en serios como finanzas o tecnología.|Le niveau d'animation. Recommandé : plus pour les chaînes fun, moins pour les sérieuses (finance, tech).|Quão agitado o vídeo fica. Recomendado: mais em canais de humor, menos em sérios como finanças ou tecnologia.|Quanto è movimentato il video. Consigliato: di più per canali divertenti, meno per quelli seri come finanza o tecnologia.|Насколько динамичным будет видео. Рекомендуется: больше для развлекательных, меньше для серьёзных (финансы, техника).|動画のにぎやかさ。おすすめ: エンタメ系は多め、金融やテックなど真面目な系は少なめ。|视频的热闹程度。推荐：娱乐频道多一些，财经、科技等严肃频道少一些。
f_style_accent|Own accent colour|Kendi vurgu rengin|Eigene Akzentfarbe|Color de acento propio|Couleur d'accent perso|Cor de destaque própria|Colore d'accento|Свой акцентный цвет|独自のアクセントカラー|自定义强调色
h_style_accent|Optional, like #FFCC00. Empty = the pack's colour.|İsteğe bağlı, ör. #FFCC00. Boş = paketin rengi.|Optional, z. B. #FFCC00. Leer = Farbe des Pakets.|Opcional, p. ej. #FFCC00. Vacío = color del paquete.|Facultatif, ex. #FFCC00. Vide = couleur du pack.|Opcional, ex. #FFCC00. Vazio = cor do pacote.|Facoltativo, es. #FFCC00. Vuoto = colore del pacchetto.|Необязательно, напр. #FFCC00. Пусто = цвет пакета.|任意。例: #FFCC00。空欄 = パックの色。|可选，例如 #FFCC00。留空 = 风格包颜色。
f_editor|App's video editor|Uygulamanın video kurgusu|Video-Editor der App|Editor de video de la app|Éditeur vidéo de l'app|Editor de vídeo do app|Editor video dell'app|Видеоредактор приложения|アプリの動画編集|应用视频剪辑
h_editor|Styled captions, zooms, stickers, sound effects and music in one pass. Off = the engine's simple captions.|Stilli altyazı, zoom, çıkartma, ses efekti ve müzik tek seferde. Kapalı = motorun basit altyazısı.|Gestylte Untertitel, Zooms, Sticker, Soundeffekte und Musik in einem Durchgang. Aus = einfache Untertitel der Engine.|Subtítulos con estilo, zooms, stickers, efectos y música en un paso. Apagado = subtítulos simples del motor.|Sous-titres stylés, zooms, stickers, effets et musique en une passe. Désactivé = sous-titres simples du moteur.|Legendas estilizadas, zooms, figurinhas, efeitos e música de uma vez. Desligado = legendas simples do motor.|Sottotitoli con stile, zoom, sticker, effetti e musica in un passaggio. Spento = sottotitoli semplici del motore.|Стильные субтитры, зумы, стикеры, звуки и музыка за один проход. Выкл = простые субтитры движка.|スタイル字幕・ズーム・ステッカー・効果音・音楽を一度に。オフ = エンジンのシンプルな字幕。|一次完成样式字幕、缩放、贴纸、音效和音乐。关闭 = 引擎的简单字幕。
f_hook_intro|2-second hook|İlk 2 saniye kancası|2-Sekunden-Hook|Gancho de 2 segundos|Accroche de 2 secondes|Gancho de 2 segundos|Gancio di 2 secondi|Зацепка на 2 секунды|最初の2秒フック|前 2 秒钩子
h_hook_intro|Big text, a zoom punch and a whoosh right at the start, so people stop scrolling.|En başta büyük yazı, zoom ve whoosh sesi: izleyici kaydırmayı bıraksın.|Großer Text, Zoom und Whoosh direkt am Anfang, damit niemand weiterscrollt.|Texto grande, zoom y whoosh al inicio para que dejen de deslizar.|Grand texte, zoom et whoosh dès le début pour stopper le scroll.|Texto grande, zoom e whoosh logo no início para pararem de rolar.|Testo grande, zoom e whoosh subito all'inizio per fermare lo scroll.|Крупный текст, зум и «вжух» в начале, чтобы зритель не листал дальше.|冒頭に大きな文字・ズーム・効果音でスクロールを止めます。|开头大字、缩放和音效，让观众停止划走。
f_loop_end|Loop ending|Döngü sonu|Loop-Ende|Final en bucle|Fin en boucle|Final em loop|Finale in loop|Зацикленный финал|ループエンド|循环结尾
h_loop_end|The last sentence flows back into the first one, so the video replays seamlessly (more rewatches).|Son cümle ilk cümleye bağlanır, video fark ettirmeden baştan başlar (daha çok tekrar izlenme).|Der letzte Satz führt in den ersten zurück, das Video läuft nahtlos weiter (mehr Wiederholungen).|La última frase enlaza con la primera y el video se repite sin cortes (más repeticiones).|La dernière phrase revient à la première, la vidéo boucle sans couture (plus de revisionnages).|A última frase volta para a primeira e o vídeo se repete sem emenda (mais replays).|L'ultima frase si collega alla prima e il video riparte senza stacco (più rivisualizzazioni).|Последняя фраза переходит в первую, видео незаметно повторяется (больше пересмотров).|最後の文が最初の文につながり、自然にループします(リピート増)。|最后一句接回第一句，视频无缝重播（更多重看）。
f_stickers|Stickers on key words|Önemli kelimelerde çıkartma|Sticker bei Schlüsselwörtern|Stickers en palabras clave|Stickers sur les mots clés|Figurinhas nas palavras-chave|Sticker sulle parole chiave|Стикеры на ключевых словах|キーワードにステッカー|关键词贴纸
h_stickers|Fun emoji or GIF pop-ups that match the moment.|O ana uygun eğlenceli emoji veya GIF.|Passende Emoji- oder GIF-Einblendungen.|Emojis o GIFs divertidos según el momento.|Emojis ou GIF amusants selon le moment.|Emojis ou GIFs divertidos que combinam com o momento.|Emoji o GIF divertenti adatti al momento.|Весёлые эмодзи или GIF к моменту.|場面に合った楽しい絵文字やGIF。|贴合当下的趣味表情或 GIF。
src_emoji|Emoji (safe)|Emoji (güvenli)|Emoji (sicher)|Emoji (seguro)|Emoji (sûr)|Emoji (seguro)|Emoji (sicuro)|Эмодзи (безопасно)|絵文字 (安全)|表情（安全）
src_openverse|Openverse (CC0)|Openverse (CC0)|Openverse (CC0)|Openverse (CC0)|Openverse (CC0)|Openverse (CC0)|Openverse (CC0)|Openverse (CC0)|Openverse (CC0)|Openverse（CC0）
src_folder|My folder|Kendi klasörüm|Mein Ordner|Mi carpeta|Mon dossier|Minha pasta|La mia cartella|Моя папка|自分のフォルダー|我的文件夹
src_builtin|Built-in sounds|Hazır sesler|Eingebaute Sounds|Sonidos integrados|Sons intégrés|Sons embutidos|Suoni integrati|Встроенные звуки|内蔵サウンド|内置音效
src_freesound|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound（CC0）
f_sticker_source|Sticker source|Çıkartma kaynağı|Sticker-Quelle|Fuente de stickers|Source des stickers|Fonte das figurinhas|Fonte degli sticker|Источник стикеров|ステッカーの入手先|贴纸来源
h_sticker_source|Your folder: put GIF/PNG files in the folder chosen in Settings. Meme templates from films are copyrighted, avoid them.|Kendi klasörün: Ayarlar'da seçtiğin klasöre GIF/PNG koy. Filmlerden alınan meme şablonları telifli, kullanma.|Eigener Ordner: GIF/PNG in den Ordner aus den Einstellungen legen. Meme-Vorlagen aus Filmen sind urheberrechtlich geschützt.|Tu carpeta: pon GIF/PNG en la carpeta elegida en Ajustes. Las plantillas de memes de películas tienen copyright.|Ton dossier : mets des GIF/PNG dans le dossier choisi dans les réglages. Les mèmes tirés de films sont protégés.|Sua pasta: coloque GIF/PNG na pasta escolhida em Configurações. Memes de filmes têm direitos autorais.|La tua cartella: metti GIF/PNG nella cartella scelta nelle Impostazioni. I meme tratti da film sono protetti.|Своя папка: положите GIF/PNG в папку из настроек. Мем-шаблоны из фильмов защищены авторским правом.|自分のフォルダー: 設定で選んだフォルダーに GIF/PNG を入れます。映画のミーム素材は著作権があるので避けましょう。|我的文件夹：把 GIF/PNG 放进设置中选择的文件夹。电影截图类表情包有版权，请避免。
f_sfx|Sound effects|Ses efektleri|Soundeffekte|Efectos de sonido|Effets sonores|Efeitos sonoros|Effetti sonori|Звуковые эффекты|効果音|音效
h_sfx|Whoosh, pop, ding and more at the right moments, kept quieter than the voice.|Doğru anlarda whoosh, pop, ding gibi sesler; sesin altında kalır.|Whoosh, Pop, Ding & Co. an den richtigen Stellen, leiser als die Stimme.|Whoosh, pop, ding y más en el momento justo, por debajo de la voz.|Whoosh, pop, ding… au bon moment, sous la voix.|Whoosh, pop, ding e mais na hora certa, abaixo da voz.|Whoosh, pop, ding e altro al momento giusto, sotto la voce.|«Вжух», «поп», «динь» в нужные моменты, тише голоса.|ここぞという所で whoosh・pop・ding など。声より小さく。|在恰当时刻加入嗖、啵、叮等音效，音量低于人声。
f_sfx_source|Sound effect source|Ses efekti kaynağı|Quelle der Soundeffekte|Fuente de efectos|Source des effets|Fonte dos efeitos|Fonte degli effetti|Источник звуков|効果音の入手先|音效来源
h_sfx_source|Pixabay sounds have no API: download them from pixabay.com/sound-effects into your folder and choose My folder.|Pixabay seslerinin API'si yok: pixabay.com/sound-effects'ten indirip klasörüne koy ve Kendi klasörüm'ü seç.|Pixabay-Sounds haben keine API: von pixabay.com/sound-effects in deinen Ordner laden und Mein Ordner wählen.|Los sonidos de Pixabay no tienen API: descárgalos de pixabay.com/sound-effects a tu carpeta y elige Mi carpeta.|Les sons Pixabay n'ont pas d'API : télécharge-les depuis pixabay.com/sound-effects dans ton dossier et choisis Mon dossier.|Os sons do Pixabay não têm API: baixe de pixabay.com/sound-effects para sua pasta e escolha Minha pasta.|I suoni di Pixabay non hanno API: scaricali da pixabay.com/sound-effects nella tua cartella e scegli La mia cartella.|У звуков Pixabay нет API: скачайте их с pixabay.com/sound-effects в свою папку и выберите «Моя папка».|Pixabay の効果音には API がありません。pixabay.com/sound-effects からフォルダーに保存し「自分のフォルダー」を選んでください。|Pixabay 音效没有 API：请从 pixabay.com/sound-effects 下载到你的文件夹，并选择“我的文件夹”。
genre_auto|From the style|Stile göre|Nach Stil|Según el estilo|Selon le style|Pelo estilo|Dallo stile|По стилю|スタイルに合わせる|随风格
genre_upbeat|Upbeat|Hareketli|Fröhlich|Animada|Entraînante|Animada|Allegra|Бодрая|アップビート|欢快
genre_lofi|Lo-fi|Lo-fi|Lo-fi|Lo-fi|Lo-fi|Lo-fi|Lo-fi|Lo-fi|ローファイ|Lo-fi
genre_electronic|Electronic|Elektronik|Elektronisch|Electrónica|Électronique|Eletrônica|Elettronica|Электронная|エレクトロ|电子
genre_cinematic|Cinematic|Sinematik|Filmisch|Cinemática|Cinématique|Cinematográfica|Cinematografica|Кинематографичная|シネマティック|电影感
genre_corporate|Clean background|Sade arka plan|Dezenter Hintergrund|Fondo sobrio|Fond sobre|Fundo neutro|Sottofondo sobrio|Спокойный фон|落ち着いたBGM|简洁背景
genre_acoustic|Acoustic|Akustik|Akustisch|Acústica|Acoustique|Acústica|Acustica|Акустическая|アコースティック|原声
genre_ambient|Ambient|Ambiyans|Ambient|Ambiental|Ambiance|Ambiente|Ambient|Эмбиент|アンビエント|氛围
genre_funny|Funny|Komik|Lustig|Divertida|Drôle|Engraçada|Buffa|Забавная|コミカル|搞笑
f_music_genre|Music genre|Müzik türü|Musikgenre|Género musical|Genre musical|Gênero musical|Genere musicale|Жанр музыки|音楽ジャンル|音乐类型
h_music_genre|Used for online music and to pick from your folder (put the genre in file names, e.g. lofi_1.mp3).|Çevrim içi müzikte ve klasöründen seçerken kullanılır (dosya adına türü yaz, ör. lofi_1.mp3).|Für Online-Musik und die Auswahl aus deinem Ordner (Genre in den Dateinamen, z. B. lofi_1.mp3).|Para música online y para elegir de tu carpeta (pon el género en el nombre, p. ej. lofi_1.mp3).|Pour la musique en ligne et le choix dans ton dossier (mets le genre dans le nom, ex. lofi_1.mp3).|Para música online e para escolher da sua pasta (coloque o gênero no nome, ex. lofi_1.mp3).|Per la musica online e per scegliere dalla cartella (metti il genere nel nome, es. lofi_1.mp3).|Для онлайн-музыки и выбора из папки (жанр в имени файла, напр. lofi_1.mp3).|オンライン音楽とフォルダーからの選択に使います(ファイル名にジャンル。例: lofi_1.mp3)。|用于在线音乐及从文件夹中挑选（文件名带类型，如 lofi_1.mp3）。
f_thumbnail|Thumbnail|Thumbnail (kapak)|Thumbnail|Miniatura|Miniature|Miniatura|Miniatura|Значок (обложка)|サムネイル|缩略图
h_thumbnail|A frame with the hook text in your style. Needs a phone-verified channel to upload.|Kanca yazısıyla stiline uygun bir kare. Yüklemek için kanalın telefonla doğrulanmış olması gerekir.|Ein Bild mit dem Hook-Text in deinem Stil. Zum Hochladen muss der Kanal per Telefon verifiziert sein.|Un fotograma con el texto gancho en tu estilo. Para subirla el canal debe estar verificado por teléfono.|Une image avec le texte d'accroche dans ton style. La chaîne doit être validée par téléphone.|Um quadro com o texto do gancho no seu estilo. O canal precisa estar verificado por telefone.|Un fotogramma con il testo gancio nel tuo stile. Serve un canale verificato via telefono.|Кадр с текстом-зацепкой в вашем стиле. Для загрузки канал должен быть подтверждён по телефону.|フック文字入りのスタイル付きフレーム。アップロードには電話確認済みチャンネルが必要。|带钩子文字的风格化画面。上传需要手机验证过的频道。
f_video_qc|Check the video before upload|Yüklemeden önce videoyu kontrol et|Video vor dem Upload prüfen|Revisar el video antes de subir|Vérifier la vidéo avant l'envoi|Verificar o vídeo antes de enviar|Controlla il video prima del caricamento|Проверять видео перед загрузкой|アップロード前に動画をチェック|上传前检查视频
h_video_qc|Looks for black or frozen picture, long silence and length problems. A video with problems waits for your approval.|Siyah veya donmuş görüntü, uzun sessizlik ve süre sorunlarına bakar. Sorunlu video senin onayını bekler.|Sucht schwarzes oder eingefrorenes Bild, lange Stille und Längenprobleme. Ein Video mit Problemen wartet auf deine Freigabe.|Busca imagen negra o congelada, silencios largos y problemas de duración. Un video con problemas espera tu aprobación.|Cherche image noire ou figée, longs silences et problèmes de durée. Une vidéo à problème attend ton accord.|Procura imagem preta ou congelada, silêncio longo e problemas de duração. Um vídeo com problema aguarda sua aprovação.|Cerca immagine nera o bloccata, silenzi lunghi e problemi di durata. Un video con problemi attende la tua approvazione.|Ищет чёрный или застывший кадр, долгую тишину и проблемы длины. Видео с проблемами ждёт вашего одобрения.|黒画面・静止画・長い無音・長さの問題を確認。問題があれば承認待ちになります。|检查黑屏、画面冻结、长时间静音和时长问题。有问题的视频会等待你审核。
preview_style|Preview the style|Stili önizle|Stil-Vorschau|Previsualizar estilo|Aperçu du style|Pré-visualizar estilo|Anteprima stile|Предпросмотр стиля|スタイルをプレビュー|预览风格
music_openverse|Free online (CC0)|Ücretsiz çevrim içi (CC0)|Kostenlos online (CC0)|Gratis en línea (CC0)|Gratuit en ligne (CC0)|Grátis online (CC0)|Gratis online (CC0)|Бесплатно онлайн (CC0)|無料オンライン (CC0)|免费在线（CC0）
music_freesound|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound (CC0)|Freesound（CC0）
f_music_cc_by|Also allow credit-required music|Kaynak gösterilen müziğe de izin ver|Auch Musik mit Namensnennung|Permitir también música con atribución|Autoriser aussi la musique avec crédit|Permitir também música com crédito|Consenti anche musica con attribuzione|Разрешить музыку с указанием автора|クレジット表記が必要な音楽も許可|也允许需署名的音乐
h_music_cc_by|CC-BY tracks: the credit line is added to the description automatically. Off = only CC0 and public domain (safest).|CC-BY parçalar: kaynak satırı açıklamaya otomatik eklenir. Kapalı = sadece CC0 ve kamu malı (en güvenli).|CC-BY-Titel: Die Namensnennung kommt automatisch in die Beschreibung. Aus = nur CC0 und gemeinfrei (am sichersten).|Pistas CC-BY: el crédito se añade solo a la descripción. Apagado = solo CC0 y dominio público (lo más seguro).|Titres CC-BY : le crédit est ajouté à la description. Désactivé = uniquement CC0 et domaine public (le plus sûr).|Faixas CC-BY: o crédito vai para a descrição automaticamente. Desligado = só CC0 e domínio público (mais seguro).|Brani CC-BY: il credito viene aggiunto alla descrizione. Spento = solo CC0 e pubblico dominio (più sicuro).|Треки CC-BY: строка с автором добавляется в описание. Выкл = только CC0 и общественное достояние (безопаснее).|CC-BY 曲: クレジットは説明欄に自動追加。オフ = CC0 とパブリックドメインのみ(最も安全)。|CC-BY 曲目：署名会自动加到简介。关闭 = 仅 CC0 和公有领域（最安全）。
f_description|Channel description|Kanal açıklaması|Kanalbeschreibung|Descripción del canal|Description de la chaîne|Descrição do canal|Descrizione del canale|Описание канала|チャンネル説明|频道简介
h_description|What the channel is about. Filled from YouTube automatically; used by Best settings.|Kanalın ne hakkında olduğu. YouTube'dan otomatik dolar, En iyi ayarlar bunu kullanır.|Worum es im Kanal geht. Wird von YouTube übernommen; Beste Einstellungen nutzt es.|De qué trata el canal. Se rellena desde YouTube; lo usan los Mejores ajustes.|Le sujet de la chaîne. Rempli depuis YouTube ; utilisé par Meilleurs réglages.|Sobre o que é o canal. Preenchido do YouTube; usado em Melhores configurações.|Di cosa parla il canale. Compilato da YouTube; usato da Impostazioni migliori.|О чём канал. Заполняется из YouTube; используется в «Лучших настройках».|チャンネルの内容。YouTube から自動入力され、ベスト設定で使います。|频道内容。自动从 YouTube 读取，供“最佳设置”使用。
sec_media|Sound effects, music and stickers|Ses efekti, müzik ve çıkartmalar|Soundeffekte, Musik und Sticker|Efectos, música y stickers|Effets sonores, musique et stickers|Efeitos, música e figurinhas|Effetti, musica e sticker|Звуки, музыка и стикеры|効果音・音楽・ステッカー|音效、音乐与贴纸
h_freesound|Optional. freesound.org → sign up → API keys (free). Only CC0 sounds are used.|İsteğe bağlı. freesound.org → kayıt ol → API keys (ücretsiz). Sadece CC0 sesler kullanılır.|Optional. freesound.org → registrieren → API keys (kostenlos). Nur CC0-Sounds werden genutzt.|Opcional. freesound.org → regístrate → API keys (gratis). Solo se usan sonidos CC0.|Facultatif. freesound.org → inscription → API keys (gratuit). Seuls les sons CC0 sont utilisés.|Opcional. freesound.org → cadastre-se → API keys (grátis). Só sons CC0 são usados.|Facoltativo. freesound.org → registrati → API keys (gratis). Solo suoni CC0.|Необязательно. freesound.org → регистрация → API keys (бесплатно). Используются только звуки CC0.|任意。freesound.org → 登録 → API keys(無料)。CC0 の音だけを使います。|可选。freesound.org → 注册 → API keys（免费）。只使用 CC0 声音。
f_sfx_folder|My sound effects folder|Ses efekti klasörüm|Mein Soundeffekt-Ordner|Mi carpeta de efectos|Mon dossier d'effets|Minha pasta de efeitos|La mia cartella effetti|Моя папка со звуками|自分の効果音フォルダー|我的音效文件夹
h_sfx_folder|For example sounds downloaded from Pixabay. Put the kind in the file name: whoosh, pop, ding, boom, rise, click.|Ör. Pixabay'den indirdiğin sesler. Dosya adına türünü yaz: whoosh, pop, ding, boom, rise, click.|Z. B. von Pixabay geladene Sounds. Art in den Dateinamen: whoosh, pop, ding, boom, rise, click.|P. ej. sonidos de Pixabay. Pon el tipo en el nombre: whoosh, pop, ding, boom, rise, click.|Ex. sons téléchargés sur Pixabay. Mets le type dans le nom : whoosh, pop, ding, boom, rise, click.|Ex. sons baixados do Pixabay. Coloque o tipo no nome: whoosh, pop, ding, boom, rise, click.|Es. suoni scaricati da Pixabay. Metti il tipo nel nome: whoosh, pop, ding, boom, rise, click.|Например, звуки с Pixabay. Тип в имени файла: whoosh, pop, ding, boom, rise, click.|例: Pixabay の効果音。ファイル名に種類を: whoosh, pop, ding, boom, rise, click。|例如从 Pixabay 下载的音效。文件名写类型：whoosh、pop、ding、boom、rise、click。
f_gif_folder|My stickers folder|Çıkartma klasörüm|Mein Sticker-Ordner|Mi carpeta de stickers|Mon dossier de stickers|Minha pasta de figurinhas|La mia cartella sticker|Моя папка стикеров|自分のステッカーフォルダー|我的贴纸文件夹
h_gif_folder|GIF or PNG files you may use. A word in the file name helps the match (e.g. money.gif).|Kullanma iznin olan GIF veya PNG dosyaları. Dosya adındaki kelime eşleşmeye yardım eder (ör. money.gif).|GIF- oder PNG-Dateien, die du nutzen darfst. Ein Wort im Dateinamen hilft (z. B. money.gif).|Archivos GIF o PNG que puedas usar. Una palabra en el nombre ayuda (p. ej. money.gif).|Fichiers GIF ou PNG autorisés. Un mot dans le nom aide (ex. money.gif).|Arquivos GIF ou PNG que você pode usar. Uma palavra no nome ajuda (ex. money.gif).|File GIF o PNG che puoi usare. Una parola nel nome aiuta (es. money.gif).|GIF или PNG, которые можно использовать. Слово в имени помогает (напр. money.gif).|使用許可のある GIF/PNG。ファイル名の単語でマッチします(例: money.gif)。|你有权使用的 GIF 或 PNG。文件名中的词有助匹配（如 money.gif）。
f_send_reports|Send daily stats to the developer|Günlük istatistikleri geliştiriciye gönder|Tägliche Statistik an den Entwickler senden|Enviar estadísticas diarias al desarrollador|Envoyer les stats quotidiennes au développeur|Enviar estatísticas diárias ao desenvolvedor|Invia statistiche giornaliere allo sviluppatore|Отправлять дневную статистику разработчику|毎日の統計を開発者に送る|每天向开发者发送统计
h_send_reports|With a GitHub token: after each daily report, a stats summary (numbers and settings only, no keys or comments) goes to the repo's Issues with the label "report". Note: Issues of a public repo are public.|GitHub token ile: her günlük rapordan sonra bir istatistik özeti (sadece sayılar ve ayarlar, anahtar veya yorum yok) repodaki Issues'a "report" etiketiyle gider. Not: herkese açık repodaki Issues herkese açıktır.|Mit GitHub-Token: nach jedem Tagesbericht geht eine Statistik-Zusammenfassung (nur Zahlen und Einstellungen) mit dem Label „report“ an die Issues. Hinweis: Issues eines öffentlichen Repos sind öffentlich.|Con token de GitHub: tras cada informe diario se envía un resumen (solo números y ajustes) a Issues con la etiqueta "report". Nota: los Issues de un repo público son públicos.|Avec un jeton GitHub : après chaque rapport, un résumé (chiffres et réglages seulement) part dans les Issues avec le label « report ». Note : les Issues d'un dépôt public sont publiques.|Com token do GitHub: após cada relatório diário, um resumo (só números e configurações) vai para Issues com a etiqueta "report". Obs.: Issues de repositório público são públicas.|Con token GitHub: dopo ogni report un riepilogo (solo numeri e impostazioni) va negli Issues con l'etichetta "report". Nota: gli Issues di un repo pubblico sono pubblici.|С токеном GitHub: после каждого отчёта сводка (только цифры и настройки) уходит в Issues с меткой «report». Важно: Issues публичного репозитория видны всем.|GitHub トークンがあれば、毎日のレポート後に統計の要約(数値と設定のみ)を "report" ラベルで Issues に送ります。公開リポジトリの Issues は公開されます。|有 GitHub 令牌时：每次日报后把统计摘要（仅数字和设置）以 "report" 标签发到 Issues。注意：公开仓库的 Issues 是公开的。
best_thinking|Thinking…|Düşünüyorum…|Denke nach…|Pensando…|Réflexion…|Pensando…|Ci penso…|Думаю…|考え中…|思考中…
best_already|Your settings already match the best settings. 👍|Ayarların zaten en iyi ayarlarla aynı. 👍|Deine Einstellungen sind schon optimal. 👍|Tus ajustes ya son los mejores. 👍|Tes réglages sont déjà optimaux. 👍|Suas configurações já são as melhores. 👍|Le tue impostazioni sono già le migliori. 👍|Ваши настройки уже лучшие. 👍|すでにベスト設定です。👍|你的设置已经是最佳。👍
best_intro|Suggested changes for your country, niche, channel description and results so far. Untick a group to skip it, lock a group so it is never changed. You can still edit everything later.|Ülkene, konuna, kanal açıklamana ve şimdiye kadarki sonuçlara göre önerilen değişiklikler. Bir grubu atlamak için işaretini kaldır, hiç değişmesin istersen kilitle. Sonra her şeyi yine düzenleyebilirsin.|Vorschläge für dein Land, deine Nische, die Kanalbeschreibung und bisherige Ergebnisse. Haken entfernen zum Überspringen, sperren damit eine Gruppe nie geändert wird. Alles bleibt später änderbar.|Cambios sugeridos según tu país, nicho, descripción y resultados. Desmarca un grupo para omitirlo o bloquéalo para que nunca cambie. Luego puedes editar todo.|Changements suggérés selon ton pays, ta niche, la description et tes résultats. Décoche un groupe pour l'ignorer, verrouille-le pour qu'il ne change jamais. Tout reste modifiable.|Mudanças sugeridas para seu país, nicho, descrição e resultados. Desmarque um grupo para pular, bloqueie para nunca mudar. Tudo continua editável.|Modifiche suggerite per paese, nicchia, descrizione e risultati. Togli la spunta per saltare un gruppo, bloccalo perché non cambi mai. Puoi sempre modificare tutto.|Предложения по стране, теме, описанию канала и результатам. Снимите галочку, чтобы пропустить группу, или заблокируйте её. Всё можно изменить позже.|国・ジャンル・チャンネル説明・これまでの結果に基づく提案です。グループのチェックを外すとスキップ、ロックすると今後変更されません。後で自由に編集できます。|根据你的国家、领域、频道简介和已有结果给出的建议。取消勾选可跳过某组，锁定则永不更改。之后仍可随时编辑。
adv_g_schedule|Schedule|Zamanlama|Zeitplan|Horario|Planning|Agenda|Orari|Расписание|スケジュール|时间安排
adv_g_content|Content|İçerik|Inhalt|Contenido|Contenu|Conteúdo|Contenuti|Контент|コンテンツ|内容
adv_g_voice|Host and voice|Sunucu ve ses|Moderator und Stimme|Presentador y voz|Présentateur et voix|Apresentador e voz|Presentatore e voce|Ведущий и голос|ホストと声|主持人与声音
adv_g_style|Style|Stil|Stil|Estilo|Style|Estilo|Stile|Стиль|スタイル|风格
adv_g_sound|Sound and music|Ses ve müzik|Ton und Musik|Sonido y música|Son et musique|Som e música|Audio e musica|Звук и музыка|サウンドと音楽|声音与音乐
adv_g_visuals|Visuals|Görsel|Bild|Visuales|Visuels|Visual|Immagini|Визуал|ビジュアル|画面
adv_g_quality|Quality and safety|Kalite ve güvenlik|Qualität und Sicherheit|Calidad y seguridad|Qualité et sécurité|Qualidade e segurança|Qualità e sicurezza|Качество и безопасность|品質と安全|质量与安全
adv_g_growth|Growth|Büyüme|Wachstum|Crecimiento|Croissance|Crescimento|Crescita|Рост|成長|增长
adv_lock|Lock|Kilitle|Sperren|Bloquear|Verrouiller|Bloquear|Blocca|Блок|ロック|锁定
best_apply|Apply selected|Seçilenleri uygula|Auswahl anwenden|Aplicar seleccionados|Appliquer la sélection|Aplicar selecionados|Applica selezionati|Применить выбранное|選択を適用|应用所选
best_applied|{n} settings changed and saved.|{n} ayar değişti ve kaydedildi.|{n} Einstellungen geändert und gespeichert.|{n} ajustes cambiados y guardados.|{n} réglages modifiés et enregistrés.|{n} configurações alteradas e salvas.|{n} impostazioni modificate e salvate.|Изменено и сохранено настроек: {n}.|{n} 件の設定を変更して保存しました。|已更改并保存 {n} 项设置。
cancel|Cancel|Vazgeç|Abbrechen|Cancelar|Annuler|Cancelar|Annulla|Отмена|キャンセル|取消
r_country|Best for viewers in {region}.|{region} izleyicisi için en iyisi.|Am besten für Zuschauer in {region}.|Lo mejor para espectadores en {region}.|Idéal pour les spectateurs en {region}.|Melhor para espectadores em {region}.|Ideale per spettatori in {region}.|Лучше всего для зрителей в {region}.|{region} の視聴者に最適。|最适合 {region} 的观众。
r_best_hours|The hours your videos grew fastest.|Videolarının en hızlı büyüdüğü saatler.|Die Stunden, in denen deine Videos am schnellsten wuchsen.|Las horas en que tus videos crecieron más rápido.|Les heures où tes vidéos ont le plus vite progressé.|Os horários em que seus vídeos cresceram mais rápido.|Le ore in cui i tuoi video sono cresciuti di più.|Часы, когда ваши видео росли быстрее всего.|動画が最も伸びた時間帯。|你的视频增长最快的时段。
r_publish|YouTube publishes on time even if your PC is off.|Bilgisayar kapalı olsa da YouTube zamanında yayınlar.|YouTube veröffentlicht pünktlich, auch wenn der PC aus ist.|YouTube publica a tiempo aunque el PC esté apagado.|YouTube publie à l'heure même PC éteint.|O YouTube publica no horário mesmo com o PC desligado.|YouTube pubblica in orario anche a PC spento.|YouTube опубликует вовремя, даже если ПК выключен.|PC がオフでも YouTube が時間通りに公開。|即使电脑关机，YouTube 也会按时发布。
r_auto_times|Enough data to learn the best hours.|En iyi saatleri öğrenmeye yetecek veri var.|Genug Daten, um die besten Zeiten zu lernen.|Hay datos suficientes para aprender las mejores horas.|Assez de données pour apprendre les meilleures heures.|Dados suficientes para aprender os melhores horários.|Dati sufficienti per imparare le ore migliori.|Достаточно данных, чтобы найти лучшие часы.|最適な時間を学ぶのに十分なデータがあります。|已有足够数据学习最佳时段。
r_len_default|35-50 seconds works for most niches.|35-50 saniye çoğu konu için iyi çalışır.|35-50 Sekunden passen für die meisten Nischen.|35-50 segundos funcionan en la mayoría de nichos.|35-50 secondes conviennent à la plupart des niches.|35-50 segundos funcionam na maioria dos nichos.|35-50 secondi vanno bene per quasi tutte le nicchie.|35-50 секунд подходят большинству тем.|多くのジャンルで 35〜50 秒が効果的。|35-50 秒适合大多数领域。
r_len_short|Viewers watch only {pct}% on average, shorter videos keep them.|İzleyiciler ortalama sadece %{pct} izliyor, kısa videolar daha iyi tutar.|Zuschauer sehen im Schnitt nur {pct} %, kürzere Videos halten sie.|Ven solo el {pct}% de media; videos más cortos los retienen.|Les spectateurs regardent {pct} % en moyenne : des vidéos plus courtes les retiennent.|Assistem só {pct}% em média; vídeos mais curtos seguram mais.|Guardano in media solo il {pct}%: video più brevi li trattengono.|В среднем досматривают {pct}%, короткие видео удержат лучше.|平均視聴率は {pct}% のみ。短い動画の方が離脱しにくい。|观众平均只看 {pct}%，更短的视频更留人。
r_len_keep|Viewers watch {pct}% on average, keep this length.|İzleyiciler ortalama %{pct} izliyor, bu uzunluk iyi.|Zuschauer sehen im Schnitt {pct} %, Länge beibehalten.|Ven el {pct}% de media; mantén esta duración.|Les spectateurs regardent {pct} % en moyenne : garde cette durée.|Assistem {pct}% em média; mantenha essa duração.|Guardano in media il {pct}%: mantieni questa durata.|В среднем досматривают {pct}%, оставьте длину.|平均視聴率 {pct}%。この長さを維持。|观众平均观看 {pct}%，保持这个时长。
r_keep_voice|Keeps the channel's current voice.|Kanalın şu anki sesini korur.|Behält die aktuelle Stimme des Kanals.|Mantiene la voz actual del canal.|Garde la voix actuelle de la chaîne.|Mantém a voz atual do canal.|Mantiene la voce attuale del canale.|Сохраняет текущий голос канала.|現在の声を維持します。|保留频道当前的声音。
r_energy|Fits the {pack} style.|{pack} stiline uyar.|Passt zum Stil {pack}.|Encaja con el estilo {pack}.|Va avec le style {pack}.|Combina com o estilo {pack}.|Si adatta allo stile {pack}.|Подходит к стилю «{pack}».|{pack} スタイルに合います。|契合“{pack}”风格。
r_voice_auto|The best voice for the language and gender.|Dil ve cinsiyet için en iyi ses.|Die beste Stimme für Sprache und Geschlecht.|La mejor voz para el idioma y el género.|La meilleure voix pour la langue et le genre.|A melhor voz para o idioma e o gênero.|La voce migliore per lingua e genere.|Лучший голос для языка и пола.|言語と性別に最適な声。|最适合该语言和性别的声音。
r_pack|Matches the channel's concept.|Kanalın konseptine uyar.|Passt zum Kanalkonzept.|Encaja con el concepto del canal.|Correspond au concept de la chaîne.|Combina com o conceito do canal.|Adatto al concetto del canale.|Соответствует концепции канала.|チャンネルのコンセプトに合います。|符合频道定位。
r_fx|Recommended for this concept: {level}.|Bu konsept için önerilen: {level}.|Empfohlen für dieses Konzept: {level}.|Recomendado para este concepto: {level}.|Recommandé pour ce concept : {level}.|Recomendado para este conceito: {level}.|Consigliato per questo concetto: {level}.|Рекомендуется для этой концепции: {level}.|このコンセプトのおすすめ: {level}。|此定位推荐：{level}。
r_captions|2-5 word captions keep viewers reading.|2-5 kelimelik altyazılar izleyiciyi tutar.|2-5-Wort-Untertitel halten die Zuschauer.|Subtítulos de 2-5 palabras retienen al público.|Des sous-titres de 2-5 mots retiennent l'attention.|Legendas de 2-5 palavras prendem a atenção.|Sottotitoli da 2-5 parole tengono l'attenzione.|Субтитры по 2-5 слов удерживают внимание.|2〜5語の字幕で見続けてもらえます。|2-5 词的字幕更能留住观众。
r_music_own|Your licensed music folder.|Kullanma iznin olan müzik klasörün.|Dein lizenzierter Musikordner.|Tu carpeta de música con licencia.|Ton dossier de musique sous licence.|Sua pasta de músicas licenciadas.|La tua cartella di musica con licenza.|Ваша папка с лицензионной музыкой.|使用許可のある音楽フォルダー。|你已获授权的音乐文件夹。
r_music_free|Free CC0 / public domain music, no copyright risk.|Ücretsiz CC0 / kamu malı müzik, telif riski yok.|Kostenlose CC0-/gemeinfreie Musik ohne Urheberrechtsrisiko.|Música CC0 / dominio público gratis, sin riesgo de copyright.|Musique CC0 / domaine public gratuite, sans risque.|Música CC0 / domínio público grátis, sem risco de direitos.|Musica CC0 / pubblico dominio gratis, senza rischi.|Бесплатная музыка CC0 / общественное достояние, без риска.|無料の CC0・パブリックドメイン音楽。著作権リスクなし。|免费 CC0 / 公有领域音乐，无版权风险。
r_genre|From the style: {genre}.|Stile göre: {genre}.|Aus dem Stil: {genre}.|Según el estilo: {genre}.|Selon le style : {genre}.|Pelo estilo: {genre}.|Dallo stile: {genre}.|По стилю: {genre}.|スタイルから: {genre}。|按风格：{genre}。
r_sfx|Small sound effects keep the pace up.|Küçük ses efektleri tempoyu canlı tutar.|Kleine Soundeffekte halten das Tempo hoch.|Pequeños efectos mantienen el ritmo.|De petits effets gardent le rythme.|Pequenos efeitos mantêm o ritmo.|Piccoli effetti mantengono il ritmo.|Небольшие звуки держат темп.|小さな効果音でテンポを保ちます。|小音效保持节奏。
r_sfx_safe|Safe sounds with no copyright risk.|Telif riski olmayan güvenli sesler.|Sichere Sounds ohne Urheberrechtsrisiko.|Sonidos seguros sin riesgo de copyright.|Sons sûrs, sans risque de droits.|Sons seguros, sem risco de direitos.|Suoni sicuri senza rischi di copyright.|Безопасные звуки без риска.|著作権リスクのない安全な音。|安全、无版权风险的声音。
r_editor|Styled captions, zooms and stickers.|Stilli altyazı, zoom ve çıkartmalar.|Gestylte Untertitel, Zooms und Sticker.|Subtítulos con estilo, zooms y stickers.|Sous-titres stylés, zooms et stickers.|Legendas estilizadas, zooms e figurinhas.|Sottotitoli con stile, zoom e sticker.|Стильные субтитры, зумы и стикеры.|スタイル字幕・ズーム・ステッカー。|样式字幕、缩放和贴纸。
r_stickers|Emoji pop-ups on key words.|Önemli kelimelerde emoji.|Emojis bei Schlüsselwörtern.|Emojis en palabras clave.|Des emojis sur les mots clés.|Emojis nas palavras-chave.|Emoji sulle parole chiave.|Эмодзи на ключевых словах.|キーワードに絵文字。|关键词弹出表情。
r_sticker_src|Free emoji (Apache 2.0), no copyright risk.|Ücretsiz emoji (Apache 2.0), telif riski yok.|Kostenlose Emojis (Apache 2.0) ohne Risiko.|Emojis gratis (Apache 2.0), sin riesgo.|Emojis gratuits (Apache 2.0), sans risque.|Emojis grátis (Apache 2.0), sem risco.|Emoji gratis (Apache 2.0), senza rischi.|Бесплатные эмодзи (Apache 2.0), без риска.|無料絵文字 (Apache 2.0)。リスクなし。|免费表情（Apache 2.0），无风险。
r_hook|The first 2 seconds decide if people keep watching.|İlk 2 saniye izleyicinin kalıp kalmayacağını belirler.|Die ersten 2 Sekunden entscheiden, ob man weiterschaut.|Los primeros 2 segundos deciden si siguen viendo.|Les 2 premières secondes décident de la suite.|Os 2 primeiros segundos decidem se continuam vendo.|I primi 2 secondi decidono se si continua a guardare.|Первые 2 секунды решают, будут ли смотреть дальше.|最初の2秒で見続けるかが決まります。|前 2 秒决定观众是否继续看。
r_loop|A seamless loop raises rewatches.|Kesintisiz döngü tekrar izlenmeyi artırır.|Ein nahtloser Loop erhöht Wiederholungen.|Un bucle sin cortes aumenta las repeticiones.|Une boucle sans couture augmente les revisionnages.|Um loop contínuo aumenta os replays.|Un loop senza stacchi aumenta le rivisualizzazioni.|Бесшовный цикл повышает пересмотры.|自然なループでリピートが増えます。|无缝循环提升重看率。
r_match|Footage that fits each sentence.|Her cümleye uyan görüntü.|Bilder passend zu jedem Satz.|Imágenes acordes a cada frase.|Des images adaptées à chaque phrase.|Imagens que combinam com cada frase.|Immagini adatte a ogni frase.|Кадры к каждой фразе.|各文に合う映像。|每句话配合适画面。
r_thumb|A branded thumbnail for search and the channel page.|Arama ve kanal sayfası için markalı bir kapak.|Ein Marken-Thumbnail für Suche und Kanalseite.|Una miniatura con tu marca para la búsqueda y el canal.|Une miniature à ta marque pour la recherche et la chaîne.|Uma miniatura com sua marca para busca e canal.|Una miniatura con il tuo brand per ricerca e canale.|Фирменный значок для поиска и страницы канала.|検索とチャンネルページ用のブランドサムネイル。|用于搜索和频道页的品牌缩略图。
r_watermark|Brand recognition.|Marka bilinirliği.|Wiedererkennung der Marke.|Reconocimiento de marca.|Reconnaissance de la marque.|Reconhecimento da marca.|Riconoscibilità del brand.|Узнаваемость бренда.|ブランドの認知。|品牌辨识度。
r_outro|Asks viewers to subscribe.|İzleyiciyi abone olmaya davet eder.|Lädt zum Abonnieren ein.|Invita a suscribirse.|Invite à s'abonner.|Convida a se inscrever.|Invita a iscriversi.|Призывает подписаться.|チャンネル登録を促します。|邀请观众订阅。
r_fact|No wrong facts.|Yanlış bilgi olmasın.|Keine falschen Fakten.|Sin datos falsos.|Pas de fausses infos.|Sem fatos errados.|Niente fatti sbagliati.|Никаких ошибок в фактах.|誤情報を防ぎます。|避免错误信息。
r_quality|Weak scripts get rewritten.|Zayıf metinler yeniden yazılır.|Schwache Skripte werden umgeschrieben.|Los guiones flojos se reescriben.|Les scripts faibles sont réécrits.|Roteiros fracos são reescritos.|I testi deboli vengono riscritti.|Слабые тексты переписываются.|弱い台本は書き直されます。|较弱的脚本会被重写。
r_research|Learn from similar hits.|Benzer başarılı videolardan öğrenir.|Lernt von ähnlichen Hits.|Aprende de éxitos similares.|Apprend des succès similaires.|Aprende com sucessos parecidos.|Impara da successi simili.|Учится на похожих хитах.|似たヒット動画から学びます。|向类似爆款学习。
r_qc|No broken videos online.|Bozuk video yayına çıkmaz.|Keine kaputten Videos online.|Ningún video roto en línea.|Aucune vidéo cassée en ligne.|Nenhum vídeo quebrado no ar.|Nessun video difettoso online.|Никаких битых видео в сети.|壊れた動画を公開しません。|不会上线损坏的视频。
r_profanity|Advertiser-friendly.|Reklamveren dostu.|Werbefreundlich.|Apto para anunciantes.|Adapté aux annonceurs.|Amigável para anunciantes.|Adatto agli inserzionisti.|Подходит рекламодателям.|広告主に優しい。|对广告主友好。
r_series|Turns hits into a Part 2.|Tutan videoları 2. bölüme çevirir.|Macht aus Hits einen Teil 2.|Convierte éxitos en una Parte 2.|Transforme les succès en Partie 2.|Transforma sucessos em Parte 2.|Trasforma i successi in una Parte 2.|Превращает хиты во вторую часть.|ヒット動画をパート2に。|把爆款做成第 2 集。
r_first_comment|Starts the conversation.|Sohbeti başlatır.|Startet die Unterhaltung.|Inicia la conversación.|Lance la conversation.|Começa a conversa.|Avvia la conversazione.|Начинает обсуждение.|会話のきっかけを作ります。|开启讨论。
r_ai|AI: {text}|Yapay zekâ: {text}|KI: {text}|IA: {text}|IA : {text}|IA: {text}|IA: {text}|ИИ: {text}|AI: {text}|AI：{text}
tab_calendar|Calendar|Takvim|Kalender|Calendario|Calendrier|Calendário|Calendario|Календарь|カレンダー|日历
tab_comments|Comments|Yorumlar|Kommentare|Comentarios|Commentaires|Comentários|Commenti|Комментарии|コメント|评论
tab_analytics|Analytics|Analiz|Analyse|Análisis|Analyses|Análises|Analisi|Аналитика|分析|分析
vg_all|All|Tümü|Alle|Todos|Tous|Todos|Tutti|Все|すべて|全部
vg_public|Public|Herkese açık|Öffentlich|Públicos|Publiques|Públicos|Pubblici|Публичные|公開|公开
vg_scheduled|Scheduled|Planlanmış|Geplant|Programados|Planifiées|Agendados|Programmati|Запланированные|予約済み|已预定
vg_private|Private|Gizli|Privat|Privados|Privées|Privados|Privati|Скрытые|非公開|私享
vg_review|Waiting for approval|Onay bekleyen|Warten auf Freigabe|Esperando aprobación|En attente|Aguardando aprovação|In attesa di approvazione|Ждут одобрения|承認待ち|待审核
vg_other|Other|Diğer|Andere|Otros|Autres|Outros|Altri|Другие|その他|其他
videos_hint14|Only public videos are analysed.|Sadece herkese açık videolar analiz edilir.|Nur öffentliche Videos werden analysiert.|Solo se analizan los vídeos públicos.|Seules les vidéos publiques sont analysées.|Só vídeos públicos são analisados.|Si analizzano solo i video pubblici.|Анализируются только публичные видео.|分析対象は公開動画のみです。|仅分析公开视频。
edit|Edit|Düzenle|Bearbeiten|Editar|Modifier|Editar|Modifica|Изменить|編集|编辑
retry|Retry|Tekrar dene|Erneut|Reintentar|Réessayer|Tentar de novo|Riprova|Повторить|再試行|重试
delay_1h|+1 hour|+1 saat|+1 Stunde|+1 hora|+1 heure|+1 hora|+1 ora|+1 час|+1時間|+1 小时
cal_cancel|Cancel|İptal|Abbrechen|Cancelar|Annuler|Cancelar|Annulla|Отменить|キャンセル|取消
confirm_cancel|Cancel this? A scheduled YouTube video goes back to private.|İptal edilsin mi? Planlanmış YouTube videosu gizliye döner.|Abbrechen? Ein geplantes YouTube-Video wird wieder privat.|¿Cancelar? Un vídeo programado vuelve a privado.|Annuler ? Une vidéo planifiée redevient privée.|Cancelar? Um vídeo agendado volta a ser privado.|Annullare? Un video programmato torna privato.|Отменить? Запланированное видео станет скрытым.|キャンセルしますか？予約動画は非公開に戻ります。|确定取消？已预定的视频将改回私享。
cal_hint|Next 7 days: upload slots, scheduled videos, approvals, other platforms and the job queue.|Önümüzdeki 7 gün: yükleme saatleri, planlanmış videolar, onaylar, diğer platformlar ve iş kuyruğu.|Nächste 7 Tage: Upload-Zeiten, geplante Videos, Freigaben, andere Plattformen und Warteschlange.|Próximos 7 días: horarios, vídeos programados, aprobaciones, otras plataformas y cola.|7 prochains jours : créneaux, vidéos planifiées, validations, autres plateformes et file.|Próximos 7 dias: horários, vídeos agendados, aprovações, outras plataformas e fila.|Prossimi 7 giorni: orari, video programmati, approvazioni, altre piattaforme e coda.|Ближайшие 7 дней: слоты, запланированные видео, одобрения, платформы и очередь.|今後7日間：投稿枠・予約動画・承認・他プラットフォーム・ジョブ。|未来 7 天：上传时段、预定视频、审核、其他平台和任务队列。
cal_skip|Skip / resume slot|Saati atla / geri al|Termin aus / an|Saltar / reanudar|Sauter / reprendre|Pular / retomar|Salta / riprendi|Пропустить / вернуть|スキップ/再開|跳过/恢复
minutes_short|min|dk|Min.|min|min|min|min|мин|分|分钟
hours_short|h|sa|Std.|h|h|h|h|ч|時間|小时
priority_up|Priority up|Öne al|Priorität hoch|Subir prioridad|Priorité +|Prioridade +|Priorità su|Повысить приоритет|優先度を上げる|提高优先级
make_long_now|Make a long video|Uzun video yap|Langes Video erstellen|Crear vídeo largo|Créer une vidéo longue|Criar vídeo longo|Crea video lungo|Сделать длинное видео|長尺動画を作成|制作长视频
clip_from_file|Clips from a long video…|Uzun videodan klip…|Clips aus langem Video…|Clips de un vídeo largo…|Clips depuis une vidéo longue…|Clipes de um vídeo longo…|Clip da un video lungo…|Клипы из длинного видео…|長尺動画からクリップ…|从长视频剪辑…
clips_started|Started. The clips will wait in Videos for your approval.|Başladı. Klipler Videolar sekmesinde onayını bekleyecek.|Gestartet. Die Clips warten unter Videos auf Freigabe.|Iniciado. Los clips esperarán tu aprobación en Vídeos.|Lancé. Les clips attendront ta validation dans Vidéos.|Iniciado. Os clipes aguardarão sua aprovação em Vídeos.|Avviato. Le clip attendono l'approvazione in Video.|Запущено. Клипы будут ждать одобрения во вкладке Видео.|開始しました。クリップは動画タブで承認待ちになります。|已开始。片段会在视频页等待审核。
news_now|Check news|Haberleri tara|Nachrichten prüfen|Revisar noticias|Vérifier l'actu|Ver notícias|Controlla notizie|Проверить новости|ニュース確認|查看新闻
cal_when_aud|Time (audience)|Saat (izleyici)|Zeit (Publikum)|Hora (audiencia)|Heure (public)|Hora (público)|Ora (pubblico)|Время (зрители)|時刻（視聴者）|时间（观众）
cal_when_local|Time (this PC)|Saat (bu PC)|Zeit (dieser PC)|Hora (este PC)|Heure (ce PC)|Hora (este PC)|Ora (questo PC)|Время (этот ПК)|時刻（このPC）|时间（本机）
cal_in|Opens in|Açılmasına|Öffnet in|Se abre en|Ouvre dans|Abre em|Apre tra|Откроется через|公開まで|距公开
cal_kind|Type|Tür|Art|Tipo|Type|Tipo|Tipo|Тип|種類|类型
cal_slot|Upload slot|Yükleme saati|Upload-Termin|Horario|Créneau|Horário|Orario|Слот загрузки|投稿枠|上传时段
cal_job|Job|İş|Aufgabe|Tarea|Tâche|Tarefa|Attività|Задача|ジョブ|任务
cal_planned|planned|planlı|geplant|previsto|prévu|previsto|previsto|запланировано|予定|计划中
cal_skipped|skipped|atlandı|ausgelassen|omitido|sauté|pulado|saltato|пропущен|スキップ|已跳过
cal_delayed|delayed|ertelendi|verschoben|retrasado|reporté|adiado|posticipato|отложен|延期|已推迟
cal_queued|in queue|sırada|in Warteschlange|en cola|en file|na fila|in coda|в очереди|待機中|排队中
yt_scheduled|scheduled on YouTube|YouTube'da planlandı|auf YouTube geplant|programado en YouTube|planifiée sur YouTube|agendado no YouTube|programmato su YouTube|запланировано на YouTube|YouTubeで予約済み|已在 YouTube 预定
select_row|Select a row first.|Önce bir satır seç.|Wähle zuerst eine Zeile.|Selecciona una fila.|Sélectionne une ligne.|Selecione uma linha.|Seleziona una riga.|Сначала выбери строку.|先に行を選んでください。|请先选择一行。
only_slots|This works on upload slots and scheduled videos.|Bu, yükleme saatlerinde ve planlanmış videolarda çalışır.|Das geht bei Upload-Terminen und geplanten Videos.|Funciona con horarios y vídeos programados.|Fonctionne sur les créneaux et vidéos planifiées.|Funciona em horários e vídeos agendados.|Funziona con orari e video programmati.|Работает для слотов и запланированных видео.|投稿枠と予約動画で使えます。|适用于上传时段和预定视频。
kind_long|Long|Uzun|Lang|Largo|Long|Longo|Lungo|Длинное|長尺|长视频
kind_teaser|Teaser|Teaser|Teaser|Teaser|Teaser|Teaser|Teaser|Тизер|ティーザー|预告
kind_thumb|Thumbnail|Kapak|Thumbnail|Miniatura|Miniature|Miniatura|Miniatura|Обложка|サムネ|封面
kind_clip|Clip|Klip|Clip|Clip|Clip|Clipe|Clip|Клип|クリップ|片段
status_interrupted|Interrupted (will resume)|Yarıda kaldı (devam edecek)|Unterbrochen (geht weiter)|Interrumpido (seguirá)|Interrompu (reprendra)|Interrompido (vai continuar)|Interrotto (riprenderà)|Прервано (продолжится)|中断（再開します）|已中断（将继续）
status_waiting|Waits for the long video|Uzun videoyu bekliyor|Wartet auf langes Video|Espera al vídeo largo|Attend la vidéo longue|Aguarda o vídeo longo|Attende il video lungo|Ждёт длинное видео|長尺動画待ち|等待长视频
status_cancelled|Cancelled|İptal edildi|Abgebrochen|Cancelado|Annulé|Cancelado|Annullato|Отменено|キャンセル済み|已取消
job_longform|long video|uzun video|langes Video|vídeo largo|vidéo longue|vídeo longo|video lungo|длинное видео|長尺動画|长视频
job_news|news|haber|Nachrichten|noticias|actualités|notícias|notizie|новости|ニュース|新闻
job_clips|clips|klipler|Clips|clips|clips|clipes|clip|клипы|クリップ|片段
job_publish|other platforms|diğer platformlar|andere Plattformen|otras plataformas|autres plateformes|outras plataformas|altre piattaforme|другие платформы|他のプラットフォーム|其他平台
job_rerender|re-render|yeniden üretim|neu erstellen|volver a crear|recréer|recriar|ricrea|пересоздание|再レンダリング|重新渲染
job_thumbs|thumbnails|kapak görselleri|Thumbnails|miniaturas|miniatures|miniaturas|miniature|обложки|サムネイル|封面
job_weekly|weekly report|haftalık rapor|Wochenbericht|informe semanal|rapport hebdo|relatório semanal|report settimanale|недельный отчёт|週間レポート|周报
cm_inbox|Comment inbox|Yorum kutusu|Kommentar-Eingang|Bandeja de comentarios|Boîte des commentaires|Caixa de comentários|Casella commenti|Входящие комментарии|コメント受信箱|评论收件箱
cm_author|Author|Yazan|Autor|Autor|Auteur|Autor|Autore|Автор|投稿者|作者
cm_comment|Comment|Yorum|Kommentar|Comentario|Commentaire|Comentário|Commento|Комментарий|コメント|评论
cm_category|Type|Tür|Art|Tipo|Type|Tipo|Tipo|Тип|種類|类型
cm_draft|Reply draft (you can edit it):|Cevap taslağı (düzenleyebilirsin):|Antwortentwurf (bearbeitbar):|Borrador de respuesta (editable):|Brouillon de réponse (modifiable) :|Rascunho de resposta (editável):|Bozza di risposta (modificabile):|Черновик ответа (можно править):|返信の下書き（編集可）：|回复草稿（可编辑）：
cm_send|Send reply|Cevabı gönder|Antwort senden|Enviar respuesta|Envoyer|Enviar resposta|Invia risposta|Отправить ответ|返信を送信|发送回复
cm_send_failed|Reply not sent (quota or connection).|Cevap gönderilemedi (kota veya bağlantı).|Antwort nicht gesendet (Kontingent/Verbindung).|Respuesta no enviada (cuota o conexión).|Réponse non envoyée (quota ou connexion).|Resposta não enviada (cota ou conexão).|Risposta non inviata (quota o connessione).|Ответ не отправлен (квота или связь).|返信できませんでした（割り当て/接続）。|回复未发送（配额或连接）。
cm_to_faq|Save as FAQ|SSS'ye kaydet|Als FAQ speichern|Guardar como FAQ|Enregistrer en FAQ|Salvar como FAQ|Salva come FAQ|В частые вопросы|FAQに保存|存为常见问题
cm_hint|Nothing is sent without your OK unless auto-reply is on.|Otomatik cevap kapalıyken onayın olmadan hiçbir şey gönderilmez.|Ohne Auto-Antwort wird nichts ohne dein OK gesendet.|Sin respuesta automática, nada se envía sin tu OK.|Sans réponse auto, rien n'est envoyé sans ton accord.|Sem resposta automática, nada é enviado sem seu OK.|Senza risposta automatica nulla parte senza il tuo OK.|Без автоответа ничего не уходит без твоего OK.|自動返信オフなら承認なしに送信しません。|未开启自动回复时，不经你同意不会发送。
cm_ideas|Video ideas from viewers|İzleyicilerden video fikirleri|Videoideen von Zuschauern|Ideas de los espectadores|Idées des spectateurs|Ideias dos espectadores|Idee dagli spettatori|Идеи от зрителей|視聴者からのアイデア|观众的视频点子
cm_idea|Idea|Fikir|Idee|Idea|Idée|Ideia|Idea|Идея|アイデア|点子
cm_idea_to_topic|Add to topics|Konulara ekle|Zu Themen|Añadir a temas|Ajouter aux sujets|Adicionar aos temas|Aggiungi agli argomenti|В темы|トピックに追加|加入话题
cm_question|Question|Soru|Frage|Pregunta|Question|Pergunta|Domanda|Вопрос|質問|问题
cm_answer|Answer|Cevap|Antwort|Respuesta|Réponse|Resposta|Risposta|Ответ|回答|回答
cm_flagged|flagged|işaretlendi|markiert|marcado|signalé|marcado|segnalato|отмечен|フラグ付き|已标记
cm_held|hidden for review|incelemeye alındı|zur Prüfung verborgen|retenido|masqué|retido|trattenuto|скрыт на проверку|保留中|已暂扣
cm_pending|draft ready|taslak hazır|Entwurf bereit|borrador listo|brouillon prêt|rascunho pronto|bozza pronta|черновик готов|下書きあり|草稿就绪
cat_question|Question|Soru|Frage|Pregunta|Question|Pergunta|Domanda|Вопрос|質問|提问
cat_praise|Praise|Övgü|Lob|Elogio|Éloge|Elogio|Elogio|Похвала|称賛|称赞
cat_criticism|Criticism|Eleştiri|Kritik|Crítica|Critique|Crítica|Critica|Критика|批判|批评
cat_spam|Spam|Spam|Spam|Spam|Spam|Spam|Spam|Спам|スパム|垃圾
cat_abuse|Abuse|Hakaret|Beleidigung|Insulto|Insulte|Ofensa|Insulto|Оскорбление|誹謗|辱骂
cat_suggestion|Suggestion|Öneri|Vorschlag|Sugerencia|Suggestion|Sugestão|Suggerimento|Предложение|提案|建议
cat_other|Other|Diğer|Andere|Otro|Autre|Outro|Altro|Другое|その他|其他
cat_own|Own|Kendi|Eigene|Propio|Moi|Próprio|Proprio|Свой|自分|自己
an_health|Channel health|Kanal sağlığı|Kanalgesundheit|Salud del canal|Santé de la chaîne|Saúde do canal|Salute del canale|Здоровье канала|チャンネルの健康度|频道健康度
an_send_weekly|Send weekly report now|Haftalık raporu şimdi gönder|Wochenbericht jetzt senden|Enviar informe semanal|Envoyer le rapport hebdo|Enviar relatório semanal|Invia report settimanale|Отправить недельный отчёт|週間レポートを送信|立即发送周报
an_ctr_note|Note: YouTube's API does not give thumbnail impressions or click-through rate (CTR), so A/B tests compare views per hour. CTR is visible only in YouTube Studio.|Not: YouTube API kapak gösterim sayısını ve tıklama oranını (TO/CTR) vermiyor; bu yüzden A/B testleri saatlik izlenmeyi karşılaştırır. CTR'yi sadece YouTube Studio'da görebilirsin.|Hinweis: Die YouTube-API liefert keine Impressionen oder Klickrate (CTR); A/B-Tests vergleichen Aufrufe pro Stunde. CTR nur in YouTube Studio.|Nota: la API de YouTube no da impresiones ni CTR; las pruebas A/B comparan vistas por hora. El CTR solo se ve en YouTube Studio.|Note : l'API YouTube ne fournit ni impressions ni CTR ; les tests A/B comparent les vues par heure. Le CTR n'est visible que dans YouTube Studio.|Nota: a API do YouTube não dá impressões nem CTR; os testes A/B comparam visualizações por hora. CTR só no YouTube Studio.|Nota: l'API di YouTube non fornisce impressioni né CTR; i test A/B confrontano le visualizzazioni orarie. Il CTR è solo in YouTube Studio.|API YouTube не отдаёт показы и CTR, поэтому A/B-тесты сравнивают просмотры в час. CTR виден только в YouTube Studio.|YouTube APIはインプレッションとクリック率(CTR)を提供しないため、A/Bテストは1時間あたりの再生数で比較します。CTRはYouTube Studioでのみ確認できます。|注意：YouTube API 不提供展示次数和点击率 (CTR)，A/B 测试比较每小时观看。CTR 仅在 YouTube 工作室可见。
an_compare|Comparisons (public videos)|Karşılaştırma (açık videolar)|Vergleiche (öffentlich)|Comparaciones (públicos)|Comparaisons (publiques)|Comparações (públicos)|Confronti (pubblici)|Сравнения (публичные)|比較（公開動画）|对比（公开视频）
an_by_format|Format|Format|Format|Formato|Format|Formato|Formato|Формат|形式|形式
an_by_weekday|Weekday|Gün|Wochentag|Día|Jour|Dia|Giorno|День|曜日|星期
an_by_kind|Type|Tür|Art|Tipo|Type|Tipo|Tipo|Тип|種類|类型
an_by_source|Idea source|Fikir kaynağı|Ideenquelle|Fuente|Source|Fonte|Fonte|Источник идеи|ネタ元|点子来源
an_group|Group|Grup|Gruppe|Grupo|Groupe|Grupo|Gruppo|Группа|グループ|分组
an_vph|Views/hour|İzlenme/saat|Aufrufe/Std.|Vistas/hora|Vues/heure|Views/hora|Visual./ora|Просм./ч|再生/時|观看/小时
an_ab|A/B tests|A/B testleri|A/B-Tests|Pruebas A/B|Tests A/B|Testes A/B|Test A/B|A/B-тесты|A/Bテスト|A/B 测试
an_result|Result|Sonuç|Ergebnis|Resultado|Résultat|Resultado|Risultato|Итог|結果|结果
ab_running_a|testing A|A deneniyor|A läuft|probando A|test A|testando A|test A|тест A|A をテスト中|测试 A 中
ab_running_b|testing B|B deneniyor|B läuft|probando B|test B|testando B|test B|тест B|B をテスト中|测试 B 中
an_competitors|Competitors (public data)|Rakipler (açık veri)|Konkurrenz (öffentlich)|Competidores (datos públicos)|Concurrents (données publiques)|Concorrentes (dados públicos)|Concorrenti (dati pubblici)|Конкуренты (открытые данные)|競合（公開データ）|竞争对手（公开数据）
an_avg_views|Typical views|Tipik izlenme|Typische Aufrufe|Vistas típicas|Vues typiques|Views típicas|Visual. tipiche|Типичные просмотры|典型的な再生数|典型观看
an_top_video|Top video|En iyi video|Top-Video|Mejor vídeo|Meilleure vidéo|Melhor vídeo|Video migliore|Лучшее видео|トップ動画|最佳视频
an_competitors_hint|Add channel ids or @handles in the channel settings.|Kanal ayarlarına kanal kimliği veya @kullanıcı adı ekle.|Kanal-IDs oder @Handles in den Kanaleinstellungen eintragen.|Añade ids o @handles en los ajustes del canal.|Ajoute des id ou @handles dans les réglages de la chaîne.|Adicione ids ou @handles nas configurações do canal.|Aggiungi id o @handle nelle impostazioni del canale.|Добавь id или @handle в настройках канала.|チャンネル設定にIDか@ハンドルを追加。|在频道设置中添加频道 ID 或 @handle。
an_platforms|Other platforms|Diğer platformlar|Andere Plattformen|Otras plataformas|Autres plateformes|Outras plataformas|Altre piattaforme|Другие платформы|他のプラットフォーム|其他平台
an_platform|Platform|Platform|Plattform|Plataforma|Plateforme|Plataforma|Piattaforma|Платформа|プラットフォーム|平台
hp_growth|Growth|Büyüme|Wachstum|Crecimiento|Croissance|Crescimento|Crescita|Рост|成長|增长
hp_retention|Retention|İzlenme süresi|Bindung|Retención|Rétention|Retenção|Fidelizzazione|Удержание|維持率|留存
hp_consistency|Consistency|Düzen|Regelmäßigkeit|Constancia|Régularité|Constância|Costanza|Регулярность|継続性|稳定性
hp_engagement|Engagement|Etkileşim|Interaktion|Interacción|Engagement|Engajamento|Coinvolgimento|Вовлечённость|エンゲージメント|互动
hp_subscribers|Subscribers|Abone|Abonnenten|Suscriptores|Abonnés|Inscritos|Iscritti|Подписчики|登録者|订阅
hp_reliability|Reliability|Güvenilirlik|Zuverlässigkeit|Fiabilidad|Fiabilité|Confiabilidade|Affidabilità|Надёжность|安定稼働|可靠性
pub_queued|queued|sırada|wartet|en cola|en file|na fila|in coda|в очереди|待機|排队
pub_uploading|uploading|yükleniyor|lädt hoch|subiendo|envoi|enviando|caricamento|загрузка|アップロード中|上传中
pub_processing|processing|işleniyor|Verarbeitung|procesando|traitement|processando|elaborazione|обработка|処理中|处理中
pub_scheduled|scheduled|planlandı|geplant|programado|planifié|agendado|programmato|запланировано|予約済み|已预定
pub_live|live|yayında|online|publicado|en ligne|no ar|online|опубликовано|公開中|已发布
pub_rejected|not posted|gönderilmedi|nicht gepostet|no publicado|non publié|não publicado|non pubblicato|не опубликовано|投稿されず|未发布
pub_failed|failed|başarısız|fehlgeschlagen|falló|échec|falhou|fallito|ошибка|失敗|失败
pub_cancelled|cancelled|iptal|abgebrochen|cancelado|annulé|cancelado|annullato|отменено|キャンセル|已取消
ed_terms|Stock search words|Stok arama kelimeleri|Stock-Suchwörter|Palabras de búsqueda|Mots de recherche|Palavras de busca|Parole di ricerca|Слова для поиска|素材検索ワード|素材搜索词
ed_keep|(keep)|(aynı kalsın)|(beibehalten)|(mantener)|(garder)|(manter)|(mantieni)|(как есть)|（変更なし）|（保持）
ed_length|Length|Süre|Länge|Duración|Durée|Duração|Durata|Длина|長さ|时长
ed_save_render|Save and make again|Kaydet ve yeniden üret|Speichern und neu erstellen|Guardar y crear de nuevo|Enregistrer et recréer|Salvar e criar de novo|Salva e ricrea|Сохранить и пересоздать|保存して作り直す|保存并重新制作
ed_started|The video is being made again; it will wait for your approval.|Video yeniden üretiliyor; onayını bekleyecek.|Das Video wird neu erstellt und wartet auf Freigabe.|El vídeo se está creando de nuevo; esperará tu aprobación.|La vidéo est recréée ; elle attendra ta validation.|O vídeo está sendo refeito; vai aguardar sua aprovação.|Il video viene ricreato; attenderà l'approvazione.|Видео пересоздаётся и будет ждать одобрения.|動画を作り直しています。承認待ちになります。|视频正在重新制作，将等待你审核。
edit_only_waiting|Only videos that are not online yet can be edited.|Sadece henüz yayında olmayan videolar düzenlenebilir.|Nur noch nicht veröffentlichte Videos sind bearbeitbar.|Solo se editan vídeos aún no publicados.|Seules les vidéos pas encore en ligne sont modifiables.|Só vídeos ainda não publicados podem ser editados.|Si modificano solo i video non ancora online.|Изменять можно только неопубликованные видео.|未公開の動画のみ編集できます。|只能编辑尚未上线的视频。
retry_not_possible|Only failed, cancelled or rejected videos can be retried.|Sadece başarısız, iptal veya reddedilen videolar tekrar denenebilir.|Nur fehlgeschlagene, abgebrochene oder abgelehnte Videos.|Solo vídeos fallidos, cancelados o rechazados.|Seulement les vidéos échouées, annulées ou refusées.|Só vídeos com falha, cancelados ou rejeitados.|Solo video falliti, annullati o rifiutati.|Повторить можно только неудачные, отменённые или отклонённые.|失敗・キャンセル・却下の動画のみ再試行できます。|只能重试失败、取消或拒绝的视频。
sec_profile|Profile and brand|Profil ve marka|Profil und Marke|Perfil y marca|Profil et marque|Perfil e marca|Profilo e brand|Профиль и бренд|プロフィールとブランド|资料与品牌
f_tone|Tone|Ton|Ton|Tono|Ton|Tom|Tono|Тон|トーン|语气
tone_auto|From the style|Stile göre|Aus dem Stil|Según el estilo|Selon le style|Pelo estilo|Dallo stile|По стилю|スタイルから|按风格
tone_educational|Educational|Eğitici|Lehrreich|Educativo|Éducatif|Educativo|Educativo|Обучающий|教育的|教育
tone_fun|Fun|Eğlenceli|Lustig|Divertido|Fun|Divertido|Divertente|Весёлый|楽しい|有趣
tone_formal|Formal|Resmi|Förmlich|Formal|Formel|Formal|Formale|Официальный|フォーマル|正式
tone_friendly|Friendly|Samimi|Freundlich|Cercano|Amical|Amigável|Amichevole|Дружелюбный|フレンドリー|亲切
f_custom_instr|Your rules for the AI|Yapay zekâ için kuralların|Deine Regeln für die KI|Tus reglas para la IA|Tes règles pour l'IA|Suas regras para a IA|Le tue regole per l'IA|Твои правила для ИИ|AIへのルール|给 AI 的规则
h_custom_instr|e.g. "always end with a question", "no jokes about politics"|ör. "hep soruyla bitir", "siyaset şakası yok"|z. B. "immer mit Frage enden"|p. ej. "termina siempre con una pregunta"|ex. « finis toujours par une question »|ex. "sempre termine com uma pergunta"|es. "chiudi sempre con una domanda"|напр. «всегда заканчивай вопросом»|例：「必ず質問で締める」|例如“结尾总是提问”
f_banned|Banned words and topics|Yasaklı kelime ve konular|Verbotene Wörter/Themen|Palabras y temas prohibidos|Mots et sujets interdits|Palavras e temas proibidos|Parole e temi vietati|Запретные слова и темы|禁止ワード・話題|禁用词和话题
h_banned|Comma separated. The AI avoids them; videos containing them wait for approval.|Virgülle ayır. Yapay zekâ bunlardan kaçınır; içeren video onay bekler.|Kommagetrennt. Videos damit warten auf Freigabe.|Separadas por comas. Si aparecen, el vídeo espera aprobación.|Séparés par des virgules. Sinon la vidéo attend validation.|Separadas por vírgula. Se aparecerem, o vídeo aguarda aprovação.|Separati da virgole. Se compaiono il video attende.|Через запятую. Видео с ними ждёт одобрения.|カンマ区切り。含む動画は承認待ちに。|逗号分隔。包含它们的视频需审核。
f_brand_color|Brand colour|Marka rengi|Markenfarbe|Color de marca|Couleur de marque|Cor da marca|Colore del brand|Цвет бренда|ブランドカラー|品牌色
f_brand_logo|Own logo file (PNG)|Kendi logo dosyan (PNG)|Eigene Logo-Datei (PNG)|Logo propio (PNG)|Logo perso (PNG)|Logo próprio (PNG)|Logo personale (PNG)|Свой логотип (PNG)|ロゴファイル (PNG)|自定义标志 (PNG)
f_brand_font|Brand font file (TTF/OTF)|Marka yazı tipi (TTF/OTF)|Marken-Schrift (TTF/OTF)|Fuente de marca (TTF/OTF)|Police de marque (TTF/OTF)|Fonte da marca (TTF/OTF)|Font del brand (TTF/OTF)|Шрифт бренда (TTF/OTF)|ブランドフォント (TTF/OTF)|品牌字体 (TTF/OTF)
f_intro_clip|Intro video file|Giriş videosu|Intro-Video|Vídeo de intro|Vidéo d'intro|Vídeo de abertura|Video intro|Видео-интро|イントロ動画|片头视频
f_outro_clip|Outro video file|Bitiş videosu|Outro-Video|Vídeo de cierre|Vidéo de fin|Vídeo de encerramento|Video outro|Видео-аутро|アウトロ動画|片尾视频
h_file_path|Full path to the file; empty = automatic.|Dosyanın tam yolu; boş = otomatik.|Voller Pfad; leer = automatisch.|Ruta completa; vacío = automático.|Chemin complet ; vide = auto.|Caminho completo; vazio = automático.|Percorso completo; vuoto = automatico.|Полный путь; пусто = авто.|フルパス。空欄で自動。|完整路径；留空为自动。
sec_captions|Captions|Altyazı|Untertitel|Subtítulos|Sous-titres|Legendas|Sottotitoli|Субтитры|字幕|字幕
f_caption_font|Caption font file|Altyazı yazı tipi|Untertitel-Schrift|Fuente de subtítulos|Police des sous-titres|Fonte da legenda|Font sottotitoli|Шрифт субтитров|字幕フォント|字幕字体
f_caption_color|Caption colour|Altyazı rengi|Untertitelfarbe|Color de subtítulos|Couleur des sous-titres|Cor da legenda|Colore sottotitoli|Цвет субтитров|字幕の色|字幕颜色
f_caption_outline|Outline colour|Kenar rengi|Randfarbe|Color del borde|Couleur du contour|Cor do contorno|Colore contorno|Цвет обводки|縁取りの色|描边颜色
f_caption_size|Caption size|Altyazı boyutu|Untertitelgröße|Tamaño|Taille|Tamanho|Dimensione|Размер|字幕サイズ|字幕大小
f_caption_hl|Highlight|Vurgulama|Hervorhebung|Resaltado|Surlignage|Destaque|Evidenziazione|Выделение|ハイライト|高亮
hl_keyword|Key words|Önemli kelimeler|Schlüsselwörter|Palabras clave|Mots clés|Palavras-chave|Parole chiave|Ключевые слова|キーワード|关键词
hl_word|Spoken word (karaoke)|Söylenen kelime (karaoke)|Gesprochenes Wort (Karaoke)|Palabra hablada (karaoke)|Mot prononcé (karaoké)|Palavra falada (karaokê)|Parola detta (karaoke)|Произносимое слово (караоке)|話している単語（カラオケ）|当前词（卡拉OK）
hl_none|None|Yok|Keine|Ninguno|Aucun|Nenhum|Nessuno|Нет|なし|无
f_caption_pos|Position|Konum|Position|Posición|Position|Posição|Posizione|Положение|位置|位置
auto|Automatic|Otomatik|Automatisch|Automático|Automatique|Automático|Automatico|Авто|自動|自动
sec_policy|Originality and policy|Özgünlük ve kurallar|Originalität und Richtlinien|Originalidad y políticas|Originalité et règles|Originalidade e políticas|Originalità e regole|Оригинальность и правила|オリジナリティとポリシー|原创与政策
f_originality|Originality check|Özgünlük kontrolü|Originalitätsprüfung|Control de originalidad|Contrôle d'originalité|Checagem de originalidade|Controllo originalità|Проверка оригинальности|オリジナリティ確認|原创检查
h_originality|Compares script, pictures and music with your last videos; repeats are re-planned or wait for approval.|Metni, görüntüyü ve müziği son videolarla karşılaştırır; tekrarlar yeniden planlanır veya onay bekler.|Vergleicht Text, Bild und Musik mit den letzten Videos.|Compara guion, imagen y música con tus últimos vídeos.|Compare texte, images et musique aux dernières vidéos.|Compara roteiro, imagem e música com os últimos vídeos.|Confronta testo, immagini e musica con gli ultimi video.|Сравнивает текст, картинку и музыку с последними видео.|台本・映像・音楽を最近の動画と比較します。|将脚本、画面和音乐与最近的视频比较。
f_sensitive|Careful on sensitive topics|Hassas konularda dikkat|Vorsicht bei heiklen Themen|Cuidado con temas sensibles|Prudence sur sujets sensibles|Cuidado com temas sensíveis|Attenzione ai temi delicati|Осторожно с чувствительными темами|センシティブな話題に注意|敏感话题谨慎
h_sensitive|Health, money, legal and news: no host character, a short note is added, and you approve first.|Sağlık, para, hukuk ve haber: sunucu karakteri kullanılmaz, kısa not eklenir, önce sen onaylarsın.|Gesundheit, Geld, Recht, News: kein Host, Hinweis, Freigabe zuerst.|Salud, dinero, legal y noticias: sin personaje, nota breve y aprobación.|Santé, argent, droit, actu : sans personnage, note, validation.|Saúde, dinheiro, jurídico e notícias: sem personagem, nota e aprovação.|Salute, soldi, legge, notizie: niente personaggio, nota e approvazione.|Здоровье, деньги, право, новости: без ведущего, с пометкой и одобрением.|健康・お金・法律・ニュース：キャラなし、注記付き、承認制。|健康、金钱、法律、新闻：不用主持人角色，加提示并需审核。
f_approve_first|Approve the first videos|İlk videoları onayla|Erste Videos freigeben|Aprobar los primeros vídeos|Valider les premières vidéos|Aprovar os primeiros vídeos|Approva i primi video|Одобрять первые видео|最初の動画を承認|先审核前几个视频
h_approve_first|The first N videos of a new channel always wait for you; 0 = off.|Yeni kanalın ilk N videosu hep seni bekler; 0 = kapalı.|Die ersten N Videos warten immer auf dich; 0 = aus.|Los primeros N vídeos esperan siempre; 0 = no.|Les N premières vidéos t'attendent ; 0 = non.|Os primeiros N vídeos sempre aguardam; 0 = desligado.|I primi N video aspettano sempre; 0 = no.|Первые N видео всегда ждут тебя; 0 = выкл.|新チャンネルの最初のN本は常に承認待ち。0でオフ。|新频道前 N 个视频总需审核；0 = 关闭。
f_ab_titles|A/B title test|A/B başlık testi|A/B-Titeltest|Prueba A/B de título|Test A/B du titre|Teste A/B de título|Test A/B titolo|A/B-тест заголовка|タイトルA/Bテスト|标题 A/B 测试
f_ab_thumbs|A/B thumbnail test|A/B kapak testi|A/B-Thumbnailtest|Prueba A/B de miniatura|Test A/B de miniature|Teste A/B de miniatura|Test A/B miniatura|A/B-тест обложки|サムネA/Bテスト|封面 A/B 测试
h_ab|If version A is below your average after the test time, B is tried; the better one stays.|A sürümü test süresinde ortalamanın altındaysa B denenir; iyi olan kalır.|Liegt A unter dem Schnitt, wird B probiert; das bessere bleibt.|Si A queda bajo tu media se prueba B; queda el mejor.|Si A est sous ta moyenne, B est testé ; le meilleur reste.|Se A ficar abaixo da média, B é testado; fica o melhor.|Se A è sotto la media si prova B; resta il migliore.|Если A ниже среднего, пробуется B; остаётся лучший.|Aが平均未満ならBを試し、良い方を残します。|若 A 低于平均则试 B，保留更好的。
sec_long|Long videos|Uzun videolar|Lange Videos|Vídeos largos|Vidéos longues|Vídeos longos|Video lunghi|Длинные видео|長尺動画|长视频
f_longform|Weekly long video|Haftalık uzun video|Wöchentliches langes Video|Vídeo largo semanal|Vidéo longue hebdo|Vídeo longo semanal|Video lungo settimanale|Длинное видео раз в неделю|毎週の長尺動画|每周长视频
h_longform|Chaptered 16:9 video with transitions, chapters and its own thumbnail.|Bölümlü 16:9 video: geçişler, bölüm zamanları ve kendi kapağı.|Kapitel-Video 16:9 mit Übergängen und Thumbnail.|Vídeo 16:9 con capítulos, transiciones y miniatura.|Vidéo 16:9 à chapitres, transitions et miniature.|Vídeo 16:9 com capítulos, transições e miniatura.|Video 16:9 a capitoli con transizioni e miniatura.|Видео 16:9 с главами, переходами и обложкой.|チャプター付き16:9動画（トランジション・サムネ付き）。|分章节 16:9 视频，含转场和封面。
f_long_minutes|Length (minutes)|Süre (dakika)|Länge (Minuten)|Duración (min)|Durée (min)|Duração (min)|Durata (min)|Длина (мин)|長さ（分）|时长（分钟）
f_long_day|Day|Gün|Tag|Día|Jour|Dia|Giorno|День|曜日|日期
f_long_time|Time|Saat|Uhrzeit|Hora|Heure|Hora|Ora|Время|時刻|时间
day_mon|Monday|Pazartesi|Montag|Lunes|Lundi|Segunda|Lunedì|Понедельник|月曜|周一
day_tue|Tuesday|Salı|Dienstag|Martes|Mardi|Terça|Martedì|Вторник|火曜|周二
day_wed|Wednesday|Çarşamba|Mittwoch|Miércoles|Mercredi|Quarta|Mercoledì|Среда|水曜|周三
day_thu|Thursday|Perşembe|Donnerstag|Jueves|Jeudi|Quinta|Giovedì|Четверг|木曜|周四
day_fri|Friday|Cuma|Freitag|Viernes|Vendredi|Sexta|Venerdì|Пятница|金曜|周五
day_sat|Saturday|Cumartesi|Samstag|Sábado|Samedi|Sábado|Sabato|Суббота|土曜|周六
day_sun|Sunday|Pazar|Sonntag|Domingo|Dimanche|Domingo|Domenica|Воскресенье|日曜|周日
f_teaser|Teaser Short|Teaser Short|Teaser-Short|Short de avance|Short teaser|Short teaser|Short teaser|Тизер-Short|ティーザーShort|预告短片
h_teaser|A 30-60 s cut with its own hook that points to the full video.|Tam videoya yönlendiren kendi kancalı 30-60 sn kesit.|30-60 s Ausschnitt mit eigenem Hook und Link.|Corte de 30-60 s con gancho propio y enlace.|Extrait de 30-60 s avec accroche et lien.|Corte de 30-60 s com gancho e link.|Estratto di 30-60 s con gancio e link.|Отрывок 30-60 с со своим крючком и ссылкой.|独自フック付き30〜60秒の切り抜き（本編へ誘導）。|30-60 秒带钩子的片段，引导看完整视频。
f_clips_per_long|Clips from each long video|Her uzun videodan klip|Clips pro langem Video|Clips por vídeo largo|Clips par vidéo longue|Clipes por vídeo longo|Clip per video lungo|Клипов из длинного видео|長尺動画ごとのクリップ|每个长视频的片段
sec_news|News|Haberler|Nachrichten|Noticias|Actualités|Notícias|Notizie|Новости|ニュース|新闻
f_news|News Shorts|Haber Shorts|News-Shorts|Shorts de noticias|Shorts d'actu|Shorts de notícias|Shorts di notizie|Новостные Shorts|ニュースShorts|新闻短片
h_news|Only stories confirmed by 2+ reliable sources, in your own words, with sources; you always approve.|Sadece 2+ güvenilir kaynağın doğruladığı haberler, kendi cümlelerinle ve kaynaklı; hep sen onaylarsın.|Nur von 2+ seriösen Quellen bestätigt, eigene Worte, mit Quellen; Freigabe nötig.|Solo noticias confirmadas por 2+ fuentes fiables, con tus palabras y fuentes; siempre apruebas.|Seulement confirmées par 2+ sources fiables, avec sources ; toujours validées.|Só notícias confirmadas por 2+ fontes confiáveis, com fontes; você aprova.|Solo notizie confermate da 2+ fonti affidabili, con fonti; approvi tu.|Только подтверждённые 2+ источниками, своими словами, с источниками; одобряешь ты.|信頼できる2つ以上の情報源で確認済みのみ。出典付き、必ず承認。|仅限 2 个以上可靠来源证实的新闻，自述并注明来源；须你审核。
f_news_keywords|News keywords|Haber anahtar kelimeleri|News-Stichwörter|Palabras clave|Mots clés|Palavras-chave|Parole chiave|Ключевые слова|キーワード|关键词
f_news_feeds|Extra RSS feeds|Ek RSS kaynakları|Weitere RSS-Feeds|RSS extra|Flux RSS en plus|RSS extras|Feed RSS extra|Доп. RSS-ленты|追加RSS|额外 RSS
h_news_feeds|Optional, comma separated feed URLs.|İsteğe bağlı, virgülle ayrılmış adresler.|Optional, kommagetrennt.|Opcional, separadas por comas.|Optionnel, séparés par des virgules.|Opcional, separadas por vírgula.|Opzionale, separati da virgole.|Необязательно, через запятую.|任意、カンマ区切り。|可选，逗号分隔。
f_news_per_day|News videos per day|Günlük haber videosu|News-Videos pro Tag|Noticias por día|Vidéos d'actu par jour|Notícias por dia|Notizie al giorno|Новостей в день|1日のニュース動画|每天新闻视频
f_news_hot|Hot news fast lane|Sıcak haber hızlı kuyruk|Eilmeldungen zuerst|Vía rápida de última hora|Voie rapide actu chaude|Fila rápida de urgentes|Corsia veloce per notizie calde|Срочные новости вне очереди|速報優先レーン|热点快速通道
h_news_hot|Big stories (3+ trusted sources in 3 hours) are made right away, then wait for approval.|Büyük haberler (3 saatte 3+ güvenilir kaynak) hemen hazırlanır, sonra onay bekler.|Große Meldungen (3+ Quellen in 3 h) sofort, dann Freigabe.|Grandes noticias (3+ fuentes en 3 h) se crean ya y esperan aprobación.|Grosses actus (3+ sources en 3 h) faites tout de suite, puis validation.|Grandes notícias (3+ fontes em 3 h) feitas já, depois aprovação.|Notizie grosse (3+ fonti in 3 ore) subito, poi approvazione.|Крупные новости (3+ источника за 3 ч) делаются сразу и ждут одобрения.|大ニュース（3時間で3つ以上）は即作成し承認待ちに。|重大新闻（3 小时内 3+ 来源）立即制作，再待审核。
sec_platforms|Other platforms|Diğer platformlar|Andere Plattformen|Otras plataformas|Autres plateformes|Outras plataformas|Altre piattaforme|Другие платформы|他のプラットフォーム|其他平台
h_tiktok|Needs a TikTok developer app (keys in Settings). Until TikTok audits it, posts are private.|TikTok geliştirici uygulaması gerekir (anahtarlar Ayarlar'da). TikTok onaylayana kadar paylaşımlar gizli olur.|Braucht eine TikTok-Entwickler-App; bis zur Prüfung privat.|Requiere app de desarrollador TikTok; privado hasta la auditoría.|Nécessite une app TikTok ; privé jusqu'à l'audit.|Requer app de desenvolvedor TikTok; privado até a auditoria.|Serve un'app sviluppatore TikTok; privato fino all'audit.|Нужно приложение TikTok для разработчиков; до проверки посты скрыты.|TikTok開発者アプリが必要。審査まで非公開投稿。|需要 TikTok 开发者应用；审核前帖子为私密。
h_instagram|Needs an Instagram professional (business/creator) account and a Meta app.|Instagram profesyonel (işletme/üretici) hesap ve Meta uygulaması gerekir.|Braucht ein Instagram-Profikonto und eine Meta-App.|Requiere cuenta profesional de Instagram y app de Meta.|Nécessite un compte Instagram pro et une app Meta.|Requer conta profissional do Instagram e app da Meta.|Serve un account Instagram professionale e un'app Meta.|Нужен профессиональный аккаунт Instagram и приложение Meta.|Instagramプロアカウントとメタアプリが必要。|需要 Instagram 专业账号和 Meta 应用。
f_delay_tiktok|TikTok delay (min after YouTube)|TikTok gecikmesi (YouTube'dan sonra dk)|TikTok-Verzögerung (Min.)|Retraso TikTok (min)|Délai TikTok (min)|Atraso TikTok (min)|Ritardo TikTok (min)|Задержка TikTok (мин)|TikTok遅延（分）|TikTok 延迟（分钟）
f_delay_instagram|Instagram delay (min after YouTube)|Instagram gecikmesi (YouTube'dan sonra dk)|Instagram-Verzögerung (Min.)|Retraso Instagram (min)|Délai Instagram (min)|Atraso Instagram (min)|Ritardo Instagram (min)|Задержка Instagram (мин)|Instagram遅延（分）|Instagram 延迟（分钟）
connect_tiktok|Connect TikTok|TikTok'u bağla|TikTok verbinden|Conectar TikTok|Connecter TikTok|Conectar TikTok|Collega TikTok|Подключить TikTok|TikTokを接続|连接 TikTok
connect_instagram|Connect Instagram|Instagram'ı bağla|Instagram verbinden|Conectar Instagram|Connecter Instagram|Conectar Instagram|Collega Instagram|Подключить Instagram|Instagramを接続|连接 Instagram
tiktok_setup|First add these in Settings → Other platform keys: {keys}|Önce Ayarlar → Diğer platform anahtarları kısmına şunları ekle: {keys}|Zuerst in Einstellungen eintragen: {keys}|Primero añade en Ajustes: {keys}|Ajoute d'abord dans Paramètres : {keys}|Primeiro adicione em Configurações: {keys}|Prima aggiungi in Impostazioni: {keys}|Сначала добавь в Настройках: {keys}|まず設定に追加してください：{keys}|请先在设置中添加：{keys}
ig_paste_token|Paste your Instagram access token (from your Meta app, Instagram login):|Instagram erişim token'ını yapıştır (Meta uygulamandan, Instagram girişi):|Instagram-Zugriffstoken einfügen (Meta-App):|Pega tu token de acceso de Instagram (app de Meta):|Colle ton jeton d'accès Instagram (app Meta) :|Cole seu token de acesso do Instagram (app Meta):|Incolla il token di accesso Instagram (app Meta):|Вставь токен доступа Instagram (из приложения Meta):|Instagramアクセストークンを貼り付け（メタアプリ）：|粘贴 Instagram 访问令牌（来自 Meta 应用）：
sec_comments14|Comment management|Yorum yönetimi|Kommentarverwaltung|Gestión de comentarios|Gestion des commentaires|Gestão de comentários|Gestione commenti|Управление комментариями|コメント管理|评论管理
f_classify|Sort comments|Yorumları sınıflandır|Kommentare sortieren|Clasificar comentarios|Trier les commentaires|Classificar comentários|Classifica commenti|Сортировать комментарии|コメントを分類|评论分类
h_classify|Question / praise / criticism / spam / abuse / suggestion, plus reply drafts and video ideas.|Soru / övgü / eleştiri / spam / hakaret / öneri; ayrıca cevap taslağı ve video fikri.|Frage/Lob/Kritik/Spam/Beleidigung/Vorschlag + Entwürfe und Ideen.|Pregunta/elogio/crítica/spam/insulto/sugerencia + borradores e ideas.|Question/éloge/critique/spam/insulte/suggestion + brouillons et idées.|Pergunta/elogio/crítica/spam/ofensa/sugestão + rascunhos e ideias.|Domanda/elogio/critica/spam/insulto/suggerimento + bozze e idee.|Вопрос/похвала/критика/спам/оскорбление/предложение + черновики и идеи.|質問/称賛/批判/スパム/誹謗/提案＋返信案とアイデア。|提问/称赞/批评/垃圾/辱骂/建议，并生成草稿和点子。
f_moderation|Spam and abuse|Spam ve hakaret|Spam und Beleidigung|Spam e insultos|Spam et insultes|Spam e ofensas|Spam e insulti|Спам и оскорбления|スパムと誹謗|垃圾和辱骂
mod_off|Do nothing|Bir şey yapma|Nichts tun|No hacer nada|Ne rien faire|Não fazer nada|Non fare nulla|Ничего не делать|何もしない|不处理
mod_flag|Flag in the app|Uygulamada işaretle|In der App markieren|Marcar en la app|Signaler dans l'app|Marcar no app|Segnala nell'app|Отмечать в приложении|アプリで表示|在应用中标记
mod_hold|Hide for review on YouTube|YouTube'da incelemeye al (gizle)|Auf YouTube zur Prüfung verbergen|Retener en YouTube|Masquer sur YouTube|Reter no YouTube|Trattieni su YouTube|Скрывать на проверку в YouTube|YouTubeで保留|在 YouTube 暂扣审核
h_moderation|"Hide" uses 50 quota units per call; comments are never deleted.|"Gizle" çağrı başına 50 kota kullanır; yorumlar asla silinmez.|"Verbergen" kostet 50 Einheiten; nichts wird gelöscht.|"Retener" usa 50 unidades; nunca se borra.|« Masquer » coûte 50 unités ; rien n'est supprimé.|"Reter" usa 50 unidades; nada é apagado.|"Trattieni" costa 50 unità; nulla viene eliminato.|«Скрыть» стоит 50 единиц квоты; ничего не удаляется.|「保留」は1回50ユニット。削除はしません。|“暂扣”每次 50 配额；不会删除评论。
f_reply_drafts|Write reply drafts|Cevap taslağı yaz|Antwortentwürfe schreiben|Escribir borradores|Écrire des brouillons|Escrever rascunhos|Scrivi bozze|Писать черновики ответов|返信案を作成|撰写回复草稿
f_competitors|Competitor channels|Rakip kanallar|Konkurrenzkanäle|Canales competidores|Chaînes concurrentes|Canais concorrentes|Canali concorrenti|Каналы конкурентов|競合チャンネル|竞争频道
h_competitors|Channel ids or @handles, comma separated (public data only).|Kanal kimliği veya @kullanıcı adı, virgülle (sadece açık veri).|IDs oder @Handles, kommagetrennt (nur öffentlich).|Ids o @handles, separados por comas (solo públicos).|Id ou @handles, séparés par des virgules (public).|Ids ou @handles, separados por vírgula (só públicos).|Id o @handle, separati da virgole (solo pubblici).|id или @handle через запятую (только открытые данные).|IDか@ハンドル（カンマ区切り、公開データのみ）。|频道 ID 或 @handle，逗号分隔（仅公开数据）。
f_weekly|Weekly report (Telegram / e-mail)|Haftalık rapor (Telegram / e-posta)|Wochenbericht (Telegram / E-Mail)|Informe semanal (Telegram / correo)|Rapport hebdo (Telegram / e-mail)|Relatório semanal (Telegram / e-mail)|Report settimanale (Telegram / e-mail)|Недельный отчёт (Telegram / почта)|週間レポート（Telegram/メール）|周报（Telegram / 邮件）
h_weekly|Mondays from 09:00. Set Telegram or e-mail in Settings.|Pazartesi 09:00'dan sonra. Telegram veya e-postayı Ayarlar'dan gir.|Montags ab 09:00. Telegram/E-Mail in Einstellungen.|Lunes desde las 09:00. Telegram o correo en Ajustes.|Le lundi dès 09:00. Telegram ou e-mail dans Paramètres.|Segundas a partir das 09:00. Telegram ou e-mail em Configurações.|Lunedì dalle 09:00. Telegram o e-mail in Impostazioni.|По понедельникам с 09:00. Telegram/почту укажи в Настройках.|毎週月曜9時以降。設定でTelegram/メールを指定。|每周一 09:00 后。在设置中填写 Telegram 或邮箱。
sec_background|Background and tray|Arka plan ve sistem tepsisi|Hintergrund und Infobereich|Segundo plano y bandeja|Arrière-plan et zone de notification|Segundo plano e bandeja|Background e area notifiche|Фон и трей|バックグラウンドとトレイ|后台与托盘
f_close_to_tray|Closing keeps it running in the tray|Kapatınca tepside çalışmaya devam etsin|Schließen läuft im Infobereich weiter|Al cerrar sigue en la bandeja|Fermer garde l'app dans la zone de notif.|Fechar mantém na bandeja|Chiudendo resta nell'area notifiche|Закрытие оставляет в трее|閉じてもトレイで動作|关闭后在托盘继续运行
h_close_to_tray|The autopilot keeps making and uploading videos 24/7. Quit from the tray icon menu.|Otomatik pilot 7/24 video üretip yüklemeye devam eder. Tamamen kapatmak için tepsi simgesi menüsünden Çık.|Der Autopilot läuft 24/7 weiter. Beenden über das Symbolmenü.|El piloto sigue 24/7. Salir desde el menú del icono.|Le pilote continue 24/7. Quitter via le menu de l'icône.|O piloto continua 24/7. Sair pelo menu do ícone.|Il pilota continua 24/7. Esci dal menu dell'icona.|Автопилот работает 24/7. Выход через меню значка.|自動運転は24時間継続。終了はトレイメニューから。|自动驾驶 24/7 继续。从托盘图标菜单退出。
f_autostart|Start with Windows|Windows ile başlat|Mit Windows starten|Iniciar con Windows|Lancer avec Windows|Iniciar com o Windows|Avvia con Windows|Запуск с Windows|Windows起動時に開始|随 Windows 启动
h_autostart|Opens straight into the tray when you log in.|Oturum açınca doğrudan tepside açılır.|Startet beim Anmelden direkt im Infobereich.|Se abre en la bandeja al iniciar sesión.|S'ouvre dans la zone de notif. à la connexion.|Abre direto na bandeja ao entrar.|Si apre nell'area notifiche all'accesso.|При входе открывается сразу в трее.|ログイン時にトレイで起動します。|登录时直接在托盘启动。
f_start_min|Start hidden in the tray|Tepside gizli başlat|Versteckt im Infobereich starten|Iniciar oculto en la bandeja|Démarrer masqué|Iniciar oculto na bandeja|Avvia nascosto|Запускать скрыто в трее|トレイに隠して起動|在托盘隐藏启动
tray_open|Open|Aç|Öffnen|Abrir|Ouvrir|Abrir|Apri|Открыть|開く|打开
tray_mini|Mini window|Mini pencere|Mini-Fenster|Mini ventana|Mini fenêtre|Mini janela|Mini finestra|Мини-окно|ミニウィンドウ|迷你窗口
tray_pause|Pause / resume|Duraklat / devam|Pause / weiter|Pausar / seguir|Pause / reprendre|Pausar / retomar|Pausa / riprendi|Пауза / продолжить|一時停止/再開|暂停/继续
tray_quit|Quit (stops the autopilot)|Çık (otomatik pilot durur)|Beenden (Autopilot stoppt)|Salir (se detiene el piloto)|Quitter (arrête le pilote)|Sair (para o piloto)|Esci (ferma il pilota)|Выйти (автопилот остановится)|終了（自動運転停止）|退出（停止自动驾驶）
tray_hint|Still running in the tray: videos keep being made and uploaded.|Tepside çalışmaya devam ediyor: videolar üretilip yüklenmeye devam eder.|Läuft im Infobereich weiter.|Sigue en la bandeja: los vídeos se siguen creando y subiendo.|Toujours actif dans la zone de notification.|Continua na bandeja: vídeos seguem sendo feitos e enviados.|Ancora attivo nell'area notifiche.|Работает в трее: видео продолжают создаваться и загружаться.|トレイで動作中：動画の作成と投稿は続きます。|仍在托盘运行：继续制作和上传视频。
sec_drive|Reports to Google Drive|Google Drive'a raporlar|Berichte in Google Drive|Informes a Google Drive|Rapports vers Google Drive|Relatórios no Google Drive|Report su Google Drive|Отчёты в Google Drive|Googleドライブにレポート|报告保存到 Google Drive
drive_connect|Connect Google Drive|Google Drive'ı bağla|Google Drive verbinden|Conectar Google Drive|Connecter Google Drive|Conectar Google Drive|Collega Google Drive|Подключить Google Drive|Googleドライブを接続|连接 Google Drive
h_drive|Daily reports go to a private "SG Studio Reports" folder in your Drive. The app can only see files it made (drive.file). Turn on the Google Drive API in your Cloud project once. YouTube does not need to be reconnected.|Günlük raporlar Drive'ındaki gizli "SG Studio Reports" klasörüne gider. Uygulama sadece kendi oluşturduğu dosyaları görebilir (drive.file). Cloud projende Google Drive API'yi bir kez aç. YouTube'u yeniden bağlamana gerek yok.|Tagesberichte gehen in einen privaten Ordner "SG Studio Reports". Die App sieht nur eigene Dateien. Google Drive API einmal aktivieren. YouTube muss nicht neu verbunden werden.|Los informes van a la carpeta privada "SG Studio Reports". La app solo ve sus archivos. Activa la API de Google Drive una vez. No hace falta reconectar YouTube.|Les rapports vont dans un dossier privé « SG Studio Reports ». L'app ne voit que ses fichiers. Active l'API Google Drive une fois. Pas besoin de reconnecter YouTube.|Os relatórios vão para a pasta privada "SG Studio Reports". O app só vê seus arquivos. Ative a API do Google Drive uma vez. Não precisa reconectar o YouTube.|I report vanno nella cartella privata "SG Studio Reports". L'app vede solo i suoi file. Attiva una volta la API di Google Drive. Non serve ricollegare YouTube.|Отчёты идут в личную папку «SG Studio Reports». Приложение видит только свои файлы. Один раз включи Google Drive API. Переподключать YouTube не нужно.|日次レポートはドライブの非公開フォルダ「SG Studio Reports」へ。アプリは自分のファイルのみ参照。Drive APIを一度有効化。YouTubeの再接続は不要。|每日报告存入 Drive 私密文件夹“SG Studio Reports”。应用只能看到自己创建的文件。请启用一次 Google Drive API。无需重新连接 YouTube。
f_drive_reports|Daily report to Drive|Günlük raporu Drive'a gönder|Tagesbericht in Drive|Informe diario a Drive|Rapport quotidien vers Drive|Relatório diário no Drive|Report giornaliero su Drive|Ежедневный отчёт в Drive|日次レポートをドライブへ|每日报告存 Drive
sec_notify|Notifications|Bildirimler|Benachrichtigungen|Notificaciones|Notifications|Notificações|Notifiche|Уведомления|通知|通知
h_telegram|From @BotFather. Chat id: send your bot a message, then open api.telegram.org/bot<token>/getUpdates.|@BotFather'dan al. Chat id: botuna mesaj at, sonra api.telegram.org/bot<token>/getUpdates aç.|Von @BotFather. Chat-ID über getUpdates.|De @BotFather. Chat id con getUpdates.|Depuis @BotFather. Chat id via getUpdates.|Do @BotFather. Chat id via getUpdates.|Da @BotFather. Chat id con getUpdates.|От @BotFather. Chat id — через getUpdates.|@BotFatherで取得。チャットIDはgetUpdatesで確認。|从 @BotFather 获取。chat id 通过 getUpdates 查看。
f_smtp_user|E-mail user|E-posta kullanıcısı|E-Mail-Benutzer|Usuario de correo|Utilisateur e-mail|Usuário de e-mail|Utente e-mail|Пользователь почты|メールユーザー|邮箱用户
f_smtp_pass|E-mail app password|E-posta uygulama şifresi|E-Mail-App-Passwort|Contraseña de aplicación|Mot de passe d'application|Senha de app|Password per app|Пароль приложения|アプリパスワード|应用专用密码
h_smtp|For Gmail use an app password (Google account → Security), not your normal password. Stored encrypted.|Gmail için normal şifren değil, uygulama şifresi kullan (Google hesabı → Güvenlik). Şifreli saklanır.|Für Gmail ein App-Passwort nutzen. Verschlüsselt gespeichert.|En Gmail usa una contraseña de aplicación. Se guarda cifrada.|Pour Gmail, un mot de passe d'application. Stocké chiffré.|No Gmail use senha de app. Guardada criptografada.|Per Gmail usa una password per app. Salvata cifrata.|Для Gmail — пароль приложения. Хранится зашифрованным.|Gmailはアプリパスワードを使用。暗号化保存。|Gmail 请用应用专用密码。加密保存。
f_email_to|Send reports to|Raporların gideceği adres|Berichte senden an|Enviar informes a|Envoyer les rapports à|Enviar relatórios para|Invia report a|Отправлять отчёты на|レポート送信先|报告发送至
sec_platform_keys|Other platform keys|Diğer platform anahtarları|Schlüssel anderer Plattformen|Claves de otras plataformas|Clés des autres plateformes|Chaves de outras plataformas|Chiavi altre piattaforme|Ключи других платформ|他のプラットフォームのキー|其他平台密钥
h_tiktok_keys|developers.tiktok.com → your app → Content Posting API. Redirect URI: http://127.0.0.1:8899/callback/|developers.tiktok.com → uygulaman → Content Posting API. Yönlendirme adresi: http://127.0.0.1:8899/callback/|developers.tiktok.com → App → Content Posting API. Redirect: http://127.0.0.1:8899/callback/|developers.tiktok.com → app → Content Posting API. Redirect: http://127.0.0.1:8899/callback/|developers.tiktok.com → app → Content Posting API. Redirect : http://127.0.0.1:8899/callback/|developers.tiktok.com → app → Content Posting API. Redirect: http://127.0.0.1:8899/callback/|developers.tiktok.com → app → Content Posting API. Redirect: http://127.0.0.1:8899/callback/|developers.tiktok.com → приложение → Content Posting API. Redirect: http://127.0.0.1:8899/callback/|developers.tiktok.com → アプリ → Content Posting API。リダイレクト: http://127.0.0.1:8899/callback/|developers.tiktok.com → 应用 → Content Posting API。回调: http://127.0.0.1:8899/callback/
h_instagram_keys|developers.facebook.com → your app → Instagram API with Instagram login. Optional: lets the app make 60-day tokens.|developers.facebook.com → uygulaman → Instagram girişli Instagram API. İsteğe bağlı: 60 günlük token yapar.|developers.facebook.com → App → Instagram API. Optional: 60-Tage-Token.|developers.facebook.com → app → API de Instagram. Opcional: tokens de 60 días.|developers.facebook.com → app → API Instagram. Optionnel : jetons 60 jours.|developers.facebook.com → app → API do Instagram. Opcional: tokens de 60 dias.|developers.facebook.com → app → API Instagram. Opzionale: token 60 giorni.|developers.facebook.com → приложение → Instagram API. Необязательно: токены на 60 дней.|developers.facebook.com → アプリ → Instagram API。任意：60日トークン。|developers.facebook.com → 应用 → Instagram API。可选：60 天令牌。
sec_web|Web panel|Web panel|Web-Panel|Panel web|Panneau web|Painel web|Pannello web|Веб-панель|Webパネル|网页面板
f_web_enabled|Web panel on|Web paneli açık|Web-Panel an|Panel web activo|Panneau web actif|Painel web ligado|Pannello web attivo|Веб-панель вкл.|Webパネルを有効化|启用网页面板
h_web|Queue, calendar, approvals, comments and stats in your browser.|Kuyruk, takvim, onaylar, yorumlar ve istatistikler tarayıcıda.|Warteschlange, Kalender, Freigaben, Kommentare im Browser.|Cola, calendario, aprobaciones y comentarios en el navegador.|File, calendrier, validations et commentaires dans le navigateur.|Fila, calendário, aprovações e comentários no navegador.|Coda, calendario, approvazioni e commenti nel browser.|Очередь, календарь, одобрения и комментарии в браузере.|キュー・カレンダー・承認・コメントをブラウザで。|在浏览器中查看队列、日历、审核和评论。
f_web_port|Port|Port|Port|Puerto|Port|Porta|Porta|Порт|ポート|端口
f_web_lan|Allow phones on the same Wi-Fi|Aynı Wi-Fi'daki telefonlara izin ver|Handys im selben WLAN erlauben|Permitir móviles en la misma Wi-Fi|Autoriser les téléphones du même Wi-Fi|Permitir celulares na mesma Wi-Fi|Consenti telefoni sulla stessa Wi-Fi|Разрешить телефоны в той же Wi-Fi|同じWi-Fiのスマホを許可|允许同一 Wi-Fi 的手机
h_web_lan|Open http://<this PC's IP>:port on the phone. Keep the password secret; Windows may ask to allow it.|Telefonda http://<bu PC'nin IP'si>:port aç. Şifreyi kimseyle paylaşma; Windows izin isteyebilir.|Am Handy http://<PC-IP>:Port öffnen. Passwort geheim halten.|Abre http://<IP del PC>:puerto en el móvil. Guarda la contraseña.|Ouvre http://<IP du PC>:port sur le téléphone. Garde le mot de passe secret.|Abra http://<IP do PC>:porta no celular. Guarde a senha.|Apri http://<IP del PC>:porta sul telefono. Tieni segreta la password.|Открой http://<IP ПК>:порт на телефоне. Пароль держи в секрете.|スマホで http://<PCのIP>:ポート を開く。パスワードは秘密に。|在手机打开 http://<电脑IP>:端口。请保密密码。
f_web_token|Panel password|Panel şifresi|Panel-Passwort|Contraseña del panel|Mot de passe du panneau|Senha do painel|Password del pannello|Пароль панели|パネルのパスワード|面板密码
web_open|Open web panel|Web paneli aç|Web-Panel öffnen|Abrir panel web|Ouvrir le panneau web|Abrir painel web|Apri pannello web|Открыть веб-панель|Webパネルを開く|打开网页面板
web_off|Turn the web panel on and save first.|Önce web panelini açıp kaydet.|Zuerst Web-Panel aktivieren und speichern.|Activa el panel web y guarda.|Active le panneau web et enregistre.|Ative o painel web e salve.|Attiva il pannello web e salva.|Сначала включи веб-панель и сохрани.|先にWebパネルを有効にして保存してください。|请先启用网页面板并保存。
sec_versions|All versions|Tüm sürümler|Alle Versionen|Todas las versiones|Toutes les versions|Todas as versões|Tutte le versioni|Все версии|すべてのバージョン|所有版本
ver_latest|Latest (recommended)|En yeni (önerilen)|Neueste (empfohlen)|Última (recomendada)|Dernière (conseillée)|Mais recente (recomendada)|Ultima (consigliata)|Последняя (рекомендуется)|最新（推奨）|最新（推荐）
ver_install|Install this version|Bu sürümü kur|Diese Version installieren|Instalar esta versión|Installer cette version|Instalar esta versão|Installa questa versione|Установить эту версию|このバージョンを入れる|安装此版本
ver_page|Releases page|Sürümler sayfası|Release-Seite|Página de versiones|Page des versions|Página de versões|Pagina delle versioni|Страница релизов|リリースページ|发布页面
ver_confirm|Switch to {v}? Your channels, videos and settings are kept.|{v} sürümüne geçilsin mi? Kanalların, videoların ve ayarların korunur.|Zu {v} wechseln? Daten bleiben erhalten.|¿Cambiar a {v}? Se conservan tus datos.|Passer à {v} ? Tes données sont gardées.|Mudar para {v}? Seus dados são mantidos.|Passare a {v}? I tuoi dati restano.|Перейти на {v}? Данные сохранятся.|{v} に切り替えますか？データは保持されます。|切换到 {v}？你的数据会保留。
h_versions|Every version stays downloadable. An older version stays until you pick "Latest" again (it never updates by itself).|Her sürüm indirilebilir kalır. Eski bir sürüm seçersen tekrar "En yeni"yi seçene kadar o sürümde kalırsın (kendiliğinden güncellenmez).|Jede Version bleibt herunterladbar. Eine ältere bleibt, bis du wieder „Neueste“ wählst.|Cada versión sigue disponible. Una antigua se mantiene hasta elegir "Última".|Chaque version reste téléchargeable. Une ancienne reste jusqu'à « Dernière ».|Cada versão continua disponível. Uma antiga fica até escolher "Mais recente".|Ogni versione resta scaricabile. Una vecchia resta finché scegli "Ultima".|Каждая версия остаётся доступной. Старая остаётся, пока не выберешь «Последняя».|全バージョンをダウンロード可能。古い版は「最新」を選ぶまで固定。|每个版本都可下载。旧版本会保持，直到再次选择“最新”。
schema_problems|Settings to check|Kontrol edilmesi gereken ayarlar|Zu prüfende Einstellungen|Ajustes por revisar|Réglages à vérifier|Configurações a verificar|Impostazioni da controllare|Проверь настройки|確認が必要な設定|需检查的设置
# ---- 1.5 (en|tr; other languages fall back to English) — later rows replace earlier ones
tab_inbox|Inbox|Gelen kutusu
tab_account|Account|Hesap yönetimi
g_create|Create|Üretim
g_manage|Manage|Yönetim
g_ideas|Ideas|Fikirler
g_setup|Setup|Kurulum
theme_aurora|Aurora (vivid)|Aurora (canlı)
color_aurora|Aurora violet|Aurora moru
color_cyan|Cyan|Turkuaz
color_magenta|Magenta|Fuşya
color_sunrise|Sunrise|Gün doğumu
f_animations|Animations|Animasyonlar
h_animations|Smooth page changes, rolling numbers and growing charts. Off = faster on very weak PCs.|Yumuşak sayfa geçişleri, yükselen sayılar ve büyüyen grafikler. Kapalı = çok zayıf bilgisayarda daha hızlı.
later|Later|Sonra
open|Open|Aç
undo|Undo|Geri al
undone|Changes undone|Değişiklikler geri alındı
job_mail|inbox|gelen kutusu
job_account|account care|hesap bakımı
job_morning|morning summary|sabah özeti
job_sync|Drive backup|Drive yedeği
cp_channel|📺 Channel|📺 Kanal
cp_voice|🎙 Voice|🎙 Ses
cp_look|🎨 Look|🎨 Görünüm
cp_video|🎞 Video & music|🎞 Video & müzik
cp_publish|📅 Publishing|📅 Yayın
cp_quality|🛡 Quality|🛡 Kalite
cp_community|💬 Community|💬 Topluluk
cp_account|💼 Account|💼 Hesap
sp_general|🎨 General|🎨 Genel
sp_ai|🤖 AI|🤖 Yapay zekâ
sp_media|🎞 Media|🎞 Medya
sp_accounts|🔐 Accounts & Drive|🔐 Hesaplar & Drive
sp_notify|🔔 Alerts & web|🔔 Bildirim & web
sp_engine|⚙ Engine|⚙ Motor
best_settings_one|Best settings (one click)|En iyi ayarlar (tek tık)
h_best_fast|Sets every setting at once in about a second. You can still change anything and press Save.|Tüm ayarları yaklaşık 1 saniyede birlikte doldurur. İstediğini yine değiştirip Kaydet'e basabilirsin.
best_fast_done|{n} settings set to their best values and saved.|{n} ayar en iyi değerine getirildi ve kaydedildi.
best_ai_done|AI fine-tuning: {n} more settings adjusted to your channel.|Yapay zekâ ince ayarı: {n} ayar daha kanalına göre düzenlendi.
best_what|What changed?|Neler değişti?
best_lock_hint|Locked groups are never changed. Not happy with a value? Change it and press Save, or press Undo.|Kilitli gruplar hiç değişmez. Bir değeri beğenmezsen değiştirip Kaydet'e bas ya da Geri al'ı kullan.
adv_g_account|Account management|Hesap yönetimi
r_category|YouTube category that matches your channel's topic.|Kanalının konusuna uyan YouTube kategorisi.
r_tone|The tone follows your style pack automatically.|Anlatım tonu stil paketine göre kendiliğinden seçilir.
r_video_defaults|Proven values for Shorts: easy to read, lively clip changes.|Shorts için denenmiş değerler: rahat okunur, canlı görüntü geçişleri.
r_volume|Music stays under the voice.|Müzik sesin altında kalır.
r_publish_defaults|Public, not for kids, AI content declared: what YouTube expects.|Herkese açık, çocuklara yönelik değil, yapay içerik beyanlı: YouTube'un beklediği.
r_policy|Protects monetisation: no repeats, careful with sensitive topics.|Para kazanmayı korur: tekrar yok, hassas konularda dikkat.
r_growth_tools|Growth tools that cost nothing extra.|Ek maliyeti olmayan büyüme araçları.
r_moderation|Spam and insults are hidden for review automatically (never deleted).|Spam ve hakaretler otomatik incelemeye alınır (asla silinmez).
r_account|Account management runs by itself and keeps you informed.|Hesap yönetimi kendi kendine çalışır ve seni haberdar eder.
sec_account15|Account management|Hesap yönetimi
f_inbox|Read the channel's e-mails|Kanal maillerini oku
h_inbox|After "Connect Gmail": new mails are sorted (sponsor, collab, fan, YouTube, spam) and summarised. Read-only: the app can't send or delete mail.|"Gmail bağla"dan sonra yeni mailler sıralanır (sponsor, işbirliği, hayran, YouTube, spam) ve özetlenir. Sadece okuma: uygulama mail gönderemez, silemez.
f_inbox_minutes|Check mail every (minutes)|Maili kontrol et (dakikada bir)
h_inbox_minutes|How often new mails are read.|Yeni maillerin ne sıklıkla okunacağı.
f_mail_notify|Tell me about important mails|Önemli mailleri bildir
h_mail_notify|Sponsor offers, YouTube warnings and risky mails as a pop-up (and Telegram / e-mail if set up).|Sponsor teklifleri, YouTube uyarıları ve riskli mailler bildirim olarak gelir (kuruluysa Telegram / e-posta da).
f_morning|Morning summary|Sabah özeti
h_morning|Yesterday's views and subscribers plus today's to-do list, every morning.|Her sabah dünkü izlenme ve aboneler, bugünün yapılacakları.
f_morning_time|Morning summary time|Sabah özeti saati
h_morning_time|HH:MM in the audience's time zone, e.g. 08:30.|İzleyici saat diliminde SS:DD, ör. 08:30.
f_morning_notify|Send the summary to me|Özeti bana gönder
h_morning_notify|As a pop-up, and by Telegram / e-mail if set up in Settings.|Bildirim olarak; Ayarlar'da kuruluysa Telegram / e-postayla da.
f_health_check|Channel health check|Kanal sağlığı kontrolü
h_health_check|Daily: rejected, hidden, age-restricted or blocked videos and YouTube warnings (copyright, strikes) are reported at once.|Her gün: reddedilen, gizlenen, yaş sınırlı ya da engellenen videolar ve YouTube uyarıları (telif, ihlal) hemen bildirilir.
f_auto_playlists|Automatic playlists|Otomatik oynatma listeleri
h_auto_playlists|New videos go into topic playlists (max 8). Viewers watch more videos in a row.|Yeni videolar konusuna göre listelere girer (en fazla 8). İzleyici art arda daha çok video izler.
f_refresh_old|Refresh weak old videos|Zayıf eski videoları canlandır
h_refresh_old|Weekly: new title, description and tags for old videos far below your normal. Waits for your approval.|Haftada bir: normalin çok altında kalan eski videolara yeni başlık, açıklama ve etiket. Onayını bekler.
f_refresh_auto|Apply refreshes without asking|Yenilemeleri sormadan uygula
h_refresh_auto|Off = you approve each one in Account → Growth.|Kapalı = her birini Hesap → Büyüme'de sen onaylarsın.
f_community_drafts|Community post drafts|Topluluk gönderisi taslakları
h_community_drafts|3 drafts every week (poll, question, teaser). YouTube doesn't let apps post them: copy with one click.|Her hafta 3 taslak (anket, soru, tanıtım). YouTube uygulamaların paylaşmasına izin vermiyor: tek tıkla kopyala.
an_overview|📊 Overview|📊 Genel bakış
an_details|🔍 Details & A/B|🔍 Ayrıntılar & A/B
an_days|days|gün
an_nodata|Not enough data yet. Numbers appear after your first public videos (and once the YouTube Analytics API is on).|Henüz yeterli veri yok. İlk herkese açık videolardan sonra (ve YouTube Analytics API açıkken) görünür.
an_vs_prev|vs. previous period|önceki döneme göre
an_avg7|7-day average|7 günlük ortalama
ak_views|Views|İzlenme
ak_per_video|Views per video|Video başına izlenme
ak_retention|Avg. watched|Ort. izlenme oranı
ak_likes|Like rate|Beğeni oranı
ak_subs|New subscribers|Yeni abone
ak_videos|Videos published|Yayınlanan video
ac_views_daily|📈 Daily views|📈 Günlük izlenme
ac_per_video|🎯 Views of your latest videos|🎯 Son videolarının izlenmesi
ac_heatmap|⏰ Best publishing times (views/hour)|⏰ En iyi yayın saatleri (izlenme/saat)
ac_formats|🏆 Formats that work|🏆 İşe yarayan formatlar
ac_retention_mix|⏱ How much of each video is watched|⏱ Videoların ne kadarı izleniyor
ac_scatter|🔬 Watch rate vs views|🔬 İzlenme oranı ve izlenme
ac_subs_videos|👥 Videos that bring subscribers|👥 Abone kazandıran videolar
ac_top|Top videos|En iyi videolar
ac_insights|What the numbers say|Rakamlar ne diyor
in_few|At least 3 public videos with numbers are needed for insights.|Yorum için sayıları olan en az 3 herkese açık video gerekiyor.
in_trend|Views are {dir} {p} compared with the previous period.|İzlenmeler önceki döneme göre {p} {dir}.
in_up|up|arttı
in_down|down|azaldı
in_format|"{name}" is your strongest format ({x}× the weakest). Make more of it.|"{name}" en güçlü formatın (en zayıfın {x} katı). Bundan daha çok yap.
in_time|Videos published on {day} around {hour} grow fastest.|{day} günü {hour} civarında yayınlanan videolar en hızlı büyüyor.
in_ret_good|Viewers watch {p} of a video on average: great hooks, keep going.|İzleyiciler bir videonun ortalama {p} kadarını izliyor: kancalar çok iyi, böyle devam.
in_ret_bad|Viewers watch {p} of a video on average. Shorter videos and a stronger first 2 seconds will help.|İzleyiciler bir videonun ortalama {p} kadarını izliyor. Daha kısa video ve daha güçlü ilk 2 saniye yardımcı olur.
in_best|Best video: "{title}" ({v} views).|En iyi video: "{title}" ({v} izlenme).
in_refresh|{n} old videos are far below your normal: new titles are suggested in Account → Growth.|{n} eski video normalinin çok altında: Hesap → Büyüme'de yeni başlıklar öneriliyor.
acp_today|☀ Today|☀ Bugün
acp_growth|🚀 Growth|🚀 Büyüme
acp_fans|⭐ Fans|⭐ Hayranlar
acp_sponsor|💰 Sponsors|💰 Sponsorlar
acp_brand|🎨 Branding|🎨 Marka
acp_security|🔐 Security|🔐 Güvenlik
acc_run_now|Run now|Şimdi çalıştır
acc_started|Account care started: health check, playlists, suggestions and the morning summary.|Hesap bakımı başladı: sağlık kontrolü, listeler, öneriler ve sabah özeti.
acc_health|health check|sağlık kontrolü
acc_playlists|playlists|oynatma listeleri
acc_refresh|refresh ideas|yenileme önerileri
acc_community|community drafts|topluluk taslakları
st_account|Account care: {step}|Hesap bakımı: {step}
st_account_done|Account care done|Hesap bakımı tamam
mo_card|Today|Bugün
mo_title|☀ Good morning, {name} · {date}|☀ Günaydın, {name} · {date}
mo_yesterday|Yesterday|Dün
mo_views|Views|İzlenme
mo_subs|New subscribers|Yeni abone
mo_uploaded|Videos published|Yayınlanan video
mo_best|Best this week|Bu haftanın en iyisi
mo_today|Today|Bugün
mo_planned|Planned uploads|Planlanan yükleme
mo_alerts|Channel alerts|Kanal uyarısı
mo_mails|Important mails|Önemli mail
mo_risky|risky|riskli
mo_review|Videos waiting for approval|Onay bekleyen video
mo_drafts|Comment replies waiting|Onay bekleyen yorum cevabı
mo_suggestions|Suggestions waiting|Bekleyen öneri
mo_nothing|Nothing needs you today. The autopilot handles it.|Bugün seni bekleyen bir şey yok. Otomatik pilot hallediyor.
al_title|Channel alerts|Kanal uyarıları
al_done|Done|Tamam
al_hint|Copyright claims and strikes are only told by e-mail: connect Gmail so they show up here.|Telif iddiaları ve ihlal uyarıları sadece mailla gelir: burada görünmeleri için Gmail'i bağla.
al_gone|Video not found on YouTube: {title}|Video YouTube'da bulunamadı: {title}
al_gone_d|It may have been deleted or removed. Check YouTube Studio.|Silinmiş ya da kaldırılmış olabilir. YouTube Studio'ya bak.
al_rejected|Rejected: {title} ({reason})|Reddedildi: {title} ({reason})
al_rejected_d|Open the video in YouTube Studio to see details and appeal if it's a mistake.|Ayrıntılar için videoyu YouTube Studio'da aç; hata varsa itiraz et.
al_age|Age-restricted: {title}|Yaş sınırı kondu: {title}
al_age_d|Fewer people can see it and it earns less. You can appeal in YouTube Studio.|Daha az kişi görebilir ve daha az kazanır. YouTube Studio'dan itiraz edebilirsin.
al_blocked|Blocked in {n} countries: {title}|{n} ülkede engellendi: {title}
al_hidden|No longer public: {title}|Artık herkese açık değil: {title}
al_hidden_d|It was public before. If you didn't change it, YouTube may have restricted it.|Daha önce herkese açıktı. Sen değiştirmediysen YouTube kısıtlamış olabilir.
al_mail|YouTube notice: {subject}|YouTube bildirimi: {subject}
hc_copyright|copyright|telif
hc_duplicate|duplicate|kopya
hc_inappropriate|inappropriate content|uygunsuz içerik
hc_legal|legal|hukuki
hc_terms|terms of use|kullanım şartları
hc_trademark|trademark|marka hakkı
hc_suspended|account suspended|hesap askıda
hc_closed|account closed|hesap kapalı
hc_other|other reason|başka sebep
sg_title|Suggestions waiting for you|Seni bekleyen öneriler
sg_refresh|Refresh|Yenileme
sg_community|Community post|Topluluk gönderisi
sg_apply|Apply|Uygula
sg_dismiss|Dismiss|Yok say
sg_old|Old title|Eski başlık
sg_new|New title|Yeni başlık
sg_hint|Refresh: changes title, description and tags on YouTube. Community post: copied and the Community page opens.|Yenileme: YouTube'da başlık, açıklama ve etiketleri değiştirir. Topluluk gönderisi: kopyalanır ve Topluluk sayfası açılır.
sg_confirm|Change this video's title, description and tags on YouTube?|Bu videonun başlığı, açıklaması ve etiketleri YouTube'da değiştirilsin mi?
sg_applied|Video updated on YouTube.|Video YouTube'da güncellendi.
pl_title|Automatic playlists|Otomatik oynatma listeleri
pl_on|New public videos are sorted into these playlists once a day.|Yeni herkese açık videolar günde bir kez bu listelere ekleniyor.
pl_off|Automatic playlists are off (Channels → 💼 Account).|Otomatik listeler kapalı (Kanallar → 💼 Hesap).
pl_none|No playlists yet. They are made after the first public videos.|Henüz liste yok. İlk herkese açık videolardan sonra oluşur.
pl_desc|Every video of this topic from {name}, in one place.|{name} kanalının bu konudaki tüm videoları tek yerde.
fan_title|Loyal fans (last 90 days)|Sadık izleyiciler (son 90 gün)
fan_thank|Write a thank-you reply|Teşekkür cevabı yaz
fan_hint|People who comment on many videos. Thanking them builds a community; the reply waits in Comments for your approval.|Birçok videoya yorum yapan kişiler. Teşekkür etmek topluluk kurar; cevap Yorumlar'da onayını bekler.
fan_thanked|{n} thank-you replies are waiting in Comments.|{n} teşekkür cevabı Yorumlar'da bekliyor.
mod_title|Comment protection|Yorum koruması
mod_text|Mode: {mode}\n\nHidden for review: {held}\nMarked: {flagged}\n\nSpam (links, "sub4sub", scams) and insults are caught automatically. Hidden comments are never deleted: you find them in YouTube Studio → Comments → Held for review.|Mod: {mode}\n\nİncelemeye alınan: {held}\nİşaretlenen: {flagged}\n\nSpam (link, "sub4sub", dolandırıcılık) ve hakaretler otomatik yakalanır. Gizlenen yorumlar asla silinmez: YouTube Studio → Yorumlar → İncelenmek üzere tutulanlar'da bulursun.
sp_title|What you can ask sponsors|Sponsorlardan ne isteyebilirsin
sp_note|Estimate from your median views (last 30 days) and typical rates in your niche. Ask for more if the brand fits well; never pay anything to "get" a sponsorship.|Son 30 günün ortanca izlenmesi ve nişindeki tipik ücretlerden tahmin. Marka çok uygunsa daha fazlasını iste; sponsorluk "almak" için asla para ödeme.
sp_integration|Mention in a Short|Short içinde tanıtım
sp_dedicated|Dedicated Short|Markaya özel Short
sp_bundle3|Package of 3 Shorts|3 Short paketi
sp_long_mention|Mention in a long video|Uzun videoda tanıtım
sp_offers|Offers from your inbox|Gelen kutundaki teklifler
mk_title|Media kit (PDF)|Tanıtım dosyası (PDF)
mk_hint|A one-page PDF for brands: your numbers, audience, top videos and packages. Updated with fresh numbers every time.|Markalar için tek sayfalık PDF: rakamların, izleyicin, en iyi videoların ve paketlerin. Her seferinde güncel rakamlarla.
mk_make|Make media kit|Tanıtım dosyası oluştur
mk_done|Media kit ready (also saved to Drive).|Tanıtım dosyası hazır (Drive'a da kaydedildi).
mk_contact|Business e-mail|İş e-postası
mk_subtitle|Media kit · YouTube Shorts|Tanıtım dosyası · YouTube Shorts
mk_avg_views|Avg. views per Short|Short başına ort. izlenme
mk_videos|Videos|Video
mk_audience|Audience|İzleyici
mk_top|Top videos|En iyi videolar
mk_packages|Packages|Paketler
mk_note|Numbers from YouTube, updated automatically by SG Studio.|Rakamlar YouTube'dan, SG Studio tarafından otomatik güncellenir.
br_title|Channel art|Kanal görselleri
br_hint|Banner (2560×1440, text inside the safe area for phones and TVs) and profile picture in your channel colours, plus an SEO description. Nothing changes on YouTube until you press upload.|Kanal renklerinde banner (2560×1440, yazılar telefon ve TV'de görünen güvenli alanda) ve profil resmi, ayrıca SEO uyumlu açıklama. Yükle'ye basmadan YouTube'da hiçbir şey değişmez.
br_empty|Press "Make" to see your new banner here|Yeni bannerını görmek için "Oluştur"a bas
br_make|Make banner, picture and description|Banner, resim ve açıklama oluştur
br_making|Making…|Hazırlanıyor…
br_ready|New channel art is ready. Check it, then upload.|Yeni kanal görselleri hazır. Kontrol et, sonra yükle.
br_upload_banner|Upload banner to YouTube|Banner'ı YouTube'a yükle
br_upload_desc|Upload description to YouTube|Açıklamayı YouTube'a yükle
br_profile|Profile picture (upload by hand)|Profil resmi (elle yüklenir)
br_profile_hint|YouTube doesn't let apps change the profile picture: profile.png is in the opened folder, upload it on the YouTube Studio page.|YouTube uygulamaların profil resmini değiştirmesine izin vermiyor: profile.png açılan klasörde, YouTube Studio sayfasından yükle.
br_desc|Channel description|Kanal açıklaması
br_keywords|Channel keywords (comma separated)|Kanal anahtar kelimeleri (virgülle)
br_make_first|Make the channel art first.|Önce kanal görsellerini oluştur.
br_confirm_banner|Replace your channel banner on YouTube with the new one?|YouTube'daki kanal bannerın yenisiyle değiştirilsin mi?
br_confirm_desc|Replace your channel description and keywords on YouTube?|YouTube'daki kanal açıklaman ve anahtar kelimelerin değiştirilsin mi?
br_banner_done|Banner is live on YouTube.|Banner YouTube'da yayında.
br_desc_done|Description updated on YouTube.|Açıklama YouTube'da güncellendi.
br_schedule|{n} new Shorts every day|Her gün {n} yeni Short
sec_panel|All channels at a glance|Tüm kanallar tek bakışta
sec_last_upload|Last upload|Son yükleme
sec_expired|sign-in expired|giriş süresi doldu
sec_no_refresh|reconnect|yeniden bağlan
sec_tips|Tip: if YouTube sign-ins end every 7 days, set your Google Cloud app to "In production" (OAuth consent screen). Keep client_secret.json private; never give your password to anyone who mails you a "sponsor" file.|İpucu: YouTube girişi 7 günde bir düşüyorsa Google Cloud uygulamanı "Üretimde" (In production) yap (OAuth izin ekranı). client_secret.json'u kimseyle paylaşma; "sponsor dosyası" gönderen kimseye şifreni verme.
ib_f_important|⭐ Important|⭐ Önemli
ib_f_sponsor|💰 Sponsor|💰 Sponsor
ib_f_collab|🤝 Collab|🤝 İşbirliği
ib_f_fan|❤ Fans|❤ Hayran
ib_f_business|💼 Business|💼 İş
ib_f_platform|▶ YouTube|▶ YouTube
ib_f_all|All|Tümü
ib_f_spam|Spam|Spam
ib_c_sponsor|Sponsor|Sponsor
ib_c_collab|Collab|İşbirliği
ib_c_fan|Fan|Hayran
ib_c_business|Business|İş
ib_c_platform|YouTube|YouTube
ib_c_spam|Spam|Spam
ib_c_other|Other|Diğer
ib_check|Check now|Şimdi kontrol et
ib_connect|Connect Gmail|Gmail bağla
ib_connected|Gmail connected: {email}. New mails are being read.|Gmail bağlandı: {email}. Yeni mailler okunuyor.
ib_from|From|Gönderen
ib_subject|Subject|Konu
ib_amount|Offer|Teklif
ib_draft|Reply draft (you can edit it)|Cevap taslağı (düzenleyebilirsin)
ib_reply|Reply in Gmail|Gmail'de cevapla
ib_risk|Possible scam|Olası dolandırıcılık
ib_risk_confirm|This mail looks like a scam. Never open its files or log in through its links. Reply anyway?|Bu mail dolandırıcılık gibi görünüyor. Dosyalarını açma, bağlantılarından giriş yapma. Yine de cevaplansın mı?
ib_hint|Sorted automatically. "Reply in Gmail" opens your draft in Gmail; you check it and press Send yourself.|Otomatik sıralandı. "Gmail'de cevapla" taslağını Gmail'de açar; kontrol edip Gönder'e sen basarsın.
ib_setup|Press "Connect Gmail" and sign in with the channel's Google account. Turn on the Gmail API once in your Google Cloud project (like the YouTube API).|"Gmail bağla"ya bas ve kanalın Google hesabıyla giriş yap. Google Cloud projende Gmail API'yi bir kez aç (YouTube API gibi).
mail_notify_title|✉ {n} important mails for {name}|✉ {name} için {n} önemli mail
st_mail|Reading mails…|Mailler okunuyor…
st_mail_done|Inbox: {new} new, {n} sorted|Gelen kutusu: {new} yeni, {n} sıralandı
sec_drive|Google Drive storage|Google Drive depolama
st_pick_account|Choose Google account|Google hesabı seç
st_open_folder|Open folder|Klasörü aç
st_free|free|boş
st_connected|Drive connected: {email}. Everything will be stored in "SG Studio Veri".|Drive bağlandı: {email}. Her şey "SG Studio Veri" klasöründe saklanacak.
h_storage|All reports, analyses, statistics, inbox summaries, brand files and videos are stored in the "SG Studio Veri" folder of the Google account you choose (it can be another account with more space). The app only sees files it made itself. Turn on the Google Drive API once in your Cloud project.|Tüm raporlar, analizler, istatistikler, gelen kutusu özetleri, marka dosyaları ve videolar seçtiğin Google hesabındaki "SG Studio Veri" klasöründe saklanır (daha çok alanı olan başka bir hesap olabilir). Uygulama sadece kendi oluşturduğu dosyaları görür. Cloud projende Google Drive API'yi bir kez aç.
f_st_enabled|Store everything in Drive|Her şeyi Drive'da sakla
h_st_enabled|Reports, analyses and statistics, every few hours.|Raporlar, analizler ve istatistikler, birkaç saatte bir.
f_st_videos|Also videos and thumbnails|Videoları ve kapakları da
h_st_videos|Finished videos are copied to Drive (a few per run).|Hazır videolar Drive'a kopyalanır (her seferde birkaç tane).
f_st_delete|Free disk space after backup|Yedekten sonra diskte yer aç
h_st_delete|Deletes a video from this PC once it is safely in Drive.|Video Drive'a güvenle geçince bu bilgisayardan silinir.
f_st_every|Back up every (hours)|Yedekleme sıklığı (saat)
st_sync_now|Back up now|Şimdi yedekle
st_sync_started|Backup started.|Yedekleme başladı.
st_sync|Backing up to Google Drive…|Google Drive'a yedekleniyor…
st_sync_done|Google Drive backup done|Google Drive yedeği tamam
sync_reports|reports|rapor
sync_stats|statistics|istatistik
sync_analyses|analyses|analiz
sync_videos|videos|video
sync_errors|error reports|hata raporu
st_prompt_title|Where should your data live?|Verilerin nerede saklansın?
st_prompt|New in 1.5: every report, analysis, statistic and video can be stored in Google Drive. Choose the Google account (for example the one with the most free space). You can change it any time in Settings → Accounts & Drive.|1.5'te yeni: tüm raporlar, analizler, istatistikler ve videolar Google Drive'da saklanabilir. Google hesabını seç (ör. en çok boş alanı olan). İstediğin zaman Ayarlar → Hesaplar & Drive'dan değiştirebilirsin.
h_music|Safe choices: no music, free CC0 music online, Freesound (CC0) or your own folder with music you may use.|Güvenli seçenekler: müziksiz, ücretsiz CC0 müzik, Freesound (CC0) ya da kullanma iznin olan müziklerin klasörü.
h_fact_check|The AI checks names, numbers and claims again and fixes small mistakes. Risky videos wait for you.|Yapay zekâ isimleri, sayıları ve iddiaları bir kez daha kontrol edip küçük hataları düzeltir. Riskli videolar seni bekler.
h_github_token|Lets the bug button send reports in one click. Make a fine-grained token with "Issues: read and write" for this repo only.|Hata düğmesinin raporu tek tıkla göndermesini sağlar. Sadece bu repo için "Issues: read and write" izinli ince ayarlı token oluştur.
h_auto_report|Needs the GitHub token above. New errors are sent by themselves (keys and personal data removed).|Yukarıdaki GitHub token gerekir. Yeni hatalar kendiliğinden gönderilir (anahtarlar ve kişisel bilgiler silinir).
h_schedule_publish|Videos are made up to 10 hours early and YouTube publishes them on time, even if your PC is off.|Videolar 10 saate kadar önce hazırlanır, YouTube zamanı gelince yayınlar; bilgisayar kapalı olsa bile.
h_quality_loop|An editor scores each script and rewrites weak ones (max 2 rounds).|Bir editör her metni puanlar, zayıf olanları yeniden yazar (en fazla 2 tur).
h_research|Looks at similar successful Shorts before writing.|Yazmadan önce benzer başarılı Shorts'lara bakar.
h_first_comment|After upload the channel asks viewers a question in the comments (pin it in Studio if you like).|Yüklemeden sonra kanal yorumlarda izleyicilere bir soru sorar (istersen Studio'dan sabitle).
h_moderation|Hide = spam and insults wait in YouTube Studio for review. Comments are never deleted.|Gizle = spam ve hakaretler YouTube Studio'da incelemeyi bekler. Yorumlar asla silinmez.
h_close_to_tray|The X keeps the autopilot running in the tray. To quit: tray icon → Quit.|X'e basınca otomatik pilot tepside çalışmaya devam eder. Tamamen kapatmak için: tepsi simgesi → Çık.
h_threads|Fewer = cooler and quieter PC, but slower videos.|Az = daha serin ve sessiz bilgisayar, ama video daha yavaş çıkar.
h_quota_limit|YouTube's daily API allowance (10,000 by default). Uploads are always protected first.|YouTube'un günlük API hakkı (varsayılan 10.000). Yüklemeler her zaman önce korunur.
h_clip|How often the background picture changes (seconds).|Arka plan görüntüsünün kaç saniyede bir değiştiği.
h_privacy|Public for growth; Private to test first.|Büyümek için Herkese açık; önce denemek için Özel.
h_editor|The app's own editor: styled captions, zoom, stickers, sound effects and music. Off = simple captions.|Uygulamanın kendi kurgusu: stilli altyazı, zoom, çıkartma, ses efekti ve müzik. Kapalı = basit altyazı.
h_sticker_source|Your folder: put GIF/PNG files in the folder chosen in Settings → Media.|Kendi klasörün: Ayarlar → Medya'da seçtiğin klasöre GIF/PNG koy.
h_sfx_source|Built-in always works. Pixabay sounds: download them into your sound folder and choose "My folder".|Hazır sesler her zaman çalışır. Pixabay sesleri: indirip ses klasörüne koy, "Kendi klasörüm"ü seç.
h_music_genre|Used to pick online music and files from your folder (put the genre in the file name, e.g. lofi_1.mp3).|Çevrim içi müzik ve klasöründen dosya seçerken kullanılır (dosya adına türü yaz, ör. lofi_1.mp3).
h_smtp|For Gmail use an app password, not your normal password. Stored encrypted.|Gmail için normal şifreni değil uygulama şifresi kullan. Şifreli saklanır.
h_send_reports|With a GitHub token: a numbers-only summary goes to the repo's Issues with the "report" label. The repo is public, so it is off by default.|GitHub token ile: sadece sayılardan oluşan özet repodaki Issues'a "report" etiketiyle gider. Repo herkese açık olduğu için varsayılan kapalı.
"""


def _load() -> dict[str, dict[str, str]]:
    table: dict[str, dict[str, str]] = {}
    for line in _TABLE.strip().splitlines():
        if not line.strip():
            continue
        key, *cells = line.split("|")
        table[key.strip()] = {lang: cell.replace("\\n", "\n")
                              for lang, cell in zip(_ORDER, cells) if cell}
    return table


STRINGS = _load()


def t(key: str, lang: str = "en") -> str:
    row = STRINGS.get(key)
    if not row:
        return key
    return row.get(lang) or row.get("en") or key


_SHORT = {
    "en": ("K", "M"), "tr": ("bin", "Mn"), "de": ("Tsd.", "Mio."), "es": ("mil", "M"),
    "fr": ("k", "M"), "pt": ("mil", "mi"), "it": ("k", "Mln"), "ru": ("тыс.", "млн"),
    "ja": ("千", "百万"), "zh": ("千", "百万"),
}
_SEP = {  # (thousands, decimal)
    "en": (",", "."), "ja": (",", "."), "zh": (",", "."), "tr": (".", ","), "de": (".", ","),
    "es": (".", ","), "pt": (".", ","), "it": (".", ","), "fr": ("\u202f", ","), "ru": ("\u202f", ","),
}


def num(n, lang: str = "en", short: bool = False) -> str:
    """Format a number for the UI: 12.345 / 12,345 / 1,2B / 3.4M …"""
    if n is None or n == "":
        return "–"
    try:
        n = float(n)
    except (TypeError, ValueError):
        return str(n)
    th, dec = _SEP.get(lang, _SEP["en"])
    if short and abs(n) >= 10_000:  # 1.552 stays 1.552: "1,6B" looked like a different number
        k, m = _SHORT.get(lang, _SHORT["en"])
        value, unit = (n / 1_000_000, m) if abs(n) >= 1_000_000 else (n / 1000, k)
        text = f"{value:.1f}".rstrip("0").rstrip(".").replace(".", dec)
        space = "" if unit in ("K", "M", "k", "B") else " "
        return f"{text}{space}{unit}"
    if n != int(n):
        return f"{n:,.1f}".replace(",", "\0").replace(".", dec).replace("\0", th)
    return f"{int(n):,}".replace(",", th)


def pct(value, lang: str = "en") -> str:
    """78 -> "%78" in Turkish, "78%" elsewhere."""
    if value is None or value == "":
        return "–"
    v = f"{float(value):.0f}"
    return f"%{v}" if lang == "tr" else f"{v}%"
