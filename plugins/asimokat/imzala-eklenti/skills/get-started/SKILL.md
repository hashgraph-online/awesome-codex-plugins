---
name: get-started
description: "imzala.net içtihat ve mevzuat arşivine ilk kez bağlanan kullanıcıya 15 Türk hukuku uzmanlık alanını, bağlantı adımını ve ilk soruları gösterir. 'Nereden başlarım', 'bu eklenti ne yapar', 'hangi beceriler var', 'bağlantım çalışıyor mu' dendiğinde çalışır."
---

# imzala.net ile Başlarken — Türk Hukuku Uzmanlık Paketi

imzala.net, 11,7 milyon Türk yargı ve düzenleyici kurul kararı (Yargıtay, Danıştay, HGK/CGK, İBK, Anayasa Mahkemesi, AİHM Türkçe çevirileri, Sayıştay, KİK, KDK, Rekabet, TİHEK, KVKK, SPK, BDDK, BTK, HSK, TBB, Ticaret Sicili Gazetesi, Uyuşmazlık Mahkemesi, BAM ve yerel mahkemeler, GİB özelgeleri) ile madde madde yürürlükteki mevzuatı, kararlar arası çift yönlü atıf ağını, 19 modlu deterministik süre/hesaplama/aktüerya/infaz motorunu, Resmî Gazete tam metnini, TÜRKPATENT bültenlerini, doktrin künyelerini ve 22 resmî rakam cetvelini tek bağlantıda sunar.

## İlk 3 Dakikada Değer Anı (Hızlı Başlangıç Akışı)

1. **Bağlantıyı Canlı Doğrula (`abonelik_karti`):** İlk kullanımda imzala.net giriş ekranında e-posta adresi ve 6 haneli doğrulama koduyla giriş yapılır. Hemen ardından kotasız `abonelik_karti` çağrılarak görsel hesap kartı açılır ve bağlantının aktif olduğu doğrulanır.
2. **10 Saniyede İlk Gerçek Denetimi Yaptır:** Uzun özellik listesi okutmak yerine kullanıcıya elindeki gerçek bir işle başlama seçeneği sun:
   - **Karşı Taraf Dilekçe ve Karşı Oy Testi:** Elindeki bir dilekçeyi veya karşı taraf layihasını yapıştırt; kotasız `metinden_atif_denetle` ve `alinti_dogrula` ile uydurma karar künyelerini ve karşı oy tuzaklarını anında göster.
   - **E-Tebligat Son Gün Kriz Kartı:** Kutuya düşen bir UETS e-tebligat tarihini sor; `sure_hesapla` ile `7201 sayılı Kanun m. 7/a (+5 gün)` ve resmî tatil devirli kesin son gün kartını çıkar.
     Belgenin türünü de sor. Her çağrıda `usuli_rejim` ya da `belge_turu` yaz: boş bırakılırsa araç altı usule göre hesaplar, en erken günü verir ve öbür usullerin günlerini ayrıca yazar; hangi usulün uygulandığını sen seç.
3. **Büro Profilini Kaydet (`buro-profili`):** Kullanıcı kendi temsil tarafını ve ölçülebilir sözleşme kırmızı çizgilerini kalıcılaştırmak isterse `buro-profili` becerisini çalıştır.

Gerçek bir alet cevabı gelmeden "bağlı" deme. Müvekkil verisi içeren bir metin yapıştırılacaksa denetim için gerekmeyen kimlik ve adres bilgilerini çıkarabileceğini kullanıcıya hatırlat.

## Paketteki Genel Kural ve 15 Türk Hukuku Uzmanlık Becerisi (`skills/`)

