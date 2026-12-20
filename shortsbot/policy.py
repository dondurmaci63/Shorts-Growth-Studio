"""Policy protection: sensitive topics, banned terms, disclaimers and the pre-publish checklist."""

from __future__ import annotations

import json
import re

SENSITIVE = {
    "health": r"health|medic|doctor|disease|symptom|cancer|diet|weight loss|vaccin|drug|pill|therapy|mental|"
              r"depress|anxiety|supplement|sağlık|hastal|ilaç|doktor|tedavi|diyet|kilo|vitamin|"
              r"salud|médic|gesundheit|krank|santé|maladie|saúde|doença|salute|malatt|здоров|болезн",
    "finance": r"invest|stock market|crypto|bitcoin|trading|forex|loan|debt|tax|retire|income|money tip|"
               r"borsa|yatırım|kripto|hisse|kredi|vergi|faiz|döviz|para kazan|"
               r"inversi|bolsa|finanz|aktie|invest|bourse|crypto|investimento|azioni|инвест|акци|крипт",
    "legal": r"lawyer|legal advice|lawsuit|court|visa|immigration|avukat|dava|mahkeme|vize|"
             r"abogado|anwalt|avocat|advogado|avvocato|юрист|суд",
    "news": r"breaking|election|war|attack|protest|seçim|savaş|saldırı|elecci|guerra|wahl|krieg|élection|guerre",
}
_RX = {k: re.compile(rf"\b({v})", re.I) for k, v in SENSITIVE.items()}

DISCLAIMER = {
    "health": {"en": "Information only, not medical advice. Talk to a doctor about your health.",
               "tr": "Sadece bilgi amaçlıdır, tıbbi tavsiye değildir. Sağlığınız için doktora danışın.",
               "es": "Solo información, no es consejo médico. Consulta a un médico.",
               "de": "Nur zur Information, keine medizinische Beratung. Sprich mit einem Arzt.",
               "fr": "À titre d'information, pas un avis médical. Parlez-en à un médecin.",
               "pt": "Apenas informação, não é aconselhamento médico. Consulte um médico."},
    "finance": {"en": "Information only, not financial advice. Do your own research before investing.",
                "tr": "Sadece bilgi amaçlıdır, yatırım tavsiyesi değildir. Yatırım öncesi kendi araştırmanızı yapın.",
                "es": "Solo información, no es asesoría financiera.",
                "de": "Nur zur Information, keine Finanzberatung.",
                "fr": "À titre d'information, pas un conseil financier.",
                "pt": "Apenas informação, não é recomendação financeira."},
    "legal": {"en": "General information, not legal advice.",
              "tr": "Genel bilgidir, hukuki tavsiye değildir.",
              "es": "Información general, no es asesoría legal.",
              "de": "Allgemeine Information, keine Rechtsberatung.",
              "fr": "Information générale, pas un conseil juridique.",
              "pt": "Informação geral, não é aconselhamento jurídico."},
    "news": {"en": "Sources and date are in the description.",
             "tr": "Kaynaklar ve tarih açıklamada.",
             "es": "Fuentes y fecha en la descripción.",
             "de": "Quellen und Datum in der Beschreibung.",
             "fr": "Sources et date dans la description.",
             "pt": "Fontes e data na descrição."},
}


def sensitive_kind(*texts: str) -> str:
    """'health' / 'finance' / 'legal' / 'news' or '' for the first match in the texts."""
    blob = " ".join(t for t in texts if t)
    for kind, rx in _RX.items():
        if rx.search(blob):
            return kind
    return ""


def disclaimer(kind: str, lang: str) -> str:
    table = DISCLAIMER.get(kind) or {}
    return table.get(lang) or table.get("en", "")


def banned_found(ch: dict, *texts: str) -> list[str]:
    """Banned words / topics of the channel that appear in the texts (whole words, case ignored)."""
    terms = [t.strip() for t in ch.get("banned_terms") or [] if t and t.strip()]
    blob = " ".join(x for x in texts if x).lower()
    found = []
    for term in terms:
        if re.search(rf"(?<!\w){re.escape(term.lower())}(?!\w)", blob):
            found.append(term)
    return found


def banned_rule(ch: dict) -> str:
    terms = [t.strip() for t in ch.get("banned_terms") or [] if t and t.strip()]
    return ("- Never mention or use these words or topics: " + ", ".join(terms[:60]) + ".\n") if terms else ""


def checklist(ch: dict, plan: dict, md: dict, check: dict, qc: list, originality: dict,
              licences: list[dict], sensitive: str, other_platform_mark: str = "") -> list[dict]:
    """The pre-publish checklist. Each item: key, ok (True/False/None = not checked), note."""
    text = " ".join([plan.get("script", ""), md.get("title", ""), md.get("description", "")])
    banned = banned_found(ch, text)
    items = [
        {"key": "synthetic_label", "ok": bool(ch.get("contains_synthetic_media", True)),
         "note": "containsSyntheticMedia"},
        {"key": "made_for_kids", "ok": True, "note": "yes" if ch.get("made_for_kids") else "no"},
        {"key": "facts", "ok": None if check.get("verdict") in (None, "off", "unchecked") else check.get("verdict") != "risky",
         "note": check.get("verdict", "")},
        {"key": "banned_terms", "ok": not banned, "note": ", ".join(banned)},
        {"key": "profanity", "ok": not any("profanity" in i for i in check.get("issues", []) if isinstance(i, str))
         or bool(ch.get("profanity_filter", True)), "note": ""},
        {"key": "originality", "ok": originality.get("ok", True) if originality else None,
         "note": originality.get("note", "") if originality else ""},
        {"key": "sensitive", "ok": True if not sensitive else bool(plan.get("disclaimer_added")),
         "note": sensitive},
        {"key": "licences", "ok": bool(licences) or None, "note": f"{len(licences)} items"},
        {"key": "video_quality", "ok": None if qc is None else not qc, "note": "; ".join(qc or [])[:200]},
        {"key": "other_platform_watermark", "ok": not other_platform_mark, "note": other_platform_mark},
    ]
    return items


def blocking(items: list[dict]) -> list[str]:
    """Checklist items that must stop automatic publishing."""
    hard = {"banned_terms", "facts", "originality", "video_quality", "other_platform_watermark"}
    return [i["key"] for i in items if i["key"] in hard and i["ok"] is False]


def dumps(items: list[dict]) -> str:
    return json.dumps(items, ensure_ascii=False)


def platform_mark(ffprobe_tags: dict) -> str:
    """A video downloaded from another platform carries its mark in the file tags; we never repost those."""
    blob = json.dumps(ffprobe_tags or {}).lower()
    for name, needle in (("TikTok", "tiktok"), ("Instagram", "instagram"), ("CapCut", "capcut"),
                         ("Snapchat", "snapchat"), ("Kuaishou", "kwai")):
        if needle in blob:
            return name
    return ""
