# Türk Hukuku Sözleşme İnceleme Kontrol Listesi (Playbook Referansı)

Bu referans dosyası, `buro-profili` henüz özelleştirilmemişse veya büro profilinde ilgili kloz için özel bir kural tanımlanmamışsa `sozlesme-inceleme` tarafından kontrol edilecek zorunlu Türk hukuku emredici hüküm eksenlerini içerir.

## 1. Ticari, Hizmet ve SaaS Sözleşmeleri
- **Genel İşlem Koşulları (TBK m. 20-25):** Karşı tarafça tek yanlı önceden hazırlanmış, müzakere edilmemiş ve müvekkil aleyhine olağandışı yük getiren hükümler (`yazılmamış sayılma` ve `içerik denetimi`).
- **Sorumsuzluk Sınırları (TBK m. 115-116):** Ağır kusur ve kasıtta sorumluluğu kaldıran kayıtların kesin hükümsüzlüğü; dolaylı zarar / kâr kaybı ayrımı ve makul sorumluluk tavanı (ör. son 12 aylık sözleşme bedeli).
- **Tacir Cezai Şartı (TBK m. 179-182 ve TTK m. 22):** Basiretli tacirin fahiş cezai şartın tenkisini isteyememesi kuralı (ekonomik mahva yol açma istisnası hariç); cezai şartın mutlaka karşılıklı ve üst sınırlı kurulması.
- **Yetki Sözleşmesi (HMK m. 17-18):** Yalnızca tacirler veya kamu tüzel kişileri arasında geçerli olduğu; yetkinin münhasır mı yoksa genel yetkiye ek mi olduğunun açıkça belirtilmesi.
- **Dövizle Ödeme Yasağı:** Türkiye'de yerleşik kişiler arasında menkul/gayrimenkul kiralama, iş, hizmet ve eser sözleşmelerinde 32 sayılı Karar kapsamındaki döviz veya dövize endeksli bedel yasakları ve istisnaları.

## 2. Kira Sözleşmeleri (Konut ve Çatılı İşyeri)
- **Artış Oranı (TBK m. 344):** Bir önceki kira yılında TÜFE on iki aylık ortalamalara göre değişim oranını aşan artış şartlarının aşan kısım yönünden geçersizliği.
- **Kiracı Aleyhine Düzenleme ve Cezai Şart Yasağı (TBK m. 346):** Kira bedelinin zamanında ödenmemesi hâlinde cezai şart öngörülmesi veya sonraki kira bedellerinin muaccel olacağına ilişkin kayıtların geçersizliği.
- **Tahliye ve Süre (TBK m. 347, m. 352):** Kira süresinin bitimine dayanılarak kiraya verence fesih yasağı (10 yıllık uzama süresi şartı); sözleşmeyle aynı tarihte alınan tahliye taahhüdünün geçersizliği riski.

## 3. İş Sözleşmeleri
- **İbra ve Cezai Şart (TBK m. 420):** Yalnız işçiye yüklenen tek taraflı cezai şartın geçersizliği; hizmet sözleşmesinin sona ermesinden başlayarak 1 ay geçmeden yapılan ibranın kesin hükümsüzlüğü.
- **Rekabet Yasağı (TBK m. 444-447):** Müşteri çevresi veya üretim sırlarına erişim şartı; yer, zaman (özel durumlar hariç en çok 2 yıl) ve iş türü bakımından işçinin ekonomik geleceğini hakkaniyete aykırı tehlikeye düşürmeme sınırı.
- **Fazla Çalışmanın Ücrete Dahil Olması:** Temel ücretin asgari ücretin anlamlı ölçüde üzerinde olması ve yıllık en çok 270 saat sınırıyla geçerlilik.

## 4. Gizlilik (NDA) ve KVKK Ekleri (DPA)
- **Gizli Süsü Verilmiş Ek Yükümlülükler:** NDA başlığı altında gizlenmiş rekabet yasağı, personel ayartmama, münhasırlık, fikrî mülkiyet devri veya alım zorunluluğu varsa otomatik **SARI / KIRMIZI** uyarı.
- **KVKK m. 9 ve m. 12:** Yurt dışı bulut/yapay zekâ aktarımında standart sözleşme ve 5 iş günü Kurum bildirimi; veri ihlalinde veri işleyenin en geç 24 saat içinde veri sorumlusuna bildirim yükümlülüğü.

## 5. Ölçülebilir Varsayılan Kırmızı Çizgi Eşikleri (Büro Özelleştirmemişse)

| Kırmızı Çizgi Başlığı | Varsayılan Sınır / Kural | Hukuki Kontrol Notu |
|---|---|---|
| Sorumluluk Tavanı | Son 12 aylık sözleşme bedeli | Ağır kusur, kasıt ve gizlilik/KVKK ihlali hariç (`TBK m. 115`). |
| Dolaylı Zarar ve Kâr Kaybı | Karşılıklı olarak sorumluluk kapsamı dışında tutulması | Tek taraflı istisna varsa Sarı veya Kırmızı uyarı verilir. |
| Cezai Şart | Karşılıklı olması ve toplam bedelin `%10` ile `%20` üst sınırını aşmaması | Tacirlerde tenkis engeli nedeniyle `TTK m. 22` uyarısı eklenir. |
| Otomatik Yenileme ve Fesih İhbarı | En az `30 gün` önceden yazılı bildirimle yenilemeyi durdurma hakkı | Daha uzun bildirim veya tek taraflı bağlayıcılık Sarı işaretlenir. |
| Yetki ve Uygulanacak Hukuk | Türk hukuku ve müvekkil merkezinin bulunduğu yer mahkemeleri/icra daireleri | Tacir veya kamu tüzel kişisi şartı (`HMK m. 17`) kontrol edilir. |
| KVKK m. 9 Yurt Dışı Aktarım | Standart sözleşme ve 5 iş günü Kurum bildirimi taahhüdü olmadan açık yetki verilmemesi | Eksik taahhüt doğrudan Kırmızı işaretlenir. |
