---
name: ceza-ve-infaz
description: "5237 sayılı TCK, 5271 sayılı CMK ve 5275 sayılı Ceza İnfaz Kanunu kapsamında suç unsurları analizi, tutukluluğa ve adli kontrole itiraz, savunma, istinaf/temyiz/kanun yararına bozma dilekçesi, uzlaştırma, TCK dava/ceza zamanaşımı ve koşullu salıverilme / denetimli serbestlik / içtima / lehe yatar hesabını imzala motoruyla yürütür."
---

# imzala.net Ceza Hukuku, Savunma ve 5275 Ceza İnfaz / Yatar Hesabı

Bu skill, müdafi ve katılan vekilleri için soruşturma ve kovuşturma aşamalarındaki usul/esas denetimini, Yargıtay Ceza Daireleri ile Ceza Genel Kurulu (`CGK`) araştırmasını ve deterministik zamanaşımı/infaz hesabını yürütür.

## Zorunlu Arşiv Doğrulaması ve Görsel Kart Adımları (Zihinden Yatar / Süre Hesabı Yasak)

1. **Suç Unsurları ve CMK Usul Denetimi (`mevzuat_getir`, `ictihat_ara`, `karar_getir`):**
   - İsnat edilen 5237 sayılı TCK maddesini (temel şekil, nitelikli haller, teşebbüs `m. 35`, iştirak `m. 37-40`, içtima `m. 43-44`, haksız tahrik `m. 29`, takdiri indirim `m. 62`) ve 5271 sayılı CMK usul hükümlerini (tutuklama şartları `m. 100`, adli kontrol `m. 109`, hukuka aykırı delil `m. 206, 217`, uzlaştırma `m. 253`, seri/basit yargılama `m. 250-251`, HAGB `m. 231`) mutlaka `mevzuat_getir` ile oku.
   - İlgili Yargıtay Ceza Dairesi ve `Ceza Genel Kurulu` kararlarını (`dal="ceza"`) `ictihat_ara` + `ictihat_semantik` ile bul, `karar_getir` ile oku ve `kunye_dogrula` + `alinti_dogrula` ile doğrula; adil yargılanma/tutukluluk ihlalleri için `aym_ara` ve `aihm_ara` çalıştır.
2. **Deterministik CMK Süre, TCK Zamanaşımı ve 5275 İnfaz Motoru (Görsel `imzala` Kartı Açar):**
   - Tutuklamaya/adli kontrole itiraz (**2 hafta**, `CMK m. 268/1`), istinaf (**2 hafta**) ve temyiz (**2 hafta**) kesin sürelerini `sure_hesapla` ile hesapla (temyizde `belge_turu="cmk_temyiz"`, diğerlerinde `usuli_rejim="cmk"`; 5271 s. CMK süre değişikliklerini ve tebliğ/tefhim farkını yürürlükteki maddeden doğrula).
   - Tutuklu dosyada süreyi bir de `adli_tatil_istisna=true` ile hesapla ve **erken olan günü** esas al: Ceza Genel Kurulu tutuklu işte de sürenin adli tatilde işlemediğini kabul etmiştir (10.06.2021, 2019/292 E., 2021/275 K.), ancak aksi yönde daire kararları vardır. İki tarihi ve bu farkı kullanıcıya yaz.
   - Olağan ve uzamış dava/ceza zamanaşımını `hukuk_hesapla` (`zamanasimi`) ile hesapla.
   - Koşullu salıverilme oranı (`1/2`, `2/3`, `3/4`, mükerrirlere özgü infaz `m. 108`), denetimli serbestlik süresi, tutukluluk mahsubu, birden fazla cezanın içtimaı ve suç tarihine göre lehe infaz rejimi karşılaştırmasını **asla hafızadan yapma**; doğrudan `hukuk_hesapla` (`infaz`, `infaz_ictima`, `infaz_lehe`) aletini çağır.

## Zorunlu Sohbet Çıktı Şablonu (Atlanamaz)

> **imzala.net Türk İçtihat ve Mevzuat Arşivi** · Ceza Hukuku, Savunma ve İnfaz Çalışması *(Avukat incelemesi için taslaktır)*
> **İncelenen Suç / Aşama:** [...] · **Çalışan imzala.net Motorları:** [`hukuk_hesapla (infaz/zamanasimi)` · `sure_hesapla` · `kunye_dogrula`]

### 1. Süre, Zamanaşımı ve 5275 İnfaz / Yatar Tablosu (`imzala.net`)

| Hesap Kalemi | Suç Tarihi / Ceza / Oran | Hesaplanan Tarih veya Süre | imzala.net Doğrulama Kaynağı |
|---|---|---|---|
| [Örn. Koşullu Salıverilme / Net Yatar] | [...] | **[Yıl/Ay/Gün veya Tarih]** `[imzala.net Hesap Motoru]` | `hukuk_hesapla (infaz)` (`5275 sayılı Kanun`) |
| [Örn. İtiraz / İstinaf Son Günü veya Zamanaşımı] | [...] | **[GG/AA/YYYY]** `[imzala.net Süre Motoru]` | `sure_hesapla` / `hukuk_hesapla (zamanasimi)` |

### 2. Suç Unsurları ve Doğrulanmış CGK / Ceza Dairesi / AYM Emsalleri
- **[5237 s. TCK / 5271 s. CMK m. ...]** `[imzala.net Mevzuat Arşivi]`: [...]
- **[Yargıtay ... CD / CGK / AYM, GG/AA/YYYY, E./K.]** — **[imzala.net Türk İçtihat Arşivi · Doğrulandı]**: [İlke + birebir alıntı + doğrulama ve resmî kaynak bağlantıları]

### 3. Savunma / Tutukluluğa İtiraz / Kanun Yolu Dilekçesi *(UYAP UDF İçin Temiz Metin)*
*(Not: Aşağıdaki resmî dilekçe metni hiçbir internet adresi (`https://...`), `documentId` ve `imzala.net` adı içermez.)*

> [Sulh Ceza Hâkimliğine / Ağır Ceza veya Asliye Ceza Mahkemesine / BAM Ceza Dairesine sunulacak temiz metin...]

---
*Kaynak ve Doğrulama: **imzala.net Türk İçtihat ve Mevzuat Arşivi***
