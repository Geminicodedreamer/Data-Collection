# Same-mask external decoder comparison

Development-panel diagnosis. External decoders are fitted once per dataset on original JAR fit records; fixed hyperparameters never see evaluation errors. Three JAR adaptation seeds reuse paired masks and are repeated measurements, not independent datasets or sources.

The controls use train-normalized temporal lag windows (radius 2). Mean is a channel-mean baseline. MICE uses five posterior chained-regression imputations; optional IterativeImputer is deterministic. All are local adaptations; original-author implementations are not claimed.

Expected rows: 336; completed: 336; failed: 0.

| Dataset | Selector | Decoder | NMAE | JAR NMAE | Delta (external − JAR) | Paired rows |
|---|---|---|---:|---:|---:|---:|
| har | asts_jar | brits | 0.314149 | 0.227808 | +0.086342 | 12 |
| har | asts_jar | gain | 1.694246 | 0.227808 | +1.466439 | 12 |
| har | random | brits | 0.318655 | 0.240949 | +0.077706 | 12 |
| har | random | gain | 1.680131 | 0.240949 | +1.439182 | 12 |
| metro_traffic | asts_jar | brits | 0.165906 | 0.080762 | +0.085144 | 12 |
| metro_traffic | asts_jar | gain | 0.294593 | 0.080762 | +0.213830 | 12 |
| metro_traffic | random | brits | 0.196182 | 0.110093 | +0.086089 | 12 |
| metro_traffic | random | gain | 0.313404 | 0.110093 | +0.203311 | 12 |
| movement_rss | asts_jar | brits | 0.426339 | 0.298288 | +0.128052 | 12 |
| movement_rss | asts_jar | gain | 0.478139 | 0.298288 | +0.179851 | 12 |
| movement_rss | random | brits | 0.310573 | 0.257256 | +0.053316 | 12 |
| movement_rss | random | gain | 0.330608 | 0.257256 | +0.073351 | 12 |
| occupancy_detection | asts_jar | brits | 0.277842 | 0.023233 | +0.254609 | 12 |
| occupancy_detection | asts_jar | gain | 0.323710 | 0.023233 | +0.300477 | 12 |
| occupancy_detection | random | brits | 0.295794 | 0.025995 | +0.269799 | 12 |
| occupancy_detection | random | gain | 0.342346 | 0.025995 | +0.316351 | 12 |
| room_occupancy | asts_jar | brits | 0.087664 | 0.038067 | +0.049597 | 12 |
| room_occupancy | asts_jar | gain | 0.228852 | 0.038067 | +0.190785 | 12 |
| room_occupancy | random | brits | 0.087401 | 0.037710 | +0.049691 | 12 |
| room_occupancy | random | gain | 0.217242 | 0.037710 | +0.179532 | 12 |
| seoul_bike | asts_jar | brits | 0.221525 | 0.135941 | +0.085585 | 12 |
| seoul_bike | asts_jar | gain | 0.523971 | 0.135941 | +0.388031 | 12 |
| seoul_bike | random | brits | 0.239920 | 0.146807 | +0.093114 | 12 |
| seoul_bike | random | gain | 0.532019 | 0.146807 | +0.385212 | 12 |
| tetouan_power | asts_jar | brits | 0.228289 | 0.066628 | +0.161661 | 12 |
| tetouan_power | asts_jar | gain | 0.374020 | 0.066628 | +0.307392 | 12 |
| tetouan_power | random | brits | 0.239228 | 0.075247 | +0.163981 | 12 |
| tetouan_power | random | gain | 0.365525 | 0.075247 | +0.290279 | 12 |

Do not compare unequal completion sets. Inspect failure rows before drawing rankings. GAIN/BRITS labels denote documented local adaptations of their core objectives, not author-release results. Smoke uses four deep updates and is solely a functionality check; full uses 256. Different JAR continuation checkpoints do not constitute independent external-decoder training repeats.
