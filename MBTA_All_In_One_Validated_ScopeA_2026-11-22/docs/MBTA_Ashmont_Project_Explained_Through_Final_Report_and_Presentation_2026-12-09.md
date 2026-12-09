# The MBTA Ashmont project explained through the final report and presentation

**December 9, 2026 · A companion to the [final report](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf) and [presentation slides](../../Phase%207/R1/presentation/1C57%20Slides.pdf)**

Can a small change to the time a bus leaves Ashmont save a rider half an hour? On October 22, a Route 23 bus was estimated to arrive at 17:19:24. Allow three minutes to walk and board, and its riders are ready at **17:22:24**. The published Route 215 had left at 17:20, so they would wait **27 minutes 36 seconds** for the 17:50. Our historical timetable moves the 17:20 departure to **17:23**. The same riders could then catch it with **36 seconds** to spare. A three-minute change to one departure saves this transfer **27 minutes**. On another day, moving a bus earlier produces the opposite result. Both outcomes matter to the planning decision. [Report, p. 5](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=5) · [Slide 2](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=2)

### What did we know at the interim report, and what do we know now?

| Question | Finding |
|---|---|
| If every bus follows its timetable, can we improve the connections? | **Yes.** The November Scope A analysis reduced the average wait from **13.51 to 12.46 minutes** across 41 scheduled transfers. Julia later reproduced the result. |
| What if a whole incoming route is delayed? | The Scope B route-level timetable reduced the **worst average** across the common delay grid from **16.51 to 15.68 minutes**, compared with the published timetable. |
| What if each incoming trip experiences its own delay? | The Scope B historical timetable achieved the lowest mean of the **four main timetables** on the five held-out weekdays, **14.90 minutes** against **15.65** for published service. Eight transfers incurred substantial extra waits. |

All three results describe **modeled waiting after the passenger is ready to board**. The first two use designed operating conditions. The third uses historical incoming arrival estimates and assumes Route 215 follows the timetable being evaluated. The [November explainer](MBTA_Ashmont_Project_Explained_Up_to_Interim_Report_2026-11-22.md) records the earlier work in detail. [Final comparison table](../../Scope%20B%20Expanded%20Primary/phase6/tables/main_comparison.csv)

## 1. What exactly are we changing at Ashmont?

### What are the 41 opportunities, 37 departures and six decisions?

Imagine getting off **Route 22 or 23 at Ashmont** and changing to **Route 215 toward Quincy Center**. The analysis follows that change of buses. We selected incoming trips originally scheduled to arrive from 16:00 up to, but excluding, 19:00.

| Count | What it means | Why we count it |
|---:|---|---|
| **41 incoming trips** | 18 on Route 22 and 23 on Route 23 per study day | Each incoming trip represents one opportunity for its riders to transfer. Several incoming trips can feed the same Route 215 departure. |
| **37 onward departures** | Eligible Route 215 departures across the representative service day | Riders who arrive late can catch a later bus, including service after 19:00. |
| **6 adjustable departures** | Route 215 departures originally at **16:20, 16:50, 17:20, 17:50, 18:20 and 18:52** | The model chooses how many whole minutes to shift each departure. Zero is a choice. The other 31 departures retain their published times. |

The number of people boarding each connection is unknown. We give one vote to each incoming trip and assume space to board the first catchable bus. That makes a *minute saved per transfer opportunity* a meaningful unit. To translate it into total passenger-minutes, we would need transfer counts. The number of buses in service, trip paths and scheduled running times are fixed. [Report, pp. 1–2](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=1) · [Slides 3–4](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=3)

### Did we use one October day, 16 weekdays or 21 weekdays?

**All three numbers refer to different parts of the study.** Scope A uses the **Thursday, October 15, 2026 timetable** as a representative regular weekday. It asks how well the scheduled connections fit together if service runs on time. For Scope B we matched the same 41 incoming trip slots across **21 regular October weekdays**. We used **16 earlier weekdays to design timetables** and **the five weekdays of October 26–30 to evaluate them**. October 12 had holiday service. October 15 also appears as a historical training day, where its *estimated delays* can differ from zero. [Report, Section 2](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=2)

## 2. How did we establish the Scope A baseline?

### What does 13.51 minutes of waiting actually measure?

