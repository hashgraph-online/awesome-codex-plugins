---
name: bordro-sgk-tesvik
description: "Bordro, işveren maliyeti, prime esas kazanç, SGK prim oranı ya da teşvik kodu sorulduğunda veya SGK'dan idari para cezası, ödeme emri ya da asgari işçilik tebligatı geldiğinde hesabı ve son günü imzala araçlarıyla çıkarır, dayanağı kanun metninden okur."
---

# Bordro, SGK ve Teşvik

Kullanıcı bordro hesabı, işveren maliyeti, prim oranı, teşvik seçimi ya da SGK'dan gelen bir tebligat sorduğunda bu akışı izle.

> **Mesleki Çerçeve (3568 s. Kanun):** Araç kaynağı getirir; değerlendirme meslek mensubunundur. Muhasebe programının yerine geçmez. Örnek anlatımlarda yalnız kurgusal `Mavikoru Ambalaj A.Ş.` (VKN `0000000001`) kullanılır.

## 1. Bordro ve işveren maliyeti

`hukuk_hesapla` aracını `hesap_turu="bordro"` ile çağır:

- `brut_ucret`: aylık tutar. `bordro_yonu`: `brutten_nete` ya da `netten_brute`.
- `tesvik_5510`: Hazine prim teşviki uygulanacaksa `true`, uygulanmayacaksa `false`. `imalat_mi`: işyeri imalat sektöründeyse `true`. `emekli_mi`: çalışan emekliyse `true`.
- Teşvik koşulları (borç durumu, bildirimin süresinde verilmesi, sektör) bilinmiyorsa önce sor. Cevap yoksa iki hesabı yan yana ver: teşvikli ve teşviksiz.

Hesap on iki aylık ve kümülatiftir. Çalışan yıl içinde işe girdiyse ya da başka işverenden matrah devrediyorsa sonucun değişeceğini söyle. Kart yalnız yıllık toplamı gösteriyorsa ay ay dökümü aracın metin çıktısından al; metin yoksa aylık rakamı tahminle doldurma.

## 2. Resmî oran ve sınırlar

`veri_getir` aracını `tur="cetvel"` ile çağır ve `tarih` alanına dönemi yaz:

| İhtiyaç | `kod` |
|---|---|
| Prime esas kazancın alt ve üst sınırı | `PEK_ALT`, `PEK_UST` |
| Yasal aylık alt sınır | `ASGARI_UCRET` |
| Prim oranları | `SGK_PRIM_ORANLARI` |
| Gelir vergisi tarifesi ve istisna tutarları | `GV_TARIFESI`, `ISTISNA_TUTARLARI` |
| Kıdem tazminatı üst sınırı | `KIDEM_TAVANI` |
| Teşvik kanun numaraları | `TESVIK_KODLARI` |
| İdari para cezaları | `IPC_4857`, `IPC_6331`, `IPC_CALISMA_IZNI` |

Dönem için kayıt dönmüyorsa önceki dönemin rakamını kullanma. Kullanıcıya kaydın olmadığını söyle ve resmî duyuruyu `resmi_gazete_ara` ile ara.

## 3. Teşvik seçimi

1. `veri_getir` (`tur="cetvel"`, `kod="TESVIK_KODLARI"`) tablosunu al. Satırların durum bilgisi vardır: güncel, tarihsel ya da belirsiz. Yalnız güncel olanı öner; belirsiz satırı "SGK'dan teyit edilmeli" notuyla ver.
2. Dayanak maddeyi `mevzuat_getir` ile oku (örneğin 5510 sayılı Kanun m.81 ya da 4447 sayılı Kanunun ilgili geçici maddesi). Süreli teşviklerde bitiş tarihini metinden kontrol et.
3. Koşul tablosu çıkar: koşul, işyerinin durumu, belgesi. Bilinmeyen koşulu "sorulacak" diye işaretle.
4. Uygulama tereddüdünde `kurum_karari_ara` (`kurum="sgk"`, `sorgu="sigorta primi teşviki"`) ile kurum kararına bak ve `karar_getir` ile oku.

## 4. SGK tebligatında süre

`sure_hesapla` aracını `teblig_tarihi` ve `belge_turu` ile çağır. SGK belgeleri için kodlar:

- `sgk_idari_para_cezasi`, `sgk_ipc_itiraz_reddi`, `sgk_asgari_iscilik`, `odeme_emri_sgk`

Belge elektronik geldiyse `teblig_turu="uets"` ekle ve iletim gününü yaz. Cevapta her yolun son günü ayrı satırda gelir. Cevapta "SON GÜN" satırı görünmüyorsa son günü tahmin etme: dayanak maddeyi `mevzuat_getir` ile oku, oradaki süreyi `sure` alanına yazıp aracı `usuli_rejim="idari"` ile yeniden çağır. `usuli_rejim` boş kalırsa araç hukuk davası rejimini varsayar, adli tatil uzaması ekler ve haftalarca geç tarih verebilir.

Ceza tutarının dayanağı için 5510 sayılı Kanun m.102'yi, iş mevzuatı cezaları için `IPC_4857` cetvelini kullan. Dava yoluna gidilecekse son günü bildir ve dosyayı mükellefin vekiline devret.

## 5. Bildirim ve ödeme günleri

Muhtasar ve prim hizmet beyannamesi ile vergi ödeme günlerini `veri_getir` (`tur="takvim"`, `kod="muhtasar"`) ile al. Takvim GİB'in takvimidir; yalnız SGK'ya ödenen kalemlerin gününü burada bulamazsan bunu söyle ve SGK duyurusunu esas aldır. Portal ekran adımları için `portal-ve-e-donusum-akislari` becerisine geç.

## 6. Çıktı ve veri kuralı

- Tablo: kalem, dönem, oran ya da matrah, tutar, dayanak. Altına `Kaynak: imzala.net` satırını yaz.
- Çalışanın adı, TCKN ve IBAN bilgisi araç çağrısına girmez. Birden çok çalışan varsa `Çalışan 1`, `Çalışan 2` diye numarala.
- Resmî yazıya ve bordro belgesine internet adresi, belge kimliği (`documentId`) ya da `imzala.net` adı yazma.
