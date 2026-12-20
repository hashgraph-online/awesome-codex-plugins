# imzala: Mali Müşavir & Vergi — Çoklu Yapay Zekâ Eklentisi

[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dasimokat%252Fimzala-musavir-eklenti%26metric%3Drelease)](https://hol.org/registry/plugins/asimokat%2Fimzala-musavir-eklenti?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=asimokat%2Fimzala-musavir-eklenti&ref=plugin-author-847694a3)
[![Mentioned in Awesome Antigravity Plugins](https://img.shields.io/badge/Awesome-Antigravity%20Plugins-6366f1?logo=google&logoColor=white)](https://github.com/biTQ-m/awesome-antigravity-plugins)
[![Featured in Awesome Codex Plugins](https://img.shields.io/badge/Awesome-Codex%20Plugins-10a37f?logo=openai&logoColor=white)](https://hol.org/plugins/best-codex-plugins)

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
| **Google Antigravity** | `agy plugin install https://github.com/asimokat/imzala-musavir-eklenti` |
| **Cursor** | Cursor Marketplace üzerinden ya da depoyu `~/.cursor/plugins/local/imzala-musavir` klasörüne klonlayın (`.cursor-plugin/plugin.json`, `.mcp.json`, `rules/imzala-musavir.mdc` ve 3 `skills/` otomatik yüklenir). |
| **OpenAI Codex** | `codex plugin marketplace add asimokat/imzala-musavir-eklenti` |
| **Gemini CLI / Qwen Code** | `gemini extensions install https://github.com/asimokat/imzala-musavir-eklenti` · `qwen extensions install asimokat/imzala-musavir-eklenti` |
| **GitHub Copilot CLI & VS Code** | `copilot plugin install asimokat/imzala-musavir-eklenti` · `.vscode/mcp.json`: `"imzala-musavir": { "type": "http", "url": "https://mcp.imzala.net/musavir/mcp" }` |
| **Kiro** | Powers → Add Custom Power → `https://github.com/asimokat/imzala-musavir-eklenti` |
| **Windsurf, Cline ve diğerleri** | Streamable HTTP MCP sunucusu olarak `https://mcp.imzala.net/musavir/mcp` ekleyin (`llms-install.md`). |

## Güvenlik ve Gizlilik

- Yalnız `https://mcp.imzala.net/musavir/mcp` adresine HTTPS üzerinden bağlanır; arama sorgularının metni sunucuda kaydedilmez.
- `md2udf.py` yalnızca Python standart kütüphanesini kullanır ve ağa bağlanmaz.
- Ayrıntı: [API gizlilik bildirimi](https://imzala.net/api-gizlilik) · [API kullanım koşulları](https://imzala.net/api-kosullar) · [musavir.imzala.net](https://musavir.imzala.net/yapay-zeka)

## Lisans

MIT, bkz. [LICENSE](LICENSE).