For the published timetable, start at the incoming bus's scheduled arrival, allow **three minutes to walk and board**, and find the first Route 215 departure at or after that ready time. Count only the time from readiness until departure.

| One scheduled Route 23 connection | Published timetable | Scope A timetable |
|---|---:|---:|
| Incoming bus reaches Ashmont | 18:19 | 18:19 |
| Passenger ready after three minutes | 18:22 | 18:22 |
| First catchable Route 215 departure | 18:52 | 18:22 |
| **Wait after readiness** | **30 min** | **0 min** |
| Total from arrival at Ashmont to onward departure | 33 min | 3 min |

The model permits boarding exactly at readiness. Under the published timetable, all 41 post-allowance waits add to **554 minutes**. Dividing by 41 gives **13.5122 minutes**. Adding the allowance gives **16.5122 minutes** from incoming arrival to onward departure. Both are measures of the transfer at Ashmont. The journey to Quincy starts afterward. [Report, Appendix F.3](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=20)

### How did we know the schedule, and why could we solve Scope A before resolving historical delays?

The starter package contained a published timetable in **General Transit Feed Specification (GTFS)** format and a separate extract of operational bus events. GTFS identifies the active trips, their stops and times, and the trips one vehicle is scheduled to operate in sequence. We checked the October 15 trip selection against the archived feed that covered that date. Rebuilding the inputs reproduced the scheduled arrivals, departures, vehicle links and baseline connections.

This answered the question Scope A asks. Its input is the *planned* time for each bus. The operational data become essential in Scope B, when we ask what happens if a Route 22 or 23 bus reaches Ashmont early or late. The November 12 revised one-page interim report documented the scheduled result. The subsequent Julia runs and historical evaluation supplied the evidence that was still pending at that point. [Interim guide, Sections 2–3 and 8](MBTA_Ashmont_Project_Explained_Up_to_Interim_Report_2026-11-22.md)

## 3. How does the Scope A model choose a timetable?

### Can I read the entire decision in plain language first?

> Choose one allowed shift for each of the six Route 215 departures. Keep enough time for each vehicle to do its preceding and following work. Keep consecutive departures acceptably spaced. For each of the 41 incoming trips, calculate the wait until the first bus its riders can catch. Choose the feasible timetable with the **smallest average of those 41 waits**.

The **objective** is the goal of reducing waiting. The **objective function** adds the 41 waits and divides by 41. Its **value** for the optimal on-time timetable is 12.4634 minutes. Here is the notation used to turn those instructions into the finite-grid mixed-integer linear program (MILP). “Finite grid” means there is a finite list of whole-minute shifts to choose from. [Report, equations (3.1)–(3.8)](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=3)

| Part of the model | Meaning |
|---|---|
| $a_i$, $r_i=a_i+180$ | Scheduled arrival and passenger-ready time for incoming trip $i$, in seconds after midnight. |
| $d_j$, $k$, $K_j$ | Original departure time for onward trip $j$ in seconds, one candidate shift $k$ in minutes, and its list of allowed shifts $K_j$. For a fixed departure, the list is just zero. |
| $z_{jk}$, $x_j$ | The binary choice $z_{jk}=1$ selects shift $k$. Exactly one is selected per trip. The resulting shift is $x_j=\sum_k k z_{jk}$, in minutes. |
| $D_j(x)=d_j+60x_j$ | New departure time in seconds. Moving the 16:20 trip two minutes earlier gives 58,800 − 120 = 58,680 seconds after midnight, or **16:18**. |
| $d_j+60k\ge r_i$ | A candidate departure is catchable if it leaves at or after the passenger is ready. On a catchable option the waiting cost is $c_{ijk}=d_j+60k-r_i$ seconds. |
| $y_{ijk}$ | The assignment of incoming opportunity $i$ to departure $j$ with shift $k$. Its assignments sum to one and may use only selected, catchable options. |

**Why seconds if we only change the timetable in minutes?** The observations in Scope B include seconds. An arrival at 16:17:00 can make a 16:20 departure after the allowance. An arrival at 16:17:01 misses it by one second. We choose shifts in whole minutes, calculate catchability in seconds, then divide by 60 when reporting average minutes.

