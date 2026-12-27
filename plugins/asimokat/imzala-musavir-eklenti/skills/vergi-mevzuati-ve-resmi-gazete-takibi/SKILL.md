---
name: vergi-mevzuati-ve-resmi-gazete-takibi
description: "Vergi, sosyal güvenlik ya da ticaret mevzuatında değişiklik, yeni tebliğ, sirküler, had ve oran sorulduğunda veya mükellef duyurusu istendiğinde Resmî Gazete metnini ve yürürlükteki maddeyi imzala arşivinden okur, henüz yasalaşmamış teklifi ayrı gösterir."
---

# Vergi Mevzuatı ve Resmî Gazete Takibi

Kullanıcı "bu ay ne değişti", "yeni tebliğ çıktı mı", "had kaç oldu", "bu madde hâlâ yürürlükte mi" ya da "mükelleflere duyuru yaz" dediğinde bu akışı izle.

> **Mesleki Çerçeve (3568 s. Kanun):** Araç kaynağı getirir; değerlendirme meslek mensubunundur. Muhasebe programının yerine geçmez. Örnek anlatımlarda yalnız kurgusal `Mavikoru Ambalaj A.Ş.` (VKN `0000000001`) kullanılır.

## 1. Hangi soruya hangi araç

| Soru | Araç | Not |
|---|---|---|
| Ne yayımlandı, hangi gün, hangi sayıda | `resmi_gazete_ara` | Yayımlandığı günün metnini verir; sonradan işlenmiş hâlini vermez |
| Madde bugün ne diyor | `mevzuat_getir` | Yürürlükteki metin |
| Hangi tebliğ düzenliyor | `mevzuat_ara` (`tur="teblig"`) | Sonuçtaki belge kimliğiyle `mevzuat_icinde_ara` |
| Mecliste ne var, hangi kanun değişti | `hukuk_gundemi` | Teklif, yürürlükteki kanun değildir |
| Oran, had, takvim | `veri_getir` | Aşağıdaki sınırlara bak |

## 2. Dönem taraması

1. `resmi_gazete_ara` ile dönemi süz: `sorgu` alanına tırnak içinde tam ifade, `tarihBas` ve `tarihSon` alanlarına gün, istersen `yil` alanına yıl yaz. Vergi için işe yarayan ifadeler: `"Vergi Usul Kanunu Genel Tebliği"`, `"Katma Değer Vergisi Genel" AND Tebliğ*`, `"Gelir Vergisi Genel Tebliği"`, `"sigorta primi"`.
2. Bu arama harf katlaması yapmaz. Ek almış kelimeyi ayrı sayar ("Tebliği" ile "Tebliğinde" farklıdır); kelime sonuna yıldız koy. Sonuç boşsa ifadeyi kısalt, büyük ve küçük harfini ya da şapkalı yazımını değiştirip yeniden dene. Boş sonuç "değişiklik yok" demek değildir; kullanıcıya hangi ifadeleri aradığını yaz.
3. `hukuk_gundemi` aracını kanun numarasıyla çağır (`konu="213"`, `konu="3065"`, `konu="5510"`). Teklifleri "henüz yasalaşmadı" başlığı altında ayrı ver.
4. Her değişiklik için yürürlük maddesini oku. Yayım günü ile yürürlük günü farklı olabilir; ikisini de yaz.

## 3. Had ve oranı metinden oku

Rakamı hafızadan yazma ve bu dosyada örnek arama. Yol şudur:

- **Fatura düzenleme haddi:** `mevzuat_getir` (`mevzuat_no="213"`, `madde_no="232"`). Kanun metninde güncel tutar parantez içinde gösterilir. O yılın hadlerini açıklayan Vergi Usul Kanunu genel tebliğini `mevzuat_ara` (`tur="teblig"`) ile bulup teyit et. Bu had için `cetvel` serisi yoktur.
- **Tevsik zorunluluğu sınırı:** `mevzuat_icinde_ara` (`documentId="gib-teblig:7953"`, `sorgu="Kapsam ve Tutar"`) ile 459 sıra no'lu Vergi Usul Kanunu Genel Tebliği'nin güncel hâlinden oku. Kimlik sonuç vermezse `mevzuat_ara` (`sorgu="459 sıra no Vergi Usul Kanunu Genel Tebliği güncel hali"`, `tur="teblig"`) ile başlığında "Güncel Hali" yazan kaydı seç. Değişiklik tebliğinden rakam alma: arama, eski tutarı yazan değişiklik tebliğini ilk sırada getirebilir.
- **KDV oranı:** `veri_getir` (`tur="kdv"`, `kod="<mal ya da hizmet adı>"`). Dönen listeyi ve sıra numarasını yaz; kalem bulunmuyorsa genel oranı kesin saymadan önce KDV mevzuatından kontrol et.
- **Tarifeler ve istisnalar:** `veri_getir` (`tur="cetvel"`): `GV_TARIFESI`, `ISTISNA_TUTARLARI`, `DEFTER_HADLERI`, `YENIDEN_DEGERLEME`, `DAMGA_BEYANNAME`, `AMORTISMAN`, `DENETIM_ESIKLERI`. Satırın dönemine bak. Araç o dönem için kayıt yok diyorsa önceki yılın rakamını yenisi gibi yazma.
- **Beyan ve ödeme günleri:** `veri_getir` (`tur="takvim"`). Uzatma sirküleri takvime işlenmiş gelir. İleriki aylar için takvim kısmi olabilir; kayıt dönmemesi yükümlülük olmadığı anlamına gelmez.

## 4. Değişikliğin uygulamaya etkisi

1. Eski ve yeni metni karşılaştır. Eski metin elinde yoksa Resmî Gazete'deki değişiklik hükmünden neyin değiştiğini aktar; eski hâli tahmin etme.
2. İlgili özelge varsa `kurum_karari_ara` (`kurum="gib"`) ile bul, `karar_getir` ile oku. Özelgenin tarihi değişiklikten önceyse bunu açıkça yaz: özelge eski metne dayanıyor olabilir.
3. Yargı uygulaması gerekiyorsa `madde_haritasi` (`kanun="kdvk"`, `madde="29"` biçiminde) ile maddeyi en çok inceleyen daireyi gör, sonra `ictihat_ara` ve `ictihat_semantik` ile kararı bul.

## 5. Çıktı

Sohbette önce tablo ver:

| Düzenleme | Resmî Gazete tarih ve sayı | Yürürlük | Kimi ilgilendirir | Yapılacak iş |
|---|---|---|---|---|

Tablonun altında "Henüz yasalaşmadı" başlığıyla teklifleri, "Aranan ifadeler" satırıyla taramanın sınırını yaz. Tablodan sonra `Kaynak: imzala.net` satırını ekle.

Mükellefe gidecek bilgi notu ayrı bir metindir: en çok on satır, tek konu, resmî künye (kanun, madde, Resmî Gazete tarih ve sayısı) ve yapılacak iş. Bu nota internet adresi, belge kimliği (`documentId`) ya da `imzala.net` adı yazma. Notu kullanıcı onaylamadan kimseye gönderme.
