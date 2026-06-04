# University Agent Project

Universite ogrencileri icin gelistirilen RAG ve akademik veri destekli yapay zeka asistanidir. Sistem, universite dokumanlarindan kaynakli cevap uretir; ogrenci transkripti, ders katalogu, onkosullar ve kredi bilgileri gibi yapisal verileri kullanarak kisisel akademik yonlendirme yapar.

Bu proje okul projesi kapsaminda hazirlanmistir. Amac yalnizca genel bir chatbot yapmak degil, universite dikeyinde kullanilabilecek daha guvenilir bir akademik asistan mimarisinin temelini kurmaktir.

## Temel Ozellikler

- Dokumanlara dayali RAG soru-cevap sistemi
- PDF, Markdown ve metin dosyalarindan dokuman yukleme
- ChromaDB ile lokal vector store
- Google Gemini ile LLM cevap uretimi
- Kaynak gosterimli cevaplar
- JSON tabanli session memory
- Ogrenci profili ve transkript verisiyle kisisellestirme
- Mezuniyet ilerlemesi hesaplama
- Ders onkosul kontrolu
- Alinabilecek dersleri listeleme
- Transkript basari paternine gore secmeli ders onerisi
- Cevap uretim adimlarini gosteren tool/retrieval trace bilgisi
- Ogrenci/danisman rol secimi
- FastAPI backend ve statik dashboard arayuzu

## Proje Mantigi

Sistem iki bilgi tipini birlikte kullanir:

1. **Dokumansal bilgi**
   - Mufredat
   - Staj yonergeleri
   - Universite/birim kurallari
   - PDF veya Markdown kaynaklar

2. **Yapisal akademik bilgi**
   - Ogrenci transkripti
   - GPA
   - Tamamlanan dersler
   - Harf notlari
   - Ders katalogu
   - Onkosullar
   - AKTS/kredi bilgileri

RAG katmani metinsel kurallari bulmak icin kullanilir. Kredi, onkosul, mezuniyet ve ders onerisi gibi hesaplanabilir konular ise servis/tool mantigiyla deterministik olarak hesaplanir. LLM bu sonuclari kullaniciya dogal ve aciklayici sekilde aktarir.

## Mimari

```text
frontend/index.html
        |
        | HTTP
        v
app/main.py                  FastAPI endpointleri
        |
        v
app/services/rag_service.py  Chat akisi, RAG + akademik tool yonlendirme
        |
        +--> chroma_store.py  Vector DB arama/yukleme
        +--> ingest.py        PDF/MD/TXT dokuman ingestion
        +--> student_service.py
        |       - ogrenci profili
        |       - mezuniyet ilerlemesi
        |       - onkosul kontrolu
        |       - secmeli ders onerisi
        +--> memory.py        JSON session memory
        +--> llm_client.py    Gemini LLM istemcisi
```

## Klasor Yapisi

```text
app/
  main.py                    FastAPI uygulamasi
  schemas.py                 API request/response modelleri
  services/
    chroma_store.py          ChromaDB vector store islemleri
    ingest.py                Dokuman okuma ve ChromaDB'ye yukleme
    llm_client.py            Gemini baglantisi
    memory.py                Kalici session memory
    rag_service.py           Chat akisi ve LLM orchestration
    student_service.py       Ogrenci/ders hesaplama servisleri

frontend/
  index.html                 Ana dashboard/chat arayuzu
  app.py                     Alternatif Streamlit arayuzu
  gradio_app.py              Alternatif Gradio arayuzu

data/
  documents/                 RAG kaynak dokumanlari
  mock/                      Demo ogrenci ve ders verileri
  chroma_store/              Lokal vector DB verisi (git'e alinmaz)
  memory/                    Session memory dosyalari (git'e alinmaz)

AGENT_SYSTEM_ROADMAP.md      Uzun vadeli agent sistemi hedefleri
PROJECT_PLAN.md              Sprint/proje plani
requirements.txt             Python bagimliliklari
```

## Kurulum

### 1. Sanal ortam olustur

```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
```

Python 3.11 yoksa kurulu surumleri kontrol et:

```powershell
py -0p
```

### 2. Bagimliliklari yukle

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Ortam degiskenlerini ayarla

`.env.example` dosyasini `.env` olarak kopyala:

```powershell
Copy-Item .env.example .env
```

Sonra `.env` icine Gemini API anahtarini yaz:

```text
GEMINI_API_KEY=your-api-key-here
```