**Why can the assignment be continuous?** Suppose someone is ready at 18:20 and the available buses leave at 18:22 and 18:52. Their waits are 2 and 32 minutes. A half-and-half mathematical assignment costs 17 minutes. Assigning all of it to 18:22 costs 2. With space to board, every incoming trip can take its earliest connection. In Scope B some scenarios can have slack in the worst-case objective, so we explicitly look up the earliest departure for every reported wait.

### What makes an individual shift feasible for the bus?

A **vehicle block** is the scheduled sequence of trips for one vehicle. The block tells us where the vehicle is expected before and after the trip. Physical vehicle identity on the street would require operational evidence. The incoming Route 22/23 trips and the six adjustable Route 215 trips have separate scheduled blocks in this study. Riders change buses at Ashmont.

Take the **16:20 Route 215**. Its preceding trip is scheduled to finish at Ashmont at **16:15**. With three minutes to turn around, the earliest it can leave is **16:18**. At the other end, this trip normally reaches Quincy Center at **17:08**. Its next assignment, a Route 220 trip at a different berth, starts at **17:14**. We allow three minutes to turn around plus two minutes to reposition, leaving just one minute to spare. So the latest it can leave Ashmont is **16:21**. Its actual choices are **−2, −1, 0 and +1 minutes**, all within the general ±5-minute limit.

Moving a trip moves *every stop* equally. If it leaves Ashmont a minute later, it reaches Quincy a minute later, using one minute of recovery time there. Equation (3.7) checks this for **12 pairs** of consecutive assignments touching the six selected trips. In symbols, $g_{pq}+60(x_q-x_p)\ge m_{pq}$: the adjusted gap from trip $p$ ending to trip $q$ starting must cover the required turnaround. The turnaround, berth allowance and transfer allowance are project assumptions. The three-minute **passenger** allowance and the three-minute **vehicle** turnaround apply to different movements. [Report, Appendix B](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=13)

### Why can two individually allowed shifts be infeasible together?

A **headway** is the gap between successive Route 215 departures from Ashmont toward Quincy. We check the six adjustable departures together with their fixed neighbors at **15:50** and **19:20**. Eight departures create **seven gaps**. For an earlier trip $e$ and a later trip $\ell$, with original gap $h$ in seconds, equation (3.8) is

$$
h-300 \le h+60(x_\ell-x_e) \le h+300.
$$

If the earlier bus leaves later, the gap shrinks. If the later bus leaves later, it grows. For the original **16:50 and 17:20** departures, the permitted gap is **25 to 35 minutes**.

| First departure | Next departure | New gap | Result for this pair |
|---|---|---:|---|
| 16:50 | 17:18 | 28 min | Feasible |
| 16:55 | 17:20 | 25 min | Feasible, exactly at the minimum |
| 16:55 | 17:18 | 23 min | Infeasible. The +5 and −2 shifts shrink the gap by seven minutes. |

**What about 17:15?** That would be 20 minutes after 16:55. It also falls outside the 17:20 trip's own vehicle-based shift range of −2 through +4. The model checks the vehicle's availability *and* the spacing between departures. [Report, pp. 4 and 13](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=4) · [Slide 5](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=5)

### What did the nominal optimization achieve, and who lost time?

The published and optimized totals are **554 and 511 opportunity-minutes**. The saving is 43 minutes across 41 arrivals, or **7.76%** of the published total. Eighteen incoming trips saved 57 minutes between them. Seven waited **two minutes longer each**, adding back 14 minutes. Sixteen had the same wait. For example, moving 18:20 to 18:22 helps the 18:19 arrival in Section 2, while a Route 23 arrival already ready at 17:55 waits 27 minutes instead of 25.

Three counts of seven arise in this project. The **seven headway gaps** are operating constraints. The **seven incoming transfers with longer waits** are a comparison with published service. The **seven nominal-optimal connections with zero seconds to spare** describe how sensitive some catches are to the assumed walking time. Under a 181-second allowance the fixed Scope A timetable's mean rises from **12.46 to 17.67 minutes**. Reoptimizing for that allowance produces **13.08**. A test of an existing timetable and a new optimization answer different planning questions. [Report, pp. 7–8 and Appendix F.3](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=7)

## 4. Phase 1 — Where did Scope B's historical arrivals come from?

### What is the difference between the timetable, the monthly export and LAMP?

