"""BookStat classroom prototype: cover OCR + catalog search + 30-class CNN suggestions.

Run from your book-cover-classification-bookstat repository:
    python -m streamlit run demo/app.py

Place this file at demo/app.py (repository root is one level above demo/).
Uses existing local checkpoint files and a .env Google Books API key.
"""

from __future__ import annotations

import hashlib
import html
import os
import re
import unicodedata
from difflib import SequenceMatcher
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import streamlit as st
import torch
import torch.nn as nn
from dotenv import load_dotenv
from PIL import Image, ImageOps, ImageEnhance, UnidentifiedImageError
from ocr_matcher import ocr_candidates, merge_ocr_results
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
CHECKPOINTS = ROOT / "checkpoints"
META = ROOT / "data" / "metadata" / "book30-listing-train.csv"
GOOGLE_KEY = os.getenv("GOOGLE_BOOKS_API_KEY", "").strip()
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

st.set_page_config(page_title="BookStat | Kapaktan Kitap Bul", page_icon="📚", layout="wide")
st.title("📚 BookStat — Kapaktan Kitap Bul")
st.caption("Araştırma prototipi · OCR + kitap kataloğu + kendi eğittiğimiz CNN modelleri")
st.info(
    "OCR metni ve katalog eşleştirmesi kullanıcı tarafından kontrol edilmelidir. "
    "CNN çıktıları kesin kitap türü değil, kapak görüntüsünden öneridir."
)

@st.cache_resource(show_spinner="OCR modeli hazırlanıyor…")
def get_ocr_reader():
    import easyocr
    # GPU belleğini iki CNN modeline ayırmak için OCR'yi CPU'da tutuyoruz.
    return easyocr.Reader(["tr", "en"], gpu=False)

@st.cache_data
def get_category_names():
    data = pd.read_csv(
        META,
        header=None,
        names=["id", "filename", "url", "title", "author", "label", "category"],
        encoding="latin1",
    )
    data["label"] = pd.to_numeric(data["label"], errors="coerce")
    data = data.dropna(subset=["label", "category"])
    mapping = {int(k): str(v) for k, v in data.groupby("label")["category"].first().items()}
    if len(mapping) != 30:
        raise ValueError(f"Kategori eşleşmesi eksik: {len(mapping)}/30")
    return mapping

@st.cache_resource(show_spinner="CNN modeli yükleniyor…")
def get_cnn(model_name: str):
    if model_name == "ResNet50":
        net = models.resnet50(weights=None)
        net.fc = nn.Linear(net.fc.in_features, 30)
        checkpoint = CHECKPOINTS / "resnet50_finetune_best.pth"
    elif model_name == "EfficientNet-B0":
        net = models.efficientnet_b0(weights=None)
        net.classifier[1] = nn.Linear(net.classifier[1].in_features, 30)
        checkpoint = CHECKPOINTS / "efficientnet_b0_finetune_best.pth"
    else:
        raise ValueError("Bilinmeyen model")
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Checkpoint yok: {checkpoint}")
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    net.load_state_dict(state["model_state_dict"])
    return net.to(DEVICE).eval()

TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])

def predict_categories(image: Image.Image, model_name: str):
    x = TRANSFORM(image.convert("RGB")).unsqueeze(0).to(DEVICE)
    net = get_cnn(model_name)
    with torch.inference_mode():
        probs = torch.softmax(net(x), dim=1)
        scores, labels = probs.topk(5, dim=1)
    names = get_category_names()
    return [
        {"Sıra": index + 1, "Kategori": names.get(int(label), str(label)),
         "Model skoru (%)": round(float(score) * 100, 2)}
        for index, (label, score) in enumerate(
            zip(labels[0].cpu().tolist(), scores[0].cpu().tolist())
        )
    ]

def clean_description(value):
    if isinstance(value, dict):
        value = value.get("value", "")
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(value or ""))).split())

def normalize_text(text: str) -> str:
    """Karşılaştırma için noktalama ve fazla boşlukları gider."""
    text = unicodedata.normalize("NFKC", str(text or "")).casefold()
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio()


def title_matches(query: str, result_title: str) -> bool:
    a, b = normalize_text(query), normalize_text(result_title)
    return bool(a and b and (a in b or b in a or similarity(a, b) >= 0.61))


