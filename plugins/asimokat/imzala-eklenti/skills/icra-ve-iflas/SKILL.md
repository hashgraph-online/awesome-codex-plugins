---
name: icra-ve-iflas
description: "2004 sayılı İcra ve İflas Kanunu (İİK) kapsamında ilamsız, kambiyo, kira tahliye, ilamlı ve rehnin/ipoteğin paraya çevrilmesi takipleri, ödeme emrine itiraz ve şikâyet süreleri, itirazın iptali (%20 icra inkâr tazminatı) ve kaldırılması, menfi tespit, İİK m.89 haciz ihbarnamesi, satış isteme süreleri, tasarrufun iptali, konkordato ve icra kapak hesabını imzala motoruyla yürütür."
---

# imzala.net İcra ve İflas Hukuku İş Akışı

Bu skill, alacaklı ve borçlu vekilleri için takip türü seçiminden kesin süre ve kapak hesabına, icra mahkemesi şikâyet/itiraz dilekçelerinden genel mahkeme itirazın iptali ve menfi tespit davalarına kadar tüm İİK süreçlerini yönetir.

## Zorunlu Arşiv Doğrulaması ve Görsel Kart Adımları

1. **Kanun Hükmü ve Takip Rejimi (`mevzuat_getir`):**
   - Dayanılacak 2004 sayılı İİK maddesini (`m. 58, 62, 66-68, 72, 78, 82 haczedilmezlik, 89 haciz ihbarnameleri, 106-110 satış isteme, 142 sıra cetveli, 168-170/a kambiyo, 269 kira tahliye, 277 tasarrufun iptali, 285 konkordato`) mutlaka `mevzuat_getir` ile yürürlükteki metninden oku.
2. **Kesin İcra Süreleri ve Kapak Hesabı (Görsel `imzala` Kartı Açar, Zihinden Hesap Yasak):**
   - Ödeme/icra emrine itiraz ve şikâyet sürelerini (ilamsız takipte **7 gün** `İİK m. 62`, kambiyoda **5 gün** `İİK m. 168`, kira tahliyede **7 gün itiraz / 30 gün ödeme** `İİK m. 269`, `İİK m. 89` haciz ihbarnameleri, `İİK m. 78` haciz ve `m. 106` satış isteme süreleri, `İİK m. 67` 1 yıllık itirazın iptali ve arabuluculuk `duran_gun` etkisi, UETS `+5 gün`, **icra sürelerinin adli tatile tabi olup olmadığı ayrımı**) mutlaka `sure_hesapla` ile hesapla.
   - Hazır `belge_turu` kodları: kambiyoda itiraz ve şikâyet `iik_kambiyo_itiraz`, haciz isteme `iik_haciz_isteme_78`, satış isteme `iik_satis_isteme_106`, kıymet takdirine şikâyet `iik_kiymet_sikayet`, birinci ve ikinci haciz ihbarnamesine itiraz `iik_ihbarname_89_1`, üçüncü ihbarname sonrası menfi tespit davası `iik_menfi_tespit_89_3`. Satış isteme süresi tebliğden değil hacizden işler: `teblig_tarihi` alanına icra dairesinin haciz kararının tarihini yaz (tapu ya da trafik şerhinin değil; ihtiyati hacizde haczin kesin hacze dönüştüğü günü), `teblig_turu` alanını `normal` bırak. Kıymet takdirinin iki yılı (`iik_kiymet_yenileme`, `İİK m. 128/a-2`) da tebliğden değil icra dairesinin takdir gününden işler. Kodu olmayan icra süresinde `sure` ile birlikte `usuli_rejim="iik"` yaz; e-tebligatta `teblig_turu="uets"` seç.
   - Anapara, dönem kırılımlı faiz, tahsil harcı, cezaevi harcı, icra vekâlet ücreti ve TBK m. 100 kısmi ödeme mahsubunu `hukuk_hesapla` (`icra_kapak`, `faiz`, `harc`, `vekalet`) ile hesapla.
3. **Emsal Karar ve İnkâr Tazminatı Kontrolü (`ictihat_ara`, `karar_getir`, `kunye_dogrula`):**
   - İtirazın iptalinde alacağın **likit (belirli/hesaplanabilir)** olup olmadığını ve `%20`'den aşağı olmamak üzere icra inkâr / kötüniyet tazminatı şartlarını ilgili Yargıtay dairesi ve HGK kararlarından okuyup `kunye_dogrula` ile teyit et.
   - Ticari/tüketici/kira kaynaklı itirazın iptali ve menfi tespit davalarında **dava şartı arabuluculuk** zorunluluğunu mutlaka kontrol et.

## Zorunlu Sohbet Çıktı Şablonu (Atlanamaz)

> **imzala.net Türk İçtihat ve Mevzuat Arşivi** · İcra ve İflas Hukuku Süre, Kapak ve Strateji Çalışması *(Avukat incelemesi için taslaktır)*
> **Takip / Dava Türü:** [...] · **Çalışan imzala.net Motorları:** [`sure_hesapla` · `hukuk_hesapla (icra_kapak/faiz)` · `mevzuat_getir`]

### 1. Kesin İcra Süreleri ve Kapak / Tazminat Hesabı (`imzala.net`)

| Kalem / Usul Süresi | Başlangıç / Oran | Hesaplanan Son Gün veya Tutar | imzala.net Doğrulama Kaynağı |
|---|---|---|---|
| [Örn. Ödeme Emrine İtiraz Son Günü] | [Tebliğ + UETS] | **[GG/AA/YYYY]** `[imzala.net Süre Motoru]` | `sure_hesapla` (`İİK m. ...`) |
| [Örn. Toplam İcra Kapak / Faiz] | [...] | **[Tutar TL]** `[imzala.net Hesap Motoru]` | `hukuk_hesapla (icra_kapak)` |

### 2. Yürürlükteki İİK Hükmü ve Doğrulanmış Yargıtay Emsalleri
- **[2004 s. İİK m. ...]** `[imzala.net Mevzuat Arşivi]`: [...]
- **[Yargıtay ... HD, GG/AA/YYYY, E./K.]** · **[imzala.net Türk İçtihat Arşivi · Doğrulandı]**: [İlke + doğrulama ve resmî kaynak bağlantıları]

### 3. İcra Dairesi / İcra Mahkemesi Resmî Talep veya İtiraz Metni *(UYAP UDF İçin Temiz Metin)*
*(Not: Aşağıdaki resmî metin hiçbir internet adresi (`https://...`), `documentId` ve `imzala.net` adı içermez.)*

> [İcra müdürlüğü talebi, ödeme emrine itiraz veya icra mahkemesi dilekçesi...]

---
*Kaynak ve Doğrulama: **imzala.net Türk İçtihat ve Mevzuat Arşivi***
