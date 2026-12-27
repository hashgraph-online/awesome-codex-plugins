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
- Resmî metinde uzun tire kullanılmaz. Ara söz virgül ya da parantezle ayrılır, açıklama iki noktayla bağlanır, gerekirse cümle bölünür. Yerine orta tire ya da boşluklu kısa tire de konmaz. Tek istisna karar alıntısıdır: kararın kendi metnindeki uzun tire tırnak içinde aynen korunur.

## Teslim Öncesi 3'lü Ön Kontrol (UYAP Öncesi Son Denetim)

Avukat mevcut bir taslağı "kontrol et" veya "dilekçemi mahkemeden önce vur" diyerek verdiğinde ya da kapsamlı bir dava, cevap veya istinaf layihası tamamlandığında teslimden önce üç denetim katmanını çalıştır (alt-ajan destekleyen ortamlarda ilgili alt-ajanlara devrederek, diğer ortamlarda doğrudan MCP araçlarıyla):

1. **Atıf ve Karşı Oy Kalkanı (`kunye-denetcisi` / `metinden_atif_denetle` + `alinti_dogrula`):** Uydurma künyeleri ve bağlayıcı olmayan karşı oy (`muhalefet şerhi`) alıntılarını yakala; karşı oy çıkarsa aynı yönde doğrulanmış çoğunluk gerekçesi öner.
2. **Süre, Faiz ve Harç Doğrulaması (`hesap-ve-sure-denetcisi` / `sure_hesapla` + `hukuk_hesapla`):** `UETS +5 gün` ve tatil kaydırmalı kesin son günü, alacak kalemine uygun faiz türünü (ör. kıdem tazminatında en yüksek mevduat faizi, ticari işlerde avans faizi), temerrüt tarihini ve harç ile AAÜT tutarlarını doğrula.
   - Her çağrıda `usuli_rejim` ya da `belge_turu` yaz: boş bırakılırsa araç altı usule göre hesaplar, en erken günü verir ve öbür usullerin günlerini ayrıca yazar; hangi usulün uygulandığını sen seç.
