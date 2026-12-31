#!/usr/bin/env python3
"""Render an explicit Roundtable JSON snapshot to a fresh, private offline HTML file."""
import argparse
from collections import defaultdict
import html
import json
import math
import os
import re
from pathlib import Path
import stat
import sys

MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 1500
MAX_TEXT = 100_000
CSS = """
:root{color-scheme:light dark;--bg:#f4f6fb;--paper:#fff;--text:#17293f;
--muted:#46576e;--edge:#ced7e5;--green:#145b47;--blue:#174e94;--amber:#914c0b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:16px/1.55 system-ui,-apple-system,sans-serif}
main{max-width:1180px;margin:auto;padding:2rem clamp(1rem,4vw,3rem);min-width:0}
a{color:var(--blue);text-underline-offset:.2em}
:focus-visible{outline:3px solid var(--blue);outline-offset:3px}
.skip-link{position:absolute;inset-inline-start:1rem;top:.5rem;padding:.65rem 1rem;background:var(--paper);z-index:3;
transform:translateY(-180%)}.skip-link:focus{transform:none}
.report-nav{display:flex;flex-wrap:wrap;gap:.45rem;padding:.75rem 0;margin:0 0 1.2rem;border-bottom:1px solid var(--edge)}
.report-nav a{border:1px solid var(--edge);border-radius:8px;padding:.45rem .7rem;
background:var(--paper);font-size:.9rem;font-weight:600}
.decision{border:1px solid var(--edge);border-inline-start:4px solid var(--blue);border-radius:12px;padding:1rem;background:var(--paper)}
.decision pre{margin-bottom:0}
.readiness{border:1px solid var(--edge);border-inline-start:4px solid var(--amber);border-radius:12px;padding:1rem;background:var(--paper)}
.readiness .grid{margin:.65rem 0}.readiness .tile{padding:.75rem;min-width:0;background:var(--bg)}
.readiness ul{padding-inline-start:1.4rem;margin:.5rem 0}.readiness li{margin:.45rem 0;overflow-wrap:anywhere;white-space:pre-wrap;list-style-position:inside}
.readiness details{margin:.6rem 0}.readiness .identity{color:var(--muted);font-size:.85rem;display:block}
header{border-bottom:1px solid var(--edge);margin-bottom:1.75rem;padding-bottom:1.2rem}
h1,h2,h3{line-height:1.25;margin:.35rem 0 .75rem;overflow-wrap:anywhere}
h1{font-size:clamp(2rem,4vw,3.2rem);letter-spacing:-.05em}
h2{font-size:1.42rem}h3{font-size:1.05rem}
p{margin:.5rem 0;overflow-wrap:anywhere}section{margin:1.7rem 0;min-width:0}
h2[id]{scroll-margin-top:1rem}
.eyebrow{font-size:.82rem;text-transform:uppercase;letter-spacing:.13em;font-weight:650;color:var(--blue)}
.muted{color:var(--muted);font-size:.93rem}
.grid,.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12.3rem),1fr));
gap:1rem;margin:1rem 0}
.tile,.step,.card,.notice{border:1px solid var(--edge);border-radius:12px;padding:1rem;background:var(--paper)}
.tile strong{font-size:1.9rem;display:block;letter-spacing:-.04em}
.step span{display:inline-block;font-size:.85rem;font-weight:700;color:var(--blue)}
.badge{font-size:.84rem;font-weight:650;display:inline-block;border:1px solid currentColor;
border-radius:99px;padding:.18rem .62rem;margin:.15rem;margin-inline-start:0;color:var(--muted);overflow-wrap:anywhere;max-width:100%}
.good{color:var(--green)}.warn{color:var(--amber)}.blue{color:var(--blue)}
.card{margin:.8rem 0}.card p{overflow-wrap:anywhere}
.notice.warn{border-inline-start:4px solid var(--amber)}.notice ul{padding-inline-start:1.5rem}.notice li{margin:.3rem 0}
[dir=rtl] h1,[dir=rtl] .eyebrow,[dir=rtl] .tile strong{letter-spacing:normal}
.tile strong{font-variant-numeric:tabular-nums}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;background:var(--bg);
border:1px solid var(--edge);border-radius:8px;padding:.85rem;margin:.65rem 0}
 .table-wrap{overflow-x:auto;max-width:100%;padding:3px;margin:.65rem 0}
table{width:100%;min-width:42rem;border-collapse:collapse;table-layout:fixed}th,td{text-align:start;vertical-align:top;
border-bottom:1px solid var(--edge);padding:.65rem;overflow-wrap:anywhere}th{font-size:.86rem;color:var(--muted)}
th:first-child{width:30%}th:nth-child(2){width:18%}th:nth-child(3){width:24%}
details summary{cursor:pointer;font-weight:650;overflow-wrap:anywhere;padding:.35rem 0}
.role-group{margin:.8rem 0;padding:.75rem 1rem;border:1px solid var(--edge);border-radius:10px;background:var(--paper)}
.role-group summary,.opinion summary{min-height:2.4rem}
.role-group .muted{margin:.35rem 0}
.opinion>summary{display:list-item;font-size:1.05rem}
.opinion>details{margin:.65rem 0;padding-inline-start:.65rem;border-inline-start:2px solid var(--edge)}
.meeting-board{border:1px solid var(--edge);border-radius:24px;padding:clamp(.65rem,2.4vw,1.8rem);
background:var(--paper);margin:1rem 0 1.4rem}
.roundtable{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(3,minmax(5.5rem,auto));
gap:clamp(.4rem,1.6vw,1.2rem);position:relative;max-width:780px;margin:1.2rem auto;isolation:isolate}
.roundtable:before{content:"";position:absolute;inset:12% 9%;border:2px solid var(--edge);
border-radius:50%;background:var(--bg);z-index:-1}
.hub{grid-column:2;grid-row:2;display:flex;flex-direction:column;justify-content:center;text-align:center;border-radius:22px;
border:2px solid var(--blue);background:var(--paper);padding:.65rem;overflow-wrap:anywhere}
.hub .eyebrow{font-size:.68rem}.hub strong{line-height:1.2}
.seat{border:1px solid var(--edge);border-inline-start:4px solid var(--muted);background:var(--paper);
border-radius:10px;padding:.65rem;min-width:0;overflow-wrap:anywhere}
.seat strong{display:block;font-size:.88rem;line-height:1.3}
.seat small{display:block;color:var(--muted);font-size:.73rem;line-height:1.35;margin-top:.24rem}
.seat-received{border-inline-start-color:var(--green)}.seat-received .seat-state{color:var(--green)}
.seat-selected{border-inline-start-color:var(--blue)}.seat-selected .seat-state{color:var(--blue)}
.seat-attention{border-inline-start-color:var(--amber)}.seat-attention .seat-state{color:var(--amber)}
.seat-muted{border-inline-start-color:var(--muted)}
.seat-1{grid-area:1/1}.seat-2{grid-area:1/2}.seat-3{grid-area:1/3}.seat-4{grid-area:2/3}
.seat-5{grid-area:3/3}.seat-6{grid-area:3/2}.seat-7{grid-area:3/1}.seat-8{grid-area:2/1}
.seat-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,9.2rem),1fr));
gap:.55rem;margin:1rem 0;list-style:none;padding:0}
.seat-grid .seat{padding:.52rem}.seat-grid .seat-state{font-size:.74rem;font-weight:700}
.seat-grid .seat strong{font-size:.82rem}.legend{display:flex;flex-wrap:wrap;gap:.45rem;list-style:none;padding:0}
.legend li{margin:0}.legend .badge{margin:0}.seat-state{font-weight:650}

.flow .step{position:relative;border-radius:12px;border-top:3px solid var(--blue);min-width:0}
.flow .step strong{font-size:1.55rem;font-variant-numeric:tabular-nums;display:block;line-height:1.25;color:var(--text)}
.flow .step p{margin:0;color:var(--muted);font-size:.83rem}
.timeline-panel{padding:clamp(.65rem,2vw,1.3rem);background:var(--paper);border:1px solid var(--edge);border-radius:16px}
.timeline{list-style:none;padding:0;margin:1rem 0 0;border-inline-start:2px solid var(--edge)}
.timeline-event{position:relative;margin:0 0 .85rem;padding:0 0 0 1.15rem;padding-inline-start:1.15rem;padding-inline-end:0;min-width:0}
.timeline-event::before{content:"";position:absolute;inset-inline-start:-6px;top:.9rem;width:10px;height:10px;
border-radius:50%;border:2px solid var(--paper);background:var(--muted)}
.timeline-event.received::before{background:var(--green)}.timeline-event.attention::before{background:var(--amber)}
.timeline-card{padding:.8rem;border:1px solid var(--edge);border-radius:10px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.45rem;background:var(--bg);align-items:start;min-width:0}
.timeline-card strong{display:block;line-height:1.3;overflow-wrap:anywhere}
.timeline-card .timeline-meta{font-size:.82rem;color:var(--muted);overflow-wrap:anywhere}
.timeline-card .timeline-index{color:var(--blue);font-size:.85rem;font-weight:700;font-variant-numeric:tabular-nums}
.timeline-card .timeline-result{max-width:100%;text-align:end}
.timeline-unrecorded{list-style:none;margin:.5rem 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:.5rem}
.timeline-unrecorded li{padding:.55rem;border:1px solid var(--edge);border-radius:8px;overflow-wrap:anywhere}
@media(max-width:480px){.timeline-card{grid-template-columns:minmax(0,1fr)}.timeline-card .timeline-result{text-align:start}}
@media(max-width:620px){main{padding:1rem}.report-nav{gap:.35rem}.report-nav a{padding:.55rem;font-size:.85rem}
th,td{font-size:.88rem;padding:.45rem}.roundtable{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:auto}
.roundtable:before{display:none}.roundtable .hub{grid-area:auto;grid-column:1/-1;padding:.75rem}
.roundtable .seat{grid-area:auto;padding:.6rem}.seat strong{font-size:.86rem}.seat small{font-size:.76rem}
.role-group{padding:.7rem}.hub strong{font-size:1rem}}
@media(prefers-color-scheme:dark){:root{--bg:#121c2a;--paper:#202d40;--text:#ebf1fa;
--muted:#c0ccdc;--edge:#46566c;--green:#8ce4c5;--blue:#a5c9ff;--amber:#ffd0a1}}
"""


