# imzala.net: Türk Hukuku Çoklu Yapay Zekâ Eklentisi (`imzala: Hukuk, Karar & Kanun`)

[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dasimokat%252Fimzala-eklenti%26metric%3Drelease)](https://hol.org/registry/plugins/asimokat%2Fimzala-eklenti?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=asimokat%2Fimzala-eklenti&ref=plugin-author-847694a3)
[![Mentioned in Awesome Antigravity Plugins](https://img.shields.io/badge/Awesome-Antigravity%20Plugins-6366f1?logo=google&logoColor=white)](https://github.com/biTQ-m/awesome-antigravity-plugins)
[![Featured in Awesome Codex Plugins](https://img.shields.io/badge/Awesome-Codex%20Plugins-10a37f?logo=openai&logoColor=white)](https://hol.org/plugins/best-codex-plugins)

**GÜNLÜK GÜNCELLENİR, HEP TAZE:** yeni kararlar ve Resmî Gazete her gün arşive eklenir.

Bu depo, **imzala.net** Türk hukuk, içtihat, mevzuat, sözleşme denetimi ve dava arşivini **Google Antigravity, Cursor, OpenAI Codex, Gemini CLI, Qwen Code, GitHub Copilot / VS Code, Windsurf, Kiro, Cline ve DeepSeek Harness** araçlarına tam uzmanlık paketiyle bağlayan çok biçimli eklentidir. Her yapay zekâ aracı kendi yerel manifest dosyasını okur. Claude için ayrı hukuk deposu: [asimokat/imzala-claude-eklenti](https://github.com/asimokat/imzala-claude-eklenti). *(SMMM, YMM ve muhasebe büroları için özel Mali Müşavir & Vergi eklentileri: [asimokat/imzala-musavir-eklenti](https://github.com/asimokat/imzala-musavir-eklenti) ve [asimokat/imzala-musavir-claude](https://github.com/asimokat/imzala-musavir-claude)).*

Arşivde **11,7 milyon** Türk yargı ve düzenleyici kurul kararı, madde madde yürürlükteki mevzuat, kararlar arası çift yönlü atıf ağı, usul/icra süresi ve **19 modlu** hukuk/vergi/aktüerya/infaz hesaplayıcıları, doktrin künyeleri, Resmî Gazete tam metni, TÜRKPATENT bültenleri, kanun maddesi haritası ile TCMB/TÜİK/GİB verisi ve **25 resmî rakam cetveli** bulunur.

**English:** [tools, connection and sign-in for any MCP client](#english)

## Paket Bileşenleri

| Parça | Ne yapar |
|---|---|
| `.antigravity-plugin/plugin.json`, `mcp_config.json` | **Google Antigravity** yerel eklenti manifesti, 128×128 logo ve MCP bağlantısı. |
| `.cursor-plugin/plugin.json`, `.mcp.json`, `rules/imzala.mdc` | **Cursor Marketplace** yerel eklenti manifesti ve her zaman açık `.mdc` çalışma kuralları. |
| `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` | **OpenAI Codex CLI** yerel eklenti ve pazar kataloğu tanımı. |
| `plugin.json`, `mcp.json`, `gemini-extension.json`, `smithery.yaml` | **Agent Plugins / Kiro / Copilot CLI**, **Gemini CLI / Qwen Code** ve **Smithery** tanımları (`https://mcp.imzala.net/mcp`, 28 alet). |
| `dev.kiro/INSTRUCTIONS.md`, `kimi.plugin.json`, `.kimi-plugin/locales/` | **Kiro** çalışma yönergeleri ve **Kimi** eklenti manifesti (Türkçe ve İngilizce). |
| `skills/` (**17 beceri**) | `get-started`, `turk-hukuku-once-imzala` (genel kural) + 15 Türk hukuku uzmanlık alanı, `sozlesme-inceleme/scripts/docx_redline.py` çevrimdışı Word **Değişiklikleri İzle (`.docx` Track Changes + yorum balonu)** üreticisi ve `dilekce-yazimi/scripts/md2udf.py` çevrimdışı UYAP `.udf` dönüştürücüsü. |
| `agents/` (**8 uzman alt-ajan**) | `kunye-denetcisi`, `ictihat-arastirmacisi`, `sozlesme-denetcisi`, `hesap-ve-sure-denetcisi`, `karsi-taraf-vekili`, `bulten-ve-marka-denetcisi`, `kvkk-ve-kurul-denetcisi` ve `sirket-ve-veri-odasi-denetcisi` (salt okunur izole araştırma ve çekişmeli denetim). |
| `rules/AGENTS.md`, `rules/imzala.mdc` | Sıfır uydurma, okumadan atıf yasağı ve **4 kilitli `imzala.net` kaynak görünürlüğü** kuralları. |
| `deepseek-harness/` | DeepSeek Harness için yama parçası, kurallar ve 17 becerinin tamamını kuran `kur.ps1` (Windows) ile `kur.sh` (macOS, Linux) betikleri. |

## 17 Türk Hukuku Becerisi (`skills/`)

| Beceri | Uzmanlık Alanı ve Kapsam |
|---|---|
| `get-started` | İlk bağlantı, hesap doğrulaması ve 15 uzmanlık alanına hızlı giriş. |
| `turk-hukuku-once-imzala` | Kısa ya da genel her Türk hukuku sorusunda ezbere cevap yerine önce arşive, mevzuata ve hesap motoruna bakma kuralı. |
| `buro-profili` | `abonelik_karti` bağlantı testi, temsil tarafı ve büro sözleşme kırmızı çizgileri (`references/varsayilan-kirmizi-cizgiler.md`). |
| `ictihat-arastirma` | Kelime + anlam araması, tam karar/madde okuması ve çift yönlü atıf ağıyla sıfır uydurmalı araştırma. |
| `atif-denetimi` | Dilekçe, bilirkişi raporu ve karşı yan layihalarında toplu künye, birebir alıntı ve karşı oy (`muhalefet şerhi`) denetimi. |
| `sozlesme-inceleme` | Kira, iş, SaaS, NDA ve ticari sözleşmelerde TBK/TTK emredici hüküm kontrolü, Yeşil/Sarı/Kırmızı tablo, temiz revize madde ve `docx_redline.py` ile Word **Değişiklikleri İzle (`.docx` Track Changes)** çıktısı. |
| `sirketler-ve-birlesme` | TTK A.Ş./Ltd. genel kurul ve YK kararları, pay devri (`SPA`/`SHA`), M&A veri odası ve Rekabet/TTSG taraması. |
| `kvkk-uyum` | 6698 s. KVKK (güncel m. 6 ve m. 9 yurt dışı aktarım), DPA, aydınlatma metni, veri ihlali süreleri ve Kurul kararları. |
| `arabuluculuk-iscilik` | 7036/TTK 5-A/TKHK 73-A/HUAK 18-B dava şartı, kıdem/ihbar/fazla çalışma/kira/yürürlükteki arabuluculuk tarifesi hesabı ve İİK m. 38 anlaşma tutanağı. |
| `icra-ve-iflas` | İİK süreleri, icra kapak ve TBK m. 100 kısmi ödeme hesabı, itirazın iptali, menfi tespit, haciz ve konkordato. |
| `ceza-ve-infaz` | TCK/CMK savunma ve katılan dilekçesi, dava zamanaşımı ve 5275 s. Kanun koşullu salıverilme/denetimli serbestlik/içtima hesabı. |
| `aile-ve-miras` | Boşanma protokolü, nafaka, TMK m. 202-241 mal rejimi (`katılma`/`DAPA`/kredili mal) ve saklı paylı miras kesir hesabı. |
| `idare-ve-vergi-davasi` | İYUK iptal ve tam yargı, yürütmenin durdurulması, VUK m. 370 izaha davet/uzlaşma, GİB özelgesi ve Danıştay VDDK araştırması. |
| `tuketici-ve-sigorta` | TKHK ayıplı mal/hizmet, hakem heyeti sınırı, Sigorta Tahkim ve TRH-2010 aktüeryal destekten yoksun kalma/iş göremezlik hesabı. |
| `marka-patent-fshhm` | TÜRKPATENT bülten taraması, 6769 s. SMK itiraz süreleri, WIPO MGS Türkçe mal/hizmet listesi, iltibas ve FSEK telif. |
| `sure-ve-hesaplama` | UETS `+5 gün`, adli/mali tatil ve bayram kaydırmalı kesin süreler ile 19 modlu faiz, harç, AAÜT ve 25 resmî cetvel. |
| `dilekce-yazimi` | İki katmanlı Türk dilekçe/layiha/ihtarname biçimi, `metinden_atif_denetle` son kontrolü ve `md2udf.py` ile UYAP `.udf` üretimi. |

## Kurulum

> **Google Antigravity için önce Antigravity CLI'yi kurun.** `agy` komutu bu araçla gelir; kurulu değilse `agy plugin install` komutu "agy is not recognized" (komut bulunamadı) hatası verir.
>
> - **Windows (PowerShell):** `irm https://antigravity.google/cli/install.ps1 | iex`
> - **Windows (Komut İstemi / CMD):** `curl -fsSL https://antigravity.google/cli/install.cmd -o install.cmd && install.cmd && del install.cmd`
> - **macOS / Linux:** `curl -fsSL https://antigravity.google/cli/install.sh | bash`
>
> Kurulumdan sonra PowerShell'i (veya terminali) kapatıp yeniden açın, ardından `agy --version` ile kurulumu kontrol edin. Sürüm numarası görünüyorsa aşağıdaki `agy plugin install` komutunu çalıştırabilirsiniz. Ayrıntılar: [Antigravity CLI kurulum belgesi](https://antigravity.google/docs/getting-started).

| Araç | Kurulum |
|---|---|
| **Google Antigravity** | `agy plugin install https://github.com/asimokat/imzala-eklenti` ya da depoyu `~/.gemini/config/plugins/imzala` klasörüne kopyalayın. |
| **Cursor** | Cursor Marketplace üzerinden ya da depoyu `~/.cursor/plugins/local/imzala` klasörüne klonlayın (`.cursor-plugin/plugin.json`, `.mcp.json`, `rules/imzala.mdc` ve 17 `skills/` otomatik yüklenir). Tek başına MCP için `~/.cursor/mcp.json` içine `https://mcp.imzala.net/mcp` ekleyin. |
| **OpenAI Codex** | `codex plugin marketplace add asimokat/imzala-eklenti` |
| **ChatGPT** | ChatGPT Eklenti/Uygulama dizininden **`imzala: Hukuk, Karar & Kanun`** eklentisini etkinleştirin (veya Özel Bağlayıcı olarak `https://mcp.imzala.net/mcp` ekleyin). |
| **Gemini CLI** | `gemini extensions install https://github.com/asimokat/imzala-eklenti` |
| **Qwen Code** | `qwen extensions install asimokat/imzala-eklenti` |
| **GitHub Copilot CLI & VS Code** | CLI: `copilot plugin install asimokat/imzala-eklenti` · VS Code: `.vscode/mcp.json` içine `"imzala": { "type": "http", "url": "https://mcp.imzala.net/mcp" }` ekleyin (`llms-install.md`). |
| **Windsurf** | `~/.codeium/windsurf/mcp_config.json` içine `"imzala": { "serverUrl": "https://mcp.imzala.net/mcp" }` ekleyin (`llms-install.md`). |
| **Kiro** | Powers → Add Custom Power → `https://github.com/asimokat/imzala-eklenti` |
| **Kimi** | `/plugins install https://github.com/asimokat/imzala-eklenti`, ardından `/reload` |
| **skills.sh (Ortak CLI)** | `npx skills add asimokat/imzala-eklenti` |
| **Cline / Roo Code** | Ajanınıza `"https://github.com/asimokat/imzala-eklenti deposundaki llms-install.md'ye göre imzala MCP sunucusunu kur"` deyin. |
| **JetBrains Junie** | `/extensions marketplace add asimokat/imzala-claude-eklenti` (Claude biçimindeki depo) |
| **Google Workspace (Gmail · Docs · Sheets · Takvim)** | [Google Workspace Marketplace'ten kur](https://workspace.google.com/marketplace/app/imzalanet_hukuk_mali_m%C3%BC%C5%9Favirlik/493099381807) (App ID: `493099381807`) |

İlk kullanımda imzala.net giriş sayfası açılır: e-postanızı yazın, gelen 6 haneli kodu girin ve izin verin. Giriş ekranını desteklemeyen araçlar için [mcp.imzala.net/anahtar](https://mcp.imzala.net/anahtar) adresinden kişisel anahtar alınır ve `Authorization: Bearer imz_…` başlığıyla kullanılır.

### DeepSeek Harness

DeepSeek Harness uzak MCP sunucusuna giriş ekranıyla bağlanamaz; kişisel anahtar kullanılır.

1. [mcp.imzala.net/anahtar](https://mcp.imzala.net/anahtar) adresinden anahtarınızı alın. Anahtar `imz_` ile başlar.
2. Depoyu indirip açın ve PowerShell'de şunu çalıştırın: `powershell -ExecutionPolicy Bypass -File deepseek-harness\kur.ps1`
   macOS ve Linux'ta: `bash deepseek-harness/kur.sh` (anahtarı sormaz, `IMZALA_ANAHTAR` ortam değişkenini nasıl tanımlayacağınızı yazar).
   Betik `~/.dsh/profiles/desktop/cordis.patch.yml` dosyasının yedeğini alıp imzala girdisini ekler, **17 becerinin tamamını** `imzala-` önekiyle `~/.dsh/skills` altına kopyalar, çalışma kurallarını `~/.dsh/AGENTS.md` dosyasına yazar ve anahtarı sorar.
3. DeepSeek Harness'tan sistem tepsisindeki simgeye sağ tıklayıp **Çıkış (Quit)** ile tamamen çıkıp uygulamayı yeniden açın. Aletler `mcp__imzala__ictihat_ara` gibi adlarla görünür.
4. Anahtarı değiştirdiğinizde betiği `-AnahtarYenile` ile yeniden çalıştırın, sonra uygulamadan yine tamamen çıkıp açın.

## Ne gönderir, ne saklar

- Eklenti yalnız `https://mcp.imzala.net/mcp` adresine bağlanır. Kanca ve yerel sunucu içermez.
- `md2udf.py` (UYAP `.udf`) ve `docx_redline.py` (Word `.docx` Değişiklikleri İzle / yorum balonu) dönüştürücüleri yalnız Python'un kendi standart kütüphaneleriyle çalışır, ağa bağlanmaz ve yalnız kullanıcı belge dönüşümü istediğinde yerel çalışır.
- `deepseek-harness/kur.ps1` ve `kur.sh` yalnız DeepSeek Harness kurulumunda elle çalıştırılır, ağa bağlanmaz.
- Arama aletlerinin sorgu metni sunucuda kaydedilmez. Derin araştırmada sorunun ilk 300 karakteri iş kaydına yazılır ve araştırma Google Gemini ile yürütülür.
- Ayrıntı: [API gizlilik bildirimi](https://imzala.net/api-gizlilik) · [API kullanım koşulları](https://imzala.net/api-kosullar)

Hizmet ücretlidir; her yeni hesap 14 günlük denemeyle başlar. Hesap ve planlar: [imzala.net/yapay-zeka](https://imzala.net/yapay-zeka)

## Destek

Sorular ve sorun bildirimi için: [imzala.net/yardim](https://imzala.net/yardim). Gizlilik politikası: [imzala.net/api-gizlilik](https://imzala.net/api-gizlilik).

## English

This multi-format plugin connects AI coding and legal assistants to the **imzala.net** Turkish case-law, legislation, contract-review, and litigation archive, updated daily, through a remote MCP server at `https://mcp.imzala.net/mcp` (28 tools; nothing is written to the archive). The same repository ships native manifests side by side for **Google Antigravity** (`.antigravity-plugin/plugin.json`, `mcp_config.json`, `rules/AGENTS.md`, 8 `agents/`), **Cursor** (`.cursor-plugin/plugin.json`, `.mcp.json`, `rules/imzala.mdc`), **OpenAI Codex** (`.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`), **Agent Plugins / Kiro / Copilot CLI** (`plugin.json`, `mcp.json`), **Gemini CLI / Qwen Code** (`gemini-extension.json`), and **DeepSeek Harness** (`deepseek-harness/`). It bundles **17 Turkish legal skills** (including contract Red/Yellow/Green triage, M&A/corporate, KVKK privacy, mandatory mediation & labor calculations, enforcement, criminal sentence execution, family/inheritance, administrative/tax, consumer/actuarial insurance, IP/TÜRKPATENT, bulk citation & dissenting-opinion verification, and a standard-library Python UYAP `.udf` converter) plus **8 read-only specialist subagents**.

<!-- Bu bölüm asimokat/imzala-claude-eklenti README'sindeki İngilizce bölümle aynıdır; ikisi birlikte güncellenir. -->
### Tools

The server exposes 28 tools. Twenty-seven are read-only (`readOnlyHint: true`). `arastirma_baslat` is not read-only: each call starts a deep-research job and uses 10 units of the account's monthly quota. It deletes or changes nothing, and no tool writes to the archive. Tool descriptions and parameters are in Turkish.

| Tool | What it does | Read-only |
|---|---|---|
| `ictihat_ara` | Keyword search across 11.7 million decisions (Court of Cassation, Council of State, Constitutional Court, ECtHR, Court of Accounts, regional and first-instance courts, tax rulings, and regulatory boards). Filters by court, year, civil or criminal branch, outcome, document type and the statute article a decision relies on. Each hit has the citation, a document ID, a snippet and the official source link. | yes |
| `ictihat_semantik` | Semantic search: takes a plain-language sentence and finds decisions close in meaning even when the words differ (vector index of 28.7 million passages). | yes |
| `karar_getir` | Returns a decision (or open-access `CC BY` / `CC0` article) by document ID: the operative part (default), the passage around a given term, or the full text in pages, headed by the citation and the official source link. | yes |
| `kunye_dogrula` | Checks whether a citation exists (zero quota cost). From the docket and/or decision number it returns the real court, date, outcome and source link, flags a court or date that does not match, and lists near matches when the citation is not found. | yes |
| `alinti_dogrula` | Deterministically verifies whether a quoted sentence appears word-for-word in the target decision (`...` ellipses and `[...]` brackets supported), highlights any added/omitted words, and flags whether the quote sits in the binding majority reasoning/holding or in a non-binding dissenting opinion (`karşı oy` / `muhalefet şerhi`) (zero quota cost). | yes |
| `metinden_atif_denetle` | Bulk-audits an entire petition, brief, expert report, or legal memo (up to 50,000 chars) in a single call: extracts all case citations, surrounding verbatim quotes, and statute references; checks existence, court/date match, verbatim accuracy, and dissenting-opinion traps; and drafts court-ready objection language for defective citations (zero quota cost). | yes |
| `mevzuat_ara` | Searches Turkish legislation (statutes, decree-laws, presidential decrees, regulations) by title, law number, or topic, returning full title, enactment and Official Gazette dates, and top matching articles. | yes |
| `mevzuat_icinde_ara` | Searches inside a specific statute or regulation for terms and lists matching articles with snippets. | yes |
| `mevzuat_getir` | Retrieves the verbatim text of specific article(s) (including provisional, additional, andbis/repeated articles such as `344`, `Ek 1`, `Geçici 2`, or comma-separated `343,344,345`), table of contents, or paged text of a statute or regulation. | yes |
| `sure_hesapla` | Deterministic procedural and enforcement deadline calculator under HMK, CMK, İYUK, İİK (`Arts. 62, 78, 89, 106, 168`), and VUK/6183, accounting for electronic service (`UETS +5 days`), judicial recess (`adli tatil`), financial recess (`mali tatil`), suspended days (`duran_gun`), weekends, official holidays, and 2024-2035 religious holidays. | yes |
| `hukuk_hesapla` | 19-mode deterministic legal & tax calculator: tiered statutory/commercial/public interest (`3095`, `6183`, `VUK`, plus `TBK Art. 100` partial-payment deduction), 2026-2027 attorney fee schedule (`AAÜT`), 2026-2027 mediation fee schedule & deadlines (`AAT` / `HUAK`), labor receivables (`1475 Art. 14` severance, `4857` notice, annual leave, overtime/UBGT), `TRH-2010` actuarial bodily-injury/dependency damages (`aktuerya`), matrimonial property regime (`TMK Arts. 218-241` DAPA/surplus & mortgaged asset ratio), statutory inheritance & reserved shares (`TMK Arts. 495-506` exact fractions), criminal & civil statute of limitations (`TCK Arts. 66-68`, `TBK`, `KTK Art. 109`), enforcement cover sheet (`icra_kapak`), `TBK Art. 344` CPI rent increase (`kira_artis`), 12-month cumulative payroll & employer SSI cost (`bordro`), shareholder/cash `adat` interest, corporate tax & `KKEG` (`kurumlar_vergisi`), 2026-2027 court/enforcement fees, witness & expert tariffs, `SMM`, VAT withholding, and Law No. 5275 criminal sentence execution (`infaz`, `infaz_ictima`, `infaz_lehe`). | yes |
| `karar_atiflari` | Bidirectional decision-to-decision citation graph across the Court of Cassation (`Yargıtay`, `HGK`, `İBK`), Council of State (`Danıştay`), Regional Courts of Appeal (`BAM`), and Constitutional Court (`AYM`): lists both later decisions citing a given decision and earlier decisions it cites. | yes |
| `benzer_kararlar` | Lists decisions that rest on the same legal grounds as a given decision, or later citing decisions (`atifYapanlar`). | yes |
| `kurum_karari_ara` | Unified search across 21 regulatory boards and public institutions, including `BTK` (Information and Communication Technologies Authority), `HSK` (Council of Judges and Prosecutors), `TBB`, `Ticaret Sicili Gazetesi` (`TTSG`), Competition Authority, Public Procurement Authority (`KİK`), Data Protection Authority (`KVKK`), `BDDK`, `SPK`, Court of Accounts (`Sayıştay`), Ombudsman (`KDK`), `TİHEK`, Advertising Board, Tax Administration rulings (`GİB`), `SGK`, `MASAK`, `KGK`, and `TÜRMOB`. | yes |
| `aym_ara` | Dedicated Constitutional Court (`Anayasa Mahkemesi`) search with filters for individual application vs. norm review and violation/annulment outcomes. | yes |
| `aihm_ara` | Dedicated European Court of Human Rights (`ECtHR / AİHM`) search prioritizing official Turkish translations. | yes |
| `madde_haritasi` | For a statute article (for example `hmk` 107), shows how the decisions relying on it are distributed: which courts, outcome rates and the trend by year. Returns aggregate counts, not individual decisions. | yes |
| `doktrin_ara` | Searches 98,651 theses and law-journal articles. Returns title, citation, abstract and link for copyrighted works (`FSEK Art. 35`), and enables full-text access via `karar_getir` for verified open-access (`CC BY` / `CC0`) articles. | yes |
| `resmi_gazete_ara` | Full-text search of the Official Gazette of the Republic of Türkiye from 27 June 2000 onward: more than 110,000 documents, including notices. | yes |
| `turkpatent_bulten_ara` | Searches the official bulletins of the Turkish Patent and Trademark Office (`TÜRKPATENT`): Trademark, Design, Patent/Utility Model, Geographical Indication, and Public Notification bulletins, returning publication dates, statutory objection deadlines under Industrial Property Code No. 6769 (`SMK`), full-text matches, and official PDF links. | yes |
| `turkpatent_bulten_tarama` | Collides a trademark portfolio (`markalar`) or registered owner/attorney portfolio (`sahip`, `vekil`) against official `TÜRKPATENT` Trademark (`SMK Art. 18/1`), Geographical Indication (`SMK Art. 40/2`), Design (`SMK Art. 67/2`), and Public Notification (`SMK Art. 160/7`) bulletins with 6-criteria confusion scoring, `SMK Art. 19/2` five-year proof-of-use flags, registry encumbrance warnings, verified Court of Cassation 11th Civil Chamber precedents, and an interactive Excel card. | yes |
| `mal_hizmet_turkcesi` | Returns accepted Turkish wording and Nice class numbers for goods and services terms from WIPO's Madrid Goods & Services Manager (MGS), for trademark applications and limitations. | yes |
| `hukuk_gundemi` | Legislative agenda: bills before the Turkish Parliament with their status, recent amendments published in the Official Gazette and legal-press headlines, each in the source's own words. | yes |
| `veri_getir` | Official figures used in legal calculations: the central bank's advance and rediscount interest rates, price indices (consumer, producer, construction and services), exchange rates for 43 currencies, tax calendar, VAT rates, public late-payment/deferral rate history, 25 official statutory threshold/rate tables (`cetvel`: severance cap, minimum wage, social security bases, administrative fines, expert/witness/advance tariffs, revaluation rate, etc.), and TÜRKPATENT bulletin deadlines, with the source named. | yes |
| `hukuk_rehberi` | Zero-quota methodology and formatting guide covering Turkish case-law research, legislation lookup, deadline/fee calculation, petition drafting, UYAP `.udf` XML specification, and the 229-app / 146-workflow SMMM/YMM & UYAP Portal Atlas (`konu="portallar"`). | yes |
| `abonelik_karti` | Returns the signed-in account's plan, remaining quota, and renewal dates (zero quota cost). | yes |
| `arastirma_baslat` | Starts a deep-research job for a broad legal question and returns a job ID. The report is usually ready in about 4 minutes and ties every claim to a verified citation and a verbatim quote. | **no**: starts a job and uses quota |
| `arastirma_sonuc` | Returns the report of a deep-research job by its job ID. While the job is still running, it waits up to 40 seconds and then returns the progress. | yes |

### Connecting from any MCP client

- Endpoint: `https://mcp.imzala.net/mcp` (full 28-tool archive, OAuth 2.1 / Bearer key)
- Zero-auth public calculator endpoint: `https://mcp.imzala.net/hesaplama` (exposes `sure_hesapla` and 19-mode `hukuk_hesapla` with no sign-in required)
- Transport: Streamable HTTP
- Authorization: OAuth 2.1 with sign-in by e-mail code, or a personal API key sent as a Bearer token
- MCP Registry name: `net.imzala/ictihat`
- Glama connector: [![imzala.net MCP connector](https://glama.ai/mcp/connectors/net.imzala/ictihat/badges/score.svg)](https://glama.ai/mcp/connectors/net.imzala/ictihat)
- Product Hunt: [![imzala.net on Product Hunt](https://api.producthunt.com/widgets/embed-image/v1/featured.svg?post_id=1332561&theme=neutral)](https://www.producthunt.com/products/imzala-net?embed=true&utm_source=badge-featured&utm_medium=badge&utm_campaign=badge-imzala-net)
- Google Workspace Add-on (Gmail, Docs, Sheets, Calendar), available from the Google Workspace Marketplace: [![Get it from the Google Workspace Marketplace](https://workspace.google.com/static/img/marketplace/en/gwmBadge.svg)](https://workspace.google.com/marketplace/app/imzalanet_legal_tax_tr/493099381807)
  <sub>Google Workspace Marketplace and the Google Workspace Marketplace logo are trademarks of Google LLC.</sub>

Clients that support remote servers and OAuth need only the URL; they start the sign-in on first use. The configuration format depends on the client. A common form:

```json
{
  "mcpServers": {
    "imzala": { "url": "https://mcp.imzala.net/mcp" }
  }
}
```

VS Code (`.vscode/mcp.json`) uses `"servers"` and `"type": "http"` for the same entry. In Claude Code: `claude mcp add --transport http imzala https://mcp.imzala.net/mcp`.

Clients that can only start local (stdio) servers can use the `mcp-remote` bridge, which opens the same browser sign-in:

```json
{
  "mcpServers": {
    "imzala": { "command": "npx", "args": ["-y", "mcp-remote@0.1.37", "https://mcp.imzala.net/mcp"] }
  }
}
```

### Sign-in with an e-mail code (OAuth 2.1)

What the user sees:

1. The client opens an imzala.net page in the browser.
2. The user types an e-mail address. A 6-digit code is sent to it. The code is valid for 10 minutes and allows 5 attempts.
3. The user enters the code. A consent page names the requesting application, and the user clicks **İzin ver** (Allow).
4. The browser returns to the client, which receives its tokens.

There is no password. A new e-mail address gets an account automatically, starting with a 14-day trial. After the first sign-in the browser keeps a 30-day cookie, so connecting another application from the same browser skips the code; the consent click is still required. The user can turn the cookie off on the consent page. Limits: 5 codes per hour and 10 per 24 hours for one e-mail address, and 20 per hour from one IP address.

For client developers:

- An unauthenticated request to `/mcp` returns `401` with `WWW-Authenticate: Bearer resource_metadata="https://mcp.imzala.net/.well-known/oauth-protected-resource/mcp", scope="ictihat"`.
- Authorization server metadata: `https://mcp.imzala.net/.well-known/oauth-authorization-server`
- Client registration: Dynamic Client Registration (RFC 7591) at `https://mcp.imzala.net/register`, or a Client ID Metadata Document (an HTTPS URL used as `client_id`). Public clients only (`token_endpoint_auth_method: none`).
- Authorization code flow with PKCE, `S256` only. Scopes: `ictihat`, plus `offline_access` for a refresh token. Resource indicator, if sent: `https://mcp.imzala.net/mcp`. Redirect URIs must be HTTPS or loopback HTTP (`localhost`, `127.0.0.1`, `[::1]`).
- Access tokens last 1 hour. Refresh tokens last 30 days and are replaced at each use.

### Personal API key (clients without OAuth)

1. Open https://mcp.imzala.net/anahtar and sign in with the e-mail code.
2. Create a key. It starts with `imz_` and is shown only once. When creating a new key you can revoke the old ones.
3. Send it with every request as a Bearer token in the `Authorization` header. Enter the key where the client keeps secrets, such as its token or header field, together with the server URL above.

Keep the key out of repositories and shared configuration files. Clients with OAuth support sign in with the e-mail code and need no key or header.

### Check the connection

Call `kunye_dogrula` with `esas` `2023/1532` and `karar` `2024/250`. The answer should report Yargıtay 3. Hukuk Dairesi (Court of Cassation, 3rd Civil Chamber), 18.01.2024, ONAMA (affirmed).

Support: https://imzala.net/yardim · Privacy policy: https://imzala.net/api-gizlilik · Terms of use: https://imzala.net/api-kosullar

## Lisans

MIT, bkz. [LICENSE](LICENSE). Lisans yalnız bu depodaki eklenti dosyalarını kapsar; imzala.net hizmeti ve arşiv içeriği [kullanım koşullarına](https://imzala.net/api-kosullar) tabidir.