def author_matches(query: str, result_authors: str) -> bool:
    if not query.strip():
        return True  # Yazar belirtilmediyse doğrulama yapılamaz.
    a, b = normalize_text(query), normalize_text(result_authors)
    if not b:
        return False
    words = a.split()
    # İsim ve soyad birlikte bulunuyorsa baş harfi farklı olsa da eşleşme kabul edilir.
    if len(words) >= 2 and len(words[-1]) >= 4:
        if words[-1] in b.split() and words[0] in b.split():
            return True
    return similarity(a, b) >= 0.72


def ocr_suggestions(raw_results, height: int):
    """Return multiple title/author options rather than largest-font guesses."""
    return ocr_candidates(raw_results, height)


def enhanced_ocr(image, reader):
    """Optional second OCR pass to catch small/low contrast text."""
    adjusted = ImageEnhance.Sharpness(ImageOps.autocontrast(image.convert("RGB"))).enhance(1.45)
    return reader.readtext(
        np.array(adjusted), detail=1,
        contrast_ths=0.18, adjust_contrast=0.65,
    )


def catalog_crosscheck(titles, ocr_lines, limit=2):
    """Check a small number of OCR title hypotheses against catalog metadata.

    Catalog text is used as a second source of evidence. No entry is auto-selected.
    """
    scored = []
    messages = []
    for hypothesis in titles[:limit]:
        if not hypothesis.strip():
            continue
        # Search by title alone: the OCR author guess might be incorrect.
        records, message = google_search(hypothesis, "")
        if message:
            messages.append(message)
        # Google Books adaylarının OCR'deki yazar metniyle uyumu düşükse
        # Open Library'yi de kontrol et; ilk bulunan başlığa körü körüne güvenme.
        best_evidence = max(
            (max((similarity(line, r["authors"]) for line in ocr_lines), default=0.0)
             for r in records if r["authors"]),
            default=0.0,
        )
        if not records or best_evidence < 0.65:
            alternatives, message = open_library_search(hypothesis, "")
            records = records + alternatives
            if message:
                messages.append(message)
        for record in records:
            title_score = similarity(hypothesis, record["title"])
            if title_score < 0.56:
                continue
            # Does any OCR line resemble a returned catalog author?
            author_score = max(
                (similarity(line, record["authors"]) for line in ocr_lines),
                default=0.0,
            ) if record["authors"] else 0.0
            combined = 0.78 * title_score + 0.22 * author_score
            scored.append({
                "title_hypothesis": hypothesis,
                "record": record,
                "title_score": title_score,
                "author_score": author_score,
                "combined_score": combined,
            })
    scored.sort(key=lambda x: x["combined_score"], reverse=True)
    unique = []
    seen = set()
    for candidate in scored:
        record_id = candidate["record"]["id"]
        if record_id not in seen:
            seen.add(record_id)
            unique.append(candidate)
        if len(unique) >= 8:
            break
    return unique, " ".join(messages)


@st.cache_data(ttl=3600, show_spinner=False)
def google_search(title: str, author: str):
    if not GOOGLE_KEY:
        return [], "Google Books API anahtarı yok; Open Library ile devam ediliyor."
    query = " ".join(x for x in (title, author) if x.strip())
    try:
        response = requests.get(
            "https://www.googleapis.com/books/v1/volumes",
            params={"q": query, "maxResults": 20, "printType": "books", "key": GOOGLE_KEY},
            timeout=20,
        )
        response.raise_for_status()
        items = response.json().get("items", [])
    except requests.RequestException as exc:
        return [], f"Google Books erişimi başarısız ({exc}); Open Library deneniyor."

    records = []
    for item in items:
        info = item.get("volumeInfo") or {}
        authors = ", ".join(info.get("authors") or [])
        title_value = info.get("title") or ""
        records.append({
            "id": "google:" + str(item.get("id", "")), "source": "Google Books",
            "title": title_value, "authors": authors,
            "publisher": info.get("publisher") or "", "date": info.get("publishedDate") or "",
            "pages": info.get("pageCount"), "language": info.get("language") or "",
            "isbn": ", ".join(x.get("identifier", "") for x in (info.get("industryIdentifiers") or [])),
            "description": clean_description(info.get("description")),
            "url": info.get("infoLink") or "", "work_key": "",
        })
    return records, ""

