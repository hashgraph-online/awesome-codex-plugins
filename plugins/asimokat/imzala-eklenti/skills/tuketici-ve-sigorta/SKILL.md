---
name: tuketici-ve-sigorta
description: "6502 sayılı TKHK tüketici uyuşmazlıkları (ayıplı mal/hizmet, hakem heyeti parasal sınırları, mesafeli sözleşme, konut, Reklam Kurulu), 2918 sayılı KTK trafik kazası araç değer kaybı, Sigorta Tahkim Komisyonu, TRH-2010 aktüerya iş göremezlik/destekten yoksun kalma tazminatı ve kira tespit/tahliye davalarını imzala motoruyla yürütür."
---

# imzala.net Tüketici, Sigorta / Aktüerya Tazminat ve Kira Uyuşmazlıkları

Bu skill, tüketici hukuku, trafik kazası / bedensel zarar (aktüerya) ve kira hukuku uyuşmazlıklarında parasal görev sınırlarını, dava şartı arabuluculuğu, deterministik aktüerya/kira hesabını ve emsal araştırmasını yürütür.

## Zorunlu Arşiv Doğrulaması ve Görsel Kart Adımları

1. **Parasal Sınırlar, Aktüerya ve Kira Hesabı (Görsel `imzala` Kartı Açar, Zihinden Hesap Yasak):**
   - **Tüketici Hakem Heyeti Sınırı (`mevzuat_ara`, `resmi_gazete_ara`):** Bu sınır `veri_getir` cetvellerinde yoktur. `6502 s. TKHK m. 68` metnindeki tutar taban rakamdır ve her yıl artırılır; güncel sınır diye yazma. Başvuru yılının tebliğini `mevzuat_ara` (`tur="teblig"`, sorgu: tüketici hakem heyeti parasal sınır) ya da `resmi_gazete_ara` (sorgu: "parasal sınırların artırılmasına" AND "6502 sayılı") ile bul ve parasal sınır maddesini `mevzuat_getir` ile oku. Listede eski yılların tebliği de çıkar: maddede başvuru yılının yazdığını gör. Bulunamazsa rakam yazma, kullanıcıya söyle. Sınırın altındaki uyuşmazlıkta heyete başvuru zorunludur; üstündeki uyuşmazlıkta Tüketici Mahkemesinden önce dava şartı arabuluculuğu (`m. 73/A` istisnalarıyla) kontrol et.
   - **TRH-2010 Bedensel Zarar ve Destek Aktüeryası (`hukuk_hesapla` → `aktuerya`):** Trafik kazası, iş kazası veya tıbbi malpraktiste sürekli iş göremezlik ve destekten yoksun kalma tazminatını (TRH-2010 yaşam tablosu, aktif/pasif dönem, kusur ve maluliyet oranı) `hukuk_hesapla` ile hesapla; KTK m. 109 uzamış ceza zamanaşımını `hukuk_hesapla` (`zamanasimi`) ile denetle.
   - **Kira Artışı ve İhtar Süreleri (`hukuk_hesapla` → `kira_artis`, `sure_hesapla`):** TBK m. 344 TÜFE 12 aylık ortalama kira artışını `hukuk_hesapla` ile, TBK m. 345 kira tespit ihtar süresini ve TBK m. 352 iki haklı ihtar / tahliye taahhüdü 1 aylık dava süresini `sure_hesapla` ile hesapla.
   - Kira ihtarı ve tahliye davası sürelerinde `sure_hesapla` çağrısına `usuli_rejim="idari"` yaz; `hmk` yazılırsa adli tatile rastlayan son gün geç çıkar.
2. **Mevzuat, Yargıtay (3. HD / 4. HD / 11. HD / 17. HD) ve Kurul Kararları:**
   - Dayanılan 6502 s. TKHK, 2918 s. KTK, 6102 s. TTK (Sigorta Kitabı) ve 6098 s. TBK maddelerini `mevzuat_getir` ile oku.
   - Emsal Yargıtay kararlarını `ictihat_ara` + `ictihat_semantik` ve `karar_getir` ile açıp `kunye_dogrula` ile teyit et; aldatıcı ticari uygulamalar için `kurum_karari_ara` üzerinden **Reklam Kurulu** kararlarını tara; sigorta tahkim öncesi sigorta şirketine başvuru ve 15 gün bekleme şartını (`KTK m. 97`) mutlaka denetle.

## Zorunlu Sohbet Çıktı Şablonu (Atlanamaz)

> **imzala.net Türk İçtihat ve Mevzuat Arşivi** · Tüketici, Sigorta / Aktüerya ve Kira Çalışması *(Avukat incelemesi için taslaktır)*
> **Görevli Merci & Ön Şart:** [Hakem Heyeti / Arabuluculuk + Mahkeme / Sigorta Tahkim] · **Çalışan imzala.net Motorları:** [`hukuk_hesapla` · `mevzuat_getir` · `sure_hesapla`]

### 1. Tazminat / Kira / Görev Sınırı ve Süre Tablosu (`imzala.net`)

| Hesap veya Usul Kalemi | Parametre / Dönem | Hesaplanan Değer veya Son Gün | imzala.net Doğrulama Kaynağı |
|---|---|---|---|
| [Örn. TRH-2010 Tazminat / TÜFE Kira / Hakem Sınırı] | [...] | **[Tutar TL / GG/AA/YYYY]** `[imzala.net Hesap Motoru / Mevzuat Arşivi]` | `hukuk_hesapla` / `mevzuat_getir` (hakem sınırı tebliği) |

### 2. Mevzuat ve Doğrulanmış Yargıtay / Reklam Kurulu Emsalleri
- **[6502 s. TKHK / 2918 s. KTK / 6098 s. TBK m. ...]** `[imzala.net Mevzuat Arşivi]`: [...]
- **[Yargıtay 3. HD / 4. HD / Reklam Kurulu Künyesi]** · **[imzala.net Türk İçtihat Arşivi · Doğrulandı]**: [İlke + doğrulama ve resmî kaynak bağlantıları]

### 3. Başvuru / İhtarname / Dava Dilekçesi *(UYAP UDF İçin Temiz Metin)*
*(Not: Aşağıdaki resmî metin hiçbir internet adresi (`https://...`), `documentId` ve `imzala.net` adı içermez.)*

> [Tüketici Hakem Heyeti / Sigorta Şirketi Başvurusu / Sigorta Tahkim veya Mahkeme Dilekçesi...]

---
*Kaynak ve Doğrulama: **imzala.net Türk İçtihat ve Mevzuat Arşivi***
