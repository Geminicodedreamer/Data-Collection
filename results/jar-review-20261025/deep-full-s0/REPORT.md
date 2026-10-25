# Same-mask external decoder comparison

Development-panel diagnosis. External decoders are fitted once per dataset on original JAR fit records; fixed hyperparameters never see evaluation errors. Three JAR adaptation seeds reuse paired masks and are repeated measurements, not independent datasets or sources.

The controls use train-normalized temporal lag windows (radius 2). Mean is a channel-mean baseline. MICE uses five posterior chained-regression imputations; optional IterativeImputer is deterministic. All are local adaptations; original-author implementations are not claimed.

Expected rows: 336; completed: 336; failed: 0.

| Dataset | Selector | Decoder | NMAE | JAR NMAE | Delta (external − JAR) | Paired rows |
|---|---|---|---:|---:|---:|---:|
| har | asts_jar | brits | 0.295729 | 0.227808 | +0.067921 | 12 |
| har | asts_jar | gain | 0.595826 | 0.227808 | +0.368018 | 12 |
| har | random | brits | 0.305972 | 0.240949 | +0.065023 | 12 |
| har | random | gain | 0.614751 | 0.240949 | +0.373802 | 12 |
| metro_traffic | asts_jar | brits | 0.154694 | 0.080762 | +0.073931 | 12 |
| metro_traffic | asts_jar | gain | 0.288489 | 0.080762 | +0.207727 | 12 |
| metro_traffic | random | brits | 0.190086 | 0.110093 | +0.079992 | 12 |
| metro_traffic | random | gain | 0.313644 | 0.110093 | +0.203550 | 12 |
| movement_rss | asts_jar | brits | 0.477341 | 0.298288 | +0.179053 | 12 |
| movement_rss | asts_jar | gain | 0.432082 | 0.298288 | +0.133794 | 12 |
| movement_rss | random | brits | 0.349105 | 0.257256 | +0.091849 | 12 |
| movement_rss | random | gain | 0.321166 | 0.257256 | +0.063910 | 12 |
| occupancy_detection | asts_jar | brits | 0.244053 | 0.023233 | +0.220820 | 12 |
| occupancy_detection | asts_jar | gain | 0.309866 | 0.023233 | +0.286633 | 12 |
| occupancy_detection | random | brits | 0.260232 | 0.025995 | +0.234237 | 12 |
| occupancy_detection | random | gain | 0.341131 | 0.025995 | +0.315136 | 12 |
| room_occupancy | asts_jar | brits | 0.084309 | 0.038067 | +0.046242 | 12 |
| room_occupancy | asts_jar | gain | 0.137742 | 0.038067 | +0.099675 | 12 |
| room_occupancy | random | brits | 0.081935 | 0.037710 | +0.044225 | 12 |
| room_occupancy | random | gain | 0.134947 | 0.037710 | +0.097237 | 12 |
| seoul_bike | asts_jar | brits | 0.223471 | 0.135941 | +0.087531 | 12 |
| seoul_bike | asts_jar | gain | 0.519545 | 0.135941 | +0.383604 | 12 |
| seoul_bike | random | brits | 0.245571 | 0.146807 | +0.098764 | 12 |
| seoul_bike | random | gain | 0.545532 | 0.146807 | +0.398725 | 12 |
| tetouan_power | asts_jar | brits | 0.245908 | 0.066628 | +0.179280 | 12 |
| tetouan_power | asts_jar | gain | 0.362172 | 0.066628 | +0.295544 | 12 |
| tetouan_power | random | brits | 0.259137 | 0.075247 | +0.183890 | 12 |
| tetouan_power | random | gain | 0.360904 | 0.075247 | +0.285657 | 12 |

Do not compare unequal completion sets. Inspect failure rows before drawing rankings. GAIN/BRITS labels denote documented local adaptations of their core objectives, not author-release results. Smoke uses four deep updates and is solely a functionality check; full uses 256. Different JAR continuation checkpoints do not constitute independent external-decoder training repeats.
