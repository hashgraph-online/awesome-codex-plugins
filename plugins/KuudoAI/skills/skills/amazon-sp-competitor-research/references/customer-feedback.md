# Customer feedback

Use Customer Feedback v2024-06-01 for the US, UK, France, Italy, Germany, Spain and Japan. Amazon supplies these summaries in English and refreshes them weekly. Check role availability (Brand Analytics or Selling Partner Insights) and provider support. A denial alone cannot identify the exact missing permission. Keep the rest of the research usable.

| Question | Operation and scope |
| --- | --- |
| What do buyers praise or criticize? | `getItemReviewTopics` with a **child ASIN**, `marketplaceId` and `sortBy` of `MENTIONS` or `STAR_RATING_IMPACT`. Resolve parents first. |
| Has a product theme changed? | `getItemReviewTrends` for the same child and marketplace. |
| Which category applies? | `getItemBrowseNode` when the feedback node is uncertain. Check the node name against the intended category. |
| How does the category compare? | `getBrowseNodeReviewTopics` with `browseNodeId`, `marketplaceId` and `sortBy`. Add `getBrowseNodeReviewTrends` only for trends. |
| Why are items returned? | `getBrowseNodeReturnTopics` and, if needed, `getBrowseNodeReturnTrends` for that node and marketplace. These describe the category. |

Read each relevant node once per operation and marketplace. Keep the returned `dateRange`, the metric level and the sort order. Compare aligned time windows and sentiment groups. For product topics retain `positiveTopics` and `negativeTopics`, `asinMetrics.numberOfMentions`, `occurrencePercentage` and `starRatingImpact` where available. Keep parent, child and browse-node metrics distinct.

**Read percentages as shares of mentions, not of reviews.** Amazon's reference calls `occurrencePercentage` a percentage of reviews, but product responses checked on 2026-12-22 used a separate base for each sentiment. One mat had 11 size complaints at 40.74% (about 27 negative mentions) and 47 quality mentions at 15.21% (about 309 positive mentions). Saying “41% of reviewers complain about size” would be badly wrong. Say “11 of about 27 negative mentions, against about 309 positive ones”.

- Lead with mention counts. Estimate a sentiment's base as mentions ÷ (occurrence ÷ 100). Never compare a positive percentage with a negative one. To compare products, give each one's negative share of all mentions with both bases.
- With fewer than about 30 mentions in a sentiment, list the counts as leads without ranking them.
- Remove repeated topic rows before counting. Read the snippets too, since praise is sometimes filed as a complaint.
- `parentAsinMetrics` covers the whole family and repeats in every child's response, so do not add it across children. Label it as family evidence because another size or color may drive the theme.
- An empty product response usually means a parent ASIN or too little recent feedback, never an absence of complaints.
- These operations return no star rating or total review count. If the seller asks how reviews compare, say so and point to the product pages for those two numbers.

For one topic, the clearest answer is praise against complaints, such as “35 positive mentions, 6 negative”. In product responses, `browseNodeMetrics` can repeat one value on every negative topic. Ignore it when it does and read the category from the browse-node operation instead.

Apply the same caution to browse-node percentages: call them Amazon's reported share for that topic, not a share of buyers. Topics can overlap. A star impact is separate from an average star rating. For browse-node comparisons preserve Amazon's all-products and top-quartile labels without inventing a sales ranking.

Return-topic percentages describe category feedback. They cannot establish an ASIN's return reasons, units returned or return rate. Report sparse counts, unavailable topics and suppressed values explicitly. Keep nulls unknown. Paraphrase themes and avoid reproducing customer excerpts or personal details.
