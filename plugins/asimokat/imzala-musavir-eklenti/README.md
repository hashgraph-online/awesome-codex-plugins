# imzala: Mali Müşavir & Vergi, Çoklu Yapay Zekâ Eklentisi

[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dasimokat%252Fimzala-musavir-eklenti%26metric%3Drelease)](https://hol.org/registry/plugins/asimokat%2Fimzala-musavir-eklenti?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=asimokat%2Fimzala-musavir-eklenti&ref=plugin-author-847694a3)
[![Mentioned in Awesome Antigravity Plugins](https://img.shields.io/badge/Awesome-Antigravity%20Plugins-6366f1?logo=google&logoColor=white)](https://github.com/biTQ-m/awesome-antigravity-plugins)
[![Featured in Awesome Codex Plugins](https://img.shields.io/badge/Awesome-Codex%20Plugins-10a37f?logo=openai&logoColor=white)](https://hol.org/plugins/best-codex-plugins)

**GÜNLÜK GÜNCELLENİR, HEP TAZE:** yeni GİB özelgeleri, Danıştay vergi kararları, Resmî Gazete ve vergi verileri her gün arşive eklenir.

Bu depo, **SMMM, YMM, bağımsız denetçiler ve muhasebe büroları** için `https://mcp.imzala.net/musavir/mcp` özel Mali Müşavir hattını Google Antigravity, Codex, Gemini CLI, Cursor, VS Code, Kiro, Cline, DeepSeek Harness ve Smithery'ye bağlayan eklentidir. Claude için ayrı depo: [asimokat/imzala-musavir-claude](https://github.com/asimokat/imzala-musavir-claude). *(Hukukçular ve arabulucular için ayrı depo: [asimokat/imzala-eklenti](https://github.com/asimokat/imzala-eklenti))*

> **Mesleki Çerçeve (3568 s. Kanun):** Araç kaynağı getirir; değerlendirme meslek mensubunundur. Muhasebe programının yerine geçmez.

[Kurulum](#kurulum) · [Beceriler](#beceriler-skills) · [Ne gönderir, ne saklar](#ne-gönderir-ne-saklar) · [English](#english)

## Pakette ne var

| Dosya | Ne işe yarar |
|---|---|
| `skills/` (**7 beceri**) | Aşağıdaki tablodaki iş akışları ve `ozelge-denetim-izaha-davet/scripts/md2udf.py` çevrimdışı UDF dönüştürücüsü |
| `agents/` (**2 alt ajan**) | `fatura-mutabakat-denetcisi` ve `ozelge-vergi-arastirmacisi` (salt okunur) |
| `rules/AGENTS.md`, `rules/imzala-musavir.mdc` | Okumadan atıf yapmama, ezber rakam yazmama, belge güvenliği ve kaynak gösterme kuralları |
| `plugin.json`, `mcp.json`, `gemini-extension.json`, `mcp_config.json`, `smithery.yaml` | Agent Plugins, Copilot CLI, Kiro, Gemini CLI, Qwen Code, Antigravity ve Smithery tanımları (28 alet) |
| `.cursor-plugin/`, `.codex-plugin/`, `.antigravity-plugin/`, `dev.kiro/` | Programlara özgü tanımlar ve Kiro yönergesi |
| `deepseek-harness/` | DeepSeek Harness için `kur.ps1` ve `kur.sh` kurulum betikleri |

## Beceriler (`skills/`)

| Beceri | Kapsam |
|---|---|
| `get-started` | Bağlantı sınaması, ilk üç dakika ve hangi işte hangi becerinin kullanılacağı |
| `fis-fatura-mutabakat-anomali` | Fiş ve fatura okuma (PDF, görsel, UBL-TR `.xml`), KDV ve kısmi tevkifat kontrolü, `191-391` KDV ve `120-320` cari mutabakatı, mizanda ters bakiye, tevsik sınırı, binek oto gider kısıtı ve `100/131` adat denetimi |
| `vergi-takvimi-nakit-akisi` | Resmî beyan ve ödeme günleri, bordro ve prim yükü, `6183` gecikme ve tecil maliyetiyle 30, 60 ve 90 günlük nakit tablosu |
| `ozelge-denetim-izaha-davet` | GİB özelgesi ve Danıştay araştırması, tebligat türüne göre son gün tablosu, izaha davet yanıtında künye ve alıntı denetimi, UDF çıktısı |
| `portal-ve-e-donusum-akislari` | GİB, Defter-Beyan, e-Defter, e-Belge, SGK, MERSİS, KEP ve muhasebe yazılımlarında ekran adımları |
| `vergi-mevzuati-ve-resmi-gazete-takibi` | Tebliğ ve kanun değişikliği takibi, güncel had ve oranın metinden okunması, mükellef bilgi notu |
| `bordro-sgk-tesvik` | Bordro ve işveren maliyeti, prim oranları, teşvik kodları, SGK tebligatlarında süre |

## Kurulum

| Araç | Kurulum |
|---|---|
| **Google Antigravity** | `agy plugin install https://github.com/asimokat/imzala-musavir-eklenti` (`agy` komutu Antigravity CLI ile gelir) |
| **Cursor** | Cursor Marketplace üzerinden ya da depoyu `~/.cursor/plugins/local/imzala-musavir` klasörüne klonlayın (`.cursor-plugin/plugin.json`, `.mcp.json`, `rules/imzala-musavir.mdc` ve 7 `skills/` otomatik yüklenir). |
| **OpenAI Codex** | `codex plugin marketplace add asimokat/imzala-musavir-eklenti` |
| **Gemini CLI / Qwen Code** | `gemini extensions install https://github.com/asimokat/imzala-musavir-eklenti` · `qwen extensions install asimokat/imzala-musavir-eklenti` |
| **GitHub Copilot CLI & VS Code** | `copilot plugin install asimokat/imzala-musavir-eklenti` · `.vscode/mcp.json`: `"imzala-musavir": { "type": "http", "url": "https://mcp.imzala.net/musavir/mcp" }` |
| **Windsurf** | `~/.codeium/windsurf/mcp_config.json`: `"imzala-musavir": { "serverUrl": "https://mcp.imzala.net/musavir/mcp" }` |
| **Kiro** | Powers → Add Custom Power → `https://github.com/asimokat/imzala-musavir-eklenti` |
| **Cline / Roo Code** | Ajanınıza "asimokat/imzala-musavir-eklenti deposundaki `llms-install.md` dosyasına göre imzala-musavir MCP sunucusunu kur" deyin. |
| **Diğer MCP istemcileri** | Streamable HTTP sunucusu olarak `https://mcp.imzala.net/musavir/mcp` ekleyin. |

İlk kullanımda imzala.net giriş sayfası açılır: e-postanızı yazın, gelen 6 haneli kodu girin ve izin verin. Giriş ekranını desteklemeyen araçlarda [mcp.imzala.net/anahtar](https://mcp.imzala.net/anahtar) adresinden kişisel anahtar alınır ve `Authorization: Bearer imz_…` başlığıyla kullanılır.

### DeepSeek Harness

DeepSeek Harness uzak MCP sunucusuna giriş ekranıyla bağlanamaz; kişisel anahtar kullanılır.

1. [mcp.imzala.net/anahtar](https://mcp.imzala.net/anahtar) adresinden anahtarınızı alın. Anahtar `imz_` ile başlar.
2. Depoyu indirip açın. Windows'ta `powershell -ExecutionPolicy Bypass -File deepseek-harness\kur.ps1`, macOS ve Linux'ta `bash deepseek-harness/kur.sh` çalıştırın. Betik yapılandırmanın yedeğini alır, `mcp-imzala-musavir` girdisini ekler, 7 beceriyi `imzala-musavir-` önekiyle kopyalar ve kuralları `~/.dsh/AGENTS.md` dosyasına işaretli bölüm olarak yazar. Hukuk eklentisi kuruluysa ona dokunmaz.
3. DeepSeek Harness'tan tamamen çıkıp uygulamayı yeniden açın. Aletler `mcp__imzala-musavir__` önekiyle görünür.

## Ne gönderir, ne saklar

- Eklenti yalnız `https://mcp.imzala.net/musavir/mcp` adresine HTTPS üzerinden bağlanır. Kanca ve yerel sunucu içermez.
- Arama aletlerinin sorgu metni sunucuda kaydedilmez. Derin araştırmada sorunun ilk 300 karakteri iş kaydına yazılır ve araştırma Google Gemini ile yürütülür.
- `md2udf.py` yalnız Python standart kütüphanesini kullanır ve ağa bağlanmaz. Harness betikleri yalnız siz çalıştırınca çalışır.
- Kurallar modele gerçek VKN, TCKN, IBAN ve müşteri adını araç çağrısına yazmamasını söyler. Bu bir yönergedir, teknik süzgeç değildir: yapay zekâ programına yazdığınız ya da yüklediğiniz belge o programın sağlayıcısına gider.
- Ayrıntı: [SECURITY.md](SECURITY.md) · [API gizlilik bildirimi](https://imzala.net/api-gizlilik) · [API kullanım koşulları](https://imzala.net/api-kosullar) · [musavir.imzala.net](https://musavir.imzala.net/yapay-zeka)

## Destek

Sorular ve sorun bildirimi: [imzala.net/yardim](https://imzala.net/yardim). Sürüm notları: [CHANGELOG.md](CHANGELOG.md).

## English

This plugin connects AI assistants to the **imzala.net** line for Turkish accountants and tax professionals (SMMM, YMM, auditors) through a remote MCP server at `https://mcp.imzala.net/musavir/mcp`. It ships 7 skills, 2 read-only sub-agents, and native manifests for Antigravity, Cursor, Codex, Gemini CLI, Qwen Code, Copilot CLI, Kiro, and Smithery. The tool returns sources; professional judgment stays with the accountant (Law No. 3568). It does not replace accounting software.

### Tools

The server exposes 28 tools. All but one are read-only (`readOnlyHint: true`). `arastirma_baslat` starts a deep-research job and uses the account's quota; no tool changes or deletes archive records. Tool descriptions and parameters are in Turkish.

| Tool | What it does for a tax practice |
|---|---|
| `kurum_karari_ara` | Searches board and agency decisions, including tax rulings (`GİB`), `SGK`, `KGK`, `TÜRMOB`, `MASAK`, `SPK`, and `BDDK` |
| `ictihat_ara` | Keyword search in court decisions; on this line tax rulings and Council of State tax chambers rank first |
| `ictihat_semantik` | Semantic search from a plain Turkish sentence |
| `karar_getir` | Returns the text of a ruling or decision by document ID |
| `benzer_kararlar` | Lists decisions that rest on the same legal grounds |
| `karar_atiflari` | Shows which decisions cite a decision and which ones it cites |
| `kunye_dogrula` | Checks whether a citation exists and matches the court and date |
| `alinti_dogrula` | Checks a quotation word for word and flags dissenting opinions |
| `metinden_atif_denetle` | Audits all citations in a report or reply in one call |
| `mevzuat_ara` | Finds statutes, regulations, and communiqués |
| `mevzuat_icinde_ara` | Searches inside one statute or communiqué |
| `mevzuat_getir` | Returns the text of an article in force |
| `madde_haritasi` | Shows which courts apply an article and how often |
| `resmi_gazete_ara` | Full-text search of the Official Gazette since June 2000 |
| `hukuk_gundemi` | Bills before parliament and recently published amendments |
| `sure_hesapla` | Deadline tables for tax and social security notices, with electronic service, the fiscal recess, and holidays |
| `hukuk_hesapla` | 19 calculation modes, including VAT withholding, payroll, interest on shareholder accounts, corporate tax, and late-payment charges |
| `veri_getir` | Tax calendar, VAT rates, interest and exchange rates, price indices, and 22 official rate tables |
| `hukuk_rehberi` | Working guides, including step-by-step screens for tax, social security, and accounting portals |
| `arastirma_baslat` | Starts a deep-research job (uses quota) |
| `arastirma_sonuc` | Returns the report of a deep-research job |
| `abonelik_karti` | Shows the signed-in account and remaining quota |
| `doktrin_ara` | Searches theses and journal articles |
| `aym_ara` | Constitutional Court decisions |
| `aihm_ara` | European Court of Human Rights decisions |
| `turkpatent_bulten_ara` | Turkish patent and trademark bulletins |
| `turkpatent_bulten_tarama` | Portfolio collision watch against official trademark, geographical indication, and design bulletins |
| `mal_hizmet_turkcesi` | Turkish wording of goods and services for trademark lists |

### Install and check

See the install table above, or [llms-install.md](llms-install.md) for step-by-step instructions written for AI agents. To check the connection, ask the assistant to call `kunye_dogrula` with `esas` `2023/1532` and `karar` `2024/250`.

## Lisans

MIT, bkz. [LICENSE](LICENSE).
