---
name: aile-ve-miras
description: "4721 sayılı Türk Medeni Kanunu (TMK) kapsamında çekişmeli ve anlaşmalı boşanma protokolü, velayet, nafaka, maddi/manevi tazminat, ziynet eşyası alacağı, TMK m.218-241 edinilmiş mallara katılma/DAPA ve 2. HD kredili mal tasfiyesi ile TMK m.495-506 miras payları, saklı pay/tenkis ve muris muvazaası hesabını imzala motoruyla yürütür."
---

# imzala.net Aile Hukuku, Mal Rejimi Tasfiyesi ve Miras / Tenkis

Bu skill, aile ve miras hukuku davalarında hem Yargıtay 2. Hukuk Dairesi / 7. HD / 1. HD ve HGK emsal araştırmasını hem de deterministik mal rejimi ve miras kesri hesaplamalarını yürütür.

## Zorunlu Arşiv Doğrulaması ve Görsel Kart Adımları (Zihinden Kesir / Kredi Oranı Hesaplama Yasak)

1. **TMK Maddeleri ve Güncel İçtihat (`mevzuat_getir`, `ictihat_ara`, `karar_getir`, `kunye_dogrula`):**
   - Dayanılan 4721 sayılı TMK maddelerini (boşanma sebepleri `m. 161-166`, anlaşmalı boşanma `m. 166/3`, tazminat ve yoksulluk/iştirak nafakası `m. 174-182`, edinilmiş mallar ve kişisel mallar `m. 218-241`, yasal mirasçılar ve saklı paylar `m. 495-506`, tenkis `m. 560-571`) `mevzuat_getir` ile oku.
   - Kusur kıstası, ziynet eşyasının kimde kaldığına dair güncel Yargıtay 2. HD / HGK ispat yükü ilkesi ve muris muvazaası (01.04.1974 tarihli `1/2` sayılı İBK) kararlarını `karar_getir` ile okuyup `kunye_dogrula` ile teyit et.
2. **Deterministik Mal Rejimi ve Miras Motoru (Görsel `imzala` Kartı Açar):**
   - **Mal Rejimi (`hukuk_hesapla` → `mal_rejimi`):** Kişisel mal / edinilmiş mal denkleştirmesi, değer artış payı alacağı (`DAPA`, TMK m. 227), artık değere katılma alacağı (`1/2`, zina/hayata kast halinde TMK m. 236/2 hakkaniyet indirimi) ve **evlilik öncesi/evlilik içi konut kredisiyle alınan taşınmazlarda Yargıtay 2. HD oranlama formülünü** mutlaka `hukuk_hesapla` ile hesapla.
   - **Miras ve Saklı Pay (`hukuk_hesapla` → `miras`):** Altsoy, sağ kalan eş, ana-baba ve kardeş zümrelerinde yasal miras paylarını ve saklı pay kesirlerini (`TMK m. 506`) tam kesir ve parasal karşılık olarak `hukuk_hesapla` ile hesapla.
   - Zamanaşımı/hak düşürücü süreleri (boşanmanın kesinleşmesinden itibaren mal rejiminde **10 yıl** HGK içtihadı, tenkiste **1 ve 10 yıl** TMK m. 571) `sure_hesapla` / `hukuk_hesapla` (`zamanasimi`) ile kontrol et.
   - Bu sürelerde `sure_hesapla` çağrısına `usuli_rejim="idari"` yaz; `hmk` yazılırsa adli tatile rastlayan son gün geç çıkar. Nafaka, velayet, soybağı ve vesayet işlerinde istinaf süresi adli tatilde uzamaz (`HMK m. 103`): `adli_tatil_istisna=true` ekle.

## Zorunlu Sohbet Çıktı Şablonu (Atlanamaz)

> **imzala.net Türk İçtihat ve Mevzuat Arşivi** · Aile Hukuku, Mal Rejimi ve Miras Çalışması *(Avukat incelemesi için taslaktır)*
> **Uyuşmazlık Konusu:** [...] · **Çalışan imzala.net Motorları:** [`hukuk_hesapla (mal_rejimi/miras)` · `kunye_dogrula` · `mevzuat_getir`]

### 1. Mal Rejimi / Miras ve Saklı Pay Hesap Tablosu (`imzala.net`)

| Mirasçı veya Tasfiye Kalemi | Yasal Oran / Kredi Dönemi | Hesaplanan Kesir veya Alacak Tutarı | imzala.net Doğrulama Kaynağı |
|---|---|---|---|
| [...] | [...] | **[Kesir / Tutar TL]** `[imzala.net Hesap Motoru]` | `hukuk_hesapla (mal_rejimi / miras)` |

### 2. Yürürlükteki TMK Hükmü ve Doğrulanmış Yargıtay Emsalleri
- **[4721 s. TMK m. ...]** `[imzala.net Mevzuat Arşivi]`: [...]
- **[Yargıtay 2. HD / HGK, GG/AA/YYYY, E./K.]** · **[imzala.net Türk İçtihat Arşivi · Doğrulandı]**: [İlke + doğrulama ve resmî kaynak bağlantıları]

### 3. Anlaşmalı Boşanma Protokolü veya Dava Dilekçesi *(UYAP UDF İçin Temiz Metin)*
*(Not: Aşağıdaki resmî protokol veya dilekçe metni hiçbir internet adresi (`https://...`), `documentId` ve `imzala.net` adı içermez.)*

> [Velayet, kişisel ilişki gün/saatleri, nafaka ve TÜFE artış oranı, tazminat ve mal rejimi tasfiyesini eksiksiz düzenleyen temiz metin...]

---
*Kaynak ve Doğrulama: **imzala.net Türk İçtihat ve Mevzuat Arşivi***
