# ECO346 Assignment 4: FA24-BED-003

Run from the repository root: `python code/a4.py` (needs pandas, numpy, geopandas, matplotlib, mapclassify).

Focus district: k = ((3 − 1) mod 126) + 1 = 3, **Bannu** (code 103, Khyber Pakhtunkhwa).

## Q1. District shares and the join
- 126 district shares computed; **126** map units receive a value (of 133; 7 are not surveyed).
- **7** districts have fewer than 50 households.

## Q2. Two classifications
![Q2](figures/q2_quantile_vs_fisherjenks.svg)

| Scheme | Minimum | Upper breaks of classes 1–5 (%) | Districts per class |
|---|---|---|---|
| Quantile | 0.66 | 6.37, 9.72, 14.33, 21.06, 58.78 | 26, 25, 25, 25, 25 |
| Fisher–Jenks | 0.66 | 7.49, 14.80, 23.03, 31.97, 58.78 | 34, 44, 31, 12, 5 |

The quantile map puts roughly 25 districts in each colour, so its darkest shade covers everything from 21.1% to 58.8%. Fisher–Jenks groups districts with similar figures together, and only five, all above 32%, end up in the darkest shade. I'd publish the Fisher–Jenks map, since it makes the severe cases stand out from those that are just fairly high.

## Q3. Province against district
| Province | Food-insecure households |
|---|---|
| Khyber Pakhtunkhwa | 9.0% |
| Punjab (with Islamabad) | 12.7% |
| Sindh | 13.8% |
| Balochistan | 20.9% |

![Q3](figures/q3_district_vs_province.svg)

A province-wide average can hide big differences between districts. Punjab stands at 12.7%, but Layyah is as high as 41.0% while Gujrat is just 2.0%. In Balochistan, the 20.9% figure makes things look much better than they are in Awaran (58.8%, based on only 46 households) and much worse than in Sherani (1.9%, from 26 households).

## Q4. Focus district: Bannu
- Share **7.49%**; **95** households (92 with a FIES score).
- Quantile class **2**; Fisher–Jenks class **1**.

Bannu has enough households to colour under the 50-household rule, but its estimate is imprecise: the 95% interval is about 2.1% to 12.8%. Readers should know this. Its class also depends on the method; at 7.49% it sits exactly on the top edge of Fisher–Jenks class 1.

## Q5. Critique and redesign
![Original](figures/q5_original_quantile.svg)

Three weaknesses:
1. **Classification:** the top quantile class (21.1–58.8%) makes very different districts look alike.
2. **Sample size and uncertainty:** 108 of 126 districts have 95% intervals crossing a class break, but colours look certain.
3. **Area:** large districts dominate the eye, while small urban districts are hard to see.

![Redesign](figures/q5_redesign_intervals.svg)

The most serious weakness is false precision. The redesign ranks every district and shows its 95% interval and sample size. It reveals that many neighbouring ranks and colour classes cannot be clearly distinguished: the median interval is about 6.9 points either side. It also shows actual differences within the top class. It gives up geography, so readers cannot see regional clusters, and it is longer and slower to read than a map.

*Intervals: weighted ratio estimator, clustered by PSU, ±1.96 standard errors, truncated at 0 and 100; survey strata are not included.*
