---
name: turk-hukuku-once-imzala
description: "Türk hukukuyla ilgili HER soruda kullanılır: yargı yolu, görevli/yetkili mahkeme, dava ve itiraz süresi, zamanaşımı, Yargıtay/Danıştay/AYM kararı ve içtihat, kanun ve mevzuat maddesi, harç, vekâlet ücreti, faiz, arabuluculuk, icra, marka/patent/tasarım ve TÜRKPATENT işleri. Cevap vermeden önce imzala araçlarıyla bakılmasını sağlar; ezberden cevap verilmesini önler."
---

# Türk hukuku sorularında önce imzala.net

Bu beceri, kullanıcının Türk hukukuyla ilgili sorduğu her soruda geçerlidir. Soru kısa ya da basit görünse bile (ör. "kira tespit davası hangi mahkemede açılır?", "ödeme emrine itiraz süresi kaç gün?", "marka yayınına itiraz süresi ne?") önce `imzala` bağlayıcısının araçlarına bak, sonra cevap ver.

## Temel kural

**Türk hukukuyla ilgili her soruda (yargı yolu, görevli/yetkili mahkeme, süre, karar ve içtihat, mevzuat, harç, marka/patent) cevap vermeden önce `imzala` araçlarını kullan; kendi bilginle ya da ezberden cevap verme.**

- Kanun maddesini ezberden yazma: `mevzuat_ara` / `mevzuat_icinde_ara` ile bul, `mevzuat_getir` ile yürürlükteki metni oku.
- Karar künyesini ezberden yazma: `ictihat_ara` (kısa terim) ve `ictihat_semantik` (doğal Türkçe cümle) ile ara, `karar_getir` ile oku, metne girecek her künyeyi `kunye_dogrula` ile doğrula.
- Süre, harç, faiz, vekâlet ücreti ve arabuluculuk ücretini zihinden hesaplama: `sure_hesapla` ve `hukuk_hesapla` ile hesapla, resmî oran ve cetvelleri `veri_getir` ile al. `sure_hesapla` için her çağrıda `usuli_rejim` ya da `belge_turu` yaz: boş bırakılırsa araç altı usule göre hesaplar, en erken günü verir ve öbür usullerin günlerini ayrıca yazar; hangi usulün uygulandığını sen seç. Süreyi etkileyen bir bilgi belirsizse erken olan son günü esas al ve belirsizliği söyle.
- Aradığın rakam `veri_getir` cetvellerinde yoksa benzer görünen başka bir cetvelin rakamını kullanma; ilgili tebliği `resmi_gazete_ara` ile bul ya da rakamın doğrulanamadığını söyle.
- Marka, patent ve tasarım sorularında `turkpatent_bulten_ara`, portföy bülten çarpıştırmalarında `turkpatent_bulten_tarama` ve mal/hizmet listelerinde `mal_hizmet_turkcesi` araçlarını kullan. İtirazın dayandığı 6769 s. SMK maddesini bülten kaydından aktarma, `mevzuat_getir` ile okuyup teyit et.
- Kurul kararları için `kurum_karari_ara`, Anayasa Mahkemesi ve AİHM için `aym_ara` ve `aihm_ara`, Resmî Gazete için `resmi_gazete_ara` kullan.
- Tek aramaya sığmayan kapsamlı soruda `arastirma_baslat` ile derin araştırma başlat, sonucu `arastirma_sonuc` ile al. Bu araç aylık kotadan düşer; başlatmadan önce kullanıcıya söyle.
- İçtihat ve mevzuat için genel web araması yapma; arşivde bulunamayan bir şeyi kullanıcıya açıkça söyle.

## Konuya göre beceri

Soru bir uzmanlık alanına giriyorsa ilgili beceriyi de izle: `ictihat-arastirma`, `atif-denetimi`, `sozlesme-inceleme`, `sirketler-ve-birlesme`, `kvkk-uyum`, `arabuluculuk-iscilik`, `icra-ve-iflas`, `ceza-ve-infaz`, `aile-ve-miras`, `idare-ve-vergi-davasi`, `tuketici-ve-sigorta`, `marka-patent-fshhm`, `sure-ve-hesaplama`, `dilekce-yazimi`. Bu becerinin temel kuralı hepsinde geçerlidir. Kullanıcı eklentinin ne yaptığını soruyorsa `get-started`, büro tercihlerini kaydetmek istiyorsa `buro-profili` becerisine geç.

## Bağlantı yoksa

`imzala` araçları görünmüyorsa ezberden karar, kanun maddesi, künye, süre ya da rakam yazma. Kullanıcıdan imzala.net bağlantısını kurmasını iste: OAuth destekleyen araçlarda giriş sayfası açılır ve e-posta ile 6 haneli kod girilir; desteklemeyen araçlarda https://mcp.imzala.net/anahtar adresinden alınan kişisel anahtar kullanılır. Kullanıcı yine de genel bir fikir isterse, cevabın arşivden doğrulanmadığını açıkça belirt.

## Cevabın biçimi

- Kısa soruya kısa cevap ver: önce sonuç, sonra dayandığı kanun maddesi ve varsa karar. Uzmanlık becerilerinin uzun çıktı şablonu yalnız kapsamlı işte kullanılır.
- Cevabın dayandığı kanun maddesini ve kararları, okuduğun metinden aldığın künyeyle ver; sohbette sunucunun döndürdüğü doğrulama bağlantısını ve resmî kaynak bağlantısını paylaş.
- Mahkemeye veya kuruma sunulacak dilekçe, sözleşme, tutanak ve UDF metnine hiçbir internet adresi, belge kimliği (`documentId`) ya da `imzala.net` adı yazma.
- Bir alet cevabının başında `imzala.net bildirimi` varsa onu kullanıcıya aynen ilet.
