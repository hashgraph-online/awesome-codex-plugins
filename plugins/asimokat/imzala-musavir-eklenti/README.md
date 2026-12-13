# imzala: Mali Müşavir & Vergi — Çoklu Yapay Zekâ Eklentisi

**GÜNLÜK GÜNCELLENİR, HEP TAZE:** yeni GİB özelgeleri, Danıştay vergi kararları, Resmî Gazete ve vergi verileri her gün arşive eklenir.

Bu depo, **SMMM, YMM, bağımsız denetçiler ve muhasebe büroları** için `https://mcp.imzala.net/musavir/mcp` özel Mali Müşavir hattını Google Antigravity, Codex, Gemini CLI, Cursor, VS Code, Kiro, Cline ve Smithery'ye bağlayan eklentidir. Claude için ayrı depo: [asimokat/imzala-musavir-claude](https://github.com/asimokat/imzala-musavir-claude). *(Hukukçular ve arabulucular için ayrı depo: [asimokat/imzala-eklenti](https://github.com/asimokat/imzala-eklenti))*

> **Mesleki Çerçeve (3568 s. Kanun):** Araç kaynağı getirir; değerlendirme meslek mensubunundur. Muhasebe programının yerine geçmez.

## Öne Çıkan Özellikler ve Beceriler (`skills/` & `agents/`)

- **18.437 GİB Özelgesi & Danıştay Vergi İçtihadı:** `/musavir/mcp` hattında özelge, GİB sirküleri ve Danıştay vergi daireleri otomatik önceliklendirilir; kanun maddeleri (`VUK`, `KDVK`, `GVK`, `KVK`, `6183`, `5510`, `3568`, `TTK`) birebir getirilir.
- **Fiş & Fatura Okuma, KDV ve Cari Mutabakat (`skills/fis-fatura-mutabakat-anomali`):** Fiş/fatura (PDF, görsel, UBL-TR `.xml` e-Fatura) çıktılarında resmî KDV ve kısmi tevkifat kontrolü, `191-391` KDV ve `120-320` cari hesap mutabakatı.
- **Finansal Anomali ve Hata Tespiti (`agents/fatura-mutabakat-denetcisi.md`):** Mizan üzerinde ters bakiye, tevsik sınırı aşımı, mükerrer kayıt, binek oto gider kısıtı (`KKEG`) ve `100/131` kasa/ortaklar adat faizi denetimi.
- **Resmî GİB Vergi Takvimi & 30–90 Günlük Nakit Akışı Tahmini (`skills/vergi-takvimi-nakit-akisi`):** Beyanname/ödeme son günleri, mali tatil uzaması, kümülatif maaş/SGK bordro yükü ve `6183` gecikme/tecil maliyetiyle likidite projeksiyonu.
- **VUK 370 İzaha Davet & Bilirkişi UDF Dönüştürücü (`skills/ozelge-denetim-izaha-davet`):** Künye ve tırnak içi alıntı doğrulaması ile `md2udf.py` üzerinden çevrimdışı `.udf` üretimi.

## Hızlı Kurulum

| Araç | Kurulum |
|---|---|
| Google Antigravity | `agy plugin install https://github.com/asimokat/imzala-musavir-eklenti` |
| Codex | `codex plugin marketplace add asimokat/imzala-musavir-eklenti` |
| Gemini CLI | `gemini extensions install https://github.com/asimokat/imzala-musavir-eklenti` |
| GitHub Copilot CLI | `copilot plugin install asimokat/imzala-musavir-eklenti` |
| Kiro | Powers → Add Custom Power → `https://github.com/asimokat/imzala-musavir-eklenti` |
| Cursor, VS Code, Windsurf, Cline | Streamable HTTP MCP sunucusu olarak `https://mcp.imzala.net/musavir/mcp` ekleyin. |

## Güvenlik ve Gizlilik

- Yalnız `https://mcp.imzala.net/musavir/mcp` adresine HTTPS üzerinden bağlanır; arama sorgularının metni sunucuda kaydedilmez.
- `md2udf.py` yalnızca Python standart kütüphanesini kullanır ve ağa bağlanmaz.
- Ayrıntı: [API gizlilik bildirimi](https://imzala.net/api-gizlilik) · [API kullanım koşulları](https://imzala.net/api-kosullar) · [musavir.imzala.net](https://musavir.imzala.net/yapay-zeka)

## Lisans

MIT, bkz. [LICENSE](LICENSE).