| Source | Question it answers | How we used it |
|---|---|---|
| Dated MBTA GTFS timetable | When was this bus supposed to arrive? | Established each scheduled arrival at Ashmont. We matched the correct date, route, trip and terminal sequence to the corresponding October 15 opportunity. |
| MBTA monthly operational export | What time did the operational record give at this terminal? | Used the terminal time as an arrival estimate for **831** trips. The publisher describes the field as a timepoint departure, so its interpretation at the endpoint carries uncertainty. |
| MBTA LAMP bus-event data | What do the underlying tracking events suggest about arrival? | Compared timestamps where both sources existed. For **22** monthly gaps, LAMP supplied a qualified estimate from the final in-transit message on the approach to Ashmont. |

Those **831 + 22 = 853** estimates cover **99.07%** of the 861 scheduled opportunities. The other **eight** had no usable terminal time from either source. In the validation tables, **Dataset A** is monthly only, **Dataset B** uses qualified LAMP estimates, and **Dataset C** keeps the monthly value where available and fills gaps with qualified LAMP values. Both robust *approaches* use **Dataset C**. The LAMP fallbacks retain their source flags because a bus reporting on the approach provides weaker evidence of when riders could alight than a direct stop event. [Data-validation findings](../../Data%20Dec%206%202026/Scope_B_Final_Data_Validation.md) · [Report, Appendix E.2](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=16)

### Why keep two timestamps for the same bus?

There were **830** trips with both estimates. The median absolute discrepancy was **3 seconds** across all 830. We flagged **66** whose timestamps differed by more than **18 seconds** for review. Among those 66, the median discrepancy was **37.5 seconds**, with a maximum of **1,071 seconds** (17 minutes 51 seconds). For 62 of the 66, the monthly time matched the TransitMaster arrival field and LAMP chose a later in-transit timestamp. We applied the monthly-first rule consistently, counted each trip once, and kept the alternatives so the choice can be audited.

On **October 20**, a Route 23 trip was due at **18:19**. The monthly file gives **18:20:39**, a signed delay of **+99 seconds**. LAMP gives **18:10:30**, or **−510 seconds**. Their absolute difference is **609 seconds**. Add three minutes to each arrival. The monthly time implies catching the published **18:52** departure, while the LAMP time implies catching **18:20**. This is why we keep seconds and retain negative delays for early arrivals. [Paired timestamp records](../../Data%20Dec%206%202026/Scope_B_Source_Discrepancies.csv)

## 5. Phase 2 — How did we prepare training days and test days?

### Why do the project files say both 10/4 and 16/5?

The **original complete-case experiment** required usable estimates for all 41 trips on a date. Fourteen weekdays qualified. The **expanded primary experiment** brought the seven other regular weekdays back into the study, filling eight explicitly identified gaps. This let the test week include Monday through Friday and reduced the risk of learning only from days where every trip had a recorded terminal time.

| Experiment | October training dates | October held-out dates | Historical observations or inputs |
|---|---|---|---|
| **Original, 10/4** | 2, 5, 6, 8, 9, 13, 14, 15, 19, 23 | 26, 28, 29, 30 | 410 training + 164 testing, all with available estimates |
| **Expanded, 16/5** | 1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23 | 26, **27**, 28, 29, 30 | 649 available + 7 imputed = 656 training. 204 available + 1 imputed = 205 testing. |

Each day still represents 18 Route 22 and 23 Route 23 trips. Available training estimates comprise **631 monthly + 18 LAMP**. Available test estimates comprise **200 monthly + 4 LAMP**. The original complete dates keep their original assignments. We had already inspected full-month descriptive statistics, so the later week is a **retrospective holdout**. Its timetable scores played no part in setting bounds, selecting imputations or choosing a timetable. [Expanded data preparation and date allocations](../../Scope%20B%20Expanded%2016-5/README.md)

### How did we fill the eight gaps? Which bus was estimated at 18:20?

For five trips there was a credible timestamp earlier on the bus's journey. We took that timestamp and added a **median remaining travel time learned from matching training trips**. For three trips the upstream evidence was missing or conflicted, so we used the **median delay for that same route and scheduled arrival slot** in training. A masking check temporarily hid known training arrivals to estimate how well the methods worked. On 71 comparable training records, the upstream method's mean absolute error was **4.11 minutes**, versus **5.93 minutes** for the same-slot method. The errors on the eight genuinely missing times are unknown.

