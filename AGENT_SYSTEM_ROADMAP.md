# Universite AI Agent Sistemi - Hedef Dokumani

## Amac

Bu projenin hedefi sadece sohbet eden bir chatbot yapmak degil; universite dikeyinde dokumanlara dayali, ogrenci verisini anlayan, akademik kurallari hesaplayabilen ve gerektiginde plan ureten bir AI asistan sistemi insa etmektir.

Baslangic noktasi RAG ve memory destekli chatbot'tur. Uzun vadeli hedef ise "slop" olmayan, gercek akademik is akisini destekleyen agent sistemidir.

## Urun Vizyonu

Sistem su iki bilgi tipini birlikte kullanmalidir:

- Metinsel bilgi: mufredat, staj esaslari, yonetmelikler, duyurular, ders kataloglari.
- Yapisal bilgi: transkript, GPA, tamamlanan dersler, kalan kredi, onkosullar, donem bilgisi.

LLM serbestce hesap yapan kaynak olmamalidir. Akademik hesaplar deterministik servisler tarafindan yapilmali, LLM ise bu sonuclari kullanarak anlasilir, kaynakli ve rol bazli cevap vermelidir.

## Mevcut Durum

Su an proje calisan bir MVP seviyesindedir:

- FastAPI backend var.
- ChromaDB tabanli RAG pipeline var.
- Dokuman ingestion sistemi var.
- JSON dosya tabanli session memory var.
- Mock ogrenci ve ders verisi var.
- Mezuniyet ilerlemesi, onkosul kontrolu ve alinabilecek dersleri hesaplayan servisler var.
- Statik dashboard/chat arayuzu var.

Bu haliyle proje "kaynakli akademik chatbot" olarak demo edilebilir. Ancak henuz tam anlamiyla agent degildir; cunku sistem soruya gore tool secip cok adimli karar akisi yurutmemektedir.

## Temel Ilke

Agent sisteminde karar ayrimi net olmalidir:

- RAG: Dokumanlarda gecen kurallari ve aciklamalari bulur.
- Tool/service: Kredi, onkosul, mezuniyet, ders uygunlugu gibi hesaplanabilir isleri yapar.
- LLM: Niyeti anlar, uygun tool sonucunu yorumlar, kullaniciya net cevap verir.

Ornek:

Kullanici: "BM308 alabilir miyim?"

Istenen akis:

1. Sistem sorunun onkosul kontrolu oldugunu anlar.
2. `check_prerequisites(student_id, "BM308")` calisir.
3. Gerekirse BM308 kuralini RAG ile dokumandan bulur.
4. LLM sadece sonucu aciklar: alinabilir mi, neden, eksik varsa neler eksik, kaynak ne.

## Asama 1: Saglam RAG Chatbot

Hedef: Dokumanlara dayali, kaynak gosteren, guvenilir bir akademik soru-cevap sistemi.

Yapilacaklar:

- Query classification ekle: staj, mezuniyet, ders, onkosul, genel akademik konu.
- Kategori bazli retrieval kullan: staj sorusunda staj dokumanlari, mufredat sorusunda curriculum.
- Retrieval kalite esigi ekle: bulunan chunk zayifsa LLM'e cevap uydurtma.
- Cevaplarda kaynak zorunlulugunu daha sistematik hale getir.
- RAG sonucunu debug edilebilir yap: hangi chunk, hangi distance, hangi kategori.
- PDF ingestion kalitesini iyilestir.

Basari kriteri:

- Sistem dokumanda olmayan bilgi icin "bulunamadi" diyebilmeli.
- Sistem cevabin hangi kaynaklara dayandigini net gosterebilmeli.

## Asama 2: Tool Destekli Akademik Asistan

Hedef: Chatbot'un sadece metin cevaplamasindan cikarak hesaplanabilir akademik islemleri dogru servislerle yapmasi.

Planlanan tool'lar:

- `get_student_profile(student_id)`
- `get_graduation_progress(student_id)`
- `check_prerequisites(student_id, course_code)`
- `get_eligible_courses(student_id, semester=None)`
- `search_documents(query, category=None)`
- `explain_policy(query)`

Yapilacaklar:

- `AcademicTools` katmani olustur.
- Tool sonuc formatlarini JSON olarak standartlastir.
- `RAGService` icindeki isleri ayir:
  - `DocumentQAService`
  - `AcademicAgentService`
- Sorudan niyet tespiti yap:
  - belge sorusu
  - onkosul kontrolu
  - mezuniyet durumu
  - ders onerisi
  - staj uygunlugu
- Tool sonucunu LLM'e "gercek veri" olarak ver, hesap yaptirma.

Basari kriteri:

- "Bu dersi alabilir miyim?" sorusu dogrudan onkosul tool'u ile cevaplanmali.
- "Mezuniyetime ne kadar kaldi?" sorusu kredi tool'u ile cevaplanmali.
- LLM hesap sonucu uydurmamali.