API anahtari Google AI Studio uzerinden alinabilir.

## Dokumanlari Yukleme

`data/documents/` klasorune `.pdf`, `.md` veya `.txt` dosyalari eklenir.

Ardindan:

```powershell
python -m app.services.ingest --reset
```

Bu komut:

- dokumanlari okur,
- PDF'lerden metin cikarir,
- metinleri chunk'lara boler,
- ChromaDB vector store'a yukler.

Not: Taranmis/resim tabanli PDF'ler OCR gerektirebilir. Mevcut sistem metin tabanli PDF'leri isler.

## Calistirma

### Backend

```powershell
uvicorn app.main:app --reload
```

Backend adresi:

```text
http://127.0.0.1:8000
```

Swagger dokumantasyonu:

```text
http://127.0.0.1:8000/docs
```

### Frontend

Ana arayuz:

```powershell
start frontend\index.html
```

Alternatif Streamlit arayuzu:

```powershell
streamlit run frontend/app.py
```

## API Endpointleri

| Method | Endpoint | Aciklama |
| --- | --- | --- |
| GET | `/health` | Backend saglik kontrolu |
| POST | `/chat` | RAG/tool destekli sohbet |
| GET | `/stats` | ChromaDB ve memory istatistikleri |
| POST | `/memory/clear` | Session gecmisini temizleme |
| GET | `/memory/sessions` | Aktif session listesi |
| GET | `/students` | Demo ogrenci profilleri |
| GET | `/students/{student_id}/progress` | Mezuniyet ilerlemesi |
| GET | `/students/{student_id}/eligible-courses` | Alinabilecek dersler |
| GET | `/students/{student_id}/elective-recommendations` | Transkripte gore secmeli ders onerisi |
| GET | `/students/{student_id}/check-prereq/{course_code}` | Ders onkosul kontrolu |

## Testler

LLM veya API anahtari gerektirmeyen deterministik servis testleri:

```powershell
python -m unittest discover
```

## Demo Sorulari

Frontend veya `/chat` endpointi uzerinden su sorular denenebilir:

- `Staj kosullari neler?`
- `Mezuniyet icin kac kredim kaldi?`
- `BM308 alabilir miyim?`
- `Bu donem hangi dersleri alabilirim?`
- `Hangi dersleri seceyim sence?`
- `Onumuzdeki donem hangi secmeli dersleri onerirsin?`

## Veri Kaynaklari

### RAG dokumanlari

`data/documents/` altindaki dosyalar RAG kaynaklaridir. Ornek:

- `mufredat.md`
- `AKU_BM_STAJ_REHBERI.pdf`
- `AKU-LISANS-PROGRAMLARI-YAZ-STAJI-YONERGESI.pdf`

### Mock akademik veri

`data/mock/` altindaki JSON dosyalari demo amaclidir:

- `students.json`: ogrenci profili ve transkript
- `courses.json`: ders katalogu, donem ve onkosul bilgileri

Varsayilan demo ogrenci ID'si:

```text
202400001
```

Bu veri anonim demo verisidir; gercek ogrenci bilgisi icermemelidir.

Gercek sistemde bu veriler ogrenci bilgi sistemi veya veritabani entegrasyonu ile alinmalidir.

## Git ve Lokal Dosyalar

Asagidaki dosyalar repoya alinmaz:

- `.env`
- `venv/`
- `__pycache__/`
- `data/chroma_store/`
- `data/memory/`
- `data/chroma_store_broken/`

Bu dosyalar lokal calisma sirasinda uretilir. GitHub'a yuklenmemelidir.

## Mevcut Sinirlar

- PDF extraction yalnizca metin tabanli PDF'lerde guvenilirdir.
- Taranmis PDF'ler icin OCR katmani eklenmemistir.
- Ders onerisi demo verisine dayanir; gercek acilan ders listesi ayrica kontrol edilmelidir.
- CORS ayari lokal gelistirme icin aciktir.
- Mock ogrenci verisi demo amaclidir.

## Gelistirme Yol Haritasi

Detayli agent hedefleri icin:

```text
AGENT_SYSTEM_ROADMAP.md
```

Kisa vadeli teknik hedefler:

- RAG retrieval kalite esigi eklemek
- Kategori bazli dokuman arama yapmak
- Tool trace bilgisini frontend'de gostermek
- Testleri eklemek
- `RAGService` icindeki sorumluluklari `DocumentQAService` ve `AcademicAgentService` olarak ayirmak