def fail():
    raise ValueError("Malformed or oversized report; expected Roundtable JSON snapshot")


def string(value, limit=MAX_TEXT):
    if not isinstance(value, str) or len(value) > limit:
        fail()
    return value


# Unicode Cc (except TAB/LF), Cs, and the previously escaped bidi controls.
# Match runs of ordinary text in the regex engine, visiting only unsafe characters.
UNSAFE_DISPLAY = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]")


def esc(value):
    safe = UNSAFE_DISPLAY.sub(lambda match: "\\u%04x" % ord(match[0]), value)
    return html.escape(safe, quote=True)

def optional_string(item, key, default=""):
    return string(item.get(key, default))


def num(value):
    return str(value) if type(value) is int and 0 <= value <= 10**18 else "unknown"


def label(value):
    return esc(value.replace("_", " ").replace("-", " ").capitalize())


def badge(value, style=""):
    return '<span class="badge '+style+'" dir="auto">'+value+'</span>'


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail()
        result[key] = value
    return result


def reject_constant(_):
    fail()


def finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        fail()
    return result


def load_report(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        fail()
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as src:
        info = os.fstat(src.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            fail()
        raw = src.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            fail()
    try:
        return json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=reject_constant, parse_float=finite_float)
    except (ValueError, UnicodeError, RecursionError):
        fail()


def has_response(row):
    return row["status"]=="ok" and bool(row.get("text","").strip())


# UI-only language catalog (fa, ar, zh-CN, hi); input evidence is never translated.
TEXT = {'Critique has no prior successful response.': ('نقد بدون پاسخ موفق قبلی ثبت شده است.', 'نقد دون رد سابق ناجح.', '评议缺少先前成功答复。', 'समीक्षा से पहले सफल उत्तर नहीं है।'),
 'Supplied only; not reconciled against all records.': ('فقط ارائه‌شده؛ با همه سوابق تطبیق نیافته.', 'مقدم فقط؛ لم يطابق جميع السجلات.', '仅提供；尚未与所有记录核对。', 'केवल प्रदत्त; सभी रिकॉर्ड से मिलान नहीं हुआ।'),
 'Technical role identifiers and opinion text are preserved in their original form.': ('شناسه‌های فنی نقش و متن نظر به شکل اصلی حفظ می‌شوند.', 'تُحفظ معرفات الأدوار ونصوص الآراء بصيغتها الأصلية.', '技术角色标识和意见文本保持原样。', 'तकनीकी भूमिका पहचान और राय का पाठ मूल रूप में रहता है।'),'Active': ('فعال', 'نشط', '活跃', 'सक्रिय'),
 'Aggregate totals withheld because supplied evidence conflicts. Unknown is not zero.': ('به علت تناقض شواهد، مجموع\u200cها نمایش داده نمی\u200cشوند. نامشخص '
                                                                                         'به معنای صفر نیست.',
                                                                                         'حُجبت الإجماليات لتعارض الأدلة. المجهول ليس صفرًا.',
                                                                                         '证据矛盾，暂不显示汇总。未知不等于零。',
                                                                                         'साक्ष्य विरोधाभासी होने से योग रोका गया। अज्ञात शून्य नहीं है।'),
 'All participant seats': ('صندلی\u200cهای همه شرکت\u200cکنندگان', 'جميع مقاعد المشاركين', '全部参与者席位', 'सभी भागीदार सीटें'),
 'Attempt count differs from the supplied records.': ('تعداد تلاش\u200cها با سوابق ارائه\u200cشده متفاوت است.',
                                                      'يختلف عدد المحاولات عن السجلات المقدمة.',
                                                      '尝试次数与记录不符。',
                                                      'प्रयास संख्या प्रदत्त रिकॉर्ड से भिन्न है।'),
 'Attempted / planned calls:': ('فراخوانی\u200cهای تلاش\u200cشده / برنامه\u200cریزی\u200cشده:',
                                'المحاولات / الاستدعاءات المخططة:',
                                '已尝试 / 计划调用：',
                                'प्रयासित / नियोजित कॉल:'),
 'Attempted calls exceed the supplied plan.': ('تلاش\u200cها از برنامه ارائه\u200cشده بیشترند.',
                                               'تتجاوز المحاولات الخطة المقدمة.',
                                               '尝试调用超出计划。',
                                               'प्रयासित कॉल योजना से अधिक हैं।'),
 'Back to top': ('بازگشت به بالا', 'العودة للأعلى', '返回顶部', 'शीर्ष पर लौटें'),
 'Budget deferred': ('معوق به علت بودجه', 'مؤجل للميزانية', '预算延后', 'बजट से स्थगित'),
 'Colors are supplemental. Every seat includes explicit enablement, selection state and observed outcome.': ('رنگ\u200cها مکمل\u200cاند. هر صندلی '
                                                                                                             'فعال\u200cبودن، وضعیت انتخاب و نتیجه '
                                                                                                             'مشاهده\u200cشده را نمایش می\u200cدهد.',
                                                                                                             'الألوان مساعدة؛ كل مقعد يوضح التفعيل والاختيار '
                                                                                                             'والنتيجة الملاحظة.',
                                                                                                             '颜色仅作辅助。每个席位明确显示启用、选择和观察结果。',
                                                                                                             'रंग सहायक हैं। हर सीट सक्रियता, चयन और दर्ज '
                                                                                                             'परिणाम दिखाती है।'),
 'Complete seat map': ('نقشه کامل صندلی\u200cها', 'خريطة المقاعد الكاملة', '完整席位图', 'पूर्ण सीट सूची'),
 'Complete status conflicts with missing role responses or conclusion.': ('وضعیت تکمیل با پاسخ\u200cهای غایب یا فقدان نتیجه ناسازگار است.',
                                                                          'حالة الاكتمال تتعارض مع غياب الردود أو الخلاصة.',
                                                                          '完成状态与缺少角色答复或结论冲突。',
                                                                          'पूर्ण स्थिति अनुपलब्ध उत्तर या निष्कर्ष से टकराती है।'),
 'Complete status conflicts with unsuccessful or truncated records.': ('وضعیت تکمیل با سوابق ناموفق یا کوتاه\u200cشده ناسازگار است.',
                                                                       'حالة الاكتمال تتعارض مع سجلات فاشلة أو مقتطعة.',
                                                                       '完成状态与失败或截断记录冲突。',
                                                                       'पूर्ण स्थिति असफल या कटे रिकॉर्ड से टकराती है।'),
 'Conclusion': ('نتیجه\u200cگیری', 'الخلاصة', '结论', 'निष्कर्ष'),
 'Coverage': ('پوشش', 'التغطية', '覆盖范围', 'कवरेज'),
 'Critique': ('نقد', 'النقد', '评议', 'समीक्षा'),
 'Disabled': ('غیرفعال', 'معطّل', '已禁用', 'निष्क्रिय'),
 'Disabled or excluded role has a recorded attempt.': ('برای نقش غیرفعال یا حذف\u200cشده تلاش ثبت شده است.',
                                                       'يوجد محاولة مسجلة لدور معطّل أو مستبعد.',
                                                       '禁用或排除的角色存在尝试记录。',
                                                       'निष्क्रिय या अपवर्जित भूमिका का प्रयास दर्ज है।'),
 'Duplicate role and stage records.': ('سوابق تکراری نقش و مرحله.', 'سجلات مكررة للدور والمرحلة.', '角色与阶段记录重复。', 'भूमिका और चरण के डुप्लिकेट रिकॉर्ड।'),
 'Eligible': ('واجد شرایط', 'مؤهل', '符合条件', 'पात्र'),
 'Enabled': ('فعال', 'مفعّل', '已启用', 'सक्रिय'),
 'Enabled and selected/eligible': ('فعال و انتخاب\u200cشده یا واجد شرایط', 'مفعّل ومختار أو مؤهل', '启用且已选择或符合条件', 'सक्रिय और चयनित या पात्र'),
 'Enablement': ('فعال\u200cبودن', 'التفعيل', '启用', 'सक्रियता'),
 'Enablement totals cover only supplied roster entries.': ('آمار فعال\u200cبودن فقط مربوط به فهرست ارائه\u200cشده است.',
                                                           'إجماليات التفعيل تخص الأدوار المقدمة فقط.',
                                                           '启用统计仅涵盖提供的名单。',
                                                           'सक्रियता का योग केवल प्रदत्त सूची का है।'),
 'Enablement unknown': ('فعال\u200cبودن نامشخص', 'التفعيل غير معروف', '启用状态未知', 'सक्रियता अज्ञात'),
 'Failed': ('ناموفق', 'فاشل', '失败', 'असफल'),
 'Figures below cannot establish completion. Review the source records.': ('اعداد زیر تکمیل را ثابت نمی\u200cکنند. سوابق اصلی را بررسی کنید.',
                                                                           'الأرقام أدناه لا تثبت الاكتمال. راجع سجلات المصدر.',
                                                                           '下列数字不能证明完成。请核对源记录。',
                                                                           'नीचे के आंकड़े पूर्णता सिद्ध नहीं करते। स्रोत रिकॉर्ड देखें।'),
 'Groups reflect supplied evidence, not inferred agreement. Open a group to inspect every role and any unsuccessful attempt. Scroll this table horizontally on small screens.': ('گروه\u200cها '
                                                                                                                                                                                 'بر '
                                                                                                                                                                                 'اساس '
                                                                                                                                                                                 'شواهد '
                                                                                                                                                                                 'ارائه\u200cشده\u200cاند، '
                                                                                                                                                                                 'نه '
                                                                                                                                                                                 'توافق '
                                                                                                                                                                                 'استنباطی. '
                                                                                                                                                                                 'برای '
                                                                                                                                                                                 'بررسی '
                                                                                                                                                                                 'نقش\u200cها '
                                                                                                                                                                                 'و '
                                                                                                                                                                                 'تلاش\u200cهای '
                                                                                                                                                                                 'ناموفق '
                                                                                                                                                                                 'گروه '
                                                                                                                                                                                 'را '
                                                                                                                                                                                 'باز '
                                                                                                                                                                                 'کنید. '
                                                                                                                                                                                 'در '
                                                                                                                                                                                 'صفحه '
                                                                                                                                                                                 'کوچک '
                                                                                                                                                                                 'جدول '
                                                                                                                                                                                 'را '
                                                                                                                                                                                 'افقی '
                                                                                                                                                                                 'بکشید.',
                                                                                                                                                                                 'المجموعات '
                                                                                                                                                                                 'تعكس '
                                                                                                                                                                                 'الأدلة '
                                                                                                                                                                                 'لا '
                                                                                                                                                                                 'التوافق '
                                                                                                                                                                                 'المستنتج. '
                                                                                                                                                                                 'افتح '
                                                                                                                                                                                 'مجموعة '
                                                                                                                                                                                 'لفحص '
                                                                                                                                                                                 'الأدوار '
                                                                                                                                                                                 'والمحاولات '
                                                                                                                                                                                 'الفاشلة. '
                                                                                                                                                                                 'مرر '
                                                                                                                                                                                 'الجدول '
                                                                                                                                                                                 'أفقيًا '
                                                                                                                                                                                 'على '
                                                                                                                                                                                 'الشاشات '
                                                                                                                                                                                 'الصغيرة.',
                                                                                                                                                                                 '分组反映提供的证据，而非推断的共识。展开分组查看角色及失败尝试。小屏幕可横向滚动表格。',
                                                                                                                                                                                 'समूह '
                                                                                                                                                                                 'प्रदत्त '
                                                                                                                                                                                 'साक्ष्य '
                                                                                                                                                                                 'दिखाते '
                                                                                                                                                                                 'हैं, '
                                                                                                                                                                                 'अनुमानित '
                                                                                                                                                                                 'सहमति '
                                                                                                                                                                                 'नहीं। '
                                                                                                                                                                                 'भूमिका '
                                                                                                                                                                                 'और '
                                                                                                                                                                                 'असफल '
                                                                                                                                                                                 'प्रयास '
                                                                                                                                                                                 'देखने '
                                                                                                                                                                                 'के '
                                                                                                                                                                                 'लिए '
                                                                                                                                                                                 'समूह '
                                                                                                                                                                                 'खोलें। '
                                                                                                                                                                                 'छोटे '
                                                                                                                                                                                 'स्क्रीन '
                                                                                                                                                                                 'पर '
                                                                                                                                                                                 'तालिका '
                                                                                                                                                                                 'क्षैतिज '
                                                                                                                                                                                 'स्क्रॉल '
                                                                                                                                                                                 'करें।'),
 'HOLD · Contradictory supplied evidence': ('HOLD · شواهد متناقض', 'HOLD · أدلة متناقضة', 'HOLD · 提供的证据矛盾', 'HOLD · विरोधाभासी साक्ष्य'),
 'Independent': ('مستقل', 'مستقل', '独立意见', 'स्वतंत्र'),
 'Input': ('ورودی', 'إدخال', '输入', 'इनपुट'),
 'Input tokens': ('توکن ورودی', 'رموز الإدخال', '输入令牌', 'इनपुट टोकन'),
 'Invalid supplied token aggregate.': ('مجموع توکن ارائه\u200cشده نامعتبر است.', 'إجمالي الرموز المقدم غير صالح.', '提供的令牌汇总无效。', 'प्रदत्त टोकन योग अमान्य है।'),
 'Invalid supplied token counter.': ('شمارنده توکن نامعتبر است.', 'عداد الرموز المقدم غير صالح.', '提供的令牌计数无效。', 'प्रदत्त टोकन काउंटर अमान्य है।'),
 'Known subtotal:': ('مجموع جزئی مشخص:', 'المجموع الجزئي المعروف:', '已知小计：', 'ज्ञात उप-योग:'),
 'Meeting flow': ('روند جلسه', 'مسار الاجتماع', '会议流程', 'बैठक प्रवाह'),
 'Mode': ('حالت', 'الوضع', '模式', 'मोड'),
 'Moderator': ('مدیر جلسه', 'المشرف', '主持人', 'संचालक'),
 'Moderator conclusion': ('نتیجه مدیر جلسه', 'خلاصة المشرف', '主持人结论', 'संचालक निष्कर्ष'),
 'Moderator hub': ('مرکز مدیر جلسه', 'مركز المشرف', '主持人中心', 'संचालक केंद्र'),
 'Moderator hub and representative seats. Showing {shown} of {total} participant roles around the hub; the complete seat map follows.': ('مدیر جلسه و '
                                                                                                                                         'صندلی\u200cهای '
                                                                                                                                         'نمونه؛ نمایش {shown} '
                                                                                                                                         'از {total} نقش '
                                                                                                                                         'شرکت\u200cکننده. '
                                                                                                                                         'نقشه کامل در ادامه '
                                                                                                                                         'است.',
                                                                                                                                         'المشرف والمقاعد '
                                                                                                                                         'التمثيلية؛ عرض '
                                                                                                                                         '{shown} من {total} '
                                                                                                                                         'أدوار مشاركة. تليها '
                                                                                                                                         'الخريطة الكاملة.',
                                                                                                                                         '主持人及代表席位。显示 {total} '
                                                                                                                                         '个参与角色中的 {shown} '
                                                                                                                                         '个；下方为完整席位图。',
                                                                                                                                         'संचालक और प्रतिनिधि '
                                                                                                                                         'सीटें। {total} '
                                                                                                                                         'भागीदार भूमिकाओं में '
                                                                                                                                         'से {shown} दिखाई '
                                                                                                                                         'गईं; पूरी सीट सूची '
                                                                                                                                         'नीचे है।'),
 'Moderator response recorded': ('پاسخ مدیر جلسه ثبت شده', 'رد المشرف مسجل', '已记录主持人答复', 'संचालक का उत्तर दर्ज'),
 'No answer text provided': ('متن پاسخ ارائه نشده', 'لم يقدم نص الإجابة', '未提供答复文本', 'उत्तर का पाठ उपलब्ध नहीं'),
 'No moderator recorded': ('مدیر جلسه ثبت نشده', 'لا يوجد مشرف مسجل', '无主持人记录', 'संचालक दर्ज नहीं'),
 'No moderator response record': ('پاسخ مدیر جلسه ثبت نشده', 'لا يوجد رد مشرف مسجل', '无主持人答复记录', 'संचालक का उत्तर दर्ज नहीं'),
 'No participant role supplied.': ('نقش شرکت\u200cکننده ارائه نشده است.', 'لم يُقدم دور مشارك.', '未提供参与角色。', 'कोई भागीदार भूमिका उपलब्ध नहीं।'),
 'No recorded attempts': ('فاقد تلاش ثبت\u200cشده', 'لا محاولات مسجلة', '无尝试记录', 'प्रयास दर्ज नहीं'),
 'No recorded opinions.': ('نظر ثبت\u200cشده\u200cای وجود ندارد.', 'لا آراء مسجلة.', '无意见记录。', 'कोई राय दर्ज नहीं।'),
 'No response record': ('فاقد سابقه پاسخ', 'لا يوجد سجل رد', '无答复记录', 'उत्तर का रिकॉर्ड नहीं'),
 'No role evidence was supplied.': ('شواهد نقشی ارائه نشده است.', 'لم تُقدم أدلة للأدوار.', '未提供角色证据。', 'भूमिका साक्ष्य उपलब्ध नहीं।'),
 'No separate verdict supplied. Refer to recorded moderator responses; no consensus is inferred.': ('حکم جداگانه ارائه نشده است. پاسخ\u200cهای مدیر جلسه را '
                                                                                                    'ببینید؛ اجماع استنباط نمی\u200cشود.',
                                                                                                    'لا توجد خلاصة منفصلة. راجع ردود المشرف؛ لا يُستنتج توافق.',
                                                                                                    '未提供单独结论。请查阅主持人答复；不推断共识。',
                                                                                                    'अलग निष्कर्ष उपलब्ध नहीं। संचालक के दर्ज उत्तर देखें; '
                                                                                                    'सहमति नहीं मानी जाती।'),
 'Not applicable': ('نامرتبط', 'غير منطبق', '不适用', 'लागू नहीं'),
 'Not attempted': ('تلاش\u200cنشده', 'لم يُحاول', '未尝试', 'अप्रयासित'),
 'Not supplied in roster': ('در فهرست ارائه نشده', 'غير مدرج في القائمة', '未列入名单', 'सूची में नहीं'),
 'Observed': ('مشاهده\u200cشده', 'ملاحظ', '已观察', 'देखा गया'),
 'Observed outcome': ('نتیجه مشاهده\u200cشده', 'النتيجة الملاحظة', '观察结果', 'दर्ज परिणाम'),
 'Offline visualization': ('نمایش آفلاین', 'عرض دون اتصال', '离线可视化', 'ऑफ़लाइन दृश्य'),
 'Open a role to read its supplied attempts. Failed attempts and missing answers remain distinct.': ('برای خواندن تلاش\u200cهای ثبت\u200cشده نقش را باز کنید. '
                                                                                                     'تلاش ناموفق از پاسخ غایب متمایز است.',
                                                                                                     'افتح الدور لقراءة المحاولات المقدمة. المحاولات الفاشلة '
                                                                                                     'والأجوبة الغائبة تبقى مميزة.',
                                                                                                     '展开角色阅读提供的尝试。失败尝试与缺失答复保持区分。',
                                                                                                     'दर्ज प्रयास पढ़ने के लिए भूमिका खोलें। असफल प्रयास और '
                                                                                                     'अनुपलब्ध उत्तर अलग रहते हैं।'),
 'Opinions': ('نظرها', 'الآراء', '意见', 'राय'),
 'Other or not selected': ('سایر یا انتخاب\u200cنشده', 'أخرى أو غير مختارة', '其他或未选择', 'अन्य या अचयनित'),
 'Output tokens': ('توکن خروجی', 'رموز الإخراج', '输出令牌', 'आउटपुट टोकन'),
 'Overall token usage was not supplied. Unknown is not zero; individual counts below are shown only where supplied.': ('مصرف کل توکن ارائه نشده است. نامشخص '
                                                                                                                       'صفر نیست؛ شمارنده\u200cهای جداگانه فقط '
                                                                                                                       'در صورت ارائه نمایش داده می\u200cشوند.',
                                                                                                                       'لم يُقدم إجمالي الرموز. المجهول ليس '
                                                                                                                       'صفرًا؛ العدادات الفردية تظهر عند '
                                                                                                                       'تقديمها فقط.',
                                                                                                                       '未提供总体令牌用量。未知不等于零；仅显示已提供的单项计数。',
                                                                                                                       'कुल टोकन उपयोग उपलब्ध नहीं। अज्ञात '
                                                                                                                       'शून्य नहीं; केवल प्रदत्त व्यक्तिगत '
                                                                                                                       'काउंटर दिखाई देते हैं।'),
 'Planned': ('برنامه\u200cریزی\u200cشده', 'مخطط', '已计划', 'नियोजित'),
 'Private report · generated solely from the supplied JSON data · no external assets, scripts or services.': ('گزارش خصوصی · فقط از داده JSON ارائه\u200cشده '
                                                                                                              'ساخته شده · بدون فایل، اسکریپت یا سرویس بیرونی.',
                                                                                                              'تقرير خاص · أُنشئ من بيانات JSON المقدمة فقط · '
                                                                                                              'بلا موارد أو نصوص أو خدمات خارجية.',
                                                                                                              '私有报告 · 仅由提供的 JSON 数据生成 · 无外部资源、脚本或服务。',
                                                                                                              'निजी रिपोर्ट · केवल प्रदत्त JSON से निर्मित · '
                                                                                                              'कोई बाहरी संसाधन, स्क्रिप्ट या सेवा नहीं।'),
 'Received': ('دریافت\u200cشده', 'مستلم', '已收到', 'प्राप्त'),
 'Recorded attempts': ('تلاش\u200cهای ثبت\u200cشده', 'المحاولات المسجلة', '尝试记录', 'दर्ज प्रयास'),
 'Recorded responses': ('پاسخ\u200cهای ثبت\u200cشده', 'الردود المسجلة', '记录的答复', 'दर्ज उत्तर'),
 'Report navigation': ('پیمایش گزارش', 'التنقل في التقرير', '报告导航', 'रिपोर्ट नेविगेशन'),
 'Response recorded': ('پاسخ ثبت\u200cشده', 'رد مسجل', '已记录答复', 'उत्तर दर्ज'),
 'Response recorded; unsuccessful stage': ('پاسخ ثبت\u200cشده؛ مرحله ناموفق', 'رد مسجل؛ مرحلة فاشلة', '已记录答复；存在失败阶段', 'उत्तर दर्ज; असफल चरण'),
 'Response size limit reached; text truncated.': ('به حد اندازه پاسخ رسید؛ متن کوتاه شده است.',
                                                  'بلغ حجم الرد الحد؛ النص مقتطع.',
                                                  '达到答复大小上限；文本已截断。',
                                                  'उत्तर आकार सीमा पूरी हुई; पाठ काटा गया।'),
 'Role': ('نقش', 'الدور', '角色', 'भूमिका'),
 'Role evidence': ('شواهد نقش\u200cها', 'أدلة الأدوار', '角色证据', 'भूमिका साक्ष्य'),
 'Role roster and evidence': ('فهرست نقش\u200cها و شواهد', 'قائمة الأدوار والأدلة', '角色名单与证据', 'भूमिका सूची और साक्ष्य'),
 'Roles may have more than one attempt. A failed stage or missing record is not a vote.': ('هر نقش ممکن است چند تلاش داشته باشد. مرحله ناموفق یا سابقه غایب '
                                                                                           'رأی نیست.',
                                                                                           'قد يكون للدور عدة محاولات. المرحلة الفاشلة أو السجل الغائب ليس '
                                                                                           'تصويتًا.',
                                                                                           '每个角色可能有多次尝试。失败阶段或缺失记录不是投票。',
                                                                                           'एक भूमिका के अनेक प्रयास हो सकते हैं। असफल चरण या अनुपलब्ध रिकॉर्ड '
                                                                                           'मत नहीं है।'),
 'Roles shown': ('نقش\u200cهای نمایش\u200cداده\u200cشده', 'الأدوار المعروضة', '显示的角色', 'दिखाई गई भूमिकाएँ'),
 'Roles with a recorded response': ('نقش\u200cهای دارای پاسخ ثبت\u200cشده', 'أدوار لها رد مسجل', '有答复记录的角色', 'दर्ज उत्तर वाली भूमिकाएँ'),
 'Roles without a recorded response': ('نقش\u200cهای بدون پاسخ ثبت\u200cشده', 'أدوار بلا رد مسجل', '无答复记录的角色', 'दर्ज उत्तर रहित भूमिकाएँ'),
 'Room': ('اتاق', 'الغرفة', '会议室', 'कक्ष'),
 'Roster entries provided': ('نقش\u200cهای ارائه\u200cشده', 'الأدوار المقدمة', '提供的角色条目', 'प्रदत्त भूमिका प्रविष्टियाँ'),
 'Roster unavailable. Only observed/configured records are shown; enablement and unattempted roles cannot be inferred.': ('فهرست نقش\u200cها موجود نیست؛ فقط '
                                                                                                                          'سوابق ارائه\u200cشده نمایش داده '
                                                                                                                          'می\u200cشود. فعال\u200cبودن و '
                                                                                                                          'نقش\u200cهای بدون تلاش مشخص نیست.',
                                                                                                                          'قائمة الأدوار غير متاحة؛ تُعرض '
                                                                                                                          'السجلات المقدمة فقط، ولا يمكن '
                                                                                                                          'استنتاج التفعيل أو الأدوار غير '
                                                                                                                          'المجربة.',
                                                                                                                          '未提供角色名单。只显示已提供记录，不能推断启用状态或未尝试角色。',
                                                                                                                          'भूमिका सूची उपलब्ध नहीं; केवल '
                                                                                                                          'प्रदत्त रिकॉर्ड दिखेंगे। सक्रियता '
                                                                                                                          'या अप्रयासित भूमिकाएँ नहीं मानी '
                                                                                                                          'जातीं।'),
 'Roundtable overview': ('نمای کلی میزگرد', 'نظرة عامة على الطاولة', '圆桌概览', 'गोलमेज अवलोकन'),
 'Roundtable room': ('اتاق میزگرد', 'غرفة الطاولة المستديرة', '圆桌会议室', 'गोलमेज कक्ष'),
 'STEP': ('مرحله', 'الخطوة', '步骤', 'चरण'),
 'Seat status legend': ('راهنمای وضعیت صندلی\u200cها', 'دليل حالات المقاعد', '席位状态图例', 'सीट स्थिति संकेत'),
 'Selected': ('انتخاب\u200cشده', 'مختار', '已选择', 'चयनित'),
 'Selection': ('انتخاب', 'الاختيار', '选择', 'चयन'),
 'Selection state': ('وضعیت انتخاب', 'حالة الاختيار', '选择状态', 'चयन स्थिति'),
 'Separate opinions and rounds': ('نظرها و دورهای جداگانه', 'الآراء والجولات المنفصلة', '独立意见与轮次', 'अलग राय और चरण'),
 'Session review': ('بازبینی جلسه', 'مراجعة الجلسة', '会话审查', 'सत्र समीक्षा'),
 'Skip to report': ('رفتن به گزارش', 'الانتقال إلى التقرير', '跳至报告', 'रिपोर्ट पर जाएँ'),
 'Snapshot from supplied evidence, not live monitoring. The renderer makes no model calls. Advisory text is not verified truth, votes or approval.': ('این نما '
                                                                                                                                                      'از '
                                                                                                                                                      'شواهد '
                                                                                                                                                      'ارائه\u200cشده '
                                                                                                                                                      'است، نه '
                                                                                                                                                      'پایش '
                                                                                                                                                      'زنده. '
                                                                                                                                                      'هیچ '
                                                                                                                                                      'فراخوانی '
                                                                                                                                                      'مدل '
                                                                                                                                                      'انجام '
                                                                                                                                                      'نمی\u200cشود. '
                                                                                                                                                      'متن '
                                                                                                                                                      'مشورتی '
                                                                                                                                                      'حقیقت '
                                                                                                                                                      'تأییدشده، '
                                                                                                                                                      'رأی یا '
                                                                                                                                                      'مجوز '
                                                                                                                                                      'نیست.',
                                                                                                                                                      'لقطة من '
                                                                                                                                                      'الأدلة '
                                                                                                                                                      'المقدمة '
                                                                                                                                                      'وليست '
                                                                                                                                                      'رصدًا '
                                                                                                                                                      'مباشرًا. '
                                                                                                                                                      'لا يتم '
                                                                                                                                                      'استدعاء '
                                                                                                                                                      'أي '
                                                                                                                                                      'نموذج. '
                                                                                                                                                      'النص '
                                                                                                                                                      'الاستشاري '
                                                                                                                                                      'ليس '
                                                                                                                                                      'حقيقة '
                                                                                                                                                      'مؤكدة '
                                                                                                                                                      'أو '
                                                                                                                                                      'تصويتًا '
                                                                                                                                                      'أو '
                                                                                                                                                      'موافقة.',
                                                                                                                                                      '此快照基于提供的证据，并非实时监控。不调用模型。建议文本不代表已验证事实、投票或批准。',
                                                                                                                                                      'प्रदत्त '
                                                                                                                                                      'साक्ष्य '
                                                                                                                                                      'का '
                                                                                                                                                      'स्नैपशॉट '
                                                                                                                                                      'है, '
                                                                                                                                                      'लाइव '
                                                                                                                                                      'निगरानी '
                                                                                                                                                      'नहीं। '
                                                                                                                                                      'कोई '
                                                                                                                                                      'मॉडल '
                                                                                                                                                      'कॉल '
                                                                                                                                                      'नहीं '
                                                                                                                                                      'होती। '
                                                                                                                                                      'सलाह '
                                                                                                                                                      'सत्यापन, '
                                                                                                                                                      'मत या '
                                                                                                                                                      'अनुमोदन '
                                                                                                                                                      'नहीं '
                                                                                                                                                      'है।'),
 'Supplied advisory conclusion. This is not verified approval or a counted vote.': ('نتیجه مشورتی ارائه\u200cشده، نه مجوز تأییدشده و نه رأی شمارش\u200cشده.',
                                                                                    'خلاصة استشارية مقدمة، وليست موافقة مؤكدة أو تصويتًا محسوبًا.',
                                                                                    '提供的咨询结论，并非经验证的批准或计票结果。',
                                                                                    'प्रदत्त सलाहकारी निष्कर्ष, सत्यापित अनुमोदन या गिना गया मत नहीं।'),
 'Supplied status': ('وضعیت ارائه\u200cشده', 'الحالة المقدمة', '提供的状态', 'प्रदत्त स्थिति'),
 'Supplied token aggregate conflicts with the recorded evidence.': ('مجموع توکن با شواهد ثبت\u200cشده ناسازگار است.',
                                                                    'إجمالي الرموز يتعارض مع الأدلة المسجلة.',
                                                                    '令牌汇总与记录证据冲突。',
                                                                    'टोकन योग दर्ज साक्ष्य से टकराता है।'),
 'Supplied token counters contradict each other.': ('شمارنده\u200cهای توکن با هم متناقض\u200cاند.',
                                                    'عدادات الرموز المقدمة متناقضة.',
                                                    '提供的令牌计数相互矛盾。',
                                                    'प्रदत्त टोकन काउंटर विरोधाभासी हैं।'),
 'Token usage': ('مصرف توکن', 'استخدام الرموز', '令牌用量', 'टोकन उपयोग'),
 'Total tokens': ('کل توکن', 'إجمالي الرموز', '令牌总数', 'कुल टोकन'),
 'UNKNOWN · Source records are not independently verified. No completion or approval is inferred.': ('UNKNOWN · سوابق مستقلاً تأیید نشده\u200cاند. تکمیل یا '
                                                                                                     'مجوز استنباط نمی\u200cشود.',
                                                                                                     'UNKNOWN · لم تُتحقق السجلات استقلالًا. لا يُستنتج اكتمال '
                                                                                                     'أو موافقة.',
                                                                                                     'UNKNOWN · 源记录未经独立验证。不推断完成或批准。',
                                                                                                     'UNKNOWN · स्रोत रिकॉर्ड स्वतंत्र रूप से सत्यापित नहीं '
                                                                                                     'हैं। पूर्णता या अनुमोदन नहीं माना जाता।'),
 'Unavailable': ('ناموجود', 'غير متاح', '不可用', 'अनुपलब्ध'),
 'Unknown totals are not assumed to be zero. Provider counts may be partial, use different tokenizers, and are not cost estimates.': ('مجموع نامشخص صفر محسوب '
                                                                                                                                      'نمی\u200cشود. شمارنده '
                                                                                                                                      'ارائه\u200cدهندگان ممکن '
                                                                                                                                      'است ناقص باشند، '
                                                                                                                                      'توکن\u200cساز متفاوتی '
                                                                                                                                      'داشته باشند و برآورد '
                                                                                                                                      'هزینه نیستند.',
                                                                                                                                      'لا تُعتبر الإجماليات '
                                                                                                                                      'المجهولة صفرًا. قد تكون '
                                                                                                                                      'عدادات المزود جزئية، '
                                                                                                                                      'وتستخدم تقسيمًا '
                                                                                                                                      'مختلفًا، وليست تقديرًا '
                                                                                                                                      'للتكلفة.',
                                                                                                                                      '未知总数不视为零。供应商计数可能不完整、分词器不同，且不是费用估算。',
                                                                                                                                      'अज्ञात योग को शून्य '
                                                                                                                                      'नहीं माना जाता। प्रदाता '
                                                                                                                                      'काउंटर आंशिक या अलग '
                                                                                                                                      'टोकनाइज़र वाले हो सकते '
                                                                                                                                      'हैं; ये लागत अनुमान '
                                                                                                                                      'नहीं हैं।'),
 'Unsuccessful attempt': ('تلاش ناموفق', 'محاولة فاشلة', '失败尝试', 'असफल प्रयास'),
 'Unsuccessful attempts': ('تلاش\u200cهای ناموفق', 'المحاولات الفاشلة', '失败尝试', 'असफल प्रयास'),
 'Unsuccessful, unavailable or deferred': ('ناموفق، ناموجود یا معوق', 'فاشل أو غير متاح أو مؤجل', '失败、不可用或延后', 'असफल, अनुपलब्ध या स्थगित'),
 'attempts': ('تلاش', 'محاولات', '次尝试', 'प्रयास'),
 'output': ('خروجی', 'إخراج', '输出', 'आउटपुट'),
 'received': ('دریافت\u200cشده', 'مستلم', '已收到', 'प्राप्त'),
 'recorded call': ('فراخوانی ثبت\u200cشده', 'استدعاء مسجل', '次记录调用', 'दर्ज कॉल'),
 'recorded calls': ('فراخوانی ثبت\u200cشده', 'استدعاءات مسجلة', '次记录调用', 'दर्ज कॉल'),
 'table': ('جدول', 'جدول', '表格', 'तालिका'),
 'total': ('کل', 'إجمالي', '总数', 'कुल'),
 'unknown': ('نامشخص', 'غير معروف', '未知', 'अज्ञात'),
 'unsuccessful': ('ناموفق', 'فاشل', '失败', 'असफल')}

TEXT.update({'Recorded sequence': ('ترتیب ثبت\u200cشده', 'التسلسل المسجل', '记录顺序', 'दर्ज क्रम'),
 'Supplied record order; not a live feed or measured duration.': ('ترتیب سوابق ارائه\u200cشده؛ نه '
                                                                  'جریان زنده و نه مدت\u200cزمان '
                                                                  'اندازه\u200cگیری\u200cشده.',
                                                                  'ترتيب السجلات المعطاة؛ ليس بثًا '
                                                                  'مباشرًا ولا مدة مقاسة.',
                                                                  '按所提供的记录排序；不是实时流或实测时长。',
                                                                  'प्रदत्त रिकॉर्ड का क्रम; लाइव फ़ीड '
                                                                  'या मापी अवधि नहीं।'),
 'Record gap against supplied plan:': ('کسری سوابق نسبت به برنامه ارائه\u200cشده:',
                                       'فجوة السجلات مقابل الخطة المقدمة:',
                                       '与所提供计划的记录差额：',
                                       'प्रदत्त योजना के मुकाबले रिकॉर्ड का अंतर:'),
 'Responses / records': ('پاسخ\u200cها / سوابق', 'الردود / السجلات', '回复 / 记录', 'उत्तर / रिकॉर्ड'),
 'Reported total tokens:': ('کل توکن\u200cهای گزارش\u200cشده:',
                            'إجمالي الرموز المبلغ عنه:',
                            '报告的总令牌：',
                            'रिपोर्ट किए गए कुल टोकन:'),
 'Other recorded stages': ('سایر مراحل ثبت\u200cشده', 'مراحل أخرى مسجلة', '其他已记录阶段', 'अन्य दर्ज चरण'),
 'Roster state only; no event or attempt is inferred.': ('فقط وضعیت فهرست؛ هیچ رویداد یا تلاشی استنباط '
                                                         'نمی\u200cشود.',
                                                         'حالة القائمة فقط؛ لا استنتاج لحدث أو محاولة.',
                                                         '仅名单状态；不推断事件或尝试。',
                                                         'केवल सूची की स्थिति; किसी घटना या प्रयास का '
                                                         'अनुमान नहीं।'),
 'Records with a supplied total token count:': ('سوابق دارای شمار کل توکن ارائه\u200cشده:',
                                                'السجلات ذات إجمالي رموز مقدم:',
                                                '提供总令牌数的记录：',
                                                'प्रदत्त कुल टोकन संख्या वाले रिकॉर्ड:'),
 'Reported outcome': ('نتیجه ارائه\u200cشده', 'النتيجة المقدمة', '报告的结果', 'प्रदत्त परिणाम')})

TEXT.update({'Supplied budget evidence': ('شواهد بودجه ارائه\u200cشده',
                              'أدلة الميزانية المقدمة',
                              '提供的预算证据',
                              'प्रदत्त बजट साक्ष्य'),
 'Reported ceiling state:': ('وضعیت سقف گزارش\u200cشده:',
                             'حالة الحد المبلغ عنه:',
                             '报告的上限状态：',
                             'रिपोर्ट की गई सीमा की स्थिति:'),
 'Below': ('کمتر از سقف', 'دون الحد', '低于上限', 'सीमा से नीचे'),
 'Reached': ('به سقف رسیده', 'بلغ الحد', '达到上限', 'सीमा तक पहुँचा'),
 'Unknown': ('نامشخص', 'غير معروف', '未知', 'अज्ञात'),
 'Stop reason:': ('علت توقف:', 'سبب التوقف:', '停止原因：', 'रुकने का कारण:'),
 'None supplied': ('ارائه نشده', 'غير مقدم', '未提供', 'प्रदत्त नहीं'),
 'Collection stopped because reported token usage was unknown': ('جمع\u200cآوری پاسخ به علت '
                                                                 'نامشخص\u200cبودن مصرف توکن '
                                                                 'گزارش\u200cشده متوقف شد',
                                                                 'توقف جمع الردود لأن استخدام الرموز '
                                                                 'المبلغ عنه غير معروف',
                                                                 '因报告的令牌用量未知，停止收集',
                                                                 'रिपोर्ट किए गए टोकन उपयोग के अज्ञात '
                                                                 'होने से संग्रह रुका'),
 'Collection stopped after reported token ceiling was reached': ('جمع\u200cآوری پاسخ پس از رسیدن به '
                                                                 'سقف توکن گزارش\u200cشده متوقف شد',
                                                                 'توقف جمع الردود بعد بلوغ حد الرموز '
                                                                 'المبلغ عنه',
                                                                 '达到报告的令牌上限后停止收集',
                                                                 'रिपोर्ट की गई टोकन सीमा तक पहुँचने '
                                                                 'के बाद संग्रह रुका'),
 'Unrecognized supplied stop reason': ('علت توقف ارائه\u200cشده ناشناخته است',
                                       'سبب التوقف المقدم غير معروف',
                                       '无法识别所提供的停止原因',
                                       'प्रदत्त रुकने का कारण अज्ञात है'),
 'Supplied, not independently verified; not a hard spending cap.': ('ارائه\u200cشده، بدون تأیید مستقل؛ '
                                                                    'سقف قطعی هزینه نیست.',
                                                                    'مقدم دون تحقق مستقل؛ ليس سقف '
                                                                    'إنفاق قطعيًا.',
                                                                    '所提供的数据未经独立验证；并非硬性支出上限。',
                                                                    'प्रदत्त, स्वतंत्र रूप से सत्यापित '
                                                                    'नहीं; यह कठोर खर्च सीमा नहीं है।')})

TEXT.update({
    'Decision readiness': ('آمادگی تصمیم', 'جاهزية القرار', '决策就绪度', 'निर्णय की तैयारी'),
    'Evidence gaps': ('خلأهای شواهد', 'فجوات الأدلة', '证据缺口', 'साक्ष्य की कमियाँ'),
    'Open objections': ('مخالفت‌های حل‌نشده', 'الاعتراضات المفتوحة', '未解决的异议', 'अनसुलझी आपत्तियाँ'),
    'Unknowns': ('نکات نامشخص', 'المجهولات', '未知事项', 'अज्ञात बातें'),
    'Await evidence review': ('نیازمند بررسی شواهد', 'بانتظار مراجعة الأدلة', '等待证据审查', 'साक्ष्य समीक्षा की प्रतीक्षा'),
    'Hold this decision': ('تصمیم فعلاً متوقف است', 'تعليق القرار', '暂缓此决定', 'इस निर्णय को रोकें'),
    'Decision readiness is unknown': ('آمادگی تصمیم نامشخص است', 'جاهزية القرار غير معروفة', '决策就绪度未知', 'निर्णय की तैयारी अज्ञात है'),
    'No valid readiness assessment supplied; evidence gaps, objections and unknowns cannot be inferred.': (
        'ارزیابی معتبر آمادگی ارائه نشده؛ خلأها، مخالفت‌ها و نکات نامشخص را نمی‌توان استنباط کرد.',
        'لم يُقدّم تقييم صالح للجاهزية؛ لا يمكن استنتاج الفجوات أو الاعتراضات أو المجهولات.',
        '未提供有效的就绪度评估，无法推断证据缺口、异议和未知事项。',
        'मान्य तैयारी आकलन नहीं दिया गया; कमियों, आपत्तियों और अज्ञात बातों का अनुमान नहीं लगाया जा सकता।'),
    'Supplied, not independently verified. Response delivery is separate from decision quality; not authorization or consensus.': (
        'ارائه‌شده، بدون بررسی مستقل. دریافت پاسخ با کیفیت تصمیم متفاوت است؛ این نه مجوز اجراست و نه اجماع.',
        'مقدّم دون تحقق مستقل. وصول الردود منفصل عن جودة القرار؛ ليس تفويضًا أو إجماعًا.',
        '由报告提供，未经独立验证。回复送达与决策质量不同；不代表授权或共识。',
        'प्रदत्त, स्वतंत्र रूप से सत्यापित नहीं। उत्तर मिलना निर्णय की गुणवत्ता से अलग है; यह अनुमति या सहमति नहीं है।'),
    'Showing at most the first 20 supplied entries per group. Review the source report for the rest.': (
        'حداکثر ۲۰ مورد نخست هر گروه نمایش داده می‌شود. برای بقیه، گزارش اصلی را بخوانید.',
        'يُعرض أول 20 عنصرًا على الأكثر لكل مجموعة. راجع التقرير الأصلي للباقي.',
        '每组最多显示前 20 项，请查看源报告获取其余内容。',
        'प्रति समूह पहले 20 प्रदत्त मद तक दिखते हैं। शेष के लिए मूल रिपोर्ट देखें।'),
    'None supplied; absence is not evidence of closure.': (
        'موردی ارائه نشده؛ نبودِ ثبت به معنی رفع مشکل نیست.', 'لا عناصر مقدمة؛ الغياب لا يثبت الحل.',
        '未提供条目；缺失不证明问题已解决。', 'कोई मद नहीं दी गई; अनुपस्थिति समाधान का प्रमाण नहीं है।'),
})


def decision_readiness(report):
    """Return only a bounded, well-shaped optional assessment, never certify it."""
    value = report.get("decision_readiness")
    if not isinstance(value, dict) or set(value) != {"status", "gaps", "open_objections", "unknowns"}:
        return None
    if value["status"] not in ("HOLD", "UNKNOWN", "REVIEW_REQUIRED"):
        return None
    def valid_text(item, limit):
        return isinstance(item, str) and 0 < len(item) <= limit and bool(item.strip())
    for key in ("gaps", "open_objections", "unknowns"):
        entries = value[key]
        if not isinstance(entries, list) or len(entries) > MAX_ROWS:
            return None
        content = "reason" if key == "gaps" else "text"
        for entry in entries:
            if not isinstance(entry, dict): return None
            keys = set(entry)
            if keys != {"role", "stage", content} and not (key == "gaps" and keys == {content}):
                return None
            if not valid_text(entry[content], 10000): return None
            if "role" in entry and (not valid_text(entry["role"], 300) or not valid_text(entry["stage"], 100)):
                return None
    return value


def translate(key,lang):
    if lang=="en" or key not in TEXT: return key
    return TEXT[key][("fa","ar","zh-CN","hi").index(lang)]

def integrity(report, roles, records):
    """Conservative snapshot sanity check. Never certify provenance or approval."""
    issues = []
    def flag(message):
        if message not in issues:
            issues.append(message)
    def numeric(v):
        return type(v) is int and 0 <= v <= 10**18
    attempted, planned = report.get("attempted_calls"), report.get("planned_calls")
    if numeric(attempted) and attempted != len(records):
        flag("Attempt count differs from the supplied records.")
    if numeric(planned) and (planned < len(records) or numeric(attempted) and attempted > planned):
        flag("Attempted calls exceed the supplied plan.")
    seen = set()
    successful = set()
    independent = set()
    metrics = ("input_tokens", "output_tokens", "total_tokens")
    observed = {k: [] for k in metrics}
    complete = report.get("status") == "complete"
    for row in records:
        role, stage = row["role"], row["stage"]
        active,state,_ = roles[role]
        if active is False or state in ("disabled", "not_applicable", "budget_deferred", "not_attempted"):
            flag("Disabled or excluded role has a recorded attempt.")
        if (role, stage) in seen:
            flag("Duplicate role and stage records.")
        seen.add((role, stage))
        if has_response(row) and stage in ("independent","moderator"):
            successful.add(role)
            if stage=="independent": independent.add(role)
        if complete and (not has_response(row) or row.get("truncated") is True):
            flag("Complete status conflicts with unsuccessful or truncated records.")
        u = row.get("usage")
        if isinstance(u, dict):
            vals = [u.get(k) for k in metrics]
            if any(v is not None and not numeric(v) for v in vals):
                flag("Invalid supplied token counter.")
            elif vals[2] is not None and (any(v is not None and v > vals[2] for v in vals[:2]) or
                    None not in vals and vals[0] + vals[1] != vals[2]):
                flag("Supplied token counters contradict each other.")
            for key,val in zip(metrics,vals):
                if numeric(val): observed[key].append(val)
    if complete and records and (any(v[0] is True and v[1] not in ("not_applicable", "disabled") and name not in successful for name,v in roles.items()) or not independent or not report.get("verdict")):
        flag("Complete status conflicts with missing role responses or conclusion.")
    usage=report.get("token_usage")
    agg=usage.get("overall",{}) if isinstance(usage,dict) else {}
    if isinstance(agg,dict):
        for key in metrics:
            item=agg.get(key)
            if not isinstance(item,dict): continue
            full,known,calls=(item.get(k) for k in ("all_attempted_total","known_subtotal","known_calls"))
            vals=observed[key]
            if any(v is not None and not numeric(v) for v in (full,known,calls)):
                flag("Invalid supplied token aggregate."); continue
            if (calls is not None and (calls>len(records) or calls<len(vals) or calls==0 and known is not None or calls==len(vals) and known!=(sum(vals) if vals else None))) or (known is not None and known<sum(vals)) or (full is not None and (not records or calls!=len(records) or known!=full)):
                flag("Supplied token aggregate conflicts with the recorded evidence.")
    successes={(r["role"],r["stage"]) for r in records if has_response(r)}
    for role,stage in seen:
        if stage in ("challenge-1","challenge-2") and ((role,"independent") not in successes or stage=="challenge-2" and (role,"challenge-1") not in successes):
            flag("Critique has no prior successful response.")
    return issues


def render(report, lang="en"):
    if not isinstance(report, dict):
        fail()
    records = report.get("records", [])
    roster = report.get("roster", [])
    if not isinstance(records, list) or not isinstance(roster, list) or len(records)>MAX_ROWS or len(roster)>MAX_ROWS:
        fail()
    if "records" not in report and "roster" not in report:
        fail()
    roles = {}
    groups = defaultdict(list)
    for row in roster:
        if not isinstance(row, dict):
            fail()
        role = string(row.get("role"), 300)
        state = string(row.get("state"), 100)
        enabled = row.get("enabled")
        if not role or role in roles or type(enabled) is not bool:
            fail()
        roles[role] = (enabled, state, optional_string(row,"reason"))
    for row in records:
        if not isinstance(row,dict):
            fail()
        role = string(row.get("role"),300)
        string(row.get("stage"),100)
        string(row.get("status"),100)
        for key in ("text","error","provider","model"):
            if key in row:
                string(row[key])
        if not role: fail()
        groups[role].append(row)
        if role not in roles:
            roles[role] = (None,"observed","")
    t = lambda key: translate(key,lang)
    issues = integrity(report, roles, records)
    out = []
    emit = out.append
    if lang not in ("en","fa","ar","zh-CN","hi"): fail()
    emit('<!doctype html><html lang="'+lang+'" dir="'+('rtl' if lang in ('fa','ar') else 'ltr')+'"><head><meta charset="utf-8">')
    emit('<meta name="viewport" content="width=device-width, initial-scale=1">')
    emit("""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">""")
    emit(('<title>' + 'Agent Roundtable · ' + t('Session review') + '</title>' + '<style>')+CSS+
         ('</style>' + '</head>' + '<body>' + '<a class="skip-link" href="#main">' + t('Skip to report') + '</a>' + '<main id="main" tabindex="-1">'))
    emit(('<header>' + '<p class="eyebrow">' + 'Agent Roundtable / ' + t('Offline visualization') + '</p>' + '<h1>' + t('Session review') + '</h1>'))
    for key in ("mode","status"):
        val=optional_string(report,key,"unknown")
        emit(badge(t("Supplied status" if key=="status" else "Mode")+": "+esc(val),"blue"))
    emit(('<p class="muted">' + t('Snapshot from supplied evidence, not live monitoring. The renderer makes no model calls. Advisory text is not verified truth, votes or approval.') + '</p>'))
    if issues:
        emit(('<div class="notice warn">' + '<strong>' + t('HOLD · Contradictory supplied evidence') + '</strong>' + '<ul>')+''.join('<li>'+t(issue)+'</li>' for issue in issues)+('</ul>' + '<p>' + t('Figures below cannot establish completion. Review the source records.') + '</p>' + '</div>'))
    else:
        emit(('<p class="notice">' + t('UNKNOWN · Source records are not independently verified. No completion or approval is inferred.') + '</p>'))
    emit('<p class="muted">'+t('Technical role identifiers and opinion text are preserved in their original form.')+'</p>')
    if report.get("note"):
        emit('<p class="notice" dir="auto">'+esc(string(report["note"]))+'</p>')
    emit(('</header>' + '<nav class="report-nav" aria-label="' + t('Report navigation') + '">'))
    for target,title in (("readiness","Decision readiness"),("conclusion","Conclusion"),("coverage","Coverage"),("flow","Meeting flow"),
                         ("usage","Token usage"),("meeting","Room"),("roster","Role evidence"),("opinions","Opinions")):
        emit('<a href="#'+target+'">'+t(title)+'</a>')
    emit('</nav><section class="readiness" aria-labelledby="readiness"><h2 id="readiness">'+t("Decision readiness")+'</h2>')
    assessment = decision_readiness(report)
    status = assessment["status"] if assessment else "UNKNOWN"
    status_titles = {"HOLD":"Hold this decision", "UNKNOWN":"Decision readiness is unknown", "REVIEW_REQUIRED":"Await evidence review"}
    emit(badge(status,"warn")+' <strong>'+t(status_titles[status])+'</strong>')
    emit('<p class="muted">'+t('Supplied, not independently verified. Response delivery is separate from decision quality; not authorization or consensus.')+'</p>')
    if assessment is None:
        emit('<p class="notice">'+t('No valid readiness assessment supplied; evidence gaps, objections and unknowns cannot be inferred.')+'</p>')
    else:
        headings = (("gaps","Evidence gaps"),("open_objections","Open objections"),("unknowns","Unknowns"))
        emit('<div class="grid">')
        for key,title in headings:
            emit('<div class="tile"><strong>'+str(len(assessment[key]))+'</strong>'+t(title)+'</div>')
        emit('</div>')
        for key,title in headings:
            entries = assessment[key]
            emit('<details'+(' open' if entries and len(entries)<=3 else '')+'><summary>'+t(title)+'</summary>')
            if not entries:
                emit('<p class="muted">'+t('None supplied; absence is not evidence of closure.')+'</p>')
            else:
                emit('<ul>')
                for entry in entries[:20]:
                    emit('<li dir="auto">')
                    if "role" in entry:
                        emit('<span class="identity" dir="auto">'+esc(entry["role"])+' / '+esc(entry["stage"])+'</span>')
                    emit(esc(entry["reason" if key == "gaps" else "text"])+'</li>')
                emit('</ul>')
            if len(entries)>20:
                emit('<p class="muted">'+t('Showing at most the first 20 supplied entries per group. Review the source report for the rest.')+'</p>')
            emit('</details>')
    emit('</section>')
    emit(('<section class="decision" aria-labelledby="conclusion">' + '<h2 id="conclusion">' + t('Moderator conclusion') + '</h2>'))
    verdict=report.get("verdict")
    if verdict is not None:
        emit(('<p class="muted">' + t('Supplied advisory conclusion. This is not verified approval or a counted vote.') + '</p>'))
        emit('<pre dir="auto">'+esc(string(verdict))+'</pre>')
    else:
        emit(('<p class="notice">' + t('No separate verdict supplied. Refer to recorded moderator responses; no consensus is inferred.') + '</p>'))
    emit('</section>')
    reported=sum(v[0] is not None for v in roles.values())
    enabled=sum(v[0] is True for v in roles.values())
    disabled=sum(v[0] is False for v in roles.values())
    received=sum(any(has_response(r) for r in rows) for rows in groups.values())
    without_response=len(roles)-received
    emit(('<section aria-labelledby="coverage">' + '<h2 id="coverage">' + t('Coverage') + '</h2>' + '<div class="grid">'))
    for count,title in ((len(roles),"Roles shown"), (enabled if reported else "unknown","Enabled"),
                        (disabled if reported else "unknown","Disabled"), (received,"Roles with a recorded response"),
                        (without_response,"Roles without a recorded response")):
        emit('<div class="tile"><strong>'+t(str(count))+'</strong>'+t(title)+'</div>')
    emit('</div>')
    if not roster:
        emit(('<p class="notice">' + t('Roster unavailable. Only observed/configured records are shown; enablement and unattempted roles cannot be inferred.') + '</p>'))
    elif reported<len(roles):
        emit(('<p class="muted">' + t('Enablement totals cover only supplied roster entries.') + '</p>'))
    emit(('<p class="muted">' + t('Attempted / planned calls:') + ' ')+t(num(report.get("attempted_calls")))+' / '+t(num(report.get("planned_calls")))+('. ' + t('Roles may have more than one attempt. A failed stage or missing record is not a vote.') + '</p>' + '</section>'))

    # A decision timeline derived solely from the supplied record sequence. No
    # wall-clock times, progress percent, or inferred stage attempts are added.
    emit(('<section aria-labelledby="flow">' + '<h2 id="flow">' + t('Meeting flow') + '</h2>'))
    emit('<p class="muted">'+t("Supplied record order; not a live feed or measured duration.")+'</p>')
    stage_rows={"Independent":[], "Critique":[], "Moderator":[], "Other recorded stages":[]}
    for row in records:
        stage=row["stage"]
        key=("Independent" if stage=="independent" else "Critique" if stage.startswith("challenge-")
             else "Moderator" if stage=="moderator" else "Other recorded stages")
        stage_rows[key].append(row)
    emit('<div class="flow">')
    for name,rows in stage_rows.items():
        if name=="Other recorded stages" and not rows:
            continue
        emit('<div class="step"><h3>'+t(name)+'</h3><strong>'+
             str(sum(has_response(r) for r in rows))+' / '+str(len(rows))+
             '</strong><p>'+t("Responses / records")+'</p></div>')
    emit('</div>')
    planned=report.get("planned_calls")
    attempted=report.get("attempted_calls")
    gap=(str(planned-len(records)) if not issues and num(planned)!="unknown"
         and num(attempted)==str(len(records)) and planned>=len(records) else "unknown")
    known_totals=sum(isinstance(row.get("usage"),dict) and
                     num(row["usage"].get("total_tokens"))!="unknown" for row in records)
    emit('<p class="muted">'+t("Record gap against supplied plan:")+' '+t(gap)+'</p>')
    emit('<p class="muted">'+t("Records with a supplied total token count:")+' '+
         (str(known_totals)+' / '+str(len(records)) if records else t("unknown"))+'</p>')

    if "reported_token_ceiling_state" in report or "stop_reason" in report:
        state=report.get("reported_token_ceiling_state")
        reason=report.get("stop_reason")
        state_text=("Below" if state=="below" else "Reached" if state=="reached" else "Unknown")
        reason_text=("None supplied" if reason is None else
                     "Collection stopped after reported token ceiling was reached" if reason=="reported_token_ceiling_reached" else
                     "Collection stopped because reported token usage was unknown" if reason=="reported_token_usage_unknown" else
                     "Unrecognized supplied stop reason")
        emit('<div class="notice"><h3>'+t("Supplied budget evidence")+'</h3>'+
             '<p>'+t("Reported ceiling state:")+' '+t(state_text)+'</p>'+
             '<p>'+t("Stop reason:")+' '+t(reason_text)+'</p>'+
             '<p class="muted">'+t("Supplied, not independently verified; not a hard spending cap.")+'</p></div>')
    # Preserve the input sequence even if stages interleave or the integrity
    # check flags contradictions. The user can expand long sequences on demand.
    emit('<details class="timeline-panel"'+(' open' if len(records)<=20 else '')+'><summary>'+
         t("Recorded sequence")+' ('+str(len(records))+')</summary>')
    if records:
        emit('<ol class="timeline">')
        for index,row in enumerate(records,1):
            received=has_response(row)
            result=(t("Received") if received else t("No answer text provided") if row["status"]=="ok"
                    else t(label(row["status"])))
            u=row.get("usage")
            total=num(u.get("total_tokens")) if isinstance(u,dict) else "unknown"
            emit('<li class="timeline-event '+('received' if received else 'attention')+'"><div class="timeline-card">'+
                 '<div><span class="timeline-index">#'+str(index)+'</span><strong dir="auto">'+esc(row["role"])+
                 '</strong><span class="timeline-meta" dir="auto">'+esc(row["stage"])+'</span></div>'+
                 '<div class="timeline-result">'+badge(result,"good" if received else "warn")+
                 (badge(t("Response size limit reached; text truncated."),"warn") if row.get("truncated") is True else "")+
                 '<p class="timeline-meta">'+t("Reported total tokens:")+' '+t(total)+'</p></div></div></li>')
        emit('</ol>')
    else:
        emit('<p>'+t("No recorded opinions.")+'</p>')
    emit('</details>')
    missing=[role for role in roles if not groups.get(role)]
    if missing:
        emit('<details class="role-group"'+(' open' if len(missing)<=12 else '')+'><summary>'+
             t("No recorded attempts")+' ('+str(len(missing))+')</summary>'+
             '<p class="muted">'+t("Roster state only; no event or attempt is inferred.")+'</p>'+
             '<ul class="timeline-unrecorded">')
        for role in missing:
            active,state,_=roles[role]
            activation="Enabled" if active is True else "Disabled" if active is False else "Enablement unknown"
            emit('<li><strong dir="auto">'+esc(role)+'</strong><br>'+badge(t(activation))+
                 badge(t(label(state)))+'</li>')
        emit('</ul></details>')
    emit('</section>')
    usage=report.get("token_usage")
    usage_supplied=isinstance(usage,dict) and isinstance(usage.get("overall"),dict)
    agg=usage["overall"] if usage_supplied and not issues else {}
    emit(('<section aria-labelledby="usage">' + '<h2 id="usage">' + t('Token usage') + '</h2>'))
    if issues:
        emit(('<p class="notice warn">' + t('Aggregate totals withheld because supplied evidence conflicts. Unknown is not zero.') + '</p>'))
    elif not usage_supplied:
        emit(('<p class="notice">' + t('Overall token usage was not supplied. Unknown is not zero; individual counts below are shown only where supplied.') + '</p>'))
    emit('<div class="grid">')
    for key in ("input_tokens","output_tokens","total_tokens"):
        metric=agg.get(key,{})
        if not isinstance(metric,dict):
            metric={}
        vals=[r["usage"][key] for r in records if isinstance(r.get("usage"),dict)
              and num(r["usage"].get(key))!="unknown"]
        reconciled=(bool(records) and len(vals)==len(records) and num(report.get("attempted_calls"))==str(len(records))
                    and num(metric.get("all_attempted_total"))==str(sum(vals)))
        full=num(metric.get("all_attempted_total")) if reconciled else "unknown"
        known=num(metric.get("known_subtotal"))
        calls=num(metric.get("known_calls"))
        details=""
        if full=="unknown" and known!="unknown":
            count=(" · "+calls+" "+t("recorded call" if calls=="1" else "recorded calls")) if calls!="unknown" else ""
            details=('<p class="muted">' + t('Known subtotal:') + ' ')+known+count+(' · '+t('Supplied only; not reconciled against all records.') if num(metric.get('known_calls'))!=str(len(vals)) else '')+'</p>'
        emit('<div class="tile"><strong>'+t(full)+'</strong>'+t(label(key))+details+'</div>')
    emit(('</div>' + '<p class="muted">' + t('Unknown totals are not assumed to be zero. Provider counts may be partial, use different tokenizers, and are not cost estimates.') + '</p>' + '</section>'))
    # A compact eight-seat overview keeps the visual table readable; the complete
    # seat grid underneath never drops roles. Actual evidence and enablement are separate.
    moderator_roles=list(dict.fromkeys(r["role"] for r in records if r["stage"]=="moderator"))
    moderator_rows=[r for r in records if r["stage"]=="moderator"]
    participants=[role for role in roles if role not in moderator_roles or any(
        r["stage"]!="moderator" for r in groups.get(role, []))]
    def seat_data(role):
        active,state,_=roles[role]
        rows=groups.get(role,[])
        good=sum(has_response(r) for r in rows)
        bad=len(rows)-good
        if good: style="received"; outcome=("Response recorded; unsuccessful stage" if bad else "Response recorded")
        elif bad: style="attention"; outcome="Unsuccessful attempt"
        elif state in ("budget_deferred","unavailable","failed"): style="attention"; outcome="No response record"
        elif active is True and state in ("selected","eligible","active"): style="selected"; outcome="No response record"
        else: style="muted"; outcome="No response record"
        activation="Enabled" if active is True else "Disabled" if active is False else "Enablement unknown"
        return style, activation, state, outcome
    def seat(role,position=None):
        style,activation,state,outcome=seat_data(role)
        tag="div" if position else "li"
        position_class=" seat-"+str(position) if position else ""
        return ('<'+tag+' class="seat seat-'+style+position_class+'"><strong dir="auto">'+esc(role)+
                '</strong><small>'+t(activation)+' · '+t(label(state))+'</small><small class="seat-state">'+
                t(outcome)+'</small></'+tag+'>')
    # Prioritize actual records and explicitly selected seats in the table overview.
    ordered=sorted(participants,key=lambda role:(
        not any(has_response(r) for r in groups.get(role,[])),
        roles[role][1] not in ("selected","active","eligible"),role.casefold()))
    emit(('<section aria-labelledby="meeting">' + '<h2 id="meeting">' + t('Roundtable room') + '</h2>' + '<div class="meeting-board">'))
    emit('<p class="muted">'+t("Moderator hub and representative seats. Showing {shown} of {total} participant roles around the hub; the complete seat map follows.").format(shown=min(8,len(ordered)),total=len(ordered))+'</p>')
    emit(('<div class="roundtable" aria-label="' + t('Roundtable overview') + '">'))
    emit(('<div class="hub">' + '<p class="eyebrow">' + t('Moderator hub') + '</p>' + '<strong dir="auto">')+
         (esc(" / ".join(moderator_roles)) if moderator_roles else t("No moderator recorded"))+'</strong><p class="muted">'+
         t("Moderator response recorded" if any(has_response(r) for r in moderator_rows) else "No moderator response record")+
         '</p></div>')
    for i,role in enumerate(ordered[:8],1):
        emit(seat(role,i))
    emit(('</div>' + '<h3>' + t('All participant seats') + '</h3>'))
    emit(('<ul class="legend" aria-label="' + t('Seat status legend') + '">' + '<li>')+badge(t("Response recorded"),"good")+
         '</li><li>'+badge(t("Enabled and selected/eligible"),"blue")+
         '</li><li>'+badge(t("Unsuccessful, unavailable or deferred"),"warn")+
         '</li><li>'+badge(t("Other or not selected"))+'</li></ul>')
    emit(('<p class="muted">' + t('Colors are supplemental. Every seat includes explicit enablement, selection state and observed outcome.') + '</p>'))
    if ordered:
        emit('<details class="role-group"'+(' open' if len(ordered)<=12 else '')+'>')
        emit(('<summary>' + t('Complete seat map') + ' (')+str(len(ordered))+')</summary><ul class="seat-grid">')
        for role in ordered:
            emit(seat(role))
        emit('</ul></details>')
    else:
        emit(('<p>' + t('No participant role supplied.') + '</p>'))
    emit(('</div>' + '</section>' + '<section aria-labelledby="roster">' + '<h2 id="roster">' + t('Role roster and evidence') + '</h2>'))
    emit(('<p class="muted">' + t('Groups reflect supplied evidence, not inferred agreement. Open a group to inspect every role and any unsuccessful attempt. Scroll this table horizontally on small screens.') + '</p>'))
    evidence_groups={"Recorded responses":[], "Unsuccessful attempts":[], "No recorded attempts":[]}
    for role in roles:
        rows=groups.get(role,[])
        key="Recorded responses" if any(has_response(r) for r in rows) else "Unsuccessful attempts" if rows else "No recorded attempts"
        evidence_groups[key].append(role)
    for group_name,group_roles in evidence_groups.items():
        if not group_roles:
            continue
        emit('<details class="role-group"'+(' open' if len(group_roles)<=12 else '')+'>')
        emit('<summary>'+t(group_name)+' ('+str(len(group_roles))+')</summary>')
        emit('<div class="table-wrap" role="region" aria-label="'+t(group_name)+' '+t('table')+('" tabindex="0">' + '<table>' + '<thead>' + '<tr>' + '<th scope="col">' + t('Role') + '</th>' + '<th scope="col">' + t('Enablement') + '</th>' + '<th scope="col">' + t('Selection state') + '</th>' + '<th scope="col">' + t('Observed outcome') + '</th>' + '</tr>' + '</thead>' + '<tbody>'))
        for role in group_roles:
            active,state,reason=roles[role]
            rows=groups.get(role,[])
            ok=sum(has_response(r) for r in rows)
            activation="Enabled" if active is True else "Disabled" if active is False else "Enablement unknown"
            observation=(str(ok)+' '+t("received")+' · '+str(len(rows)-ok)+' '+t("unsuccessful")) if rows else t('No response record')
            emit('<tr><th scope="row" dir="auto">'+esc(role)+'</th><td>'+badge(t(activation),"blue" if active is True else "")+'</td><td>'+badge(t(label(state)))
                 +('<p class="muted" dir="auto">'+esc(reason)+'</p>' if reason else "")+'</td><td>'+badge(observation,"good" if ok else "warn")+'</td></tr>')
        emit('</tbody></table></div></details>')
    if not roles:
        emit(('<p>' + t('No role evidence was supplied.') + '</p>'))
    emit(('</section>' + '<section aria-labelledby="opinions">' + '<h2 id="opinions">' + t('Separate opinions and rounds') + '</h2>'))
    emit(('<p class="muted">' + t('Open a role to read its supplied attempts. Failed attempts and missing answers remain distinct.') + '</p>'))
    for role,rows in groups.items():
        count=sum(has_response(r) for r in rows)
        emit('<details class="card opinion"'+(' open' if len(groups)<=8 else '')+
             '><summary><span dir="auto">'+esc(role)+'</span> · '+str(count)+' '+t('received')+' / '+str(len(rows))+(' ' + t('attempts') + '</summary>'))
        for row in rows:
            received=has_response(row)
            result_label=("Received" if received else "No answer text provided" if row["status"]=="ok" else t(label(row["status"])))
            emit('<details open><summary><span dir="auto">'+esc(row["stage"])+'</span> · '+badge(t(result_label),"good" if received else "warn")+'</summary>')
            meta=" / ".join(row[k] for k in ("provider","model") if row.get(k))
            if meta: emit('<p class="muted" dir="auto">'+esc(meta)+'</p>')
            u=row.get("usage")
            if isinstance(u,dict):
                emit(('<p class="muted">' + t('Input') + ' ')+t(num(u.get("input_tokens")))+' · '+t('output')+' '+t(num(u.get("output_tokens")))+' · '+t('total')+' '+t(num(u.get("total_tokens")))+'</p>')
            if row.get("truncated") is True: emit(('<p>' + t('Response size limit reached; text truncated.') + '</p>'))
            body=row.get("text") if received else row.get("error")
            emit('<pre dir="auto">'+(esc(body) if body else t("No answer text provided" if row["status"]=="ok" else "No response record"))+'</pre></details>')
        emit('</details>')
    if not records: emit(('<p>' + t('No recorded opinions.') + '</p>'))
    emit(('</section>' + '<footer class="muted">' + t('Private report · generated solely from the supplied JSON data · no external assets, scripts or services.') + ' ' + '<a href="#main">' + t('Back to top') + '</a>' + '</footer>' + '</main>' + '</body>' + '</html>'))
    return "\n".join(out)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,type=Path,help="Explicit existing JSON report")
    parser.add_argument("--output",required=True,type=Path,help="Explicit new private HTML file, never overwritten")
    parser.add_argument("--lang",choices=("en","fa","ar","zh-CN","hi"),default="en",help="UI language; opinion text remains literal")
    args=parser.parse_args(argv)
    try:
        result=render(load_report(args.input),lang=args.lang)
        fd=os.open(args.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            file.write(result)
    except (ValueError, OSError, UnicodeError, RecursionError):
        print("Cannot render report; check JSON shape, size and output is a new writable private file.",file=sys.stderr)
        return 2
    print("Offline HTML snapshot created; no model calls made.")
    return 0


if __name__=="__main__":
    sys.exit(main())
