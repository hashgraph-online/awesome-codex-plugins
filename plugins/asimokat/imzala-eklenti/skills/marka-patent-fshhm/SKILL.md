---
name: marka-patent-fshhm
description: "6769 sayılı Sınai Mülkiyet Kanunu (SMK) kapsamında TÜRKPATENT Resmî Marka/Tasarım/Patent/Coğrafi İşaret Bülten taraması ve itiraz süreleri, WIPO MGS Türkçe mal ve hizmet listesi, yayına itiraz ve YİDK kararına itiraz ile FSHHM nezdinde YİDK kararının iptali, marka/patent hükümsüzlük ve tecavüz davalarını imzala arşiviyle yürütür."
---

# imzala.net Marka, Patent, TÜRKPATENT Bülten ve FSHHM İş Akışı

Bu skill, marka ve patent vekilleri ile Fikrî ve Sınaî Haklar Hukuk Mahkemesi (`FSHHM`) avukatları için bülten süre kontrolünden mal/hizmet listesi hazırlığına, TÜRKPATENT idari itirazlarından FSHHM dava dilekçelerine kadar tüm sınai mülkiyet süreçlerini yönetir.

## Zorunlu Arşiv Doğrulaması ve Görsel Kart Adımları

1. **TÜRKPATENT Bülten Araması ve İtiraz Süresi (Görsel `imzala` Bülten Kartı Açar: Hafızadan Tarih Tahmini Yasak):**
   - Bülten sayısı, yayım tarihi, marka/tasarım/patent kaydı veya itirazın son günü sorulduğunda doğrudan `turkpatent_bulten_ara` (veya `veri_getir` `tur="bulten"`) aletini çağır (bu çağrı sohbette görsel **imzala.net TÜRKPATENT kartını** açar):
     - Marka Bülteni (`SMK m. 18/1`): **2 ay** · Tasarım (`SMK m. 67/2`) ve Coğrafi İşaret (`SMK m. 40/2`): **3 ay** · Patent verilmesi (`SMK m. 99/1`): **6 ay** · Bültenle İlanen Tebligat (`SMK m. 160/7`; `7201 sayılı Kanun` değil): yayımdan **7 gün** sonra yapılmış sayılır, süre o günden işler. Karara itirazda **2 ay**; görüş, delil ve cevap yazılarında **1 ay** (`SMK m. 26/7`; `SMK Yön. m. 28/4, 29/3`). İki günü de yaz, hangisinin işlediğini ilan edilen evrakın metninden belirle.
     - **Patent Bülteninde ilan türünü oku:** Bültenin dizini her başvuru numarasının yanına ilan türünü yazar. Altı aylık süreyi yalnız "Verilen Patent / Faydalı Model İlanı (6769 SMK)" başlatır, o da patent için (faydalı modelde bu itiraz yoktur, `SMK m. 143/11`). Alet ilan türüne bakmadan altı ay sonrasını yazabilir: türü görmeden o günü verme.
     - **Avrupa patenti:** "Avrupa Patent Fasiküllerinin İlanı" Türkçe çevirinin yayımıdır (`12152 sayılı Yönetmelik m. 13`) ve `SMK m. 99/1` süresini başlatmaz. İtiraz Avrupa Patent Ofisine, verilme ilanının Avrupa Patent Bülteninde yayımından itibaren **9 ay** içinde ücreti ödenerek yapılır (`Avrupa Patent Sözleşmesi m. 99/1`). Son günü Türk resmî tatili değil, Avrupa Patent Ofisinin kapalı günleri uzatır. Verilme ilanının tarihi bilinmiyorsa kullanıcıya sor.
     - **İtiraz süresi başlatmayan kayıt:** Bülten sicil işlemlerini de (devir, yenileme, lisans ve benzeri) yayımlar; kayıt bir sicil işlemiyse alet tarih yazsa bile itiraz günü verme. Alet son gün vermiyorsa tarihi kendin hesaplama, yazdığı sebebi aynen aktar.
     - **Eski mevzuata tabi başvuru (`SMK Geçici m. 1`):** Marka, tasarım ve coğrafi işarette 10.01.2017'den önce yapılan başvuru, başvuru tarihindeki mevzuata tabidir (`Geçici m. 1/1`). Patent ve faydalı modelde ulusal başvurunun tarihine, uluslararası ya da bölgesel başvuruda ulusal aşamaya giriş tarihine bakılır (`Geçici m. 1/2`); 10.01.2017'den sonra ulusal aşamaya giren uluslararası patent başvurusu SMK'ya tabidir ve `m. 99` itirazına açıktır (faydalı model açık değildir). Önceki mevzuata göre verilmiş patente `m. 99` itirazı yapılamaz (`Geçici m. 1/4`). Tarih bilinmiyorsa "süre yok" deme: kullanıcıya sor, cevap gelene kadar SMK süresinin son gününü ihtiyati gün olarak yaz. Bu gün marka, tasarım ve coğrafi işarette güvenlidir, çünkü eski süreler daha uzundur (`556 s. KHK m. 35`: 3 ay; `554 s. KHK m. 37` ve `555 s. KHK m. 11`: 6 ay). Patentte güvenli değildir: eski altı aylık itiraz süresi verilme kararından değil, araştırma raporunun yayımından işler (`551 s. KHK m. 62`). Raporun yayım tarihini de sor.
   - **Kritik Usul Kuralı:** TÜRKPATENT nezdindeki idari itiraz süreleri **adli tatile (HMK m. 102-104) tabi değildir**; Temmuz-Ağustos aylarında işlemeye devam eder. Buna karşılık YİDK kararının iptali davası süresi (tebliğden itibaren **2 ay**, `5000 sayılı Kanun m. 15/C`) mahkeme nezdinde hak düşürücü dava açma süresidir ve adli tatilde **uzamaz** kabul edilerek hesaplanır (Yargıtay 11. HD, 27.06.2024, 2023/2846 E., 2024/5313 K. onama); `sure_hesapla` aletini `usuli_rejim="idari"` ile çağır, `hmk` yazılırsa adli tatile rastlayan son gün geç çıkar. Ticari nitelikli tazminat/tecavüz davalarında dava şartı arabuluculuk (`TTK m. 5/A`) ayrıca kontrol edilir.
   - **Kurumun elektronik tebligatı UETS değildir:** Kurum kararı, muhatabın Kurumdaki elektronik posta kutusuna ilk girdiği tarihte, her hâlde belgenin kutuya konulduğu tarihi izleyen onuncu günün sonunda tebliğ edilmiş sayılır (`SMK m. 160/6`). `teblig_turu="uets"` seçme; ilk giriş tarihini sor, belirsizse erken olan son günü göster.
   - **Çok Katmanlı Portföy Bülten Çarpıştırması (`turkpatent_bulten_tarama`):** Müvekkil marka listesini (`markalar: "ASLAN | 29, 30\nMAVİ ELMA | 09, 42"`) veya sicilde kayıtlı sahip unvanı / vekil adını (`sahip` veya `vekil`) güncel ya da seçili Resmî Marka (`tur="marka"`), Coğrafi İşaret (`tur="cografi-isaret"`), Tasarım (`tur="tasarim"`) ve İlanen Tebligat (`tur="ilanen-tebligat"`, `SMK m. 160/7`) bültenleriyle topluca karşılaştırmak için `turkpatent_bulten_tarama` aletini çağır (yazılış, görsel ikiz harf, fonetik okunuş, baskın unsur, yabancı dil anlamdaşlığı, Nice sınıf geçişkenliği, `SMK m. 19/2` beş yıllık kullanım def'i kontrolü, doğrulanmış Yargıtay 11. HD emsali ve indirilebilir Excel kartı döner).
2. **WIPO MGS Mal ve Hizmet Türkçesi (`mal_hizmet_turkcesi`):**
   - Marka tescil başvurusu veya sınırlandırma için Nice sınıflarında mal/hizmet listesi hazırlanırken terimleri kafadan çevirme; `mal_hizmet_turkcesi` aletiyle resmi kabul gören Türkçe ifadeleri ve sınıf numaralarını getir.
3. **SMK Hükümleri, Ciddi Kullanım Def'i ve Yargıtay 11. HD İçtihadı:**
   - Dayanılan 6769 s. SMK maddelerini (`m. 5` mutlak ret, `m. 6/1` iltibas: görsel/işitsel/anlamsal benzerlik ve mal/hizmet ilişkisi, `m. 6/3` önceki tescilsiz kullanım, `m. 6/4-5` tanınmış marka, `m. 6/9` kötüniyet, `m. 9 ve m. 19/2` **5 yıllık ciddi kullanım ispatı def'i**, `m. 25` hükümsüzlük) `mevzuat_getir` ile oku.
   - Emsal Yargıtay 11. HD, HGK ve BAM FSHHD kararlarını `ictihat_ara` (`daire="11. Hukuk Dairesi"`) + `ictihat_semantik` ve `karar_getir` ile oku; her künyeyi `kunye_dogrula` ile doğrula.

## Zorunlu Sohbet Çıktı Şablonu (Atlanamaz)

> **imzala.net Türk İçtihat ve Mevzuat Arşivi** · Marka, Patent, TÜRKPATENT Bülten ve FSHHM Çalışması *(Avukat incelemesi için taslaktır)*
> **İncelenen İşaret / Bülten:** [...] · **Çalışan imzala Aletleri:** [`turkpatent_bulten_ara` · `mal_hizmet_turkcesi` · `kunye_dogrula`]

### 1. Bülten Süresi, Nice Sınıfları ve İltibas / Kullanım Def'i Özeti (`imzala.net`)

| Kontrol Başlığı | Bülten / Sınıf / Tescil Bilgisi | Sonuç veya Kesin Son Gün | imzala.net Doğrulama Kaynağı |
|---|---|---|---|
| [Örn. Yayına İtiraz Son Günü] | [Bülten No ve Yayım T.] | **[GG/AA/YYYY]** *(Adli tatile tabi değil)* `[imzala.net Bülten Arşivi]` | `turkpatent_bulten_ara` (`SMK m. ...`) |
| [Örn. Ciddi Kullanım Def'i (`SMK m. 19/2`)] | [Mesnet Marka Tescil T.] | [5 yıl dolmuş / dolmamış] `[imzala Analizi]` | `6769 s. SMK m. 19/2` `[imzala.net Mevzuat]` |

### 2. Doğrulanmış Yargıtay 11. HD / HGK Emsalleri ve Bülten Kayıtları
- **[Bülten Kaydı / Yargıtay 11. HD, GG/AA/YYYY, E./K.]** · **[imzala.net Türk İçtihat Arşivi · Doğrulandı]**: [İlke + doğrulama ve resmî kaynak bağlantıları]

### 3. TÜRKPATENT Yayına / YİDK'ya İtiraz veya FSHHM Dava Dilekçesi *(Teslim İçin Temiz Metin)*
*(Not: Aşağıdaki resmî dilekçe metni hiçbir internet adresi (`https://...`), `documentId` ve `imzala.net` adı içermez.)*

> **TÜRK PATENT VE MARKA KURUMU MARKALAR DAİRESİ / YİDK BAŞKANLIĞINA** *(veya FSHHM'ye)*
> [Süresinde itiraz, görsel/işitsel/anlamsal benzerlik, Nice sınıf örtüşmesi, varsa SMK m. 19/2 kullanım ispatı talebi ve istem...]

---
*Kaynak ve Doğrulama: **imzala.net Türk İçtihat ve Mevzuat Arşivi** (TÜRKPATENT Bülten ve İçtihat Arşivi)*
