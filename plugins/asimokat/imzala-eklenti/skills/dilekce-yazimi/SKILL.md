---
name: dilekce-yazimi
description: "Dava dilekçesi, cevap ve beyan layihası, istinaf ve temyiz dilekçesi, icra itiraz dilekçesi, dava kronolojisi, hukuki mütalaa veya ihtarname hazırlarken imzala arşiviyle doğrulanmış iki katmanlı Türk dilekçe biçimini uygular ve UYAP UDF dosyası üretir."
---

# imzala.net Dilekçe, Layiha, İhtarname Yazımı ve UYAP UDF Teslimi

Dilekçe, layiha, istinaf/temyiz başvurusu, mütalaa veya ihtarname: hangi hukuki metin olursa olsun aşağıdaki kurallar ve iki bölmeli görünürlük/hijyen mimarisi geçerlidir.

## Künye anlatımı bölmez

İçtihat cümlenin içine parantezle serpiştirilmez; paragrafın altında ayrı bir delil satırı olarak durur. Metin iki katmanlıdır:

**1. Gerekçe paragrafı.** Numaralı, tek fikri anlatan, akıcı metin. İçinde karar künyesi bulunmaz. Kanun maddesi atfı (`TBK m. 112`, `TKHK m. 5/2`) ve ek atfı (`EK-3`) kısa olduğu için cümle içinde kalabilir.

**2. İçtihat paragrafı.** Hemen altında, ayrı paragraf, tamamı italik:

> *Yargıtay … Hukuk Dairesi'nin GG/AA/YYYY tarihli ve YYYY/NNNN E., YYYY/NNNN K. sayılı kararı: "…kararın kendi metninden birebir alıntı…"*

İçtihat paragrafının kuralları:
- Alıntı 1-3 cümleyi geçmez ve karar metninde **birebir** geçer. Metinde bulamadığın cümleyi tırnak içine alma.
- Bir gerekçe paragrafının altına en çok iki içtihat konur; fazlaysa gerekçeyi böl.
- İçtihat paragrafı yalnız üstündeki gerekçeyi destekler.
- Alıntı kararın kendi gerekçesi değil de aktardığı önceki bozma ilamıysa bunu künyede belirt (*"…kararında aktarıldığı üzere"*).
- Bağlam farkı varsa künyede söyle (*"arsa payı karşılığı inşaat sözleşmesine ilişkin olmakla birlikte ölçü ortaktır"*).
- Aleyhe içtihadı saklama; ayrı paragrafta göster ve nasıl ayrıştığını (`karar_atiflari` kontrolüyle) yaz.

Alıntıyı ve künyeyi kararın kendi metninden (`karar_getir`), kanun hükmünü mevzuatın kendi metninden (`mevzuat_getir`) al. Künyeyi `kunye_dogrula` ile, tırnak içi sözün birebirliğini ve çoğunluk gerekçesinde mi yoksa bağlayıcı olmayan karşı oyda mı (`muhalefet şerhi`) geçtiğini `alinti_dogrula` ile doğrula; tamamlanan taslağı teslimden önce kotasız `metinden_atif_denetle` ile topluca denetle (bu çağrı sohbette görsel **imzala.net atıf denetim kartını** açar); usul süresini `sure_hesapla`, faiz, harç, gider avansı ve vekâlet ücretini `hukuk_hesapla` ile hesapla. Okunmamış ya da doğrulanmamış karar ve kanun maddesi metne girmez.

**Sohbet ile resmî dilekçe ayrımı:** Sohbette ilk bölmede `imzala Türk İçtihat ve Mevzuat Arşivi` doğrulama özetini, karar doğrulama bağlantılarını ve harç/süre hesabını sun; ancak mahkemeye, icra dairesine veya kuruma sunulacak **resmî dilekçe, layiha, ihtarname ve UDF metninin içine ASLA hiçbir internet adresi (`https://...`), `documentId` ya da `imzala.net` / yapay zekâ adı yazma** — resmî belgede yalnız merci adı, karar tarihi ve Esas/Karar numarası yer alır.

## Yasak biçim