| Alan | Beceri | Ne Yapar |
|---|---|---|
| Her kısa soru | `turk-hukuku-once-imzala` | Genel kural: Türk hukuku sorusunda ezbere cevap yerine önce arşive, mevzuata ve hesap motoruna bakar. |
| Büro & Kurulum | `buro-profili` | Bağlantı testi (`abonelik_karti`), temsil tarafı ve sözleşme kırmızı çizgileri (playbook) kaydı. |
| İçtihat & Mevzuat | `ictihat-arastirma` | Kelime + anlam araması, tam karar/madde okuması ve çift yönlü atıf ağıyla kaynağı doğrulanmış araştırma. |
| Künye & Karşı Oy | `atif-denetimi` | Dilekçe ve mütalaalardaki tüm karar künyelerini, birebir alıntıları ve karşı oy tuzaklarını toplu denetler. |
| Sözleşme Triyajı | `sozlesme-inceleme` | Kira, iş, SaaS, NDA ve ticari sözleşmelerde TBK/TTK emredici hüküm kontrolü, Yeşil/Sarı/Kırmızı tablo ve revize madde. |
| Şirketler & M&A | `sirketler-ve-birlesme` | TTK A.Ş./Ltd. genel kurul-Yönetim Kurulu kararları, pay devri (SPA/SHA), M&A veri odası ve Rekabet/TTSG taraması. |
| KVKK & Regülasyon | `kvkk-uyum` | 6698 s. KVKK (güncel m. 6 & m. 9 yurt dışı aktarım), DPA, aydınlatma metni, veri ihlali ve Kurul kararları uyumu. |
| Arabuluculuk & İş | `arabuluculuk-iscilik` | Dava şartı kontrolü, duran süre, kıdem/ihbar/fazla çalışma/kira/AAT hesabı ve İİK m. 38 anlaşma tutanağı. |
| İcra & İflas | `icra-ve-iflas` | İİK süreleri, icra kapak ve TBK m. 100 kısmi ödeme hesabı, menfi tespit, istirdat, haciz ve konkordato. |
| Ceza & İnfaz | `ceza-ve-infaz` | TCK/CMK savunma ve katılan dilekçesi, dava zamanaşımı ve 5275 s. Kanun koşullu salıverilme/denetimli serbestlik hesabı. |
| Aile & Miras | `aile-ve-miras` | Boşanma protokolü, nafaka, TMK m. 202-241 mal rejimi (katılma/DAPA/kredili mal) ve saklı paylı miras kesir hesabı. |
| İdare & Vergi | `idare-ve-vergi-davasi` | İYUK iptal/tam yargı, yürütmenin durdurulması, VUK m. 370 izaha davet/uzlaşma, GİB özelgesi ve Danıştay VDDK araştırması. |
| Tüketici & Sigorta | `tuketici-ve-sigorta` | TKHK ayıplı mal/hizmet, hakem heyeti sınırı, Sigorta Tahkim ve TRH-2010 aktüeryal destekten yoksun kalma/iş göremezlik hesabı. |
| Marka & Patent | `marka-patent-fshhm` | TÜRKPATENT bülten taraması, 6769 s. SMK itiraz süreleri, WIPO MGS Türkçe mal/hizmet listesi, iltibas ve FSEK telif. |
| Süre & Hesap | `sure-ve-hesaplama` | UETS `+5 gün`, adli/mali tatil ve bayram kaydırmalı kesin süreler ile 19 modlu faiz, harç, AAÜT ve 22 resmî cetvel. |
| Dilekçe & UDF | `dilekce-yazimi` | İki katmanlı Türk dilekçe/layiha/ihtarname yazımı, `metinden_atif_denetle` son kontrolü ve temiz UYAP `.udf` üretimi. |

## 8 Uzman Denetçi Alt-Ajan (`agents/`)

Alt-ajan destekleyen ortamlarda ana sohbeti küçük tutmak ve bağımsız denetim almak için 8 salt okunur uzman alt-ajan kullanılır: `ictihat-arastirmacisi` (emsal ve mevzuat taraması), `kunye-denetcisi` (künye, alıntı ve karşı oy denetimi), `hesap-ve-sure-denetcisi` (süre, faiz, harç ve tarife doğrulaması), `sozlesme-denetcisi` (uzun sözleşme triyajı ve yapısal kırılma analizi), `karsi-taraf-vekili` (dilekçe teslim öncesi karşı taraf gözüyle usul, ispat ve aleyhe içtihat denetimi), `bulten-ve-marka-denetcisi` (TÜRKPATENT bülten süreleri, WIPO MGS Türkçe mal/hizmet listesi ve marka iltibas/kullanım def'i analizi), `kvkk-ve-kurul-denetcisi` (6698 s. KVKK, DPA ve 21 düzenleyici kurul uyum denetimi) ve `sirket-ve-veri-odasi-denetcisi` (6102 s. TTK kurumsal kararlar, Rekabet/TTSG ve çok belgeli M&A veri odası incelemesi).

## Kullanıcıya Önerilecek İlk Sorular

- "Karşı tarafın dilekçesindeki tüm Yargıtay karar künyelerini ve tırnak içi alıntıları doğrula; karşı oydan alınmış olanları yakala."
- "Bu ticari hizmet veya kira sözleşmesini TBK/TTK emredici hükümlerine göre Yeşil/Sarı/Kırmızı risk tablosuyla incele ve revize madde yaz."
- "İş uyuşmazlığı arabuluculuk dava şartı süresini, kıdem/ihbar/fazla çalışma alacaklarını ve İİK m. 38 anlaşma tutanağını hazırla."
- "15.07.2026'da UETS'ye bırakılan asliye hukuk kararının adli tatil dikkate alınarak kesin istinaf son gününü hesapla."

## Kapanış

Kullanıcıya şunu bir kez söyle: çıktılar avukat incelemesi için taslaktır, son sorumluluk avukattadır. Ardından seçtiği işe geç; bu tanıtımı aynı konuşmada yineleme.
