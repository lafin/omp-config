# MakerWorld evidence

Checked 2026-12-27. Read this when a listing decision is disputed, when the user asks why, or when a rule looks out of date. Recheck the linked rule pages before relying on a limit that a publish attempt contradicts.

## Rules

| Rule | Source |
|---|---|
| Title at most 50 characters, at most 10 tags, cover 4:3. The tag limit was 50 until late 2026; some accounts still saw 50 in December. | upload form; [title limit](https://forum.bambulab.com/t/model-titles-now-limited-to-50-characters/64638), [tag limit reports](https://www.reddit.com/r/makerworld/comments/1yc4pdh) |
| Since 2026-11-20: a new model needs at least three real photos of the complete print, from different angles, besides the cover. The cover must show the complete model and match the real photos in material, colour regions and structure; background and lighting may be enhanced. A non-compliant cover reduces visibility. Republishing an edited old model needs the three photos too. | [image rules](https://makerworld.com/en/community/post/1934883) |
| Violations: tags or category unrelated to the model; title, files, images or description that disagree; advertising; near-identical uploads that differ only in pattern, text or size; one model split into several. | [model guidelines](https://wiki.bambulab.com/en/makerworld/tutorials/model-upload-guidelines) |
| Print profile titles may not claim speed ("fast", "quick"), comparison ("better"), guarantees, exclusivity or official status, and need a photo of that print. | [profile guidelines](https://wiki.bambulab.com/en/makerworld/tutorials/print-profile-upload) |
| The site refuses some words, for example Lego, Labubu, Pop Mart, Warhammer, "100% success". | `GET https://api.bambulab.com/v1/design-service/design/forbiddenwords` |
| Featured models are judged on originality, looks, practicality, proven printing, complete instructions and replies to comments. | [featured guidelines](https://wiki.bambulab.com/en/makerworld/tutorials/featured-model-guidelines) |
| Points favour complete, attractive, useful or fun models and newly published ones; models without a print profile earn much less. | [point system](https://makerworld.com/en/community/post/1676111) |

## How search ranks

- **Stated by a Bambu Lab employee (2024):** relevance combines the match between the search words and the title and tags with popularity (downloads, likes). A title that is too long or too many tags may lower the match. [Source](https://forum.bambulab.com/t/what-is-the-criteria-for-relevance-in-search-what-can-i-do-better/88217)
- **Measured 2026-12-27, logged out, default order:**

| Test | Result |
|---|---|
| Position against downloads, 6 keywords × 300 results | median rank correlation −0.62: more downloads, better position |
| Position against title length and number of tags, same data | 0.01 and 0.00: no visible penalty within the limits |
| Models at most 60 days old in the top 20, same data | median 0 |
| 5 phrases built from words of a model's description, at most one of them also in its title or tags | the model was never in the first 100 |
| 3 phrases from a model's title or tags | rank 1 each time |
| `LILLABO` against `lillabo`, top 20 | same 20 models |
| `phone stand` against `phone stands` | 17 of 20 the same |
| `phone stand` against `phonestand` | 3 of 20 the same |
| 3 German and French keywords, 50 results each | about a third of the results had no such word in title or tags, so search also matches across languages |

These are small samples of one day. Search is personalised for logged-in users, so positions differ between people. The `total` in a search response is not a measure of competition: fuzzy matching fills it to more than 1,000 for almost any keyword.

## What goes with downloads

From the [Million Model Report](https://www.filamentors.com/studies/million-model-report) (November 2026, 327,759 MakerWorld models). These are associations, not proven causes. "Same creator" compares one creator's models of similar age.

| Feature | Downloads, same creator |
|---|---|
| Print profile | +384% |
| Exclusive to MakerWorld | +54% |
| 4 or more gallery photos | +30% |
| Assembly guide or parts list | +27% |
| Description of 800 or more characters | +26% |
| 8 or more tags | +25% |
| Video | +13% |

- Titles: the median is 4 words and 28 characters. Median downloads rise with length: 11 for one or two words, 18 for three or four, 22 for five or six, 24 for seven to nine. "Vase", "Earrings" and "Phone Stand" are each the exact title of more than 100 models.
- Title words, as a multiple of the typical downloads per day: "no supports" 2.75, "helmet" 2.31, "coaster" 0.52, "vase" 0.46.
- Categories, share of uploads against share of downloads: Toys & Games 10.0% and 17.4%; Tools 12.2% and 15.0%; Household 25.3% and 23.9%; Art 13.0% and 7.2%.
- Weekday makes no difference; the hour makes little.
- Christmas models against other models of the same month: posted in October 1.28×, November 1.05×, December 0.56×.

Benchmarks for a new model:

| Age | Median downloads | With none |
|---|---|---|
| 1 week | 1 | 41% |
| 1 month | 3 | 24% |
| 3 months | 5 | 17% |
| 6 months | 11 | 9% |
| 1 year | 20 | 5% |

Median downloads at 6 to 24 months by the creator's followers: none 4; 1–9 11; 10–99 22; 100–999 31; 1,000–9,999 45; 10,000 or more 78.
