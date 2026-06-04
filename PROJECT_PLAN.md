# University Agent Project - Proje Plani

## Amaç

Universite ogrencileri icin dokumanlara dayali, kaynak gosteren ve ogrenci
verisiyle kisisellestirilebilen bir AI asistan. Once RAG chatbot, sonra
tool destekli akademik asistan ve agent temelleri.

## Ogrenme Yaklasimi

Her sprint bir konsepte odaklanir:
1. RAG'i ogren -> calisan chatbot yap
2. Memory'yi ogren -> kisileslestir
3. Agent'i ogren -> aksiyon aldir

## Sprint Plani

### Sprint 1: RAG Chatbot (MVP - Hocaya Goster) TAMAMLANDI

**Hedef:** Calisan, demo edilebilir bir RAG chatbot.

**Ne Ogrenirsin:**
- RAG nedir, nasil calisir?
- Embedding nedir?
- Chunking nedir?
- ChromaDB nedir?

**Yapildi:**
- [x] ChromaDB vector store kurulumu (akilli chunking)
- [x] Dokuman ingestion (yukleme)
- [x] RAG pipeline (sor -> bul -> cevapla)
- [x] Statik dashboard frontend
- [x] Alternatif Streamlit/Gradio frontend dosyalari
- [x] Kaynak gosterimi
- [x] Kalici memory (JSON dosya tabanli)
- [x] Rol bazli cevaplar (student/advisor)
- [x] Dokumanlar (mufredat, staj, ders katalogu)
- [x] API endpoint'leri (/chat, /stats, /memory)

**Cikti:** Hocaya gosterilecek demo.

---

### Sprint 2: Dokuman Zenginlestirme + Gerçek Üniversite Verileri

**Hedef:** Gerçek üniversite dokümanlariyla calisan sistem.

**Ne Ogrenirsin:**
- Chunking stratejileri
- Retrieval kalitesi nasil ölçülür?
- Prompt engineering

**Yapilacaklar:**
- [ ] Gerçek üniversite dokümanlarini ekle (PDF -> Markdown dönüstürme)
- [ ] Chunking stratejisini iyilestir
- [ ] Retrieval kalitesini artir
- [ ] Hata durumlarini yonet
- [ ] Loading states, bos durumlar

**Cikti:** Gerçek dokümanlarla calisan saglam sistem.

---

### Sprint 3: Memory + Kisileslestirme DEVAM EDIYOR

**Hedef:** Ogrencinin durumunu hatirlayan, kisileslestirilmis cevaplar.

**Ne Ogrenirsin:**
- Memory türleri (session vs long-term)
- Context window yönetimi
- Message summarization

**Yapilacaklar:**
- [x] Mock ogrenci profilleri (transkript, GPA, dersler)
- [x] "Benim durumuma göre cevap ver" özelligi
- [x] Mezuniyet ilerlemesi hesaplama
- [x] Onkosul kontrolu
- [x] Transkript basari paternine gore secmeli ders onerisi
- [ ] Memory özetleme (uzun konusmalar)
- [ ] Önemli bilgi çikarma (ögrenci hedefleri, tercihler)
- [ ] Vector-based memory search (önceki konusmalarda ara)

**Cikti:** "Ben CS302'den kaldim, ne yapmaliyim?" -> Kisisel cevap.

---

### Sprint 4: Agent (Sonraki Asama)

**Hedef:** Sadece cevap degil, aksiyon alan sistem.

**Ne Ogrenirsin:**
- Agent pattern'leri
- Tool calling
- Multi-step planning
- Orchestration

**Yapilacaklar:**
- [x] Basit tool destekli secmeli ders onerisi
- [ ] Tool calling katmanini ayri servis haline getir
- [ ] Ders plani olustur, risk analizi yap
- [ ] Multi-step islemler
- [ ] "What-if" simulasyonlari
- [ ] Proaktif uyari sistemi
- [ ] Ders seçimi önerisi

**Cikti:** Gerçek bir ögrenci asistani.

---

## Simdiki Durum

**Sprint 1:** Tamamlandi.

**Sprint 2:** Temel dokuman ingestion ve PDF destegi var, kalite iyilestirme devam ediyor.

**Sprint 3:** Ogrenci verisiyle kisisellestirme basladi.

## Calistirma Sirasi

```powershell
# 1. Dokümanlari yükle
python -m app.services.ingest --reset

# 2. Backend baslat
uvicorn app.main:app --reload

# 3. Frontend baslat
start frontend\index.html

# Alternatif:
# streamlit run frontend/app.py
```

## Doküman Ekleme

```
data/documents/ klasörüne:
- .md dosyasi ekle (Markdown)
- .txt dosyasi ekle (Duz metin)
- .pdf dosyasi ekle (metin tabanli PDF)

Sonra:
python -m app.services.ingest --reset
```

Dosya adina göre otomatik kategori:
- `staj*.md` → internship
- `mezuniyet*.md` → graduation  
- `mufredat*.md` → curriculum
- `ders*.md` → courses
- `yonetmelik*.md` → regulations