| Often-confused cases | What we know | What the analysis used |
|---|---|---|
| **Wednesday, Oct 7 · training · Route 22 due 18:12** | Two different vehicle traces made the upstream evidence ambiguous. | **18:20:45**, a same-slot estimate, **8 min 45 sec late**, flagged low confidence. |
| **Tuesday, Oct 27 · testing · Route 23 due 18:19** | The vehicle departed its origin at 17:59:47. Fifteen matching training trips gave a median 49 min 51 sec from there to Ashmont. Its terminal arrival was unconfirmed. | **18:49:38**, or **30 min 38 sec late**. Adding the transfer allowance makes riders ready at **18:52:38**. All four main timetables give them the fixed 19:20 departure and **27 min 22 sec** of waiting. |

Tuesday had **40 available arrivals and one imputation**. Adding Tuesday to the four-day results adds all 41 opportunities. The imputed arrival contributes the same wait to the four timetables at its adopted value. [Eight-trip imputation audit](../../Scope%20B%20Expanded%2016-5/review_inputs/imputations.csv) · [Report, Appendix A](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=12)

## 6. Phase 3 — What kinds of uncertain arrivals did we model?

### What is the difference between Scope A, Scope B Approach A and Scope B Approach B?

Take one afternoon with several Route 23 buses. In **Scope A**, every bus reaches Ashmont at its scheduled time. In **Scope B Approach A**, we might test a scenario where *every* Route 23 bus is ten minutes late. In **Scope B Approach B**, an early bus and a late bus can appear on the same route that afternoon. Both robust approaches choose one fixed onward timetable. They differ in the incoming arrival patterns that timetable must handle.

| Expanded training experiment | Route 22 delay in minutes | Route 23 delay in minutes | Scenarios | Best achievable worst scenario mean |
|---|---|---|---:|---:|
| Nominal, also used to reproduce Scope A | 0 | 0 | 1 | 12.46 min |
| Approach A, P75 | 0 to 11 | 0 to 9 | 120 | 15.10 min |
| Approach A, P90 | 0 to 15 | 0 to 15 | 256 | 15.41 min |
| Approach A, P95 | 0 to 18 | 0 to 18 | 361 | 15.68 min |
| Approach A, two-sided | −4 to 18 | −9 to 18 | 644 | 15.68 min |
| Approach B, historical | Each of 18 incoming trips has its own delay | Each of 23 incoming trips has its own delay | 16 historical days + 1 nominal = 17 | 15.99 min |

**Where do the bounds come from?** We used the **649 available training estimates**, including qualified LAMP estimates. For each route, we calculated the chosen delay percentile and rounded its upper bound up to a whole minute. Route 22's P95 was **1,072.30 seconds** and Route 23's was **1,065.75 seconds**. Each rounds up to 18 minutes. Using only available estimates keeps the seven training imputations from setting the bounds. Approach B does use those seven values so each training scenario has a complete vector of 41 arrivals. [Calibration and scenario counts](../../Scope%20B%20Expanded%20Primary/inputs/approach_a_candidate_boxes.csv) · [Report, pp. 5–6 and Appendix E.3](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=6)

### What does “common P95 stress grid” mean?

Imagine a table. Along the top are possible whole-minute delays for Route 22, from **0 through 18**. Down the side are the same choices for Route 23. Each cell is one hypothetical afternoon. In cell **(14, 15)** all 18 Route 22 trips arrive 14 minutes late and all 23 Route 23 trips arrive 15 minutes late. For one fixed timetable, find the first catchable bus for every incoming trip and average the 41 waits. Repeat for every cell. There are **19 × 19 = 361 cells**, including zero on each axis.

**Common** means every timetable is scored on the same cells. **Worst** means we report the largest of that timetable's 361 averages. The published timetable's worst cell was **(14, 15)**, with **16.51 minutes**. The expanded P95 timetable's worst cell was **(15, 11)**, with **15.68 minutes**. Moving a departure changes the delays at which riders just miss it. This is why we check the entire grid, including its interior. P95 describes the historical percentile used to choose the upper limits. The cells carry no assigned probabilities or guarantee about the proportion of passengers who make a connection. [Grid results](../../Scope%20B%20Expanded%20Primary/phase6/tables/set_scores.csv) · [Slide 12](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=12)

