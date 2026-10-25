# Same-mask external decoder comparison

Development-panel diagnosis. External decoders are fitted once per dataset on original JAR fit records; fixed hyperparameters never see evaluation errors. Three JAR adaptation seeds reuse paired masks and are repeated measurements, not independent datasets or sources.

The controls use train-normalized temporal lag windows (radius 2). Mean is a channel-mean baseline. MICE uses five posterior chained-regression imputations; optional IterativeImputer is deterministic. All are local adaptations; original-author implementations are not claimed.

Expected rows: 70; completed: 70; failed: 0.

| Dataset | Selector | Decoder | NMAE | JAR NMAE | Delta (external − JAR) | Paired rows |
|---|---|---|---:|---:|---:|---:|
| har | asts_jar | knn | 0.372334 | 0.439293 | -0.066960 | 1 |
| har | asts_jar | mean | 0.546678 | 0.439293 | +0.107385 | 1 |
| har | asts_jar | mice | 0.252213 | 0.439293 | -0.187080 | 1 |
| har | asts_jar | softimpute | 0.256162 | 0.439293 | -0.183131 | 1 |
| har | asts_jar | weighted_knn | 0.369800 | 0.439293 | -0.069494 | 1 |
| har | random | knn | 0.397789 | 0.473536 | -0.075747 | 1 |
| har | random | mean | 0.578230 | 0.473536 | +0.104694 | 1 |
| har | random | mice | 0.357242 | 0.473536 | -0.116294 | 1 |
| har | random | softimpute | 0.345464 | 0.473536 | -0.128072 | 1 |
| har | random | weighted_knn | 0.396264 | 0.473536 | -0.077272 | 1 |
| metro_traffic | asts_jar | knn | 0.359735 | 0.098945 | +0.260790 | 1 |
| metro_traffic | asts_jar | mean | 0.478123 | 0.098945 | +0.379178 | 1 |
| metro_traffic | asts_jar | mice | 0.158241 | 0.098945 | +0.059296 | 1 |
| metro_traffic | asts_jar | softimpute | 0.157001 | 0.098945 | +0.058056 | 1 |
| metro_traffic | asts_jar | weighted_knn | 0.359987 | 0.098945 | +0.261042 | 1 |
| metro_traffic | random | knn | 0.348157 | 0.136007 | +0.212150 | 1 |
| metro_traffic | random | mean | 0.478748 | 0.136007 | +0.342741 | 1 |
| metro_traffic | random | mice | 0.176624 | 0.136007 | +0.040617 | 1 |
| metro_traffic | random | softimpute | 0.205155 | 0.136007 | +0.069148 | 1 |
| metro_traffic | random | weighted_knn | 0.366281 | 0.136007 | +0.230274 | 1 |
| movement_rss | asts_jar | knn | 0.512871 | 0.352721 | +0.160150 | 1 |
| movement_rss | asts_jar | mean | 0.516200 | 0.352721 | +0.163479 | 1 |
| movement_rss | asts_jar | mice | 0.508182 | 0.352721 | +0.155461 | 1 |
| movement_rss | asts_jar | softimpute | 0.571141 | 0.352721 | +0.218419 | 1 |
| movement_rss | asts_jar | weighted_knn | 0.513284 | 0.352721 | +0.160563 | 1 |
| movement_rss | random | knn | 0.281533 | 0.253632 | +0.027902 | 1 |
| movement_rss | random | mean | 0.431898 | 0.253632 | +0.178266 | 1 |
| movement_rss | random | mice | 0.293614 | 0.253632 | +0.039983 | 1 |
| movement_rss | random | softimpute | 0.303372 | 0.253632 | +0.049741 | 1 |
| movement_rss | random | weighted_knn | 0.282849 | 0.253632 | +0.029218 | 1 |
| occupancy_detection | asts_jar | knn | 0.063320 | 0.014409 | +0.048911 | 1 |
| occupancy_detection | asts_jar | mean | 0.185424 | 0.014409 | +0.171015 | 1 |
| occupancy_detection | asts_jar | mice | 0.027048 | 0.014409 | +0.012639 | 1 |
| occupancy_detection | asts_jar | softimpute | 0.041551 | 0.014409 | +0.027142 | 1 |
| occupancy_detection | asts_jar | weighted_knn | 0.067878 | 0.014409 | +0.053469 | 1 |
| occupancy_detection | random | knn | 0.095076 | 0.014449 | +0.080627 | 1 |
| occupancy_detection | random | mean | 0.206755 | 0.014449 | +0.192306 | 1 |
| occupancy_detection | random | mice | 0.071058 | 0.014449 | +0.056609 | 1 |
| occupancy_detection | random | softimpute | 0.062022 | 0.014449 | +0.047572 | 1 |
| occupancy_detection | random | weighted_knn | 0.102924 | 0.014449 | +0.088475 | 1 |
| room_occupancy | asts_jar | knn | 0.032199 | 0.020676 | +0.011522 | 1 |
| room_occupancy | asts_jar | mean | 0.373083 | 0.020676 | +0.352407 | 1 |
| room_occupancy | asts_jar | mice | 0.117150 | 0.020676 | +0.096473 | 1 |
| room_occupancy | asts_jar | softimpute | 0.084081 | 0.020676 | +0.063405 | 1 |
| room_occupancy | asts_jar | weighted_knn | 0.032309 | 0.020676 | +0.011632 | 1 |
| room_occupancy | random | knn | 0.032247 | 0.019752 | +0.012495 | 1 |
| room_occupancy | random | mean | 0.368883 | 0.019752 | +0.349131 | 1 |
| room_occupancy | random | mice | 0.101607 | 0.019752 | +0.081855 | 1 |
| room_occupancy | random | softimpute | 0.060843 | 0.019752 | +0.041091 | 1 |
| room_occupancy | random | weighted_knn | 0.032696 | 0.019752 | +0.012944 | 1 |
| seoul_bike | asts_jar | knn | 0.208858 | 0.125730 | +0.083129 | 1 |
| seoul_bike | asts_jar | mean | 0.482246 | 0.125730 | +0.356516 | 1 |
| seoul_bike | asts_jar | mice | 0.262715 | 0.125730 | +0.136985 | 1 |
| seoul_bike | asts_jar | softimpute | 0.175719 | 0.125730 | +0.049990 | 1 |
| seoul_bike | asts_jar | weighted_knn | 0.208422 | 0.125730 | +0.082692 | 1 |
| seoul_bike | random | knn | 0.229767 | 0.129667 | +0.100100 | 1 |
| seoul_bike | random | mean | 0.482629 | 0.129667 | +0.352962 | 1 |
| seoul_bike | random | mice | 0.239614 | 0.129667 | +0.109947 | 1 |
| seoul_bike | random | softimpute | 0.181068 | 0.129667 | +0.051400 | 1 |
| seoul_bike | random | weighted_knn | 0.229379 | 0.129667 | +0.099711 | 1 |
| tetouan_power | asts_jar | knn | 0.144368 | 0.058186 | +0.086183 | 1 |
| tetouan_power | asts_jar | mean | 0.430238 | 0.058186 | +0.372052 | 1 |
| tetouan_power | asts_jar | mice | 0.065093 | 0.058186 | +0.006907 | 1 |
| tetouan_power | asts_jar | softimpute | 0.132463 | 0.058186 | +0.074278 | 1 |
| tetouan_power | asts_jar | weighted_knn | 0.144473 | 0.058186 | +0.086288 | 1 |
| tetouan_power | random | knn | 0.155412 | 0.064366 | +0.091047 | 1 |
| tetouan_power | random | mean | 0.425058 | 0.064366 | +0.360692 | 1 |
| tetouan_power | random | mice | 0.095113 | 0.064366 | +0.030748 | 1 |
| tetouan_power | random | softimpute | 0.149239 | 0.064366 | +0.084873 | 1 |
| tetouan_power | random | weighted_knn | 0.157312 | 0.064366 | +0.092946 | 1 |

Do not compare unequal completion sets. Inspect failure rows before drawing rankings. GAIN/BRITS labels denote documented local adaptations of their core objectives, not author-release results. Smoke uses four deep updates and is solely a functionality check; full uses 256. Different JAR continuation checkpoints do not constitute independent external-decoder training repeats.
