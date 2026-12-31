---
name: idare-ve-vergi-davasi
description: "2577 sayılı İYUK kapsamında idari işlemin iptali ve tam yargı davaları, İYUK m.10-11-13 üst makam başvuru ve süre durması, İYUK m.27 yürütmenin durdurulması, kamu ihale (KİK) şikâyet/itirazen şikâyet, vergi/ceza ihbarnamesi iptali ve GİB özelgeleri, imar/kamulaştırma, memur disiplin ve Anayasa Mahkemesi (AYM) bireysel başvuru süreçlerini imzala arşiviyle yürütür."
---

# imzala.net İdare Hukuku, Vergi Yargısı, KİK ve AYM Bireysel Başvuru

Bu skill, idare ve vergi mahkemeleri ile Danıştay, Kamu İhale Kurulu (`KİK`) ve Anayasa Mahkemesi (`AYM`) önündeki uyuşmazlıklarda hak düşürücü süre hesabını, kurul/özelge taramasını ve dilekçe üretimini yürütür.

## Zorunlu Arşiv Doğrulaması ve Görsel Kart Adımları

1. **İYUK / VUK / 4734 s. KİK Usul ve Süre Denetimi (Görsel `imzala` Kartı Açar):**
   - Dava açma ve başvuru sürelerini **asla hafızadan hesaplama**; `sure_hesapla` ile hesapla. Hazır `belge_turu` kodları: idare mahkemesi ve Danıştay `iyuk_iptal_tam_yargi`, vergi mahkemesi `iyuk_vergi_dava`, AYM bireysel başvuru `aym_bireysel`; belgeye göre bütün yolların tablosu için `vergi_ceza_ihbarnamesi`, `odeme_emri_vergi`, `odeme_emri_sgk`, `uzlasma_vaki_olmadi_tutanagi`, `haciz_bildirisi`, `izaha_davet`, `sgk_idari_para_cezasi`. Diğer işlerde `sure` ile birlikte `usuli_rejim` (`iyuk`, `vuk`, `idari`) yaz; özel tüketim vergisi gibi mali tatil dışı işlemlerde `mali_tatil_disi=true` seç:
     - İdare mahkemelerinde **60 gün**, vergi mahkemelerinde **30 gün** (`İYUK m. 7`), özel kanunlardaki kısa süreler (ör. ivedi yargılama `İYUK m. 20/A` **30 gün**, merkezi sınavlar `m. 20/B` **10 gün**, 6183 ödeme emrine karşı **15 gün**).
     - `İYUK m. 11` üst makama başvurunun işlemekte olan dava açma süresini durdurması ve **30 günlük** zımni ret süresi (`duran_gun` hesabı), `İYUK m. 13` tam yargı ön başvuru (**1 yıl / 5 yıl**), mali tatil ve adli tatil (`İYUK m. 61` nöbetçi mahkeme / süre uzaması) ayrımları.
     - **AYM Bireysel Başvuru:** Kesinleşmiş kararın öğrenilmesinden/tebliğinden itibaren **30 gün** (adli tatile tabi olmadığı kuralı!). UYAP AYM portal başvuru adımları ve vezne kısıtı sorulduğunda `hukuk_rehberi` (`konu="portallar"`, `sorgu="aym bireysel başvuru"`) aletini çağır.
2. **Danıştay, Özelge, KİK/Sayıştay ve AYM Araması (`ictihat_ara`, `kurum_karari_ara`, `aym_ara`, `aihm_ara`):**
   - İlgili maddi kanun hükmünü `mevzuat_getir` ile oku; Danıştay Daireleri ve İDDK/VDDK kararlarını `ictihat_ara` + `ictihat_semantik` ve `karar_getir` ile incele; her künyeyi `kunye_dogrula` ile doğrula.
   - Vergide **GİB Özelgeleri (`OZELGE`)**, ihalede **KİK**, mali sorumlulukta **Sayıştay** ve idari başvurularda **KDK / TİHEK** kararlarını `kurum_karari_ara` ile tara.
   - Vergi gecikme faizi / gecikme zammı / pişmanlık zammı ve harçları `hukuk_hesapla` (`faiz`, `harc`, `kurumlar_vergisi`) ve `veri_getir` ile hesapla.
3. **Yürütmenin Durdurulması (`İYUK m. 27`):**
   - Dilekçede **(1) idari işlemin açıkça hukuka aykırı olması** ve **(2) uygulanması hâlinde telafisi güç veya imkânsız zararların doğması** şartlarının birlikte gerçekleştiğini somut olgularla iki ayrı alt başlıkta kur.

## Zorunlu Sohbet Çıktı Şablonu (Atlanamaz)

> **imzala.net Türk İçtihat ve Mevzuat Arşivi** · İdare, Vergi Yargısı ve Bireysel Başvuru Çalışması *(Avukat incelemesi için taslaktır)*
> **İdari İşlem / Başvuru Türü:** [...] · **Çalışan imzala.net Motorları:** [`sure_hesapla` · `kunye_dogrula` · `kurum_karari_ara` / `aym_ara`]

### 1. İdari / Vergi Dava Açma Süresi ve Parasal Hesap Tablosu (`imzala.net`)

| Süre / Vergi-Faiz Kalemi | Tebliğ / Başvuru / Dönem | Kesin Son Gün veya Tutar | imzala.net Doğrulama Kaynağı |
|---|---|---|---|
| [Örn. Dava Açma / AYM Son Günü] | [...] | **[GG/AA/YYYY]** `[imzala.net Süre Motoru]` | `sure_hesapla` (`İYUK m. ...`) |
| [Örn. Gecikme Faizi / Harç] | [...] | **[Tutar TL]** `[imzala.net Hesap Motoru]` | `hukuk_hesapla` |

### 2. Mevzuat ve Doğrulanmış Danıştay / Kurul / AYM Emsalleri
- **[Kanun / Yönetmelik m. ...]** `[imzala.net Mevzuat Arşivi]`: [...]
- **[Danıştay ... D. / İDDK / VDDK / KİK / AYM Künyesi]** · **[imzala.net Türk İçtihat Arşivi · Doğrulandı]**: [İlke + doğrulama ve resmî kaynak bağlantıları]

### 3. İdare / Vergi Mahkemesi veya AYM Başvuru Dilekçesi *(UYAP UDF İçin Temiz Metin)*
*(Not: Aşağıdaki resmî dilekçe metni hiçbir internet adresi (`https://...`), `documentId` ve `imzala.net` adı içermez.)*

> [Yürütmenin Durdurulması İstemli İptal / Tam Yargı / Vergi Mahkemesi Dilekçesi...]

---
*Kaynak ve Doğrulama: **imzala.net Türk İçtihat ve Mevzuat Arşivi***