### Why did we also run the historical approach?

Actual estimates varied substantially *within the same route on the same date*. That within-day variation accounted for **87.6%** of the measured variation for Route 22 and **80.5%** for Route 23. Approach A gives a controlled experiment about a route-wide disruption. Approach B keeps the observed pattern of early and late individual trips together, down to the second. One row of its input is one training day and the 41 columns are its incoming trips. It also includes the all-on-time row. We kept the five historical test patterns separate. [Validation findings](../../Data%20Dec%206%202026/Scope_B_Final_Data_Validation.md) · [Historical training patterns](../../Scope%20B%20Expanded%20Primary/inputs/historical_training_scenarios.csv)

## 7. Phase 4 — How is the robust formulation a modification of Scope A?

### What changes in the equations when buses can run early or late?

Let $s$ denote one allowed scenario, and let $\delta_{is}$ be incoming trip $i$'s signed delay in seconds in that scenario. For a feasible timetable $x$, the robust decision can be written in one block:

$$
\begin{aligned}
r_{is} &= a_i+\delta_{is}+180 && \text{passenger ready time in seconds},\\
w_{is}(x) &= \min_{j:\,D_j(x)\ge r_{is}} [D_j(x)-r_{is}] && \text{wait for first catchable departure},\\
\min_{x,T}\quad &\frac{T}{41\times60} && \text{worst mean wait in minutes},\\
\sum_{i=1}^{41} w_{is}(x)&\le T && \text{for every scenario }s.
\end{aligned}
$$

The first two lines describe what we independently calculate for any fixed timetable. The report's MILP implements the connection choices with the assignment variables. In Scope B the catchable options, wait costs and assignments each gain a scenario index. The binary departure choices $z$ and resulting shifts $x$ are **shared across scenarios**. The vehicle and headway rules apply once to that shared timetable. Route 215 follows its selected plan in every replay. [Report, equations (4.1)–(4.9)](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=5)

**What is $T$?** For each scenario, add the waiting seconds across all 41 trips. The model requires $T$ to cover every one of those totals, then minimizes it. For expanded Approach B, the optimal worst total was **39,343 seconds**. Dividing by **41 × 60** gives **15.9931 minutes per opportunity**. That is the worst *daily average* among the 17 training patterns. It says nothing by itself about the longest wait experienced by one transfer. With one on-time scenario, the same formulation reduces to Scope A.

## 8. Phase 5 — How do we know the optimization actually ran?

### Where do Julia, HiGHS and exhaustive enumeration fit?

The November Scope A work used a Python implementation with **SciPy/HiGHS** and an exhaustive timetable check. In the final project, **Julia** ran the model built with **JuMP**, and **HiGHS** solved the MILPs. All six expanded runs finished with optimal status and a **zero reported optimality gap**. The nominal Julia run reproduced **30,660 total waiting seconds**, or **12.463414634 minutes**, and shifts **(−2, 0, −2, −1, +2, 0)**.

Separately, we enumerated every feasible whole-minute timetable. The six individual shift lists contain **4 × 8 × 7 × 8 × 8 × 8 = 114,688** candidate combinations. Checking the spacing and operating constraints leaves **71,673 feasible timetables**. For the expanded historical experiment that means conceptually scoring each candidate that survived against the same 17 patterns. Enumeration found the same optimum as the MILP for every expanded set. We also recomputed the earliest catchable bus for **57,359 opportunity–scenario cases** across the six selected timetables and checked **150 operating conditions**. Solver status, bounds, timings, shifts and independent checks are in the [Phase 5 verification table](../../Scope%20B%20Expanded%20Primary/phase5/results/freeze/verification_summary.csv).

**How did we handle the large box grids?** For a fixed onward timetable, the wait contributed by Route 22 depends only on its own delay, and likewise for Route 23. Because the grid includes every combination, the worst Route 22 delay can be paired with the worst Route 23 delay. Adding the two route-wise worst totals gives exactly the full-grid worst total. We verified this shortcut against the full grids. We scored historical days as complete 41-trip patterns, since taking one route from Tuesday and another from Thursday would create a new scenario. [Report, Section 5](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=6)