3. **Karşı Taraf Gözüyle Çekişmeli Denetim (`karsi-taraf-vekili`):** Görev/yetki, husumet, dava şartı arabuluculuk, davanın açılış tarihine göre talep türü (31.07.2026'dan itibaren belirsiz alacak davası açılamaz, kısmi davada `HMK m. 109/4` uygulanır) ve zamanaşımı def'i, `HMK m. 200` senetle ispat açıkları ile aleyhe içtihadı kontrol et. Tespitleri 1. Bölmede raporla; 2. Bölmedeki temiz resmî dilekçe metnini bu açıkları kapatmış hâlde ve `md2udf.py` ile UYAP `.udf` dönüşümüne hazır teslim et.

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
- Dönüştürücü `UYARI` satırı yazarsa (uzun tire, simge, silinen karakter) metni düzelt ve yeniden çevir; uyarı varken UDF teslim edilmez.
- Dönüştürme bitince paragraf ve karakter sayısını kullanıcıya bildir.
- e-imzalı gelen UDF belgeler (arabuluculuk tutanağı, tensip zaptı) PDF'e çevrilmez, orijinal hâliyle ek yapılır.

### UDF biçimi tarifi

UDF, içinde yalnız `content.xml` girdisi bulunan ZIP dosyasıdır (uzantı `.udf`, sıkıştırma deflate; ZIP içinde klasör yoktur, dosya UTF-8 ve BOM'suz yazılır). Dosyanın iskeleti:

- Kök yapı: İlk satırda UTF-8 XML bildirimi bulunur, ardından `template` kök etiketi (`format_id="1.8"`) açılır ve sırasıyla dört ana alt etiketi barındırır:
  - `content`: Tüm düz metni tek bir `CDATA` bloğu içinde tutar. CDATA açılışı ile ilk harf ve son satır sonu ile CDATA kapanışı arasına hiçbir karakter konmaz.
  - `properties`: İçinde `pageFormat` etiketi (`mediaSizeName="1"`, `leftMargin="70.0"`, `rightMargin="50.0"`, `topMargin="60.0"`, `bottomMargin="50.0"`, `paperOrientation="1"`, `headerFOffset="20.0"`, `footerFOffset="20.0"`) yer alır.
  - `elements` (`resolver="hvl-default"`): Her paragraf için bir `paragraph` etiketi (`Alignment="3"`, `LineSpacing="0.0"`, `SpaceAbove="2.0"`, `SpaceBelow="4.0"`, `RightIndent="0.0"`, `LeftIndent="0.0"`) ve içinde biçim parçası başına bir `content` etiketi (`family="Times New Roman"`, `size="12"`, `startOffset="0"`, `length="..."`) yer alır.
  - `styles`: İki sabit `style` etiketi içerir (`name="default" family="Dialog" size="12" description="Geçerli"` ve `name="hvl-default" family="Times New Roman" size="12" description="Gövde"`).

Kurallar:
- Bütün metin tek CDATA içinde durur. Her paragraf, Markdown işaretleri çıkarılmış hâliyle ve sonuna bir satır sonu (`\n`) eklenerek metne yazılır. Metinde `]]>` geçerse `] ]>` yapılır; `【` ve `】` karakterleri `[` ve `]` olur; XML'de yasak denetim karakterleri silinir; yalnız `---` bulunan ayraç satırı atlanır. Bu temizliklerin hepsi konumlar hesaplanmadan önce yapılır.
- `<elements>` içinde her paragraf bir `<paragraph>`, paragrafın her biçim parçası bir `<content>` öğesidir. `startOffset` ve `length`, CDATA metnindeki karakter indeksleridir (bayt değil, ilk karakter 0). Metne emoji koyma: UYAP tarafında iki karakter sayılır ve sonraki konumları kaydırır. Paragrafın sondaki satır sonu karakteri son `<content>` öğesinin `length` değerine dahildir; boş paragrafta `length="1"` olan tek `<content>` bulunur.
- Hizalama: gövde, alıntı ve madde `Alignment="3"` (iki yana yaslı); `#` ve `##` başlık `Alignment="1"` (ortalı); `###` ve `####` başlık `Alignment="0"` (sol). Başlıklar `bold="true"` yazılır, başlık içindeki `*` işaretleri atılır.
- Girinti: alıntı bloğu `LeftIndent="14.0"`; madde `LeftIndent="10.0"` ve metnin başına `– ` (kısa çizgi ve boşluk) konur. Diğer paragraflarda `LeftIndent="0.0"`.
- `**kalın**` parçası `bold="true"`, `*italik*` parçası `italic="true"` olan ayrı bir `<content>` öğesi olur; işaretler metne yazılmaz, offsetler işaretsiz metne göre hesaplanır.
- Her `<content>` öğesinde `family="Times New Roman" size="12"` bulunur; `pageFormat` ve `<styles>` yukarıdaki gibi sabittir.
- Doğrulama: üretilen ZIP yeniden açılır. `content.xml` XML olarak ayrışmalı; ilk `startOffset` 0 olmalı; `<elements>` içindeki öğeler baştan sona birbirini boşluksuz izlemeli (`startOffset + length == sonraki startOffset`); uzunlukların toplamı CDATA metninin uzunluğuna eşit olmalı; her paragrafın son karakteri satır sonu olmalı.

## Ekler

Dosya sistemine erişim varsa:
- Dilekçeyle aynı yerde `ekler/` klasörü açılır.
- Dosya adları `EK-01-...` biçimindedir; numaralar dilekçedekiyle birebir aynı ve boşluksuzdur.
- Elde olmayan belge ek listesine yazılmaz; gerekiyorsa delil listesinde "celbi talep olunur" satırı olur.
- Klasöre `00-EKLER-LISTESI.md` konur: hangi ek ne, hangisi eksik, nereden gelecek.

Dosya sistemi yoksa (yalnız sohbet ortamı) aynı ek listesi metnin sonunda verilir.
