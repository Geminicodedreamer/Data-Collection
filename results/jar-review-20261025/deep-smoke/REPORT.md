# Same-mask external decoder comparison

Development-panel diagnosis. External decoders are fitted once per dataset on original JAR fit records; fixed hyperparameters never see evaluation errors. Three JAR adaptation seeds reuse paired masks and are repeated measurements, not independent datasets or sources.

The controls use train-normalized temporal lag windows (radius 2). Mean is a channel-mean baseline. MICE uses five posterior chained-regression imputations; optional IterativeImputer is deterministic. All are local adaptations; original-author implementations are not claimed.

Expected rows: 28; completed: 28; failed: 0.

| Dataset | Selector | Decoder | NMAE | JAR NMAE | Delta (external − JAR) | Paired rows |
|---|---|---|---:|---:|---:|---:|
| har | asts_jar | brits | 0.538485 | 0.439293 | +0.099192 | 1 |
| har | asts_jar | gain | 0.540741 | 0.439293 | +0.101447 | 1 |
| har | random | brits | 0.569388 | 0.473536 | +0.095852 | 1 |
| har | random | gain | 0.565785 | 0.473536 | +0.092249 | 1 |
| metro_traffic | asts_jar | brits | 0.423048 | 0.098945 | +0.324103 | 1 |
| metro_traffic | asts_jar | gain | 0.531887 | 0.098945 | +0.432942 | 1 |
| metro_traffic | random | brits | 0.443695 | 0.136007 | +0.307688 | 1 |
| metro_traffic | random | gain | 0.541768 | 0.136007 | +0.405761 | 1 |
| movement_rss | asts_jar | brits | 0.663189 | 0.352721 | +0.310467 | 1 |
| movement_rss | asts_jar | gain | 0.577573 | 0.352721 | +0.224852 | 1 |
| movement_rss | random | brits | 0.513952 | 0.253632 | +0.260321 | 1 |
| movement_rss | random | gain | 0.456054 | 0.253632 | +0.202422 | 1 |
| occupancy_detection | asts_jar | brits | 0.204142 | 0.014409 | +0.189733 | 1 |
| occupancy_detection | asts_jar | gain | 0.863648 | 0.014409 | +0.849239 | 1 |
| occupancy_detection | random | brits | 0.226326 | 0.014449 | +0.211877 | 1 |
| occupancy_detection | random | gain | 0.936143 | 0.014449 | +0.921694 | 1 |
| room_occupancy | asts_jar | brits | 0.285508 | 0.020676 | +0.264832 | 1 |
| room_occupancy | asts_jar | gain | 1.440009 | 0.020676 | +1.419333 | 1 |
| room_occupancy | random | brits | 0.272975 | 0.019752 | +0.253223 | 1 |
| room_occupancy | random | gain | 1.401570 | 0.019752 | +1.381818 | 1 |
| seoul_bike | asts_jar | brits | 0.439615 | 0.125730 | +0.313885 | 1 |
| seoul_bike | asts_jar | gain | 2.437446 | 0.125730 | +2.311717 | 1 |
| seoul_bike | random | brits | 0.443200 | 0.129667 | +0.313532 | 1 |
| seoul_bike | random | gain | 2.074047 | 0.129667 | +1.944380 | 1 |
| tetouan_power | asts_jar | brits | 0.437255 | 0.058186 | +0.379069 | 1 |
| tetouan_power | asts_jar | gain | 0.731565 | 0.058186 | +0.673380 | 1 |
| tetouan_power | random | brits | 0.437359 | 0.064366 | +0.372993 | 1 |
| tetouan_power | random | gain | 0.728731 | 0.064366 | +0.664365 | 1 |

Do not compare unequal completion sets. Inspect failure rows before drawing rankings. GAIN/BRITS labels denote documented local adaptations of their core objectives, not author-release results. Smoke uses four deep updates and is solely a functionality check; full uses 256. Different JAR continuation checkpoints do not constitute independent external-decoder training repeats.