**What if two timetables tie?** Expanded P95 had two exact optima. We chose the one changing the fewest departures, then the smallest sum of absolute shifts, then the first signed shift vector in ascending order when read chronologically. This selected a timetable moving five buses by six minutes in total over another moving all six by 13 minutes. The verified timetable selections were frozen on **December 7 before held-out replay**. [Freeze record](../../Scope%20B%20Expanded%20Primary/phase5/results/freeze/freeze_manifest.json)

### What departure times did we actually select?

Each column below is a **complete alternative schedule for the same six buses**. Read down a column to see the timetable a planner could publish. Read across a row to see how one published departure changes.

| Published Route 215 | Scope A, on time | Scope B, P95 (original and expanded) | Scope B, original historical | Scope B, expanded historical |
|---:|---:|---:|---:|---:|
| 16:20 | 16:18 | 16:21 | 16:19 | 16:19 |
| 16:50 | 16:50 | 16:49 | 16:52 | 16:52 |
| 17:20 | 17:18 | 17:19 | 17:20 | 17:23 |
| 17:50 | 17:49 | 17:48 | 17:48 | 17:51 |
| 18:20 | 18:22 | 18:21 | 18:18 | 18:18 |
| 18:52 | 18:52 | 18:52 | 18:51 | 18:48 |

**Why do “original historical” and “expanded historical” differ?** The original chose a timetable against ten complete training days plus nominal, **11 scenarios**. The expanded model used sixteen training days plus nominal, **17 scenarios**. Adding six daily patterns changed which transfers put the greatest pressure on the timetable. The historical timetable therefore changed even though the objective and operating rules stayed the same. This comparison changes the training dates and the treatment of missing endpoints together. For P95, the original grid had **342** pairs (0–18 and 0–17), and the expanded grid had **361**. Both selected the same departure times. [Timetable records](../../Scope%20B%20Expanded%20Primary/phase6/tables/timetables.csv) · [Slide 7](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=7)

## 9. Phase 6 — How did the fixed timetables perform under the same conditions?

### How should I read the main results slide?

Compare schedules **down one column**. The first column assumes on-time arrivals. The second reports each timetable's *highest* mean across 361 hypothetical delay pairs. The last two are means across 164 and 205 historical opportunities, respectively. Every entry is in minutes after readiness.

| Fixed timetable | On-time mean | Worst mean on common P95 grid | Four complete test days | Full five-day test week |
|---|---:|---:|---:|---:|
| Published MBTA | 13.51 | 16.51 | 15.62 | 15.65 |
| Scope A, deterministic | **12.46** | 16.73 | 16.11 | 16.32 |
| Scope B, expanded P95 | 14.66 | **15.68** | 15.78 | 15.57 |
| Scope B, expanded historical | 13.34 | 16.68 | **14.95** | **14.90** |

Scope A gives the best coordination when the timetable is accurate. Against the specified route-wide stress, the P95 schedule offers the strongest protection, at the price of **2.20 minutes** of on-time mean wait compared with Scope A. On both historical test samples, the expanded historical timetable gives the lowest mean among these four. The five-day improvement over published service is about **45 seconds per opportunity**. For comparison, the original historical timetable scored **15.65** on the same four days and **15.69** on the five. [Report, Section 6](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=7) · [Slide 6](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=6)

### How can the average fall if more transfers have longer waits?

Over the full week, **93 transfers had shorter waits**, saving **569 minutes** in total. **99 had longer waits**, adding **415 minutes**, and **13 were unchanged**. The net saving is **569 − 415 = 154 opportunity-minutes**. Dividing by 205 gives the roughly 45-second average benefit. Its distribution matters as much as its size.

On **Wednesday, October 28**, a Route 23 transfer was ready at **16:19:11**. Under the published timetable, the 16:20 bus was **49 seconds** away. The historical timetable moved it to **16:19**, just **11 seconds before** readiness. Its next bus left at 16:52, giving a wait of **32 minutes 49 seconds**. The difference for this opportunity was **32 extra minutes**. Across the week, eight opportunities lost a connection and incurred **28 or 32 extra minutes**. All eight had monthly arrival estimates. These losses are a reason to examine specific connections before recommending a trial. [Report, Appendix D](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=14) · [Slides 8 and 10](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=8)

### What was the greedy heuristic on slide 9, and why compare it?

