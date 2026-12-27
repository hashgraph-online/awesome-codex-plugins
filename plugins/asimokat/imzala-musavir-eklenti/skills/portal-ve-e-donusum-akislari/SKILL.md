---
name: portal-ve-e-donusum-akislari
description: "Dijital Vergi Dairesi, e-Beyanname, Defter-Beyan, e-Fatura, e-Arşiv, e-Defter, SGK e-Bildirge, MERSİS, KEP ya da bir muhasebe programında işlemin ekran adımları sorulduğunda veya hata iletisi alındığında güncel iş akışını imzala rehberinden getirir; menü yolunu ezberden yazmaz."
---

# Portal ve e-Dönüşüm Akışları

Kullanıcı bir resmî portalda, e-dönüşüm uygulamasında ya da muhasebe yazılımında "nereden girilir", "hata verdi", "belgeyi nasıl indiririm" ya da "Luca'ya nasıl aktarırım" diye sorduğunda bu akışı izle.

> **Mesleki Çerçeve (3568 s. Kanun):** Araç kaynağı getirir; değerlendirme meslek mensubunundur. Muhasebe programının yerine geçmez. Örnek anlatımlarda yalnız kurgusal `Mavikoru Ambalaj A.Ş.` (VKN `0000000001`) kullanılır.

## 1. Ekran adımını araçtan al

`hukuk_rehberi` aracını `konu="portallar"` ve `sorgu="<portal ya da işlem adı>"` ile çağır. Menü yolunu, düğme adını ve ekran sırasını hafızadan yazma; portallar sık değişir.

| İş | Örnek `sorgu` |
|---|---|
| Defter-Beyan mükellef geçişi, gelir ve gider kaydı | `defter beyan` |
| e-Defter paketi, berat yükleme ve hata okuma | `edefter berat` |
| e-Arşiv ve e-Fatura sorgulama, taslak ve imza | `e-arşiv`, `e-fatura` |
| Beyanname ve tahakkuk fişi indirme | `ebeyanname`, `tahakkuk fişi` |
| Vergi ve ceza ihbarnamesi, uzlaşma başvurusu | `uzlaşma talebi` |
| Ödeme emri ve borç durum yazısı | `ödeme emri`, `borcu yoktur` |
| e-Tebligat ve KEP kutusu | `e-tebligat`, `KEP` |
| SGK tahakkuk ve hizmet listesi | `SGK e-bildirge` |
| KDV iadesi listeleri ve ön kontrol | `geksis`, `KDV iadesi` |
| Muhasebe yazılımları arasında aktarım | `paraşüt luca` |
| Sicil ve bildirimler | `mersis`, `sanayi sicil` |

- Sorguyu iki üç kelimeyle ver. Sonuç birden çok akış döndürür; kullanıcının ekranına uyanı seç, gerisini dökme.
- Araç "eşleşen özel bir portal iş akışı bulunamadı" derse yalnız genel kurallar gelmiştir. Bunu kullanıcıya söyle, başka kelimeyle bir kez daha dene, yine yoksa menü yolu uydurma.
- Akışta geçen otomasyon komutlarını, seçici ve alan kodlarını kullanıcıya aktarma; yalnız ekran, menü ve düğme adını yaz.
- Rehberdeki tutar, tarih ve oranlar ekran akışını anlatmak içindir. Hesaba ya da yazıya girecek rakamı `mevzuat_getir`, `mevzuat_ara` ya da `veri_getir` ile ayrıca doğrula.

## 2. Kullanıcının elinde kalan adımlar

Tarayıcıyı kullanabilen bir programda çalışıyor olsan da şu adımları kullanıcı yapar:

- Kullanıcı kodu, şifre, SMS kodu, güvenlik kodu ve e-imza PIN girişi. Bunları sohbette isteme.
- `Onayla`, `Gönder`, `İmzala` ve `Öde` düğmeleri. Beyanname, berat, fatura ve başvuru bu düğmelerle resmîleşir. Düğmeden önce özet çıkar ve kullanıcının basmasını bekle.
- Okunmamış e-Tebligat, UETS ve KEP iletisini açma; açılıp açılmayacağına kullanıcı karar verir. Açmamak süreyi durdurmaz: vergi e-Tebligatı, açılmasa da iletimi izleyen beşinci günün sonunda tebliğ edilmiş sayılır (VUK m.107/A). Bunu kullanıcıya söyle.

## 3. Son günü ayrı hesapla

Portal ekranında görünen tarihi son gün sayma:

- Beyan, ödeme ve berat günleri için `veri_getir` (`tur="takvim"`, `kod="defter berat"`, `tarih="YYYY-AA"`) kullan. `kod` alanına konu yazılır: `KDV`, `muhtasar`, `geçici vergi`, `defter berat`.
- Aynı konu için birden çok satır gelirse (dönem ya da mükellef türü farkı) hepsini göster ve kullanıcıya hangisinin kendisine uyduğunu sor. Uyan satır belirlenemezse en erken günü esas al ve bunu söyle.
- Tebligattan doğan süreler için `ozelge-denetim-izaha-davet` becerisindeki süre adımını uygula.

## 4. Cevap biçimi

1. Bir cümlede hangi portal ve hangi işlem olduğunu yaz.
2. Adımları numaralı ver; her adımda bir ekran ya da bir düğme olsun.
3. Kullanıcının yapacağı adımı `(siz)` diye işaretle.
4. Sonda iki satır: işlemin tamamlandığını gösteren belge (tahakkuk fişi, onaylı berat, tescil yazısı) ve varsa resmî son gün.
5. Ekran adımlarının altına `Kaynak: imzala.net` satırını yaz. Aracın döndürdüğü resmî portal adresini sohbette verebilirsin; resmî yazıya hiçbir internet adresi ya da `imzala.net` adı girmez.

## 5. Ekran görüntüsü ve hata iletisi

Kullanıcı hata iletisi ya da ekran görüntüsü verirse iletiyi aynen oku, ilgili portalı `hukuk_rehberi` ile bul ve iletinin karşılığını akışta ara. Akışta karşılığı yoksa tahmini kesin bilgi gibi sunma; portalın kendi destek hattına yönlendir. Görüntüdeki VKN, TCKN ve şifre alanlarını cevapta tekrar yazma.