@st.cache_data(ttl=3600, show_spinner=False)
def open_library_search(title: str, author: str):
    params = {"title": title, "limit": 12}
    if author.strip():
        params["author"] = author
    try:
        response = requests.get("https://openlibrary.org/search.json", params=params, timeout=20)
        response.raise_for_status()
        docs = response.json().get("docs", [])
    except requests.RequestException as exc:
        return [], f"Open Library araması başarısız: {exc}"
    records = []
    for item in docs:
        key = item.get("key", "")
        records.append({
            "id": "openlibrary:" + key,
            "source": "Open Library", "title": item.get("title") or "",
            "authors": ", ".join(item.get("author_name") or []),
            "publisher": "", "date": str(item.get("first_publish_year") or ""),
            "pages": None, "language": "", "isbn": "",
            "description": "", "url": "https://openlibrary.org" + key,
            "work_key": key,
        })
    return records, ""

def lookup_books(title: str, author: str):
    """Baskıları arar, bariz yanlış eser/yazar eşleşmelerini dışarıda bırakır."""
    google, google_message = google_search(title, author)

    # Google sonuçlarında doğru yazar veya başlık yoksa alternatif katalogdan ara.
    eligible_google = [b for b in google
                       if title_matches(title, b["title"])
                       and author_matches(author, b["authors"])]
    alternative, alternative_message = ([], "")
    if not eligible_google:
        alternative, alternative_message = open_library_search(title, author)

    merged = eligible_google + [b for b in alternative
                                if title_matches(title, b["title"])
                                and author_matches(author, b["authors"])]
    unique = {b["id"]: b for b in merged}
    books = list(unique.values())
    books.sort(key=lambda b: (
        0.70 * similarity(title, b["title"])
        + (0.30 * similarity(author, b["authors"]) if author.strip() else 0),
        bool(b.get("description")),
    ), reverse=True)
    message = " ".join(x for x in [google_message, alternative_message] if x)
    if not books:
        message += (" Başlık ve yazarla tutarlı katalog kaydı bulunamadı. "
                    "OCR alanlarını düzeltip yeniden ara; yanlış kitabın açıklaması gösterilmeyecek.")
    return books, message.strip()

def fetch_work_description(book):
    if book["description"] or book["source"] != "Open Library":
        return book["description"]
    key = book.get("work_key", "")
    if not key.startswith("/works/"):
        return ""
    try:
        resp = requests.get(f"https://openlibrary.org{key}.json", timeout=20)
        resp.raise_for_status()
        return clean_description(resp.json().get("description"))
    except requests.RequestException:
        return ""

# Uploaded image and per-image session state
uploaded = st.file_uploader("Kitap kapağı yükle", type=["jpg", "jpeg", "png", "webp"])
if uploaded is None:
    st.caption("Başlamak için bir kapak görüntüsü yükle. İşlemleri sırayla başlatabilirsin.")
    st.stop()

raw = uploaded.getvalue()
try:
    uploaded_image = Image.open(BytesIO(raw)).convert("RGB")
except (UnidentifiedImageError, OSError):
    st.error("Görsel okunamadı. JPG veya PNG dene.")
    st.stop()

image_id = hashlib.sha256(raw).hexdigest()
if st.session_state.get("image_id") != image_id:
    st.session_state.image_id = image_id
    for key in ["ocr_result", "ocr_options", "catalog_checked", "catalog_info", "candidate_title", "candidate_author", "catalog_choice", "matches", "lookup_info", "translated_text", "translated_id", "cnn_results"]:
        st.session_state.pop(key, None)
    st.session_state.title_query = ""
    st.session_state.author_query = ""

left, right = st.columns([1, 2], gap="large")
with left:
    st.image(uploaded_image, caption=uploaded.name, use_container_width=True)

