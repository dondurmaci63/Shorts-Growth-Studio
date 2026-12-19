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
h_music|Music can cause copyright claims. Use no music, or only tracks you are allowed to use (e.g. the YouTube Audio Library) in your own folder.|Müzik telif talebine yol açabilir. Müziksiz kullan ya da klasörüne sadece kullanma iznin olan parçaları koy (ör. YouTube Ses Kitaplığı).|Musik kann Urheberrechtsansprüche auslösen. Nutze keine Musik oder nur erlaubte Titel (z. B. YouTube-Audio-Mediathek) in deinem Ordner.|La música puede causar reclamaciones de derechos de autor. Usa sin música o solo pistas permitidas (p. ej. la Biblioteca de audio de YouTube) en tu carpeta.|La musique peut entraîner des réclamations de droits d'auteur. Utilisez « sans musique » ou seulement des titres autorisés (ex. bibliothèque audio YouTube) dans votre dossier.|Música pode gerar reivindicações de direitos autorais. Use sem música ou apenas faixas permitidas (ex.: Biblioteca de áudio do YouTube) na sua pasta.|La musica può causare reclami per copyright. Usa senza musica o solo brani consentiti (es. Libreria audio di YouTube) nella tua cartella.|Музыка может вызвать жалобы на авторские права. Используйте режим без музыки или только разрешённые треки (например, из Фонотеки YouTube) в своей папке.|音楽は著作権の申し立ての原因になります。音楽なしにするか、使用が許可された曲 (YouTubeオーディオライブラリなど) だけをフォルダに入れてください。|音乐可能引发版权声明。请选择无音乐，或只在文件夹中放入你有权使用的曲目（如 YouTube 音频库）。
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
    "en": ("K", "M"), "tr": ("B", "Mn"), "de": ("Tsd.", "Mio."), "es": ("mil", "M"),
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
    if short and abs(n) >= 1000:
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