## Asama 3: Planlayan Agent

Hedef: Tek soruya cevap veren asistandan, cok adimli akademik plan ureten asistana gecmek.

Ornek kullanici istegi:

"6. donem icin bana mantikli bir ders plani cikar."

Beklenen agent akisi:

1. Ogrenci profilini al.
2. Mezuniyet ilerlemesini hesapla.
3. Kalan dersleri bul.
4. Onkosullari kontrol et.
5. Donem uygunluguna bak.
6. Kredi yukunu hesapla.
7. Riskleri belirt.
8. Alternatif plan sun.

Yapilacaklar:

- Ders planlama servisi ekle.
- Kredi yuku ve donem uyumlulugu hesapla.
- Secmeli ders gruplarini modele ekle.
- What-if simulasyonlari ekle:
  - "BM308'i almazsam ne olur?"
  - "Bu donem az ders alirsam mezuniyet uzar mi?"
  - "Staji yazin yaparsam ders planim nasil etkilenir?"

Basari kriteri:

- Sistem sadece tavsiye vermemeli; gerekcelerini hesaplanan veriyle aciklamali.
- Alternatif planlar sunabilmeli.

## Asama 4: Universite Operasyon Agent'i

Hedef: Ogrenci ve danisman icin gercek is akisi destekleyen sistem.

Ogrenci tarafinda:

- Ders kayit onerisi.
- Mezuniyet denetimi.
- Staj uygunluk kontrolu.
- Belge ve yonetmelik aciklama.
- Kisisel akademik yol haritasi.

Danisman tarafinda:

- Riskli ogrenci listesi.
- Eksik kredi ve onkosul analizi.
- Mezuniyete yakin ogrenci kontrolu.
- Danisman gorusmesi icin ozet hazirlama.
- Toplu ogrenci durum raporu.

Basari kriteri:

- Sistem danismanin elle yaptigi kontrol islerini azaltmali.
- Cevaplar kaynakli ve hesaplanabilir olmalidir.

## Memory Hedefi

Mevcut memory session mesajlarini saklar. Ileride memory iki seviyeye ayrilmalidir:

- Short-term memory: son konusma mesajlari.
- Long-term academic memory: ogrencinin hedefleri, tercihleri, daha once verilen planlar, ilgi alanlari.

Yapilacaklar:

- Ogrenci hedeflerini cikarma:
  - "Yapay zeka alanina yonelmek istiyorum"
  - "Bu donem hafif ders almak istiyorum"
  - "Staji yazin yapmak istiyorum"
- Bu bilgileri profil memory'sine yazma.
- Gerektiginde onceki planlari geri cagirma.
- Memory verisini kullanici tarafindan temizlenebilir yapma.

## Kalite ve Guvenlik Ilkeleri

- Akademik kararlar LLM tahminine birakilmamalidir.
- Hesaplanabilir her sey servis/tool ile hesaplanmalidir.
- Dokumanda olmayan bilgi uydurulmamalidir.
- Cevaplar kaynak gostermelidir.
- Belirsizlik varsa sistem bunu acik soylemelidir.
- Kritik kararlarda resmi danisman/sekreterlik kontrolu onerilmelidir.

## Teknik Hedef Mimari

Onerilen servis ayrimi:

```text
app/
  services/
    document_qa_service.py       # RAG ve kaynakli dokuman cevabi
    academic_tools.py            # Deterministik akademik tool'lar
    academic_agent_service.py    # Niyet, tool secimi, cok adimli akis
    student_service.py           # Ogrenci verisi
    memory.py                    # Session ve long-term memory
    chroma_store.py              # Vector store
```

Onerilen cevap akisi:

```text
Kullanici sorusu
  -> Intent detection
  -> Tool/RAG secimi
  -> Tool sonucu veya dokuman sonucu
  -> LLM ile kaynakli aciklama
  -> Memory update
  -> Frontend'e cevap + kaynak + tool trace
```

## Oncelikli Sonraki Isler

1. `AcademicTools` katmanini ekle.
2. `DocumentQAService` ve `AcademicAgentService` ayrimini yap.
3. Intent detection icin basit kural tabanli router ekle.
4. Onkosul, mezuniyet ve alinabilecek ders cevaplarini tool uzerinden zorunlu hale getir.
5. RAG cevaplarina kategori filtresi ve kalite esigi ekle.
6. Agent trace bilgisini frontend'de gosterecek alan ekle.
7. Deterministik servisler icin test yaz.

## Kisa Vadeli Demo Hedefi

Bir sonraki guclu demo su senaryolari hatasiz yapabilmelidir:

- "BM308 alabilir miyim?"
- "Mezuniyet icin kac kredim kaldi?"
- "Bu donem hangi dersleri alabilirim?"
- "Staj yapma kosullari neler?"
- "6. donem icin bana ders plani cikar."

Bu sorular dogru tool/RAG karisimi ile cevaplandiginda proje chatbot seviyesinden cikmis olur.
