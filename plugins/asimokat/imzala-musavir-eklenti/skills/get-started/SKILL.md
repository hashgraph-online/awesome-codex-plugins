---
name: get-started
description: "imzala Mali Müşavir & Vergi eklentisine ilk kez bağlanan SMMM, YMM ve muhasebe bürosuna bağlantı adımını, beceri tablosunu ve ilk soruları gösterir."
---

# imzala.net Mali Müşavir & Vergi ile Başlarken

Bu paket; GİB özelgelerini, Danıştay vergi kararlarını, yürürlükteki vergi ve sosyal güvenlik mevzuatını, resmî vergi takvimini ve hesap araçlarını tek bağlantıda sunar. Kullanıcı "nereden başlayayım", "neler yapabiliyorsun" ya da "bağlantı çalışıyor mu" dediğinde bu akışı izle.

> **Mesleki Çerçeve (3568 s. Kanun):** Araç kaynağı getirir; değerlendirme meslek mensubunundur. Muhasebe programının yerine geçmez. Örnek anlatımlarda yalnız kurgusal `Mavikoru Ambalaj A.Ş.` (VKN `0000000001`) kullanılır.

## İlk üç dakika

1. **Bağlantıyı doğrula.** İlk çağrıda imzala.net giriş ekranı açılır; e-posta adresi ve gelen 6 haneli kodla girilir. Ardından `abonelik_karti` aracını bir kez çağır. Kart açılıyorsa bağlantı çalışıyordur. Araçlar görünmüyorsa bağlantı kurulmamıştır; ezberden özelge, oran ya da süre yazma, kullanıcıyı `llms-install.md` dosyasındaki kendi programının adımına yönlendir.
2. **Gerçek bir işle başlat.** Uzun özellik listesi okutma. Kullanıcıya şu üç işten birini öner:
   - Elindeki bir tebligatın türünü ve tarihini sor, `sure_hesapla` ile son günü çıkar.
   - Bir fatura ya da mizan satırı iste, `hukuk_hesapla` (`tevkifat`, `adat` ya da `kurumlar_vergisi`) ile kontrol et.
   - Takıldığı vergi konusunu bir cümleyle anlattır, `kurum_karari_ara` (`kurum="gib"`) ile özelge bul ve `karar_getir` ile oku.
3. **Veri kuralını söyle.** Mükellefin adı, VKN, TCKN, IBAN ve müşteri listesi araç çağrısına yazılmaz. Hesap için tutar, oran, tarih ve hesap kodu yeterlidir.

## Beceriler

| İş | Beceri | Ne yapar |
|---|---|---|
| Fiş, fatura, mizan | `fis-fatura-mutabakat-anomali` | Belge okuma, KDV ve tevkifat kontrolü, `191-391` ve `120-320` mutabakatı, anomali taraması |
| Takvim ve nakit | `vergi-takvimi-nakit-akisi` | Resmî son günler, vergi ve prim yükü, 30, 60 ve 90 günlük nakit tablosu |
| Özelge ve izaha davet | `ozelge-denetim-izaha-davet` | Özelge ve Danıştay araştırması, tebliğden son güne süre tablosu, künye ve alıntı denetimi |
| Portal ve e-dönüşüm | `portal-ve-e-donusum-akislari` | GİB, SGK, e-Defter, e-Belge ve muhasebe yazılımlarında ekran adımları |
| Mevzuat değişikliği | `vergi-mevzuati-ve-resmi-gazete-takibi` | Resmî Gazete, tebliğ ve kanun teklifi takibi, güncel had ve oranın metinden okunması |
| Bordro, SGK, teşvik | `bordro-sgk-tesvik` | Bordro ve işveren maliyeti, prim oranları, teşvik kodları, SGK tebligatlarında süre |

## Alt ajanlar

Alt ajan destekleyen programlarda uzun belge yığınını ana sohbete taşımamak için iki salt okunur alt ajan vardır: `fatura-mutabakat-denetcisi` (fatura, mizan ve mutabakat denetimi) ve `ozelge-vergi-arastirmacisi` (özelge, Danıştay kararı, mevzuat ve süre araştırması).

## Önerilecek ilk sorular

- "Mavikoru Ambalaj A.Ş. mizanındaki 131 ortaklardan alacaklar bakiyesi için cari yıl adat faizini ve KDV'sini hesapla, ilgili GİB özelgelerini getir."
- "İzaha davet yazısı bugün e-tebligat ile iletildi. Tebliğ günü ne zaman, izah için son gün hangisi?"
- "Önümüzdeki 30 gün için GİB vergi takvimini çıkar ve ödemelerin yığıldığı haftayı işaretle."
- "e-Defter beratında hata aldım. Portalda hangi ekrandan bakacağımı adım adım göster."
- "Bu ay Resmî Gazete'de yayımlanan Vergi Usul Kanunu genel tebliğlerini listele."
