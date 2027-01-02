---
name: write-whatsapp-template
description: Write a WhatsApp Business message template that follows Meta's rules, in Arabic or English, with the right category, variables, samples and buttons. Use when someone needs an order confirmation, shipping update, payment reminder, appointment reminder, abandoned cart, offer or one-time code message on WhatsApp, when a template was rejected, or when a utility template was moved to marketing. Works with any WhatsApp Business API provider.
---

# Write a WhatsApp template

A business may write freely only within 24 hours of the customer's last message. Outside that window, WhatsApp accepts approved templates only. So a template must make sense to someone who is not expecting it.

## 1. Choose the category first

Meta charges by category, and moves a template that is in the wrong one.

| Category | It is about | Examples |
|---|---|---|
| Utility | Something the customer already did or asked for | Order confirmed, parcel shipped, invoice due, appointment tomorrow |
| Authentication | A one-time code and nothing else | Sign-in code, payment code |
| Marketing | Everything else | Offers, new products, a forgotten cart, "we miss you" |

One sentence of promotion turns a utility template into marketing. "Your order is on its way" is utility. "Your order is on its way, and here is 10% off the next one" is marketing. When in doubt, split it into two templates.

## 2. The parts and their limits

- **Name:** small letters, numbers and underscores, such as `order_shipped`. It cannot be edited later.
- **Header (optional):** up to 60 characters, or a picture, video or document.
- **Body:** up to 1,024 characters. Aim for under 300, because most people read it from the notification.
- **Footer (optional):** up to 60 characters.
- **Buttons (optional):** up to 25 characters on each. A quick reply gets an answer. A link or call button sends the person somewhere.

## 3. Variables

Written `{{1}}`, `{{2}}` in order, with no number skipped.

- The body may not start or end with a variable. Put a word before the first and a full stop or a word after the last.
- No two variables side by side.
- Enough fixed words around them. "Hello {{1}}, {{2}} {{3}}" is refused, because Meta cannot tell what will be sent.
- Give a realistic sample for each: `Sara`, `1042`, `350 EGP`. Never a real customer's details.
- Keep each value on one line.

## 4. Writing it

1. Say who is writing in the first line. The customer may not have saved the number.
2. Then the one fact that matters: the number, the amount, the date.
3. Then what to do next, or that nothing is needed.
4. One message, one purpose, one main button.

In Arabic, write the way the shop speaks to its customers, and stay with one dialect. Put numbers, codes and links on their own line, so right-to-left text does not mix them up. Arabic and English are two languages of the same template, not one message with both.

## 5. Examples

**Order confirmation (utility, Arabic)**

```
أهلًا {{1}}، طلبك رقم {{2}} وصلنا.
الإجمالي {{3}} والدفع عند الاستلام.
أكّد الطلب عشان نجهّزه للشحن.
```
Buttons: `تأكيد الطلب` · `إلغاء الطلب`

**Invoice reminder (utility, English)**

```
Hello {{1}}, this is a reminder from {{2}}.
Invoice {{3}} for {{4}} is due on {{5}}.
Pay online, or ignore this message if you have already paid.
```
Button: `Pay the invoice`

**Forgotten cart (marketing, Arabic)**

```
أهلًا {{1}}، لسه حاجتك في السلة.
لو عندك سؤال عن المقاس أو الشحن، رد علينا هنا.
```
Buttons: `أكمل الطلب` · `إيقاف الرسائل`

## 6. If it was refused

| Reason | Usually means |
|---|---|
| Invalid format | A variable at the start or the end, a skipped number, or two side by side |
| Category changed | There is an offer or an invitation to buy in a utility text |
| Policy | A forbidden product, a request for a card or ID number, or a threatening tone |
| Duplicate | The same text already exists under another name |

Change the text and send it again. Sending the same text under a new name gets the same answer.

## 7. Before sending it to anyone

- Send only to people who agreed to hear from you on WhatsApp, and offer a way to stop.
- Try it on your own phone. Check the link, and how it looks in the notification.
- Start a campaign with a small group. If people block the number, its quality rating falls and WhatsApp lowers how many it may reach.

Made by [ArabyBot](https://arabybot.com/?lang=en), a WhatsApp Business platform for Arab companies.