Künyenin cümle içinden geçtiği bu biçim kullanılmaz:

> [Önerme] (TBK m.112; [Merci], GG/AA/YYYY, YYYY/NNNN E., YYYY/NNNN K.). Yargıtay; [önerme] ([Daire], GG/AA/YYYY, YYYY/NNNN E., YYYY/NNNN K.) … kabul etmektedir.

Bu biçimde numaralar ve daireler cümlenin içinden art arda geçer, anlatım okunmaz hâle gelir. Doğrusu: önerme gerekçe paragrafında anlatılır, her karar altta kendi italik paragrafında durur.

## Dil

- Sade Türkçe hukuk dili kullanılır, süslü giriş yapılmaz.
- Her paragraf tek fikir anlatır; olaylar tarih sırasıyla (kronolojik) kurulur.
- "Yani", "kaldı ki", "takvim şudur" gibi konuşma dili ve doldurma bağlaçlar kullanılmaz.

## Zorunlu İki Bölmeli Çıktı Şablonu

> **imzala.net Türk İçtihat ve Mevzuat Arşivi** · Doğrulanmış Dilekçe Çalışması ve Atıf Denetim Özeti *(Avukat incelemesi için taslaktır)*
> **imzala.net Denetim Sonucu:** [Okunan kanun maddeleri · `metinden_atif_denetle` ve `alinti_dogrula` ile doğrulanan emsal karar sayısı]

### 1. Doğrulanmış Dayanaklar ve Süre / Harç Özeti (`imzala.net`)
- **[Merci, GG/AA/YYYY, YYYY/NNNN E., YYYY/NNNN K.]** — **[imzala.net Türk İçtihat Arşivi · Doğrulandı]**: [`https://imzala.net/karar/<documentId>` doğrulama bağlantısı] · [Resmî kaynak bağlantısı]
- **Usul Süresi / Harç & Gider Avansı (varsa):** **[Son Gün / Tutar TL]** `[imzala.net Süre / Hesap Motoru]`

---

### 2. Resmî Dilekçe Metni *(Mahkeme ve UYAP UDF Teslimi İçin Temiz Metin)*

[DAVACI, VEKİLİ, DAVALI, KONU, AÇIKLAMALAR, HUKUKİ SEBEPLER, HUKUKİ DELİLLER, SONUÇ VE İSTEM, EKLER — sıfır internet adresi, sıfır marka adı]

---
*Kaynak ve Doğrulama: **imzala.net Türk İçtihat ve Mevzuat Arşivi***

## Biçim ve UDF teslimi

- Metni Markdown ile yaz: `### ` başlık, `**kalın**`, `*italik*`, `> ` alıntı bloğu, `- ` madde.
- UYAP'a verilecek metin UDF biçiminde teslim edilir (yalnızca 2. Bölmedeki temiz resmî dilekçe metni UDF'ye çevrilir; 1. Bölmedeki sohbet özeti UDF'ye konmaz). Kullanıcı UDF isterse ya da metin UYAP'a gidecekse 2. Bölmedeki temiz Markdown dosyasını bu skill'in klasöründeki çevrimdışı dönüştürücüyle çevir (`<skill klasörü>`, bu SKILL.md dosyasının bulunduğu klasördür):

  ```bash
  python "<skill klasörü>/scripts/md2udf.py" dilekce.md dilekce.udf
  ```

  Betiğe erişilemeyen bir sohbet ortamındaysan dönüştürücüyü aşağıdaki UDF biçimi tarifine göre (`re`, `zipfile`, ağsız) kendin de yazabilirsin; kod çalıştıramıyorsan metni Markdown olarak teslim et.
- Art arda gelen satırlar tek paragraf sayılır. `DAVACI`, `VEKİLİ`, `KONU` gibi ayrı satırda kalması gereken her satırın arasına boş satır koy.
- Dönüştürme bitince paragraf ve karakter sayısını kullanıcıya bildir.
- e-imzalı gelen UDF belgeler (arabuluculuk tutanağı, tensip zaptı) PDF'e çevrilmez, orijinal hâliyle ek yapılır.

### UDF biçimi tarifi

