# Retiming Route 215 at Ashmont

**Five-minute video script · target cut 4:54**  
Alex Lim, Yun Ji Seo and Luran Wang

The clock below runs from the first frame. Speaker and slide headings are recording cues. Read the paragraphs aloud. The [slide-only video](Ashmont_Recording_Visuals.mp4) advances at the listed times. For a live slide-share recording, follow slides 1, 2, 4, 6, 8 and 10 in the [presentation](../presentation/Ashmont_Transfer_Planning.pptx).

### 0:00–0:36 · Slide 1 · Alex Lim

Imagine arriving at Ashmont just as your connecting bus pulls away. The next Route 215 toward Quincy Center can be about half an hour away. Could moving a few departures by just a few minutes make that transfer easier?

We studied weekday arrivals on Routes 22 and 23 between four and seven in the evening. That gives us 41 chances to transfer each day and six Route 215 departures we can change. Each incoming trip counts once because we don't know how many riders actually transfer.

### 0:36–1:28 · Slide 2 · Alex Lim

Here's one transfer from October 22. A Route 23 bus was estimated to reach Ashmont at 5:19 and 24 seconds. We allow three minutes to walk between bays and board. That makes the transfer ready at 5:22 and 24 seconds.

On the published timetable, the 5:20 bus has already left. The next one leaves at 5:50. That's 27 minutes and 36 seconds of waiting after the walk. Our historical timetable moves the 5:20 bus to 5:23. The same transfer now waits just 36 seconds.

Three minutes of movement saves 27 minutes on this connection. Yun Ji, how do we weigh that gain against the others?

### 1:28–2:22 · Slide 4 · Yun Ji Seo

We compared three ways to choose one timetable. Scope A asks what works best if all incoming buses arrive on schedule. Our first robust model tests what happens when all the buses on one route share a delay. Each route can have a different delay.

The second robust model replays past days. One incoming bus can be early and the next one late. Each robust model chooses the timetable with the smallest average wait in its worst training scenario.

Buses still need time to turn around, and consecutive departures must stay reasonably spaced. We solved the model and independently checked every feasible timetable, over 71,000 in all.

### 2:22–3:21 · Slide 6 · Yun Ji Seo

What works best depends on the conditions. When arrivals are on time, Scope A cuts average waiting from 13.51 to 12.46 minutes. When both incoming routes face delays of up to 18 minutes each, the route-level timetable gives the lowest worst-case average, 15.68 minutes.

For the expanded historical model, we trained on 16 weekdays and froze the timetable before testing. On four days with complete arrival estimates, the mean wait fell from 15.62 to 14.95 minutes compared with the published timetable.

Adding Tuesday gives us the full workweek, including one imputed arrival. The mean fell from 15.65 to 14.90 minutes, about 45 seconds saved per opportunity. Luran, who actually gains from that change?

### 3:21–4:05 · Slide 8 · Luran Wang

Across those five days, we evaluated 205 transfer opportunities. The historical timetable shortened 93 waits, lengthened 99 and left 13 unchanged.

How can the mean still go down? The shorter waits saved 569 minutes in total. The longer waits added 415. That leaves 154 minutes saved across the incoming trips. Eight waits grew by 28 or 32 minutes. The longest wait rose from 31 minutes and 6 seconds to 32 minutes and 49 seconds.

A simple adjustment rule also came within one second per opportunity of the optimizer on the five-day mean.

### 4:05–4:54 · Slide 10 · Luran Wang

For a planner, the historical timetable is a candidate to test. First, count the riders making the transfers that improve and those that get worse. We assumed Route 215 leaves on its chosen schedule. Observing its actual departures could change which connections riders catch.

We would also check another month and trace delays back to where the incoming buses start. One Tuesday, a Route 23 bus was already over 32 minutes late leaving Ruggles. We could only estimate when it reached Ashmont.

A few minutes can determine whether someone catches a bus or waits half an hour. The next decision is which connections to protect.