with right:
    st.subheader("1 · Kapaktaki yazıyı oku")
    second_pass = st.checkbox(
        "İkinci OCR kontrolü (kontrast + keskinlik, daha yavaş)",
        value=False,
        help="Küçük veya düşük kontrastlı yazılarda alternatif bir okuma daha yapar.",
    )
    if st.button("OCR ile metinleri çıkar", type="primary"):
        try:
            with st.spinner("OCR çalışıyor…"):
                reader = get_ocr_reader()
                raw_results = reader.readtext(np.array(uploaded_image), detail=1)
                if second_pass:
                    alternative = enhanced_ocr(uploaded_image, reader)
                    raw_results = merge_ocr_results(raw_results, alternative, uploaded_image.height)
            lines = [{"Metin": t, "OCR skoru": round(float(conf), 3)}
                     for _, t, conf in raw_results]
            st.session_state.ocr_result = lines
            st.session_state.catalog_checked = []
            for widget_name in ["candidate_title", "candidate_author", "catalog_choice"]:
                st.session_state.pop(widget_name, None)
            st.session_state.catalog_info = ""
            st.session_state.matches = []
            options = ocr_suggestions(raw_results, uploaded_image.height)
            st.session_state.ocr_options = options
            if options["titles"]:
                st.session_state.title_query = options["titles"][0]
            if options["authors"]:
                st.session_state.author_query = options["authors"][0]
        except Exception as exc:
            st.error(f"OCR çalıştırılamadı: {exc}")

    if st.session_state.get("ocr_result"):
        with st.expander("Algılanan bütün metinler", expanded=False):
            st.dataframe(
                pd.DataFrame(st.session_state.ocr_result),
                hide_index=True, use_container_width=True,
            )

        options = st.session_state.get("ocr_options") or {}
        with st.expander("🔎 İkinci kontrol: OCR adayları", expanded=True):
            st.caption(
                "Başlık artık sadece büyük harfli veya büyük puntolu satırlardan seçilmiyor. "
                "Satırları birleştirip alternatifler sunuyoruz; doğru olanı kapakla karşılaştır."
            )
            titles = options.get("titles", [])
            authors = options.get("authors", [])
            if titles:
                chosen_title = st.selectbox("Başlık adayları", titles, key="candidate_title")
            else:
                chosen_title = ""
            chosen_author = st.selectbox(
                "Yazar adayları (boş seçilebilir)",
                ["(Belirsiz / elle yazacağım)"] + authors,
                key="candidate_author",
            )
            if st.button("Seçtiğim OCR adaylarını uygula"):
                st.session_state.title_query = chosen_title
                st.session_state.author_query = (
                    "" if chosen_author.startswith("(Belirsiz") else chosen_author
                )
                st.session_state.pop("matches", None)
                st.session_state.pop("catalog_checked", None)
                st.rerun()

            st.caption(
                "Ek kontrol: En fazla iki OCR başlık adayını kataloglarda arayıp başlık ve "
                "yazar uyuşmasını karşılaştırabiliriz. Bu adım API isteği yapar."
            )
            if st.button("Katalogla ikinci kontrol yap", disabled=not titles):
                with st.spinner("OCR adayları katalogla karşılaştırılıyor…"):
                    checked, message = catalog_crosscheck(
                        titles, options.get("lines", []), limit=2,
                    )
                st.session_state.catalog_checked = checked
                st.session_state.catalog_info = message
            if st.session_state.get("catalog_info"):
                st.info(st.session_state.catalog_info)
            checked = st.session_state.get("catalog_checked") or []
            if checked:
                st.caption("Puanlar metinsel uyuşmadır; kitabın kesin tanındığını göstermez.")
                st.dataframe(pd.DataFrame([
                    {
                        "Başlık": c["record"]["title"],
                        "Yazar": c["record"]["authors"],
                        "Kaynak": c["record"]["source"],
                        "Başlık uyumu": round(100*c["title_score"]),
                        "Yazar uyumu": round(100*c["author_score"]),
                        "Kontrol": (
                            "Güçlü aday" if c["title_score"] >= .80 and c["author_score"] >= .75
                            else "Yazar doğrulanamadı" if c["author_score"] < .50
                            else "Elle kontrol et"
                        ),
                    } for c in checked
                ]), hide_index=True, use_container_width=True)
                chosen_idx = st.selectbox(
                    "Katalog destekli aday seç", list(range(len(checked))),
                    format_func=lambda i: (
                        f"{checked[i]['record']['title']} — "
                        f"{checked[i]['record']['authors']}"
                    ),
                    key="catalog_choice",
                )
                if st.button("Seçilen katalog adayını başlık/yazara uygula"):
                    selected = checked[chosen_idx]["record"]
                    st.session_state.title_query = selected["title"]
                    st.session_state.author_query = selected["authors"]
                    st.session_state.pop("matches", None)
                    st.rerun()

    st.caption("Başlığı ve yazarı mutlaka kapakla karşılaştır; OCR ve katalog puanları kesinlik değildir.")
    st.text_input("Kitap başlığı (kontrol et)", key="title_query")
    st.text_input("Yazar (katalog eşleştirmesi için önemli)", key="author_query")

    st.subheader("2 · Kitap kataloglarında ara")
    if not st.session_state.author_query.strip():
        st.warning("Yazar boş: Aynı başlıkta başka bir yazarın kitabı bulunabilir. Mümkünse kapağın yazarını gir.")

    if st.button("Kitabı ara"):
        title = st.session_state.title_query.strip()
        if not title:
            st.warning("Kitap adını gir.")
        else:
            with st.spinner("Kitap katalogları aranıyor…"):
                matches, message = lookup_books(title, st.session_state.author_query.strip())
            st.session_state.matches = matches
            st.session_state.lookup_info = message
            st.session_state.pop("translated_text", None)
            st.session_state.pop("translated_id", None)

    if st.session_state.get("lookup_info"):
        st.warning(st.session_state.lookup_info)

    matches = st.session_state.get("matches", [])
    if matches:
        selected_index = st.selectbox(
            "Doğru kitabı / baskıyı seç",
            options=list(range(len(matches))),
            format_func=lambda i: (
                f"{matches[i]['title']} · {matches[i]['authors']} · "
                f"{matches[i]['language'] or '-'} · {matches[i]['source']}"
            ),
        )
        book = matches[selected_index]
        st.markdown(f"**{book['title']}** — {book['authors'] or 'Yazar belirtilmemiş'}")
        st.caption("Kitabı/baskıyı seçerken kapak ve yazarla eşleştir. Katalog açıklaması CNN tahmini değildir.")
        st.caption(
            f"Kaynak: {book['source']} · Yayınevi: {book['publisher'] or '-'} · "
            f"Sayfa: {book['pages'] or '-'} · Dil kaydı: {book['language'] or '-'}"
        )
        if book["url"]:
            st.link_button("Katalog kaydını aç", book["url"])
        description = fetch_work_description(book)
        if description:
            st.markdown("**Kaynak açıklaması**")
            st.write(description)
            description_language = st.radio(
                "Açıklamanın gerçek dili (kayıttaki kitap dilinden farklı olabilir)",
                ["İngilizce", "Türkçe / diğer"], horizontal=True,
                key=f"description_language_{book['id']}",
            )
            if description_language == "İngilizce" and st.button("Bu açıklamayı Türkçeye çevir"):
                try:
                    import argostranslate.translate
                    with st.spinner("Çevrimdışı çeviri hazırlanıyor…"):
                        translated = argostranslate.translate.translate(description, "en", "tr")
                    st.session_state.translated_text = translated
                    st.session_state.translated_id = book["id"]
                except Exception as exc:
                    st.error(f"Çeviri yapılamadı: {exc}")
            if st.session_state.get("translated_id") == book["id"]:
                st.markdown("**Türkçe çeviri (otomatik)**")
                st.write(st.session_state.translated_text)
                st.caption("Kaynak açıklamasının makine çevirisidir, özgün kitap özeti değildir.")
        else:
            st.info("Bu katalog kaydında açıklama bulunmuyor. Başka baskı seçebilirsin.")
    elif "matches" in st.session_state:
        st.info("Katalogda eşleşme bulunamadı. Başlığı/yazarı düzeltip tekrar ara.")