UDF, içinde tek bir `içerik XML kaydı` bulunan ZIP dosyasıdır (uzantı UDF, sıkıştırma deflate). Dosyanın iskeleti:

- Kök yapı: İlk satırda UTF-8 XML bildirimi bulunur, ardından `template` kök etiketi (`format_id="1.8"`) açılır ve sırasıyla dört ana alt etiketi barındırır:
  - `content`: Tüm düz metni tek bir `CDATA` bloğu içinde tutar.
  - `properties`: İçinde `pageFormat` etiketi (`mediaSizeName="1"`, `leftMargin="70.0"`, `rightMargin="50.0"`, `topMargin="60.0"`, `bottomMargin="50.0"`, `paperOrientation="1"`, `headerFOffset="20.0"`, `footerFOffset="20.0"`) yer alır.
  - `elements` (`resolver="hvl-default"`): Her paragraf için bir `paragraph` etiketi (`Alignment="3"`, `LineSpacing="0.0"`, `SpaceAbove="2.0"`, `SpaceBelow="4.0"`, `RightIndent="0.0"`, `LeftIndent="0.0"`) ve içinde biçim parçası başına bir `content` etiketi (`family="Times New Roman"`, `size="12"`, `startOffset="0"`, `length="..."`) yer alır.
  - `styles`: İki sabit `style` etiketi içerir (`name="default" family="Dialog" size="12" description="Geçerli"` ve `name="hvl-default" family="Times New Roman" size="12" description="Gövde"`).

Kurallar:
- Bütün metin tek CDATA içinde durur. Her paragraf, Markdown işaretleri çıkarılmış hâliyle ve sonuna bir satır sonu (`\n`) eklenerek metne yazılır. Metinde `]]>` geçerse `] ]>` yapılır; `【` ve `】` karakterleri `[` ve `]` olur; tek başına duran " " seçeneği satırı atlanır.
- `<elements>` içinde her paragraf bir `<paragraph>`, paragrafın her biçim parçası bir `<content>` öğesidir. `startOffset` ve `length`, CDATA metnindeki karakter indeksleridir (bayt değil). Paragrafın sondaki satır sonu karakteri son `<content>` öğesinin `length` değerine dahildir; boş paragrafta `length="1"` olan tek `<content>` bulunur.
- Hizalama: gövde, alıntı ve madde `Alignment="3"` (iki yana yaslı); `#` ve `##` başlık `Alignment="1"` (ortalı); `###` ve `####` başlık `Alignment="0"` (sol). Başlıklar `bold="true"` yazılır, başlık içindeki `*` işaretleri atılır.
- Girinti: alıntı bloğu `LeftIndent="14.0"`; madde `LeftIndent="10.0"` ve metnin başına `– ` (kısa çizgi ve boşluk) konur. Diğer paragraflarda `LeftIndent="0.0"`.
- `**kalın**` parçası `bold="true"`, `*italik*` parçası `italic="true"` olan ayrı bir `<content>` öğesi olur; işaretler metne yazılmaz, offsetler işaretsiz metne göre hesaplanır.
- Her `<content>` öğesinde `family="Times New Roman" size="12"` bulunur; `pageFormat` ve `<styles>` yukarıdaki gibi sabittir.
- Doğrulama: bir paragrafın `<content>` öğeleri birbirini boşluksuz izlemeli (`startOffset + length == sonraki startOffset`) ve bütün paragrafların toplamı CDATA metninin uzunluğuna eşit olmalı.

## Ekler

Dosya sistemine erişim varsa:
- Dilekçeyle aynı yerde `ekler/` klasörü açılır.
- Dosya adları `EK-01-...` biçimindedir; numaralar dilekçedekiyle birebir aynı ve boşluksuzdur.
- Elde olmayan belge ek listesine yazılmaz; gerekiyorsa delil listesinde "celbi talep olunur" satırı olur.
- Klasöre `ekler listesi notu` konur: hangi ek ne, hangisi eksik, nereden gelecek.

Dosya sistemi yoksa (yalnız sohbet ortamı) aynı ek listesi metnin sonunda verilir.