After evaluating the joint optimization, we asked whether a planner could achieve similar results with a simpler rule. Start with the published timetable. Visit the six departures **once, in chronological order**. For the current bus, try its feasible shifts while holding the others fixed, and keep a shift that improves the training objective. Then move to the next bus. Because it never revisits an earlier choice, this rule can miss an improvement that requires moving two buses together.

| Historical comparison | Joint optimization | One-at-a-time rule |
|---|---:|---:|
| Worst mean on its 17 training scenarios | **15.99** | 16.51 |
| Mean on four complete test days | **14.95** | 14.98 |
| Mean on five-day test week | 14.90 | **14.89** |

The rule matched the exact optimum in the separate on-time benchmark. On the historical training objective, optimizing all six departures together bought about **31 seconds** per opportunity in the worst scenario. On the five test days the rule was ahead by **less than one second** per opportunity. This is why the report calls the historical optimization best **among the four main timetables** and discusses the simple rule separately. [Report, Section 7](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=9) · [Slide 9](../../Phase%207/R1/presentation/1C57%20Slides.pdf#page=9) · [Benchmark comparisons](../../Scope%20B%20Expanded%20Primary/phase6/tables/matched_heuristic_benchmarks.csv)

## 10. Phase 7 — What can a planner take from the report, slides and video?

### Which timetable would we consider, and what remains uncertain?

For on-time coordination, the deterministic timetable is the verified benchmark. If the planning concern is a whole route running late, P95 protects the worst average on that specified grid. If the priority is the average transfer under the October trip-by-trip patterns, the historical timetable is a candidate for further evaluation. In choosing between them, a planner needs to decide how much protection to give a rider who might otherwise wait an extra half-hour.

Three follow-up questions could change that decision:

1. **Who is making each transfer?** Count riders and check actual boarding, walking and accessibility needs. Saving time on a heavily used connection could outweigh a larger saving on a lightly used one. An explicit limit or penalty for severe individual losses would express a different planning priority.
2. **Would the gains carry over to another month with real Route 215 operations?** Replay an independent month using actual onward departure and vehicle data. Check station movement and turnaround assumptions with operations staff. The October replay assumes Route 215 keeps the chosen timetable and allows an exact-time connection.
3. **Where did Routes 22 and 23 pick up their delays?** Trace each incoming vehicle's preceding assignment, origin departure and journey to Ashmont. The October 27 bus left Ruggles **32 min 47 sec late**. We have evidence of its late start, but its cause and its terminal arrival are uncertain. This helps distinguish a connection that might be improved by retiming Route 215 from one that might benefit more from recovery time upstream.

The original complete-case and expanded primary experiments are complete. Alternative imputation optimization runs, a combined route-level and historical uncertainty model, and cross-validation remain future work. [Report, Sections 7–8](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf#page=9) · [Expanded analysis and future work](../../Scope%20B%20Expanded%20Primary/README.md)

### Where do I find the final answer, a particular slide or the underlying numbers?

| If you want to… | Where to go |
|---|---|
| Follow the full argument and then inspect the mathematics | [Final technical report](../../Phase%207/R1/10-page%20report/1C57%20Project.pdf). Section 3 is Scope A, Section 4 is Scope B, Section 5 is verification, and Sections 6–8 give results and implications. |
| Explain the project aloud | [Final presentation](../../Phase%207/R1/presentation/1C57%20Slides.pdf) and [project video](../../Phase%207/R1/video/1C57%20Project%20Video.mp4). Slides 2 and 10 give a gain and a loss, slide 4 shows the study design, slide 6 compares outcomes, and slide 9 explains the simpler rule. |
| Check why an arrival was accepted or estimated | [Source validation](../../Data%20Dec%206%202026/Scope_B_Final_Data_Validation.md) and [expanded imputation evidence](../../Scope%20B%20Expanded%2016-5/README.md). |
| Find the precise departure shifts, objective values and gaps | [Julia and enumeration verification table](../../Scope%20B%20Expanded%20Primary/phase5/results/freeze/verification_summary.csv). |
| Trace one historical transfer or check a published average | [Individual held-out connections](../../Scope%20B%20Expanded%20Primary/phase6/tables/heldout_connections.csv) and [main comparison table](../../Scope%20B%20Expanded%20Primary/phase6/tables/main_comparison.csv). |
| Reproduce the calculation, starting from the saved inputs | [Repository reproduction instructions](../../README.md#reproduce-the-optimization). |