st.divider()
st.subheader("3 · Eğittiğimiz CNN modelleriyle kapaktan kategori öner")
st.caption("Bu öneriler katalog metadata'sından bağımsız, yalnızca yüklediğin görsele dayanır.")
if st.button("ResNet50 ve EfficientNet-B0 tahminlerini üret"):
    predictions = {}
    for name in ["ResNet50", "EfficientNet-B0"]:
        try:
            with st.spinner(f"{name} tahmin yapıyor…"):
                predictions[name] = predict_categories(uploaded_image, name)
        except Exception as exc:
            st.error(f"{name} için tahmin alınamadı: {exc}")
    st.session_state.cnn_results = predictions

predictions = st.session_state.get("cnn_results", {})
if predictions:
    columns = st.columns(2)
    for col, name in zip(columns, ["ResNet50", "EfficientNet-B0"]):
        with col:
            st.markdown(f"**{name}**")
            if name in predictions:
                st.dataframe(pd.DataFrame(predictions[name]), hide_index=True, use_container_width=True)
    st.caption("Model skorları kalibre edilmiş doğruluk olasılıkları değildir. Kategori kullanıcı tarafından onaylanmalıdır.")

st.divider()
st.caption("Yerel ders prototipi: Görsel kalıcı olarak yüklenmez veya Supabase'e yazılmaz.")
